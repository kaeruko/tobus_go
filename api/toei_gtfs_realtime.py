"""GTFS-native vehicle-position identity validation (not TripUpdates delays)."""
from __future__ import annotations

import datetime as dt
import math
import logging
import re
from collections import Counter
from zoneinfo import ZoneInfo

from google.transit import gtfs_realtime_pb2

from gtfs_loader import TOEI_GTFS_SCHEMA_VERSION

logger = logging.getLogger(__name__)

STRICT_EXPLICIT_DATE = "explicit-date-v1"
CALENDAR_WINDOW_5_30 = "calendar-window-5-30-v1"
_JST = ZoneInfo("Asia/Tokyo")


def _parse_service_date(raw_date):
    if len(raw_date) != 8 or not raw_date.isascii() or not raw_date.isdigit():
        raise ValueError(raw_date)
    return dt.date(int(raw_date[:4]), int(raw_date[4:6]), int(raw_date[6:]))


def calendar_window_service_date(repository, trip_id, sequence, status, timestamp):
    """Find the unique active scheduled instance in the explicit 5/30 window.

    Tokyo has no service-day DST transition. Enumerate *all* possible days
    algebraically from the minute schedule, including 24xx times, rather than
    choosing today's date or the nearest departure. Long/frequency trips need
    explicit date identification; the v3 input compiler rejects frequencies.
    No date is returned when the evidence is out of scope or ambiguous.
    """
    rows = repository.stop_times[trip_id]
    ordered = sorted(rows)
    index = ordered.index(sequence)
    if rows[ordered[-1]][2] - rows[ordered[0]][1] >= 1440:
        return None, "long_trip_requires_service_date"
    current = rows[sequence]
    if status == "STOPPED_AT":
        earliest, latest = current[1], current[2]
    elif status in ("IN_TRANSIT_TO", "INCOMING_AT"):
        earliest = rows[ordered[index - 1]][2] if index else current[1]
        latest = current[1]
    else:
        return None, "unsupported_stop_status"
    # Exact integer seconds, using the same rounded static timetable minutes
    # as route search. A timestamp on either boundary is included.
    lower = (earliest - 5) * 60
    upper = (latest + 30) * 60
    if upper < lower:
        raise ValueError("Inverted GTFS-RT observation window")
    if upper - lower >= 86400:
        return None, "overlapping_service_date_windows"
    try:
        obs = dt.datetime.fromtimestamp(timestamp, _JST)
        midnight = dt.datetime.combine(obs.date(), dt.time(), tzinfo=_JST)
        second = int((obs - midnight).total_seconds())
        min_offset = -((upper - second) // 86400)
        max_offset = (second - lower) // 86400
        candidates = [obs.date() + dt.timedelta(days=offset)
                      for offset in range(min_offset, max_offset + 1)]
    except (OverflowError, OSError, ValueError):
        return None, "invalid_observation_timestamp"
    # Calendar/repository errors are not timestamp failures; propagate.
    service_id = repository.trips[trip_id]["service_id"]
    active = [candidate for candidate in candidates
              if service_id in repository.get_active_service_ids(candidate)]
    if len(active) != 1:
        return None, "no_calendar_window_match" if not active else "ambiguous_calendar_window_match"
    return active[0], None


def parse_native_vehicle_positions(content, repository, *, observation_policy=STRICT_EXPLICIT_DATE):
    """Validate each external observation against the exact static run.

    Sequence numbers are ordered keys, not dense indexes. Reject an observation
    with a precise reason rather than guessing a route, stop or other trip.
    The default still requires explicit date/status. The separately selected
    calendar-window contract handles GTFS-RT's absent optional fields;
    it is not an exception retry or an implicit fallback. A malformed
    message itself raises.
    """
    if observation_policy not in (STRICT_EXPLICIT_DATE, CALENDAR_WINDOW_5_30):
        raise ValueError(f"Unknown native observation policy {observation_policy!r}")
    calendar_mode = observation_policy == CALENDAR_WINDOW_5_30
    if (repository.feed_id != "toei_bus" or repository.schema_version != TOEI_GTFS_SCHEMA_VERSION
            or not repository.is_loaded or not repository.input_validation):
        raise ValueError("Native VehiclePosition requires validated Toei GTFS v3")
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(content)
    if not feed.IsInitialized() or not feed.header.HasField("timestamp"):
        raise ValueError("Native VehiclePosition feed lacks required header/timestamp")
    if calendar_mode:
        if (feed.header.gtfs_realtime_version != "2.0"
                or feed.header.incrementality != gtfs_realtime_pb2.FeedHeader.FULL_DATASET
                or not feed.header.timestamp):
            raise ValueError("Calendar-window policy requires a timestamped GTFS-RT 2.0 full dataset")
        entity_ids = [entity.id for entity in feed.entity]
        if any(not identity for identity in entity_ids) or len(set(entity_ids)) != len(entity_ids):
            raise ValueError("GTFS-RT contains missing/duplicate feed entity IDs")
        vehicle_ids = Counter(entity.vehicle.vehicle.id for entity in feed.entity
                              if entity.HasField("vehicle") and entity.vehicle.vehicle.id)
        if any(count > 1 for count in vehicle_ids.values()):
            raise ValueError("GTFS-RT contains duplicate vehicle IDs")
    results = []
    for entity in feed.entity:
        if not entity.HasField("vehicle"):
            continue
        vehicle = entity.vehicle
        descriptor = vehicle.trip
        trip_id, route_id = descriptor.trip_id, descriptor.route_id
        trip = repository.trips.get(trip_id)
        reason = None
        date = None
        date_source = None
        status_source = None
        if calendar_mode and (entity.is_deleted or descriptor.schedule_relationship !=
                              gtfs_realtime_pb2.TripDescriptor.SCHEDULED):
            reason = "unsupported_schedule_relationship"
        elif not trip:
            reason = "unknown_static_trip"
        elif route_id != trip["route_id"]:
            reason = "static_route_mismatch"
        elif (calendar_mode and descriptor.HasField("direction_id")
              and str(descriptor.direction_id) != trip.get("direction_id")):
            reason = "static_direction_mismatch"
        elif not descriptor.HasField("start_date"):
            if not calendar_mode:
                reason = "missing_service_date"
        else:
            try:
                date = _parse_service_date(descriptor.start_date)
            except ValueError:
                reason = "invalid_service_date"
            else:
                if trip["service_id"] not in repository.get_active_service_ids(date):
                    reason = "inactive_service_date"
                date_source = "feed_start_date"
        if reason is None:
            rows = repository.stop_times[trip_id]
            sequence = vehicle.current_stop_sequence
            if calendar_mode and descriptor.HasField("start_time"):
                match = re.fullmatch(r"([0-9]+):([0-5][0-9]):([0-5][0-9])", descriptor.start_time)
                if (match is None or
                        (int(match[1]) * 3600 + int(match[2]) * 60 + int(match[3]) + 30) // 60
                        != rows[min(rows)][2]):
                    reason = "static_start_time_mismatch"
            if reason is not None:
                # A supplied but incompatible descriptor is never replaced.
                pass
            elif not vehicle.HasField("current_stop_sequence") or sequence not in rows:
                reason = "unknown_static_sequence"
            elif not vehicle.HasField("stop_id") or vehicle.stop_id != rows[sequence][0]:
                reason = "static_stop_mismatch"
            elif not vehicle.HasField("current_status") and not calendar_mode:
                reason = "missing_stop_status"
            elif not vehicle.vehicle.id or not vehicle.HasField("timestamp") or not vehicle.HasField("position"):
                reason = "missing_vehicle_identity_or_position"
            elif (not math.isfinite(vehicle.position.latitude)
                  or not math.isfinite(vehicle.position.longitude)
                  or not -90 <= vehicle.position.latitude <= 90
                  or not -180 <= vehicle.position.longitude <= 180):
                reason = "invalid_vehicle_coordinate"
            elif calendar_mode and (not vehicle.timestamp or vehicle.timestamp > feed.header.timestamp):
                reason = "invalid_observation_timestamp"
        if reason is None:
            # GTFS-RT reference specifies IN_TRANSIT_TO when current_status is
            # absent; this is protocol semantics, not a guessed vehicle state.
            status = (gtfs_realtime_pb2.VehiclePosition.VehicleStopStatus.Name(vehicle.current_status)
                      if vehicle.HasField("current_status") else "IN_TRANSIT_TO")
            status_source = "feed" if vehicle.HasField("current_status") else "gtfs_rt_spec_default"
            if date is None:
                date, reason = calendar_window_service_date(repository, trip_id, sequence, status, vehicle.timestamp)
                date_source = CALENDAR_WINDOW_5_30
        if reason:
            logger.warning("Native GTFS-RT observation rejected: reason=%s entity=%r trip=%r route=%r stop=%r sequence=%s",
                           reason, entity.id, trip_id, route_id, vehicle.stop_id, vehicle.current_stop_sequence)
            continue

        ordered = sorted(rows)
        index = ordered.index(sequence)
        if status == "STOPPED_AT":
            from_sequence = sequence
            following = ordered[index + 1] if index + 1 < len(ordered) else None
        else:
            from_sequence = ordered[index - 1] if index else None
            following = sequence
        from_stop = rows[from_sequence][0] if from_sequence is not None else None
        next_stop = rows[following][0] if following is not None else None
        observed = repository.stops[vehicle.stop_id]
        next_info = repository.stops[next_stop] if next_stop is not None else None
        results.append({
            "identity_contract": "toei_gtfs_v3", "service_date": date.isoformat(),
            **({"observation_policy": observation_policy, "service_date_source": date_source,
                "current_status_source": status_source} if calendar_mode else {}),
            "vehicle_id": vehicle.vehicle.id, "lat": vehicle.position.latitude,
            "lon": vehicle.position.longitude, "trip_id": trip_id,
            "trip_stop_ids": [rows[seq][0] for seq in ordered],
            "from_stop_sequence": from_sequence, "observed_stop_sequence": sequence,
            "current_stop_sequence": sequence, "before_first_stop": from_sequence is None,
            "current_status": status, "feed_timestamp": int(feed.header.timestamp),
            "vehicle_timestamp": int(vehicle.timestamp), "timestamp": int(vehicle.timestamp),
            "raw_stop_id": vehicle.stop_id, "stop_id": vehicle.stop_id,
            "raw_stop_name": observed["name"], "raw_stop_name_en": observed["name_en"],
            "route_id": route_id, "route_short_name": repository.routes[route_id]["route_short_name"],
            "destination": trip["trip_headsign"], "next_stop_id": next_stop,
            "next_stop": next_info["name"] if next_info is not None else None,
            "next_stop_en": next_info["name_en"] if next_info is not None else None,
            # Existing Flutter wire fields historically contain raw GTFS IDs.
            "odpt:busroute": route_id, "odpt:fromBusstopPole": from_stop,
        })
    return results
