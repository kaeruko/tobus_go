"""Inspect an explicitly captured VehiclePosition protobuf against a pinned v3 feed.

Read-only. No network, credentials, inferred dates, or modification to runtime
contract. Report field presence and all independent conflicts, plus the strict
parser's actual accept/reject counts. Do not write raw vehicle IDs/coordinates
to the report. A rejected observation is never assigned to another trip.
"""
from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import json
import logging
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from google.transit import gtfs_realtime_pb2
from gtfs_loader import GtfsRepository, TOEI_GTFS_SCHEMA_VERSION
from gtfs_state import load_compiled_state, sha256_file
from toei_gtfs_realtime import parse_native_vehicle_positions

JST = ZoneInfo("Asia/Tokyo")


def _has(message, field):
    return message.HasField(field)


def _date(value):
    if len(value) != 8 or not value.isascii() or not value.isdigit():
        raise ValueError("Invalid GTFS service date")
    return dt.date(int(value[:4]), int(value[4:6]), int(value[6:]))


def _range(values):
    return {"min": min(values), "max": max(values)} if values else None


class _Reasons(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.WARNING)
        self.counts = Counter()

    def emit(self, record):
        if (not record.msg.startswith("Native GTFS-RT observation rejected: reason=")
                or not record.args):
            raise RuntimeError("Unexpected GTFS-RT parser diagnostic")
        self.counts[record.args[0]] += 1


def audit_vehicle_positions(content, repo):
    if (repo.schema_version != TOEI_GTFS_SCHEMA_VERSION
            or repo.feed_id != "toei_bus" or not repo.is_loaded or not repo.input_validation):
        raise ValueError("Audit requires validated Toei GTFS v3")
    message = gtfs_realtime_pb2.FeedMessage()
    message.ParseFromString(content)
    if not message.IsInitialized():
        raise ValueError("Uninitialized GTFS-RT protobuf: " + ", ".join(message.FindInitializationErrors()))
    field_presence, field_nonempty, conflicts, statuses, relationships = (
        Counter(), Counter(), Counter(), Counter(), Counter())
    entities, vehicle_ids, instance_ids = Counter(), Counter(), Counter()
    timestamps, ages = [], []
    missing_date_active_counts = Counter()
    vehicles = 0
    for entity in message.entity:
        entities[entity.id] += 1
        if not _has(entity, "vehicle"):
            continue
        vehicles += 1
        vehicle = entity.vehicle
        descriptor = vehicle.trip
        for obj, prefix, fields in [
            (vehicle, "vehicle.", ("trip", "vehicle", "position", "current_stop_sequence",
                                     "stop_id", "current_status", "timestamp")),
            (descriptor, "trip.", ("trip_id", "route_id", "direction_id", "start_date",
                                    "start_time", "schedule_relationship")),
            (vehicle.vehicle, "vehicle_descriptor.", ("id",)),
        ]:
            for field in fields:
                key = prefix + field
                # Retain a zero count in the report even when absent from all entities.
                field_presence[key] += int(_has(obj, field))
                if field in ("trip_id", "route_id", "start_date", "start_time", "stop_id", "id"):
                    field_nonempty[key] += int(bool(getattr(obj, field)))
        if vehicle.vehicle.id:
            vehicle_ids[vehicle.vehicle.id] += 1
        if descriptor.trip_id and descriptor.start_date:
            instance_ids[(descriptor.trip_id, descriptor.start_date)] += 1
        statuses[gtfs_realtime_pb2.VehiclePosition.VehicleStopStatus.Name(vehicle.current_status)
                 if _has(vehicle, "current_status") else "(absent)"] += 1
        relationships[gtfs_realtime_pb2.TripDescriptor.ScheduleRelationship.Name(
            descriptor.schedule_relationship) if _has(descriptor, "schedule_relationship") else "(absent)"] += 1
        if _has(vehicle, "timestamp"):
            stamp = dt.datetime.fromtimestamp(vehicle.timestamp, JST)
            timestamps.append(vehicle.timestamp)
            if _has(message.header, "timestamp"):
                ages.append(int(message.header.timestamp) - int(vehicle.timestamp))
        else:
            stamp = None
        trip = repo.trips.get(descriptor.trip_id)
        if trip is None:
            conflicts["unknown_static_trip"] += 1
            continue
        if descriptor.route_id != trip["route_id"]:
            conflicts["static_route_mismatch"] += 1
        rows = repo.stop_times[descriptor.trip_id]
        if not _has(vehicle, "current_stop_sequence") or vehicle.current_stop_sequence not in rows:
            conflicts["unknown_static_sequence"] += 1
        elif vehicle.stop_id != rows[vehicle.current_stop_sequence][0]:
            conflicts["static_stop_mismatch"] += 1
        if _has(descriptor, "start_date"):
            try:
                date = _date(descriptor.start_date)
            except ValueError:
                conflicts["invalid_service_date"] += 1
            else:
                if trip["service_id"] not in repo.get_active_service_ids(date):
                    conflicts["inactive_service_date"] += 1
        else:
            conflicts["missing_service_date"] += 1
            if stamp is not None:
                # Diagnostic only: service calendars for the 3 dates around the
                # observation. This does NOT decide the actual service day or
                # imply that every active trip is temporally possible.
                days = [stamp.date() + dt.timedelta(days=i) for i in (-1, 0, 1)]
                count = sum(trip["service_id"] in repo.get_active_service_ids(d) for d in days)
                missing_date_active_counts[str(count)] += 1

    handler = _Reasons()
    logger = logging.getLogger("toei_gtfs_realtime")
    old_level, old_propagate = logger.level, logger.propagate
    logger.addHandler(handler)
    logger.setLevel(logging.WARNING)
    logger.propagate = False
    try:
        parsed = parse_native_vehicle_positions(content, repo)
    finally:
        logger.removeHandler(handler)
        logger.setLevel(old_level)
        logger.propagate = old_propagate
    if len(parsed) + sum(handler.counts.values()) != vehicles:
        raise RuntimeError("Parser audit counts do not reconcile")
    return {
        "report_schema": "toei-gtfs-rt-audit/v1",
        "header": {
            "version": message.header.gtfs_realtime_version,
            "incrementality": gtfs_realtime_pb2.FeedHeader.Incrementality.Name(message.header.incrementality),
            "incrementality_explicit": _has(message.header, "incrementality"),
            "timestamp": int(message.header.timestamp) if _has(message.header, "timestamp") else None,
        },
        "entities": len(message.entity),
        "vehicle_entities": vehicles,
        "non_vehicle_entities": len(message.entity) - vehicles,
        "duplicate_entity_ids": sum(n > 1 for n in entities.values()),
        "duplicate_vehicle_ids": sum(n > 1 for n in vehicle_ids.values()),
        "duplicate_trip_date_instances": sum(n > 1 for n in instance_ids.values()),
        "field_present": dict(sorted(field_presence.items())),
        "field_nonempty": dict(sorted(field_nonempty.items())),
        "stop_status": dict(sorted(statuses.items())),
        "schedule_relationship": dict(sorted(relationships.items())),
        "known_trip_independent_conflicts": dict(sorted(conflicts.items())),
        "missing_date_nearby_calendar_active_day_counts_diagnostic_only":
            dict(sorted(missing_date_active_counts.items())),
        "vehicle_timestamp_range": _range(timestamps),
        "header_minus_vehicle_timestamp_seconds": _range(ages),
        "strict_accepted": len(parsed),
        "strict_rejected": vehicles - len(parsed),
        "strict_reasons": dict(sorted(handler.counts.items())),
        "no_inferred_dates": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protobuf", type=Path, required=True)
    parser.add_argument("--protobuf-sha256", required=True)
    parser.add_argument("--compiled", type=Path, required=True)
    parser.add_argument("--compiled-sha256", required=True)
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for path, expected in [(args.protobuf, args.protobuf_sha256),
                           (args.compiled, args.compiled_sha256)]:
        actual = sha256_file(str(path))
        if actual != expected:
            raise RuntimeError(f"{path.name} SHA-256 mismatch: expected={expected}, actual={actual}")
    repo = GtfsRepository("toei_bus", schema_version=TOEI_GTFS_SCHEMA_VERSION)
    load_compiled_state(repo, str(args.compiled), expected_source_sha256=args.source_sha256)
    result = audit_vehicle_positions(args.protobuf.read_bytes(), repo)
    result.update({"protobuf_sha256": args.protobuf_sha256, "compiled_sha256": args.compiled_sha256,
                   "static_source_sha256": args.source_sha256})
    # No overwriting previous evidence, including after a rejected capture.
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    # A strict-rejection report is a diagnostic result, not a rollout pass.
    if result["vehicle_entities"] == 0 or result["strict_rejected"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
