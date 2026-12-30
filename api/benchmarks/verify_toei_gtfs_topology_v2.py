"""Offline validation of GTFS-native bus graphs against source ZIPs.

Requires an explicit, trusted compiled v3 checksum and original ZIP checksum.
Uses either a reviewed pinned legacy graph (trusted pickle) or a synthetic
rail fixture. Does not access AWS or publish a manifest.
"""

import argparse
import bisect
import csv
import datetime as dt
import hashlib
import io
import json
import math
import pathlib
import pickle
import sys
import time
import zipfile
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from gtfs_loader import GtfsRepository
from gtfs_state import load_compiled_state, sha256_file
from toei_gtfs_topology_v2 import (
    build_direct_toei_bus_topology, extract_rail_base,
)
from tokyo_static_compatibility import load_tokyo_prebuilt, validate_toei_bus_graph_gtfs
from tokyo_time_bounds import prepare_static_time_index
from tokyo_timetable_choices import TimetableChoices
from walking_access import haversine_m


def require(condition, message):
    if not condition:
        raise RuntimeError(f"Topology verification failed: {message}")


def source_rows(archive, name):
    with archive.open(name) as raw:
        with io.TextIOWrapper(raw, encoding="utf-8", newline="") as stream:
            yield from csv.DictReader(stream)


def rail_digest(graph):
    records = list(graph.nodes(data=True)), list(graph.edges(data=True))
    return hashlib.sha256(pickle.dumps(records, protocol=4)).hexdigest()


def railway_timetable_digest(manager):
    # Check actual schedule and metadata contents, not only a count or shared
    # object identity. Stream the pickle into the digest instead of retaining
    # a second serialized timetable in memory.
    from toei_gtfs_topology_v2 import _RAIL_MANAGER_FIELDS

    class Sink:
        def __init__(self):
            self.digest = hashlib.sha256()

        def write(self, data):
            self.digest.update(data)
            return len(data)

    sink = Sink()
    data = {name: getattr(manager, name) for name in sorted(_RAIL_MANAGER_FIELDS)
            if hasattr(manager, name)}
    pickle.dump(data, sink, protocol=4)
    return sink.digest.hexdigest()


def rail_walk_details(base, result):
    bus = set(result.manager.gtfs_bus_stop_nodes.values())
    rail_physical = sum(node[0] == "phys" for node in base)
    reviewed = sum(edge["etype"] == "walk" and bool(
        edge.get("walking_connection_verified") or "reviewed_walk_minutes" in edge
        or edge.get("evidence_url"))
        for _, _, edge in base.edges(data=True))
    bus_rail = sum(edge["etype"] == "walk" and ((a in bus and b in base) or
                    (b in bus and a in base))
                    for a, b, edge in result.graph.edges(data=True))
    return {"rail_physical_nodes": rail_physical,
            "rail_reviewed_walk_edges": reviewed,
            "bus_rail_walk_edges": bus_rail,
            "bus_bus_walk_edges": result.counts["bus_walk_edges"] - bus_rail}


def raw_comparison(zip_path, result, repo):
    """Independently check every raw occurrence against the actual graph node.

    Maintains a sequence array and small visited bit mask per trip rather than
    allocating a second million-row timetable. Sequence gaps are legal.
    """
    graph, manager = result.graph, result.manager
    sequences = {trip: tuple(sorted(rows)) for trip, rows in repo.stop_times.items()}
    seen = {trip: 0 for trip in sequences}
    count = 0
    with zipfile.ZipFile(zip_path) as archive:
        raw_routes = {row["trip_id"]: row["route_id"] for row in source_rows(archive, "trips.txt")}
        require(raw_routes.keys() == sequences.keys(), "raw trip scope")
        raw_stops = {row["stop_id"]: row for row in source_rows(archive, "stops.txt")}
        for row in source_rows(archive, "stop_times.txt"):
            trip, stop, sequence = row["trip_id"], row["stop_id"], int(row["stop_sequence"])
            ordered = sequences[trip]
            location = bisect.bisect_left(ordered, sequence)
            require(location < len(ordered) and ordered[location] == sequence,
                    f"raw sequence {trip!r}/{sequence}")
            bit = 1 << location
            require(not seen[trip] & bit, f"duplicate source occurrence {trip!r}/{sequence}")
            seen[trip] |= bit
            line = manager.gtfs_bus_trip_patterns[trip]
            phys = manager.gtfs_bus_stop_nodes[stop]
            node = ("line", phys[1], line, location)
            require(graph.has_node(node), f"missing occurrence {node!r}")
            attrs = graph.nodes[node]
            require(attrs["gtfs_route_id"] == raw_routes[trip] and attrs["gtfs_stop_id"] == stop
                    and manager.gtfs_bus_patterns[line][location] == stop,
                    f"raw occurrence mismatch {trip!r}/{sequence}")
            count += 1
        for trip, ordered in sequences.items():
            require(seen[trip] == (1 << len(ordered)) - 1, f"incomplete source trip {trip!r}")
        for stop, phys in manager.gtfs_bus_stop_nodes.items():
            row, attrs = raw_stops[stop], graph.nodes[phys]
            require(row["location_type"] == "0" and attrs["gtfs_parent_station"] == row["parent_station"]
                    and attrs["name"] == row["stop_name"]
                    and (attrs["lat"], attrs["lon"]) == (float(row["stop_lat"]), float(row["stop_lon"])),
                    f"raw physical layer mismatch {stop!r}")

    # Ordered pattern slots have been individually compared to the raw ZIP.
    # Derive the route adjacency set from those exact occurrences.
    pairs = set()
    for trip, route in raw_routes.items():
        line = manager.gtfs_bus_trip_patterns[trip]
        stops = manager.gtfs_bus_patterns[line]
        require(len(stops) == len(sequences[trip]), f"extra/missing pattern slots: {trip!r}")
        pairs.update((route, a, b) for a, b in zip(stops, stops[1:]))
    require(len(pairs) == result.counts["route_adjacencies"], "source adjacency count")
    return {"trips": len(raw_routes), "stop_times": count, "route_adjacencies": len(pairs)}


def brute_walks(result):
    """Independent all-pairs check, without the production spatial grid."""
    graph = result.graph
    bus = set(result.manager.gtfs_bus_stop_nodes.values())
    points = [(node, attrs["lat"], attrs["lon"])
              for node, attrs in graph.nodes(data=True) if node[0] == "phys"]
    expected = set()
    radius = 300
    # Latitude difference alone lower-bounds great-circle distance. This
    # conservatively avoids expensive trig on far-away pairs.
    lat_limit = math.degrees(radius / 6_371_000) + 1e-9
    for origin, lat, lon in points:
        if origin not in bus:
            continue
        for target, tlat, tlon in points:
            if origin == target or abs(lat - tlat) > lat_limit:
                continue
            if target in bus and target < origin:
                continue
            if haversine_m(lat, lon, tlat, tlon) <= radius:
                expected.add((origin, target))
                expected.add((target, origin))
    actual = {(a, b) for a, b, attrs in graph.edges(data=True)
              if attrs["etype"] == "walk" and (a in bus or b in bus)}
    require(expected == actual, f"all-pairs walking mismatch: missing={len(expected-actual)}, "
            f"extra={len(actual-expected)}")
    return len(expected)


def incident(result, repo):
    graph, manager = result.graph, result.manager
    polar = manager.gtfs_bus_stop_nodes
    report = {}
    for day in ("2026-12-28", "2026-12-29", "2026-12-30"):
        date = dt.date.fromisoformat(day)
        choices = TimetableChoices(
            graph, manager, use_realtime=False, bus_repository=repo,
            day_type=SimpleNamespace(service_date=date, has_gtfs_calendar=True,
                                     active_service_ids=repo.get_active_service_ids(date)),
        )
        day_report = {}
        for stop in ("2598-04", "2589-03"):
            trips = set()
            if stop in polar:
                origin = polar[stop]
                for node, edge in graph[origin].items():
                    if edge["etype"] != "board" or graph.nodes[node]["gtfs_route_id"] != "191":
                        continue
                    for minute, state in choices.board_options(origin, node, 0):
                        require(state.trip_id not in trips, f"unexpected repeat boarding: {state.trip_id}")
                        trips.add(state.trip_id)
                        if stop == "2598-04":
                            current = node
                            # Follow the same concrete run through the next new pole.
                            while graph.nodes[current]["gtfs_stop_id"] != "2589-03":
                                following = [n for n, e in graph[current].items() if e["etype"] == "ride"]
                                require(len(following) == 1, f"missing continuation {state.trip_id}")
                                options = choices.ride_options(current, following[0], minute, state)
                                require(len(options) == 1, f"failed concrete ride {state.trip_id}")
                                minute, state = options[0]
                                current = following[0]
                            metadata = choices.metadata(state)
                            require(metadata["origin_stop_id"] == "2598-04"
                                    and metadata["destination_stop_id"] == "2589-03",
                                    f"ride source identity {state.trip_id}")
            day_report[stop] = len(trips)
        report[day] = day_report
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zip", type=pathlib.Path, required=True)
    p.add_argument("--sha256", required=True)
    p.add_argument("--compiled", type=pathlib.Path, required=True)
    p.add_argument("--compiled-sha256", required=True)
    selection = p.add_mutually_exclusive_group(required=True)
    selection.add_argument("--synthetic-rail", action="store_true")
    selection.add_argument("--legacy-graph", type=pathlib.Path)
    p.add_argument("--legacy-sha256")
    p.add_argument("--output-dir", type=pathlib.Path, required=True)
    args = p.parse_args()
    require(sha256_file(str(args.zip)) == args.sha256, "source SHA-256")
    require(sha256_file(str(args.compiled)) == args.compiled_sha256, "compiled SHA-256")

    args.output_dir.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    if args.synthetic_rail:
        require(args.legacy_sha256 is None, "unexpected legacy SHA with synthetic fixture")
        from tests.test_toei_gtfs_topology_v2 import legacy_fixture
        legacy, manager, *_ = legacy_fixture()
        rail_source = {"mode": "synthetic-test-fixture"}
    else:
        require(args.legacy_sha256 is not None, "trusted legacy pickle checksum required")
        require(sha256_file(str(args.legacy_graph)) == args.legacy_sha256,
                "legacy graph SHA-256 mismatch (refusing to unpickle)")
        data = load_tokyo_prebuilt(str(args.legacy_graph))
        require(data["WALK_RAD"] == 300, "legacy walk radius")
        legacy, manager = data["G"], data["TM"]
        rail_source = {"mode": "trusted-legacy-graph", "sha256": args.legacy_sha256}
    base = extract_rail_base(legacy)
    before = rail_digest(base)
    timetable_before = railway_timetable_digest(manager)
    extracted = time.perf_counter()

    repo = GtfsRepository("toei_bus", schema_version=3)
    load_compiled_state(repo, str(args.compiled), expected_source_sha256=args.sha256)
    loaded = time.perf_counter()
    result = build_direct_toei_bus_topology(base, manager, repo)
    require(rail_digest(base) == before, "rail base mutation")
    require(railway_timetable_digest(manager) == timetable_before, "source rail schedule changed")
    require(railway_timetable_digest(result.manager) == timetable_before, "rail schedule changed")
    rebuilt = time.perf_counter()
    existing = validate_toei_bus_graph_gtfs(result.graph, result.manager, repo)
    require(existing.graph_adjacencies == result.counts["route_adjacencies"], "legacy adjacency validator")
    independent = raw_comparison(args.zip, result, repo)
    independent["bus_walk_edges"] = brute_walks(result)
    dates = incident(result, repo)
    index = prepare_static_time_index(result.manager, repo)
    end = time.perf_counter()
    report = {
        "source_sha256": args.sha256, "compiled_sha256": args.compiled_sha256,
        "rail_source": rail_source, "rail_records_sha256": before,
        "rail_timetable_sha256": timetable_before,
        "rail_walk_details": rail_walk_details(base, result),
        "counts": result.counts, "independent_zip": independent, "incident_boardings": dates,
        "static_time_index": index,
        "seconds": {"base": extracted-start, "hydrate": loaded-extracted,
                    "build_validate": rebuilt-loaded, "independent": end-rebuilt},
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    (args.output_dir / "report.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
