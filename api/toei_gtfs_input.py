"""Explicit Toei-only input contract for the offline compiled v3 migration.

The v2 parser remains available for the legacy runtime. This contract consumes
the official source files, not an inferred upgrade of a v2 pickle.
"""

import csv
import datetime as dt
import math
import re
from collections import defaultdict
from pathlib import Path

from gtfs_loader import _normalize_route_name


VALIDATION_VERSION = "toei-gtfs-input/v1"
_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday",
             "saturday", "sunday")
_TIME = re.compile(r"([0-9]+):([0-5][0-9]):([0-5][0-9])")
_UINT = re.compile(r"[0-9]+")
_DATE = re.compile(r"[0-9]{8}")
_EN_SOURCES = {"record_id", "field_value", "record_id+field_value"}
_PAYLOAD_FIELDS = {
    "stops", "routes", "trips", "stop_times", "stop_time_boarding",
    "route_name_to_id", "timetable_index", "service_calendar",
    "service_exceptions",
}


class ToeiGtfsInputError(ValueError):
    """The source or compiled payload violates the explicit Toei contract."""


def _fail(where, message):
    raise ToeiGtfsInputError(f"{where}: {message}")


def _rows(path, fields, *, encoding="utf-8"):
    with path.open(encoding=encoding, newline="") as file:
        reader = csv.DictReader(file, strict=True)
        try:
            header = reader.fieldnames or []
            if any(not field for field in header) or len(set(header)) != len(header):
                _fail(path.name, "blank or duplicate CSV header")
            missing = set(fields).difference(header)
            if missing:
                _fail(path.name, f"missing columns {sorted(missing)!r}")
            for row in reader:
                where = f"{path.name}:{reader.line_num}"
                if None in row or None in row.values():
                    _fail(where, "CSV record has incorrect column count")
                yield where, row
        except (csv.Error, UnicodeDecodeError) as error:
            raise ToeiGtfsInputError(
                f"{path.name}:{reader.line_num}: invalid CSV: {error}"
            ) from error


def _id(value, where):
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
        _fail(where, f"invalid ID {value!r}")
    return value


def _nonblank(value, where):
    if not isinstance(value, str) or not value.strip():
        _fail(where, f"expected nonblank text, got {value!r}")
    return value


def _new_key(mapping, key, where):
    if key in mapping:
        _fail(where, f"duplicate primary key {key!r}")


def _coordinate(value, bound, where):
    if type(value) not in (float, int) or abs(value) > bound or not math.isfinite(value):
        _fail(where, f"invalid coordinate {value!r}")
    return value


def _parse_coordinate(value, bound, where):
    try:
        number = float(value)
    except ValueError as error:
        raise ToeiGtfsInputError(f"{where}: invalid coordinate {value!r}") from error
    return _coordinate(number, bound, where)


def _date(value, where):
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        _fail(where, f"invalid YYYYMMDD date {value!r}")
    try:
        return dt.date(int(value[:4]), int(value[4:6]), int(value[6:]))
    except ValueError as error:
        raise ToeiGtfsInputError(f"{where}: invalid date {value!r}") from error


def _seconds(value, where):
    match = _TIME.fullmatch(value)
    if not match:
        _fail(where, f"invalid service-day time {value!r}")
    hour, minute, second = map(int, match.groups())
    return hour * 3600 + minute * 60 + second


def _minute(seconds):
    # Preserve the existing routing contract: round to the nearest minute.
    return (seconds + 30) // 60


def _load_translations(root, stops):
    by_id, by_name = {}, {}
    names = {row["name"] for row in stops.values()}
    path = root / "translations.txt"
    # A missing file cannot yield a valid used-pole translation. The eventual
    # error identifies the actual pole, rather than filling from ODPT or romaji.
    if not path.is_file():
        return by_id, by_name
    fields = ("table_name", "field_name", "language", "translation",
              "record_id", "field_value")
    for where, row in _rows(path, fields, encoding="utf-8-sig"):
        if (row["table_name"], row["field_name"], row["language"]) != (
                "stops", "stop_name", "en"):
            continue
        value = _nonblank(row["translation"], where).strip()
        stop, name = row["record_id"], row["field_value"]
        if not stop and not name:
            _fail(where, "English stop translation has no record_id or field_value")
        if row.get("record_sub_id"):
            _fail(where, "unexpected record_sub_id for stops.stop_name")
        for key, target, allowed in ((stop, by_id, stops), (name, by_name, names)):
            if not key:
                continue
            if key not in allowed:
                _fail(where, f"unknown English stop translation target {key!r}")
            if key in target and target[key] != value:
                _fail(where, f"conflicting English stop translation for {key!r}")
            target[key] = value
    return by_id, by_name


def _unique_route_names(routes):
    by_name = defaultdict(list)
    for route_id, row in routes.items():
        by_name[_normalize_route_name(row["route_short_name"])].append(route_id)
    # Ambiguous display codes are never resolved by insertion order.
    return {name: ids[0] for name, ids in by_name.items() if len(ids) == 1}


def read_toei_gtfs(source_dir):
    """Read exactly the supported source format and validate before publication."""
    root = Path(source_dir)
    if (root / "frequencies.txt").exists():
        _fail("frequencies.txt", "frequency-based trips are not supported by the Toei concrete schedule contract")
    stops, routes, trips = {}, {}, {}
    calendars, exceptions = {}, defaultdict(dict)
    stop_times, boarding, timetable = defaultdict(dict), defaultdict(dict), defaultdict(list)

    path = root / "calendar.txt"
    if path.is_file():
        for where, row in _rows(path, ("service_id", *_WEEKDAYS, "start_date", "end_date"),
                                encoding="utf-8-sig"):
            service = _id(row["service_id"], where)
            _new_key(calendars, service, where)
            if any(row[day] not in ("0", "1") for day in _WEEKDAYS):
                _fail(where, f"invalid calendar weekday flag for {service!r}")
            start, end = _date(row["start_date"], where), _date(row["end_date"], where)
            if start > end:
                _fail(where, f"reversed calendar date range for {service!r}")
            calendars[service] = {
                "weekdays": tuple(row[day] == "1" for day in _WEEKDAYS),
                "start_date": row["start_date"], "end_date": row["end_date"],
            }

    path = root / "calendar_dates.txt"
    if path.is_file():
        for where, row in _rows(path, ("service_id", "date", "exception_type"),
                                encoding="utf-8-sig"):
            service, day = _id(row["service_id"], where), row["date"]
            _date(day, where)
            _new_key(exceptions[day], service, where)
            if row["exception_type"] not in ("1", "2"):
                _fail(where, f"invalid exception_type {row['exception_type']!r}")
            exceptions[day][service] = int(row["exception_type"])

    for where, row in _rows(root / "stops.txt", (
            "stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station")):
        stop = _id(row["stop_id"], where)
        _new_key(stops, stop, where)
        kind = row["location_type"]
        if kind not in ("0", "1", "2"):
            _fail(where, f"unsupported location_type {kind!r} for {stop!r}")
        parent = row["parent_station"]
        if parent:
            _id(parent, where)
        stops[stop] = {
            "name": _nonblank(row["stop_name"], where),
            "lat": _parse_coordinate(row["stop_lat"], 90, f"{where} stop_lat"),
            "lon": _parse_coordinate(row["stop_lon"], 180, f"{where} stop_lon"),
            "location_type": int(kind), "parent_station": parent,
        }

    by_id, by_name = _load_translations(root, stops)
    for stop, row in stops.items():
        id_name, field_name = by_id.get(stop), by_name.get(row["name"])
        if id_name is not None and field_name is not None and id_name != field_name:
            _fail(f"stops.txt stop_id={stop!r}", "English translations disagree")
        row["name_en"] = id_name if id_name is not None else field_name
        row["name_en_source"] = (
            "record_id+field_value" if id_name is not None and field_name is not None
            else "record_id" if id_name is not None
            else "field_value" if field_name is not None else None
        )

    _validate_stops(stops)

    for where, row in _rows(root / "routes.txt", ("route_id", "route_short_name", "route_type")):
        route = _id(row["route_id"], where)
        _new_key(routes, route, where)
        _nonblank(row["route_short_name"], where)
        if row["route_type"] != "3":
            _fail(where, f"unsupported route_type {row['route_type']!r}")
        routes[route] = row

    route_ids = {key: key for key in routes}
    stop_ids = {key: key for key in stops}
    trip_ids = {}
    for where, row in _rows(root / "trips.txt", ("trip_id", "route_id", "service_id")):
        trip = _id(row["trip_id"], where)
        _new_key(trips, trip, where)
        _id(row["service_id"], where)
        route = route_ids.get(row["route_id"])
        if route is None:
            _fail(where, f"trip {trip!r} references unknown route_id {row['route_id']!r}")
        row["route_id"] = route
        trips[trip] = row
        trip_ids[trip] = trip

    if not trips:
        _fail("trips.txt", "no trips")
    _active_date_bounds(calendars, exceptions, trips)

    for where, row in _rows(root / "stop_times.txt", (
            "trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time")):
        trip, stop = trip_ids.get(row["trip_id"]), stop_ids.get(row["stop_id"])
        if trip is None:
            _fail(where, f"unknown trip_id {row['trip_id']!r}")
        if stop is None:
            _fail(where, f"unknown stop_id {row['stop_id']!r}")
        if stops[stop]["location_type"] != 0:
            _fail(where, f"trip {trip!r} references non-pole stop {stop!r}")
        if not stops[stop]["name_en"]:
            _fail(where, f"missing official English translation for {stop!r}")
        if not _UINT.fullmatch(row["stop_sequence"]):
            _fail(where, f"invalid stop_sequence {row['stop_sequence']!r}")
        sequence = int(row["stop_sequence"])
        _new_key(stop_times[trip], sequence, f"{where} trip_id={trip!r}")
        arrival = _seconds(row["arrival_time"], f"{where} arrival_time")
        departure = _seconds(row["departure_time"], f"{where} departure_time")
        if arrival > departure:
            _fail(where, f"arrival after departure: trip={trip!r} sequence={sequence}")
        flags = []
        for name in ("pickup_type", "drop_off_type"):
            value = row.get(name, "")
            if value not in ("", "0", "1", "2", "3"):
                _fail(where, f"invalid {name} {value!r}")
            flags.append(0 if value == "" else int(value))
        # Keep exact source seconds until all ordered occurrences are checked,
        # even if the CSV itself is not ordered by stop_sequence.
        stop_times[trip][sequence] = (stop, arrival, departure)
        boarding[trip][sequence] = tuple(flags)

    for trip, rows in stop_times.items():
        previous = -1
        route = trips[trip]["route_id"]
        for sequence in sorted(rows):
            stop, arrival, departure = rows[sequence]
            if arrival < previous:
                _fail("stop_times.txt", f"time reverses: trip={trip!r} sequence={sequence}")
            previous = departure
            rows[sequence] = (stop, _minute(arrival), _minute(departure))
            timetable[(route, stop)].append((_minute(departure), sequence, trip))
    for rows in timetable.values():
        rows.sort()

    payload = {
        "stops": stops, "routes": routes, "trips": trips,
        "stop_times": stop_times, "stop_time_boarding": boarding,
        "timetable_index": timetable, "route_name_to_id": _unique_route_names(routes),
        "service_calendar": calendars, "service_exceptions": exceptions,
    }
    return payload, validate_toei_payload(payload)


def _dict(value, where):
    if not isinstance(value, dict):
        _fail(where, "expected a dictionary")
    return value


def _active_date_bounds(calendars, exceptions, trips):
    # Compute first and last active dates without expanding service periods to
    # a list of daily records. Exceptions can add services absent from calendar.
    additions, removals = defaultdict(set), defaultdict(set)
    ranges = {}
    for service, row in calendars.items():
        _id(service, "calendar")
        _dict(row, f"calendar {service!r}")
        weekdays = row.get("weekdays")
        if (type(weekdays) is not tuple or len(weekdays) != 7
                or any(type(day) is not bool for day in weekdays)):
            _fail("calendar", f"invalid weekdays for {service!r}")
        start = _date(row.get("start_date"), f"calendar {service!r}")
        end = _date(row.get("end_date"), f"calendar {service!r}")
        if start > end:
            _fail("calendar", f"reversed date range for {service!r}")
        ranges[service] = (start, end, weekdays)

    for date, rows in exceptions.items():
        day = _date(date, "calendar_dates")
        for service, flag in _dict(rows, f"calendar_dates {date}").items():
            _id(service, "calendar_dates")
            if type(flag) is not int or flag not in (1, 2):
                _fail("calendar_dates", f"invalid exception for {service!r} on {date}")
            if flag == 2 and service not in calendars:
                _fail("calendar_dates", f"removal references unknown base service {service!r}")
            (additions if flag == 1 else removals)[service].add(day)

    bounds = []
    for service in sorted({row["service_id"] for row in trips.values()}):
        days = additions.get(service, set())
        candidates = [min(days), max(days)] if days else []
        if service in ranges:
            start, end, weekdays = ranges[service]
            # Search from both bounds. Work is bounded by closed weekdays and
            # explicitly removed operating days, not the entire calendar span.
            if any(weekdays):
                first, last = start.toordinal(), end.toordinal()
                for cursor, limit, step in ((first, last, 1), (last, first, -1)):
                    while (cursor <= limit if step == 1 else cursor >= limit):
                        day = dt.date.fromordinal(cursor)
                        if weekdays[day.weekday()] and day not in removals.get(service, ()):
                            candidates.append(day)
                            break
                        cursor += step
        if not candidates:
            _fail("trips", f"service_id {service!r} has no active service date")
        bounds.extend((min(candidates), max(candidates)))
    return min(bounds).isoformat().replace("-", ""), max(bounds).isoformat().replace("-", "")


def _validate_stops(stops):
    parents = defaultdict(list)
    location_counts = {"0": 0, "1": 0, "2": 0}
    for stop, row in stops.items():
        where = f"stops stop_id={stop!r}"
        _id(stop, where)
        _dict(row, where)
        _nonblank(row.get("name"), where)
        _coordinate(row.get("lat"), 90, where)
        _coordinate(row.get("lon"), 180, where)
        kind, parent = row.get("location_type"), row.get("parent_station")
        if type(kind) is not int or kind not in (0, 1, 2):
            _fail(where, f"invalid location_type {kind!r}")
        location_counts[str(kind)] += 1
        if kind == 1:
            if parent != "":
                _fail(where, f"parent station has a parent {parent!r}")
        else:
            _id(parent, where)
            if (parent not in stops or not isinstance(stops[parent], dict)
                    or type(stops[parent].get("location_type")) is not int
                    or stops[parent]["location_type"] != 1):
                _fail(where, f"invalid parent_station {parent!r}")
            if kind == 0:
                parents[parent].append(stop)
        if "name_en" not in row or "name_en_source" not in row:
            _fail(where, "missing English translation metadata")
        name, source = row["name_en"], row["name_en_source"]
        if name is None:
            if source is not None:
                _fail(where, "translation source without translation")
        else:
            _nonblank(name, where)
            if not isinstance(source, str) or source not in _EN_SOURCES:
                _fail(where, f"invalid English translation source {source!r}")

    return parents, location_counts


def validate_toei_payload(payload):
    """Validate both freshly parsed and deserialized v3 data.

    The timetable cross-check uses an exact occurrence count and verifies
    every row against its unique source occurrence; it does not allocate a
    second full-size timetable index.
    """
    _dict(payload, "payload")
    if set(payload) != _PAYLOAD_FIELDS:
        _fail("payload", f"wrong fields: missing={sorted(_PAYLOAD_FIELDS - set(payload))!r}, "
              f"extra={sorted(set(payload) - _PAYLOAD_FIELDS, key=repr)!r}")
    for field in _PAYLOAD_FIELDS:
        _dict(payload[field], f"payload.{field}")
    stops, routes, trips = (payload[name] for name in ("stops", "routes", "trips"))
    if not stops or not routes or not trips:
        _fail("payload", "stops, routes and trips must be nonempty")
    parents, location_counts = _validate_stops(stops)

    for route, row in routes.items():
        where = f"routes route_id={route!r}"
        _id(route, where)
        _dict(row, where)
        if row.get("route_id") != route or row.get("route_type") != "3":
            _fail(where, "route ID or route_type mismatch")
        _nonblank(row.get("route_short_name"), where)
    if payload["route_name_to_id"] != _unique_route_names(routes):
        _fail("route_name_to_id", "route-name index is inconsistent or ambiguous")

    stop_times, boarding = payload["stop_times"], payload["stop_time_boarding"]
    if trips.keys() != stop_times.keys() or trips.keys() != boarding.keys():
        _fail("stop_times", "trip/occurrence/boarding scope mismatch")
    used, count = set(), 0
    for trip, row in trips.items():
        where = f"trips trip_id={trip!r}"
        _id(trip, where)
        _dict(row, where)
        route, service = row.get("route_id"), row.get("service_id")
        _id(route, where)
        _id(service, where)
        if row.get("trip_id") != trip or route not in routes:
            _fail(where, "trip ID mismatch or unknown route")
        rows, flags = _dict(stop_times[trip], where), _dict(boarding[trip], where)
        if len(rows) < 2 or rows.keys() != flags.keys():
            _fail(where, "fewer than two occurrences or boarding scope mismatch")
        if any(type(sequence) is not int or sequence < 0 for sequence in rows):
            _fail(where, "invalid stop_sequence")
        previous = -1
        for sequence in sorted(rows):
            occurrence = rows[sequence]
            # Build the detailed location only on error; this loop runs
            # for every scheduled occurrence, including million-row feeds.
            if type(occurrence) is not tuple or len(occurrence) != 3:
                _fail(f"{where} sequence={sequence}", "invalid stop occurrence")
            stop, arrival, departure = occurrence
            # Dictionary keys were validated once above. Membership verifies
            # references without re-scanning the same ID's characters for
            # every one of the million-plus occurrences.
            if type(stop) is not str or stop not in stops or stops[stop]["location_type"] != 0:
                _fail(f"{where} sequence={sequence}", f"unknown or non-pole stop {stop!r}")
            if not stops[stop]["name_en"]:
                _fail(f"{where} sequence={sequence}", f"missing official English translation for {stop!r}")
            if (type(arrival) is not int or type(departure) is not int
                    or not previous <= arrival <= departure or arrival < 0):
                _fail(f"{where} sequence={sequence}", "invalid or reversed service-day minutes")
            previous = departure
            pair = flags[sequence]
            if (type(pair) is not tuple or len(pair) != 2
                    or type(pair[0]) is not int or pair[0] not in (0, 1, 2, 3)
                    or type(pair[1]) is not int or pair[1] not in (0, 1, 2, 3)):
                _fail(f"{where} sequence={sequence}", "invalid pickup/drop-off flags")
            used.add(stop)
            count += 1

    indexed = 0
    for key, entries in payload["timetable_index"].items():
        where = f"timetable_index key={key!r}"
        if type(key) is not tuple or len(key) != 2:
            _fail(where, "expected a (route_id, stop_id) tuple")
        route, stop = key
        _id(route, where)
        _id(stop, where)
        if route not in routes or stop not in used or type(entries) is not list or not entries:
            _fail(where, "invalid timetable key or empty index")
        previous = None
        for entry in entries:
            if type(entry) is not tuple or len(entry) != 3:
                _fail(where, "invalid timetable entry")
            departure, sequence, trip = entry
            if (type(departure) is not int or type(sequence) is not int
                    or type(trip) is not str or trip not in trips):
                _fail(where, f"invalid timetable entry {entry!r}")
            source = stop_times[trip].get(sequence)
            if (source is None or source[0] != stop or source[2] != departure
                    or trips[trip]["route_id"] != route):
                _fail(where, f"timetable entry disagrees with source {entry!r}")
            if previous is not None and entry <= previous:
                _fail(where, "duplicate or unsorted timetable entry")
            previous = entry
            indexed += 1
    if indexed != count:
        _fail("timetable_index", f"occurrence count mismatch: expected={count}, actual={indexed}")

    start, end = _active_date_bounds(payload["service_calendar"], payload["service_exceptions"], trips)
    return {
        "validation_version": VALIDATION_VERSION,
        "location_counts": location_counts,
        "parent_to_poles": {parent: tuple(sorted(children)) for parent, children in sorted(parents.items())},
        "used_pole_count": len(used),
        "first_service_date": start,
        "last_service_date": end,
    }
