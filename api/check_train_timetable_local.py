"""Read-only, independent official-feed audit for Tokyo train timetables.

Usage, from the api directory, with locally licensed official source files:
  python check_train_timetable_local.py \
    --prebuilt path/to/app_data.pkl \
    --toei-json path/to/odpt_TrainTimetable.json \
    --metro-gtfs-dir path/to/metro_gtfs \
    --dates 2026-11-27 2026-11-28 2026-11-29 2026-11-30

No source downloads, fixture substitution or implicit data fallback are used.
Only load a trusted, locally generated pickle; pickle executes arbitrary code.
"""
from __future__ import annotations

import argparse
import csv
from datetime import date
import json
from pathlib import Path
import pickle
from collections import Counter, defaultdict

from app.services.train_timetable import build_train_timetable
from toei_engine import determine_day_type


def _clock(value: str) -> int:
    if not isinstance(value, str):
        raise ValueError(f"Invalid official train clock: {value!r}")
    parts = value.split(":")
    if len(parts) not in (2, 3) or any(not part.isdigit() for part in parts):
        raise ValueError(f"Invalid official train clock: {value!r}")
    if len(parts) == 3 and int(parts[2]) != 0:
        raise ValueError(f"Non-minute official clock is unsupported: {value!r}")
    hour, minute = int(parts[0]), int(parts[1])
    if hour < 0 or not 0 <= minute < 60:
        raise ValueError(f"Invalid official train clock: {value!r}")
    return hour * 60 + minute


def _format(minute: int) -> str:
    if not 0 <= minute < 2880:
        raise ValueError(f"Official train clock outside supported range: {minute}")
    return f"{minute // 60:02d}:{minute % 60:02d}"


def _calendar_matches_explicit(calendar: str, day: str) -> bool:
    if not calendar:
        raise ValueError("Toei official timetable calendar is missing")
    if "Weekday" in calendar:
        return day == "weekday"
    saturday = "Saturday" in calendar
    holiday = "Holiday" in calendar
    if not (saturday or holiday):
        raise ValueError(f"Unsupported Toei calendar: {calendar!r}")
    if day == "saturday":
        return saturday
    if day == "holiday":
        return holiday
    return False


def _normalize_toei_objects(objects: list) -> list[tuple[str, int | None, int | None]]:
    """Independent ODPT station-call interpretation, not the product loader."""
    result = []
    floor = 0
    for index, item in enumerate(objects):
        if not isinstance(item, dict):
            raise ValueError(f"Toei timetable call {index} is not an object")
        departure_station = item.get("odpt:departureStation")
        arrival_station = item.get("odpt:arrivalStation")
        if departure_station and arrival_station and departure_station != arrival_station:
            raise ValueError(f"Toei arrival and departure stations disagree at {index}")
        station = departure_station or arrival_station
        if not isinstance(station, str) or not station:
            raise ValueError(f"Toei call {index} has no official station")
        arrival_text = item.get("odpt:arrivalTime")
        departure_text = item.get("odpt:departureTime")
        arrival = _clock(arrival_text) if arrival_text else None
        departure = _clock(departure_text) if departure_text else None
        if arrival is None and departure is None:
            raise ValueError(f"Toei call {index} has no arrival or departure clock")
        if arrival is not None:
            while arrival < floor:
                arrival += 1440
            floor = arrival
        if departure is not None:
            while departure < floor:
                departure += 1440
            floor = departure
        result.append((station, arrival, departure))
    return result


def official_toei_runs(path: Path, day_type: str) -> dict:
    """(operator, official route ID) -> runs with ordered, boardable calls."""
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError("Official Toei train JSON must be a nonempty list")
    routes = defaultdict(list)
    seen = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError("Official Toei train entry is not an object")
        calendar = entry.get("odpt:calendar")
        if not _calendar_matches_explicit(calendar, day_type):
            continue
        railway = entry.get("odpt:railway")
        if not isinstance(railway, str) or not railway.startswith("odpt.Railway:Toei."):
            raise ValueError(f"Unexpected official Toei railway: {railway!r}")
        train_number = entry.get("odpt:trainNumber")
        run_key = str(entry.get("owl:sameAs") or entry.get("@id") or
                      f"{calendar}|{railway}|{train_number}|{index}")
        if run_key in seen:
            raise ValueError(f"Duplicate official Toei run identity: {run_key}")
        seen.add(run_key)
        calls = _normalize_toei_objects(entry.get("odpt:trainTimetableObject"))
        if len(calls) < 2:
            raise ValueError(f"Official Toei run has fewer than two station calls: {run_key}")
        for station, _, _ in calls:
            expected_route = "odpt.Railway:" + station.split(":", 1)[1].rsplit(".", 1)[0]
            if expected_route != railway:
                raise ValueError(f"Official Toei run station/railway mismatch: {run_key}")
        routes[("toei_subway", railway)].append((run_key, calls))
    if not routes:
        raise ValueError("No official Toei runs for requested service day")
    return dict(routes)


def _csv_rows(root: Path, name: str) -> list[dict[str, str]]:
    path = root / name
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def _metro_services(gtfs: Path, service_date: date) -> set[str]:
    services = {}
    compact = service_date.strftime("%Y%m%d")
    for row in _csv_rows(gtfs, "calendar.txt"):
        service = row["service_id"]
        if service in services:
            raise ValueError(f"Duplicate Metro calendar service: {service}")
        weekdays = tuple(row[key] == "1" for key in (
            "monday", "tuesday", "wednesday", "thursday", "friday",
            "saturday", "sunday",
        ))
        services[service] = (
            row["start_date"] <= compact <= row["end_date"]
            and weekdays[service_date.weekday()]
        )
    for row in _csv_rows(gtfs, "calendar_dates.txt"):
        if row["date"] != compact:
            continue
        service, kind = row["service_id"], row["exception_type"]
        if service not in services:
            raise ValueError(f"Unknown Metro exception service: {service}")
        if kind not in ("1", "2"):
            raise ValueError(f"Unknown Metro exception type: {kind}")
        services[service] = kind == "1"
    return {service for service, active in services.items() if active}


def official_metro_runs(gtfs: Path, graph, service_date: date) -> dict:
    """Read GTFS tables independently; retain native pickup/drop-off flags."""
    station_by_gtfs = {}
    for node, attributes in graph.nodes(data=True):
        if not isinstance(node, tuple) or len(node) != 2 or node[0] != "phys":
            continue
        gtfs_id = attributes.get("gtfs_stop_id")
        if gtfs_id is None:
            continue
        if not isinstance(gtfs_id, str) or not gtfs_id.startswith("tokyo_metro:"):
            raise ValueError(f"Invalid Metro graph station reference: {gtfs_id!r}")
        if gtfs_id in station_by_gtfs:
            raise ValueError(f"Duplicate Metro graph station reference: {gtfs_id!r}")
        station_by_gtfs[gtfs_id] = node[1]
    if not station_by_gtfs:
        raise ValueError("Prebuilt graph has no Tokyo Metro official station mappings")
    active = _metro_services(gtfs, service_date)
    trips = {}
    for row in _csv_rows(gtfs, "trips.txt"):
        trip = row["trip_id"]
        if trip in trips:
            raise ValueError(f"Duplicate Metro GTFS trip: {trip}")
        trips[trip] = row
    grouped = defaultdict(list)
    for row in _csv_rows(gtfs, "stop_times.txt"):
        trip = row["trip_id"]
        if trip not in trips:
            raise ValueError(f"Unknown Metro GTFS trip in stop_times: {trip}")
        if trip not in grouped and trips[trip]["service_id"] not in active:
            continue
        if trips[trip]["service_id"] not in active:
            continue
        # Official pass-through rows have no usable clock. They are not calls.
        if not row["arrival_time"] or not row["departure_time"]:
            continue
        if row["pickup_type"] not in ("", "0", "1") or row["drop_off_type"] not in ("", "0", "1"):
            raise ValueError(f"Unsupported Metro pickup/drop-off type: {trip}")
        station_key = "tokyo_metro:" + row["stop_id"]
        if station_key not in station_by_gtfs:
            raise ValueError(f"Metro GTFS stop missing from graph: {station_key}")
        arrival = _clock(row["arrival_time"])
        departure = _clock(row["departure_time"])
        if departure < arrival:
            raise ValueError(f"Metro scheduled departure precedes arrival: {trip}")
        grouped[trip].append((
            int(row["stop_sequence"]), station_by_gtfs[station_key],
            arrival, departure, row["pickup_type"] != "1", row["drop_off_type"] != "1",
        ))
    routes = defaultdict(list)
    for trip, calls in grouped.items():
        calls.sort(key=lambda row: row[0])
        if any(first[0] >= second[0] for first, second in zip(calls, calls[1:])):
            raise ValueError(f"Invalid Metro GTFS stop sequence: {trip}")
        route = "tokyo_metro:" + trips[trip]["route_id"]
        # Existing reviewed importer removes restricted boundary stops. Keep
        # the same official permissions, but build all pairs independently.
        allowed = [(station, arrival, departure, pickup, dropoff)
                   for _, station, arrival, departure, pickup, dropoff in calls]
        if any(not row[3] or not row[4] for row in allowed[1:-1]):
            raise ValueError(f"Unsupported interior Metro boarding restriction: {trip}")
        routes[("tokyo_metro", route)].append(("tokyo_metro:" + trip, allowed))
    if not routes:
        raise ValueError("No active Tokyo Metro trips on requested date")
    return dict(routes)


def _official_departures(runs: list, origin: str, destination: str, operator: str) -> list[tuple]:
    found = []
    for run_key, calls in runs:
        for position, call in enumerate(calls[:-1]):
            if operator == "toei_subway":
                station, _, departure = call
                boardable = departure is not None
            else:
                station, _, departure, boardable, _ = call
            if station != origin or not boardable:
                continue
            for later in calls[position + 1:]:
                if operator == "toei_subway":
                    next_station, arrival, _ = later
                    alightable = arrival is not None
                else:
                    next_station, arrival, _, _, alightable = later
                if next_station == destination and alightable:
                    # The reviewed Metro importer resets its segment index
                    # after stripping a no-pickup first boundary call.
                    sequence = position
                    if operator == "tokyo_metro" and not calls[0][3]:
                        sequence -= 1
                    found.append((_format(departure), run_key, sequence))
                    break
    return sorted(found)


def audit_sources(
    manager,
    graph,
    toei_path: Path,
    gtfs_dir: Path,
    dates: list[date],
    *,
    required_operator_routes: dict[str, int] | None = None,
) -> list[dict]:
    if not dates:
        raise ValueError("Audit requires explicit service dates")
    reports = []
    for service_date in dates:
        day_type = determine_day_type(service_date)
        raw = official_toei_runs(toei_path, str(day_type))
        raw.update(official_metro_runs(gtfs_dir, graph, service_date))
        if required_operator_routes is not None:
            actual_counts = Counter(operator for operator, _ in raw)
            if dict(actual_counts) != required_operator_routes:
                raise AssertionError(
                    "Official rail source has incomplete route coverage: "
                    f"date={service_date} actual={dict(actual_counts)} "
                    f"required={required_operator_routes}"
                )
        for (operator, route), runs in sorted(raw.items()):
            stations = sorted({call[0] if operator == "toei_subway" else call[0]
                               for _, calls in runs for call in calls})
            if len(stations) < 2:
                raise ValueError(f"Official route has fewer than two stations: {operator}/{route}")
            checked = 0
            verified_departures = 0
            for station in stations:
                for destination in stations:
                    if station == destination:
                        continue
                    expected = _official_departures(runs, station, destination, operator)
                    actual = build_train_timetable(
                        manager, station_id=station, destination_id=destination,
                        route_id=route, operator_id=operator,
                        service_date=service_date, day_type=day_type,
                    )
                    observed = [
                        (entry["time"], entry["run_key"], entry["stop_sequence"])
                        for entry in actual["departures"]
                    ]
                    if sorted(observed) != expected:
                        missing = sorted((Counter(expected) - Counter(observed)).elements())
                        extra = sorted((Counter(observed) - Counter(expected)).elements())
                        raise AssertionError(
                            "Official rail timetable comparison failed: "
                            f"date={service_date} operator={operator} route={route} "
                            f"station={station} destination={destination} "
                            f"expected={len(expected)} actual={len(observed)} "
                            f"missing={missing[:8]} extra={extra[:8]}"
                        )
                    checked += 1
                    verified_departures += len(expected)
            reports.append({
                "date": service_date.isoformat(), "operator": operator,
                "route": route, "station_pairs": checked,
                "trains": len(runs),
                "verified_departures": verified_departures,
                "false_positives": 0, "false_negatives": 0,
                "result": "pass",
            })
    return reports


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prebuilt", type=Path, required=True)
    parser.add_argument("--toei-json", type=Path, required=True)
    parser.add_argument("--metro-gtfs-dir", type=Path, required=True)
    parser.add_argument("--dates", nargs="+", required=True)
    args = parser.parse_args()
    dates = [date.fromisoformat(value) for value in args.dates]
    if len(dates) != len(set(dates)):
        raise ValueError("Audit dates must be unique")
    # ONLY load the user's own trusted compiled artifact; pickle is unsafe.
    with args.prebuilt.open("rb") as source:
        state = pickle.load(source)
    if not isinstance(state, dict) or "G" not in state or "TM" not in state:
        raise ValueError("Prebuilt state must contain G and TM")
    report = audit_sources(
        state["TM"], state["G"], args.toei_json, args.metro_gtfs_dir, dates,
        required_operator_routes={"toei_subway": 4, "tokyo_metro": 9},
    )
    print(json.dumps({
        "official_source_audit": "passed",
        "date_count": len(dates),
        "route_date_count": len(report),
        "station_pairs": sum(item["station_pairs"] for item in report),
        "verified_departures": sum(item["verified_departures"] for item in report),
        "false_positives": 0,
        "false_negatives": 0,
        "report": report,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
