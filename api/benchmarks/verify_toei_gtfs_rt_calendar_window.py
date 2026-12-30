"""Offline replay of a captured official Toei VehiclePosition message.

Explicitly select the 5/30-minute calendar-window trial contract (never used
as a retry of the strict parser), then independently verify each accepted row
against the pinned *raw* timetable and calendar. No vehicle coordinates or IDs
are emitted in the aggregate report; no unknown trip is assigned an alternate ID.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import datetime as dt
import io
import json
import logging
from pathlib import Path
import sys
import zipfile
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from google.transit import gtfs_realtime_pb2 as pb
from benchmarks.audit_toei_gtfs_realtime import _Reasons, audit_vehicle_positions
from gtfs_loader import GtfsRepository
from gtfs_state import load_compiled_state, sha256_file
from toei_gtfs_realtime import CALENDAR_WINDOW_5_30, parse_native_vehicle_positions

JST = ZoneInfo("Asia/Tokyo")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def read_rows(archive, filename, *, optional=False):
    if optional and filename not in archive.namelist():
        return []
    with io.TextIOWrapper(archive.open(filename), encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def second(value):
    h, m, s = map(int, value.split(":"))
    return h * 3600 + m * 60 + s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("protobuf", "source", "compiled"):
        parser.add_argument("--" + name, required=True, type=Path)
        parser.add_argument("--" + name + "-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    for name in ("protobuf", "source", "compiled"):
        require(sha256_file(str(getattr(args, name))) == getattr(args, name + "_sha256"),
                name + " checksum mismatch")

    content = args.protobuf.read_bytes()
    message = pb.FeedMessage()
    message.ParseFromString(content)
    vehicles = {e.vehicle.vehicle.id: e.vehicle for e in message.entity if e.HasField("vehicle")}
    observed_trips = {v.trip.trip_id for v in vehicles.values()}
    repo = GtfsRepository("toei_bus", schema_version=3)
    load_compiled_state(repo, str(args.compiled), expected_source_sha256=args.source_sha256)
    old_result = audit_vehicle_positions(content, repo)
    with zipfile.ZipFile(args.source) as archive:
        require("frequencies.txt" not in archive.namelist(), "Source contains unsupported frequencies")
        trips = {t["trip_id"]: t for t in read_rows(archive, "trips.txt")}
        calendars = {c["service_id"]: c for c in read_rows(archive, "calendar.txt", optional=True)}
        exceptions = {(c["service_id"], c["date"]): c["exception_type"]
                      for c in read_rows(archive, "calendar_dates.txt", optional=True)}
        # Stream the 86MB stop_times file; retain only observed concrete trips.
        stop_times = defaultdict(dict)
        with io.TextIOWrapper(archive.open("stop_times.txt"), encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row["trip_id"] in observed_trips:
                    stop_times[row["trip_id"]][int(row["stop_sequence"])] = row

    def active(service, date):
        key = date.strftime("%Y%m%d")
        if (service, key) in exceptions:
            return exceptions[service, key] == "1"
        cal = calendars.get(service)
        return (cal is not None and cal["start_date"] <= key <= cal["end_date"]
                and cal[WEEKDAYS[date.weekday()]] == "1")

    handler = _Reasons()
    logger = logging.getLogger("toei_gtfs_realtime")
    old_level, old_propagate = logger.level, logger.propagate
    logger.addHandler(handler)
    logger.setLevel(logging.WARNING)
    logger.propagate = False
    try:
        rows = parse_native_vehicle_positions(content, repo, observation_policy=CALENDAR_WINDOW_5_30)
    finally:
        logger.removeHandler(handler)
        logger.setLevel(old_level)
        logger.propagate = old_propagate

    verified = Counter()
    for row in rows:
        v = vehicles[row["vehicle_id"]]
        t = trips[v.trip.trip_id]
        rt_times = stop_times[t["trip_id"]]
        seq = sorted(rt_times)
        i = seq.index(v.current_stop_sequence)
        current = rt_times[seq[i]]
        require(row["trip_id"] == t["trip_id"] and row["route_id"] == t["route_id"] == v.trip.route_id,
                "Raw trip and route mismatch")
        require(current["stop_id"] == v.stop_id == row["raw_stop_id"]
                and row["observed_stop_sequence"] == v.current_stop_sequence, "Raw occurrence mismatch")
        require(not v.trip.HasField("direction_id") or t["direction_id"] == str(v.trip.direction_id),
                "Raw direction mismatch")
        status = pb.VehiclePosition.VehicleStopStatus.Name(v.current_status) if v.HasField("current_status") else "IN_TRANSIT_TO"
        if status == "STOPPED_AT":
            previous = seq[i]
            following = seq[i + 1] if i + 1 < len(seq) else None
            earliest = second(current["arrival_time"])
            latest = second(current["departure_time"])
        else:
            previous = seq[i - 1] if i else None
            following = seq[i]
            earliest = (second(rt_times[previous]["departure_time"]) if previous is not None
                        else second(current["arrival_time"]))
            latest = second(current["arrival_time"])
        require(row["from_stop_sequence"] == previous and row["current_status"] == status
                and row["odpt:fromBusstopPole"] == (rt_times[previous]["stop_id"] if previous is not None else None)
                and row["next_stop_id"] == (rt_times[following]["stop_id"] if following is not None else None),
                "Raw vehicle progress mismatch")
        # Deliberately independent brute enumeration of raw seconds and dates.
        # Rejection here exposes any date disagreement from minute rounding.
        obs = dt.datetime.fromtimestamp(v.timestamp, JST)
        day = dt.date.fromisoformat(row["service_date"])
        if v.trip.HasField("start_date"):
            require(day.strftime("%Y%m%d") == v.trip.start_date and active(t["service_id"], day),
                    "Explicit date mismatch")
        else:
            require(row["service_date_source"] == CALENDAR_WINDOW_5_30, "Date provenance mismatch")
            days = [obs.date() + dt.timedelta(days=n) for n in range(-latest // 86400 - 3, 3)]
            candidates = []
            for d in days:
                midnight = dt.datetime.combine(d, dt.time(), tzinfo=JST)
                offset = (obs - midnight).total_seconds()
                if active(t["service_id"], d) and earliest - 300 <= offset <= latest + 1800:
                    candidates.append(d)
            require(candidates == [day], "Raw seconds calendar window mismatch")
        verified[row["service_date"]] += 1
    require(len(rows) + sum(handler.counts.values()) == old_result["vehicle_entities"], "Trial counts do not reconcile")
    # Investigate the provider's apparent five-token trip IDs only as a
    # diagnostic. The excluded fourth token is not a documented alias rule.
    # In particular even one similar ID is never used as a match.
    token_index = defaultdict(list)
    for trip_id, trip in trips.items():
        parts = trip_id.split("-")
        if len(parts) == 5:
            token_index[(trip["route_id"], parts[0], parts[1], parts[2], parts[4])].append(trip_id)
    unmatched_tokens = Counter()
    similar_counts = Counter()
    active_similar_counts = Counter()
    for v in vehicles.values():
        t = v.trip
        if t.schedule_relationship != pb.TripDescriptor.SCHEDULED or t.trip_id in trips:
            continue
        parts = t.trip_id.split("-")
        candidates = token_index[(t.route_id, parts[0], parts[1], parts[2], parts[4])] if len(parts) == 5 else []
        unmatched_tokens[parts[3] if len(parts) == 5 else "(different format)"] += 1
        similar_counts[len(candidates)] += 1
        observation_day = dt.datetime.fromtimestamp(v.timestamp, JST).date()
        active_similar_counts[sum(active(trips[trip_id]["service_id"], observation_day)
                                  for trip_id in candidates)] += 1
    report = {
        "report_schema": "toei-gtfs-rt-calendar-window-replay/v1",
        "protobuf_sha256": args.protobuf_sha256, "source_sha256": args.source_sha256,
        "compiled_sha256": args.compiled_sha256,
        "capture_jst": dt.datetime.fromtimestamp(message.header.timestamp, JST).isoformat(),
        "observation_policy_trial_only": CALENDAR_WINDOW_5_30,
        "vehicles": old_result["vehicle_entities"], "strict_accepted": old_result["strict_accepted"],
        "trial_accepted": len(rows), "trial_rejected": sum(handler.counts.values()),
        "trial_reasons": dict(handler.counts), "independently_verified_raw_rows": sum(verified.values()),
        "verified_service_dates": dict(verified),
        "status_provenance": dict(Counter(r["current_status_source"] for r in rows)),
        "date_provenance": dict(Counter(r["service_date_source"] for r in rows)),
        "source_contains_frequencies": False, "unknown_trip_substitution": False,
        "unknown_scheduled_trip_id_fourth_token_diagnostic_only": dict(unmatched_tokens),
        "similar_static_trip_counts_diagnostic_only": dict(similar_counts),
        "same_civil_day_active_similar_trip_counts_diagnostic_only": dict(active_similar_counts),
        "live_runtime_activation": False,
    }
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
