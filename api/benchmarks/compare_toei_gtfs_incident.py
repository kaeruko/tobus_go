"""Compare two preserved Toei feeds against the same downloaded production graph."""

import argparse
import csv
import hashlib
import io
import json
import sys
import time
import zipfile
from collections import Counter, defaultdict
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

API = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API))

from gtfs_loader import GtfsRepository
from gtfs_refresh import validate_gtfs_zip
from gtfs_state import load_compiled_state, sha256_file
from tokyo_static_compatibility import (
    TokyoStaticCompatibilityError,
    load_tokyo_prebuilt,
    validate_toei_bus_graph_gtfs,
)

OLD = "cd037209d4914a4be92de454a070d9070b0982ba4bb5421941db8e1cf1ebf661"
NEW = "6b5f67970adfb9361e73b0df4acbf24eed748be58ae035478aee641d85b28cb3"
TABLES = ("stops", "routes", "trips", "stop_times", "calendar", "calendar_dates")


def read_feed(path):
    counts, rows = {}, {}
    with zipfile.ZipFile(path) as archive:
        paths = {Path(name).name: name for name in archive.namelist()}
        for table in TABLES:
            path = paths.get(table + ".txt")
            counts[table], rows[table] = Counter(), {}
            if path is None:
                continue
            with archive.open(path) as stream:
                for row in csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")):
                    canonical = json.dumps(row, sort_keys=True, ensure_ascii=False).encode()
                    counts[table][hashlib.blake2b(canonical, digest_size=16).digest()] += 1
                    key = {"stops": "stop_id", "routes": "route_id", "calendar": "service_id"}
                    if table in key:
                        rows[table][row[key[table]]] = row
                    if table == "calendar_dates":
                        rows[table][(row["service_id"], row["date"])] = row
    return counts, rows


def identify_remaps(old, new, fields):
    def index(rows, other):
        by_identity = defaultdict(list)
        for key in rows.keys() - other.keys():
            by_identity[tuple(rows[key].get(field) for field in fields)].append(key)
        return by_identity

    left, right = index(old, new), index(new, old)
    return {left[key][0]: right[key][0] for key in left.keys() & right.keys()
            if len(left[key]) == len(right[key]) == 1}


def rows_changed(old, new, keys):
    return [{"old": old[key], "new": new[key]} for key in sorted(old.keys() & new.keys())
            if any(old[key].get(field) != new[key].get(field) for field in keys)]


def feed_summary(folder, version, graph, service_date):
    source, compiled = (folder / f"{version}{suffix}" for suffix in (".zip", ".pkl.gz"))
    zip_metadata, compiled_metadata = [
        json.loads((folder.parent / f"{kind}-{version}.json").read_text(encoding="utf-8-sig"))["Metadata"]
        for kind in ("zip", "compiled")
    ]
    compiled_sha = sha256_file(compiled)
    if sha256_file(source) != version or zip_metadata["sha256"] != version:
        raise ValueError(f"GTFS ZIP SHA-256 mismatch for {version}")
    if (compiled_metadata["sha256"] != compiled_sha or compiled_metadata["source-sha256"] != version
            or compiled_metadata["schema-version"] != "2"):
        raise ValueError(f"Compiled GTFS SHA-256 and schema metadata mismatch for {version}")
    validate_gtfs_zip(source)
    repository = GtfsRepository("toei_bus")
    load_compiled_state(repository, compiled, expected_source_sha256=version)

    try:
        topology = validate_toei_bus_graph_gtfs(graph["G"], graph["TM"], repository)
        error = None
    except TokyoStaticCompatibilityError as exc:
        if exc.report is None:
            raise
        topology, error = exc.report, str(exc)

    active = repository.get_active_service_ids(service_date)
    return repository, {
        "zip_sha256": version, "compiled_sha256": compiled_sha, "compiled_schema": 2,
        "stops": len(repository.stops), "routes": len(repository.routes), "trips": len(repository.trips),
        "stop_times": sum(map(len, repository.stop_times.values())),
        "timetable_keys": len(repository.timetable_index), "service_calendar": len(repository.service_calendar),
        "service_exception_dates": len(repository.service_exceptions),
        "active_services": len(active),
        "active_trips": sum(trip["service_id"] in active for trip in repository.trips.values()),
        "topology": topology.to_dict(), "error": error,
    }


def schedules(repository, route_remap, stop_remap):
    patterns = defaultdict(Counter)
    restrictions = defaultdict(set)
    for trip_id, rows in repository.stop_times.items():
        trip = repository.trips[trip_id]
        route = route_remap.get(trip["route_id"], trip["route_id"])
        sequence = sorted(rows)
        pattern = tuple(stop_remap.get(rows[key][0], rows[key][0]) for key in sequence)
        flags = tuple(repository.get_stop_time_boarding(trip_id, key) for key in sequence)
        times = tuple(tuple(rows[key][1:]) for key in sequence)
        patterns[(route, pattern)][(times, flags)] += 1
        restrictions[(route, pattern)].add(flags)
    return patterns, restrictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True,
                        help="Directory with app_data.pkl, version ZIPs and compiled states")
    parser.add_argument("--output", type=Path, required=True, help="Path to the JSON report")
    parser.add_argument("--service-date", type=date.fromisoformat, default=date(2026, 12, 7))
    args = parser.parse_args()
    start = time.monotonic()
    graph_path = args.inputs / "app_data.pkl"
    graph = load_tokyo_prebuilt(graph_path)
    graph_sha = sha256_file(graph_path)
    cfg = json.loads((args.inputs.parent / "api-config.json").read_text(encoding="utf-8-sig"))
    if graph_sha != cfg["Configuration"]["Graph"].split("/")[-2]:
        raise ValueError("Production app_data.pkl checksum does not match the configured S3 key")

    raw = [read_feed(args.inputs / (version + ".zip")) for version in (OLD, NEW)]
    old_rows, new_rows = raw[0][1], raw[1][1]
    route_remap = identify_remaps(old_rows["routes"], new_rows["routes"], ("route_short_name", "route_type"))
    stop_remap = identify_remaps(old_rows["stops"], new_rows["stops"],
                                 ("stop_name", "stop_lat", "stop_lon", "parent_station"))
    summaries, patterns, restrictions = [], [], []
    for index, version in enumerate((OLD, NEW)):
        repo, summary = feed_summary(args.inputs, version, graph, args.service_date)
        sched, flags = schedules(repo, route_remap if index == 0 else {}, stop_remap if index == 0 else {})
        summaries.append(summary)
        patterns.append(sched)
        restrictions.append(flags)
        del repo

    def describe_pattern(item):
        route, stops = item
        route_row = new_rows["routes"].get(route) or old_rows["routes"][route]
        return {"route": route, "name": route_row.get("route_short_name"),
                "stops": [[stop, (new_rows["stops"].get(stop) or old_rows["stops"][stop])["stop_name"]]
                          for stop in stops]}

    def edge_set(by_pattern):
        return {(route, a, b) for route, stops in by_pattern for a, b in zip(stops, stops[1:])}

    def describe_edges(edges):
        return [describe_pattern((route, (a, b))) for route, a, b in sorted(edges)]

    def nearest_old_pattern(item):
        route, stops = item
        old_options = [old for old in patterns[0] if old[0] == route]
        if not old_options:
            return None
        closest = max(sorted(old_options),
                      key=lambda old: SequenceMatcher(None, old[1], stops, autojunk=False).ratio())
        return describe_pattern(closest)

    old_edges, new_edges = map(edge_set, patterns)
    matching = patterns[0].keys() & patterns[1].keys()
    time_only = [item for item in matching if patterns[0][item] != patterns[1][item]
                 and restrictions[0][item] == restrictions[1][item]]
    flag_diffs = [item for item in matching if restrictions[0][item] != restrictions[1][item]]

    result = {
        "graph_sha256": graph_sha, "old": summaries[0], "new": summaries[1],
        "tables": {table: {
            "old_rows": raw[0][0][table].total(), "new_rows": raw[1][0][table].total(),
            "old_unmatched_rows": (raw[0][0][table] - raw[1][0][table]).total(),
            "new_unmatched_rows": (raw[1][0][table] - raw[0][0][table]).total(),
        } for table in TABLES},
        "added_adjacencies": describe_edges(new_edges - old_edges),
        "removed_adjacencies": describe_edges(old_edges - new_edges),
        "added_patterns": [
            {**describe_pattern(item), "nearest_old_pattern": nearest_old_pattern(item)}
            for item in sorted(patterns[1].keys() - patterns[0].keys())
        ],
        "removed_patterns": [describe_pattern(item) for item in sorted(patterns[0].keys() - patterns[1].keys())],
        "same_pattern_and_boarding_changed_timetable": {
            "pattern_count": len(time_only), "route_ids": sorted({item[0] for item in time_only}),
        },
        "changed_boarding_on_same_pattern": [
            {**describe_pattern(item), "old_flags": sorted(restrictions[0][item]),
             "new_flags": sorted(restrictions[1][item])} for item in sorted(flag_diffs)
        ],
        "elapsed_seconds": time.monotonic() - start,
    }
    for table, remap in (("routes", route_remap), ("stops", stop_remap), ("calendar", {}), ("calendar_dates", {})):
        left, right = old_rows[table], new_rows[table]
        fields = set().union(*(row.keys() for row in left.values()), *(row.keys() for row in right.values()))
        result[table] = {
            "id_remap": remap,
            "removed": [left[key] for key in sorted(left.keys() - right.keys() - remap.keys())],
            "added": [right[key] for key in sorted(right.keys() - left.keys() - set(remap.values()))],
            "changed": rows_changed(left, right, fields),
            "changed_fields": {field: sum(left[key].get(field) != right[key].get(field)
                                           for key in left.keys() & right.keys())
                               for field in sorted(fields)},
        }
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
