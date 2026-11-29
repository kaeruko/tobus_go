"""Station-to-destination scheduled rail departures from reviewed Tokyo source records.

Only a continuous, ordered occurrence sequence of one concrete train is eligible.
This module never estimates missing runs, train stops, calendar days, or clocks.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date

from fastapi import HTTPException

from tokyo_metro_gtfs import metro_service_is_active
from tokyo_timetable_choices import _calendar_matches, _railway_id


def _invalid(code: str, message: str) -> HTTPException:
    return HTTPException(400, detail={"code": code, "message": message})


def _required(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _invalid("train_timetable_identity_invalid", f"{label} is required")
    return value.strip()


def _clock(minute: int) -> str:
    if type(minute) is not int or not 0 <= minute < 48 * 60:
        raise ValueError(f"Invalid rail service-day minute: {minute!r}")
    return f"{minute // 60:02d}:{minute % 60:02d}"


def _validated_record(record: dict, station_key: str | None = None) -> tuple[str, str, str, int, int, int]:
    if not isinstance(record, dict):
        raise ValueError("Rail timetable segment must be an object")
    run = record.get("run_key")
    origin = record.get("origin_id", station_key)
    dest = record.get("next_sta")
    sequence = record.get("stop_sequence")
    dep = record.get("dep")
    arr = record.get("arr")
    if not all(isinstance(v, str) and v for v in (run, origin, dest)):
        raise ValueError(f"Rail timetable lacks exact run/stop identity: {record!r}")
    if type(sequence) is not int or type(dep) is not int or type(arr) is not int:
        raise ValueError(f"Rail timetable lacks integer sequence/clocks: {run!r}")
    if sequence < 0 or dep < 0 or arr < dep:
        raise ValueError(f"Rail timetable has invalid order/clocks: {run!r}")
    return run, origin, dest, sequence, dep, arr


def build_train_timetable(
    manager,
    *,
    station_id: str,
    destination_id: str,
    route_id: str,
    operator_id: str,
    service_date: date,
    day_type,
) -> dict:
    station_id = _required(station_id, "station_id")
    destination_id = _required(destination_id, "destination_id")
    route_id = _required(route_id, "route_id")
    operator_id = _required(operator_id, "operator_id")
    if type(service_date) is not date:
        raise TypeError("service_date must be a date")
    if getattr(day_type, "service_date", None) != service_date:
        raise ValueError("Rail timetable day type does not match its service date")
    if station_id == destination_id:
        raise _invalid("train_timetable_same_station", "Origin and destination must differ")

    if operator_id not in ("toei_subway", "tokyo_metro"):
        raise _invalid("train_timetable_operator_invalid", f"Unknown operator: {operator_id!r}")
    line_id = _railway_id(station_id)
    if line_id is None or _railway_id(destination_id) != line_id:
        raise _invalid(
            "train_timetable_line_mismatch",
            "The requested stations must belong to the same railway line",
        )
    if operator_id == "toei_subway":
        if not line_id.startswith("odpt.Railway:Toei."):
            raise _invalid("train_timetable_operator_mismatch", "Station is not on a Toei railway")
        source_name = (
            "train_patterns_weekday" if str(day_type) == "weekday"
            else "train_patterns_weekend"
        )
        source = getattr(manager, source_name, None)
        if not isinstance(source, dict) or not source:
            raise HTTPException(503, detail={
                "code": "train_timetable_source_missing",
                "message": f"Required reviewed Toei rail source is missing: {source_name}",
            })
        records = (
            (station, record)
            for station, rows in source.items()
            if _railway_id(station) == line_id
            for record in rows
            if _calendar_matches(record.get("calendar"), day_type)
        )
    else:
        if not line_id.startswith("odpt.Railway:TokyoMetro."):
            raise _invalid("train_timetable_operator_mismatch", "Station is not on a Metro railway")
        start = getattr(manager, "tokyo_metro_feed_start_date", None)
        end = getattr(manager, "tokyo_metro_feed_end_date", None)
        by_service = getattr(manager, "tokyo_metro_patterns_by_service", None)
        if not isinstance(start, str) or not isinstance(end, str) or not isinstance(by_service, dict):
            raise HTTPException(503, detail={
                "code": "train_timetable_source_missing",
                "message": "Reviewed Tokyo Metro GTFS source is missing",
            })
        if not date.fromisoformat(start) <= service_date <= date.fromisoformat(end):
            raise _invalid(
                "train_timetable_date_out_of_range",
                f"Tokyo Metro feed covers {start} through {end}",
            )
        # A wrong route ID must not masquerade as an empty timetable.
        # Check all service profiles, not only the active date's trips:
        # a valid route may legitimately have no service on this date.
        route_lines = {
            _railway_id(record.get("origin_id"))
            for rows in by_service.values()
            for record in rows
            if record.get("route_id") == route_id
        }
        if not route_lines:
            raise _invalid(
                "train_timetable_route_unknown",
                f"Tokyo Metro route is absent from loaded GTFS: {route_id}",
            )
        if route_lines != {line_id}:
            raise _invalid(
                "train_timetable_route_line_mismatch",
                f"Tokyo Metro route {route_id} does not belong to {line_id}: "
                f"{sorted(route_lines, key=str)}",
            )
        records = (
            (record.get("origin_id"), record)
            for service, rows in by_service.items()
            if metro_service_is_active(manager, service, service_date)
            for record in rows
            if record.get("route_id") == route_id
        )

    by_run = defaultdict(list)
    for station_key, record in records:
        if operator_id == "toei_subway" and not record.get("calendar"):
            raise ValueError("Toei timetable lacks an explicit reviewed service calendar")
        run, origin, dest, sequence, dep, arr = _validated_record(record, station_key)
        if _railway_id(origin) != line_id or _railway_id(dest) != line_id:
            raise ValueError(f"Rail timetable run crosses a different line: {run!r}")
        if operator_id == "tokyo_metro":
            if record.get("operator_id") != "tokyo_metro":
                raise ValueError(f"Incorrect operator on Metro segment: {run!r}")
            if not isinstance(record.get("service_id"), str) or not record["service_id"]:
                raise ValueError(f"Metro timetable segment has no service_id: {run!r}")
        by_run[run].append((sequence, origin, dest, dep, arr))

    departures = []
    for run, pieces in by_run.items():
        pieces.sort()
        if any(a[0] == b[0] for a, b in zip(pieces, pieces[1:])):
            raise ValueError(f"Duplicate rail occurrence in train run {run!r}")
        for index, (seq, origin, _, dep, _) in enumerate(pieces):
            if origin != station_id:
                continue
            current_station = station_id
            expected_sequence = seq
            prior_arrival = dep
            for sequence, first, last, next_departure, arrival in pieces[index:]:
                if (
                    sequence != expected_sequence
                    or first != current_station
                    or next_departure < prior_arrival
                ):
                    break
                if last == destination_id:
                    departures.append((dep, run, seq))
                    break
                current_station = last
                expected_sequence += 1
                prior_arrival = arrival

    departures.sort()
    return {
        "station_id": station_id,
        "destination_id": destination_id,
        "route_id": route_id,
        "operator_id": operator_id,
        "date": service_date.isoformat(),
        "day_type": str(day_type),
        "times": [_clock(departure) for departure, _, _ in departures],
        # Kept alongside the simple display list so official-source audits
        # can distinguish different trains departing in the same minute.
        "departures": [
            {
                "time": _clock(departure),
                "run_key": run,
                "stop_sequence": sequence,
            }
            for departure, run, sequence in departures
        ],
    }
