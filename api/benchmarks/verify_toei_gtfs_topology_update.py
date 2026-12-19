"""Build and probe an offline GTFS topology candidate using preserved inputs.

Run from the production image's application directory, with its modules on
PYTHONPATH and networking disabled. The incident input and output directories
are explicit. The build only adds complete GTFS stop sequences for the missing
bus adjacencies. Its graph is for comparison and must not be published.
"""

import argparse
import hashlib
import io
import json
import os
import pickle
import shutil
import tempfile
import time
import zipfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from gtfs_loader import GtfsRepository
from gtfs_observability import reviewed_adult_fare
from gtfs_state import load_compiled_state, sha256_file
from toei_engine import ServiceDayType, build_graph, determine_day_type
from tokyo_static_compatibility import (
    inspect_toei_bus_graph_gtfs,
    load_tokyo_prebuilt,
    validate_toei_bus_graph_gtfs,
)
from tokyo_timetable_choices import TimetableChoices


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verified(path, expected):
    actual = sha256_file(path)
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}: {actual}")
    return path


def graph_inputs(args):
    history = read_json(args.incident / "input-verification.json")
    active = history["feeds"]["active"]
    latest = history["feeds"]["current_odpt"]
    base = verified(args.base / "app_data.pkl", history["production_graph"]["sha256"])
    old = verified(args.base / f"{active['sha256']}.pkl.gz", active["compiled_sha256"])
    new = verified(args.incident / "odpt-current-compiled.pkl.gz", latest["compiled_sha256"])
    return base, old, new, active["sha256"], latest["sha256"]


def collect_patterns(repo, missing):
    patterns = defaultdict(list)
    for trip_id, rows in repo.stop_times.items():
        route = repo.trips[trip_id]["route_id"]
        ordered = tuple(stop[0] for _, stop in sorted(rows.items()))
        edges = {(route, origin, dest) for origin, dest in zip(ordered, ordered[1:])}
        if edges & missing:
            patterns[(route, ordered)].append(trip_id)
    return patterns


def add_patterns(graph, manager, choices, repo, patterns, output):
    poles = defaultdict(list)
    for node in graph.nodes:
        if node[0] == "phys" and str(node[1]).startswith("odpt.BusstopPole:Toei."):
            poles[choices._stop_id(node[1])].append(node[1])
    variants = defaultdict(set)
    for node, data in graph.nodes(data=True):
        if data.get("mode") == "bus" and node[0] == "line":
            variants[choices._bus_route(node)].add(data["route_id"])
    inputs, names, used_poles = [], {}, {}
    for route, stops in sorted(patterns):
        ids = [poles[stop] for stop in stops]
        if any(len(matches) != 1 for matches in ids) or len(variants[route]) != 1:
            raise ValueError(f"Cannot map GTFS pattern uniquely to production stops and route: {route} {stops}")
        odpt_route, = variants[route]
        stops_poles = [matches[0] for matches in ids]
        branch = defaultdict(set)
        for a, b in zip(stops_poles, stops_poles[1:]):
            branch[a].add(b)
        if any(len(destinations) > 1 for destinations in branch.values()):
            raise ValueError(f"Graph cannot represent branching occurrences in {route} {stops}")
        digest = hashlib.sha256(json.dumps([route, stops]).encode()).hexdigest()[:16]
        name = f"gtfs-verification.{route}.{digest}"
        names[(route, stops)] = name
        inputs.append({"odpt:operator": "odpt.Operator:Toei", "owl:sameAs": name,
                       "odpt:busroute": odpt_route,
                       "dc:title": f"{repo.routes[route]['route_short_name']} {repo.stops[stops[-1]]['name']}行",
                       "odpt:busstopPoleOrder": [{"odpt:index": index, "odpt:busstopPole": pole}
                                                 for index, pole in enumerate(stops_poles)]})
        manager.pattern_stops_map[name] = stops_poles
        manager.route_patterns_map[odpt_route].append(stops_poles)
        for pole in stops_poles:
            physical = graph.nodes[("phys", pole)]
            used_poles[pole] = {"owl:sameAs": pole, "geo:lat": physical["lat"], "geo:long": physical["lon"],
                                "dc:title": physical["name"], "title": {"en": physical["name_en"]}}

    synthetic_patterns, existing_poles, empty_rail = (output / name for name in
        ("verification-patterns.json", "production-poles-used.json", "empty-rail-input.json"))
    save_json(synthetic_patterns, inputs)
    save_json(existing_poles, list(used_poles.values()))
    save_json(empty_rail, [])
    addition = build_graph(str(existing_poles), str(synthetic_patterns), str(empty_rail), str(empty_rail))
    line_nodes = {node for node in addition if node[0] == "line"}
    extra_edges = [(a, b, edge) for a, b, edge in addition.edges(data=True) if a in line_nodes or b in line_nodes]
    assert not (line_nodes & graph.nodes.keys())
    assert all(not graph.has_edge(a, b) for a, b, _ in extra_edges)
    graph.add_nodes_from((node, addition.nodes[node]) for node in line_nodes)
    graph.add_edges_from(extra_edges)
    return names, len(line_nodes), len(extra_edges)


def route_payload(origin, destination, day, start, scope, preference="fewTransfers", limit=5):
    return {"alat": origin[0], "alon": origin[1], "blat": destination[0], "blon": destination[1],
            "start_time": start, "target_date_str": day, "transport_scope": scope, "pref": preference,
            "limit": limit, "accept_experimental_transfer_model": False}


def affected_cases(graph, manager, repo, missing, patterns, pattern_ids, first_day):
    days = [first_day + timedelta(days=offset) for offset in range(32)]
    services = {day: repo.get_active_service_ids(day) for day in days}
    examples = []
    for route, left, right in sorted(missing):
        options = []
        for key, trips in patterns.items():
            if key[0] != route or (left, right) not in zip(key[1], key[1][1:]):
                continue
            for trip_id in sorted(trips):
                trip = repo.trips[trip_id]
                day = next((day for day in days if trip["service_id"] in services[day]), None)
                if day is None:
                    continue
                rows = sorted(repo.stop_times[trip_id].items())
                stop_ids = [row[0] for _, row in rows]
                edge = next(i for i, pair in enumerate(zip(stop_ids, stop_ids[1:])) if pair == (left, right))
                boardable = [i for i in range(edge + 1) if repo.get_stop_time_boarding(trip_id, rows[i][0])[0] == 0]
                alightable = [i for i in range(edge + 1, len(rows)) if repo.get_stop_time_boarding(trip_id, rows[i][0])[1] == 0]
                if not boardable or not alightable:
                    continue
                board, alight = boardable[0], alightable[-1]
                options.append((day, -(alight - board), rows[board][1][2], trip_id, rows, board, alight, key))
        if not options:
            raise ValueError(f"No legal riding example for {route} {left} {right}")
        day, _, departure, trip_id, rows, board, alight, key = min(options)
        pattern_id = pattern_ids[key]
        stops = manager.pattern_stops_map[pattern_id]
        origin, destination = [graph.nodes[("phys", stops[position])] for position in (board, alight)]
        day_type = ServiceDayType(determine_day_type(day), day, frozenset(services[day]), True)
        choices = TimetableChoices(graph, manager, day_type=day_type, use_realtime=False, bus_repository=repo)
        phys = ("phys", stops[board])
        line = ("line", stops[board], f"buspat:{pattern_id}")
        terminal = choices._bus_pattern_terminal_stop_id(line)
        actual = choices._compatible_bus_boarding(phys, line, trip_id, rows[board][0], terminal)
        assert actual is not None
        assert tuple(stop.stop_id for stop in actual.stops) == key[1]
        assert all(graph.has_edge(("line", a, line[2]), ("line", b, line[2]))
                   for a, b in zip(stops[board:alight], stops[board + 1:alight + 1]))
        minute = max(0, int(departure) - 1)
        assert minute < 24 * 60
        examples.append({"edge": [route, left, right], "trip_id": trip_id, "pattern_id": pattern_id,
                         "board": rows[board][1][0], "alight": rows[alight][1][0],
                         "board_name": origin["name"], "alight_name": destination["name"],
                         "board_departure": departure,
                         "payload": route_payload((origin["lat"], origin["lon"]), (destination["lat"], destination["lon"]),
                                                  day.isoformat(), f"{minute // 60:02d}:{minute % 60:02d}", ["toei_bus"])})
    return examples


def build(args):
    base, _, compiled, _, version = graph_inputs(args)
    repository = GtfsRepository("toei_bus")
    load_compiled_state(repository, str(compiled), expected_source_sha256=version)
    data = load_tokyo_prebuilt(base)
    graph, manager = data["G"], data["TM"]
    before = inspect_toei_bus_graph_gtfs(graph, manager, repository)
    assert before.gtfs_only and not (before.graph_only or before.unresolved_graph_edges)
    missing = set(before.gtfs_only)
    choices = TimetableChoices(graph, manager, use_realtime=False, bus_repository=repository)
    patterns = collect_patterns(repository, missing)
    names, nodes, edges = add_patterns(graph, manager, choices, repository, patterns, args.output)
    after = validate_toei_bus_graph_gtfs(graph, manager, repository)
    examples = affected_cases(graph, manager, repository, missing, patterns, names, date(2026, 12, 14))
    output_graph = args.output / "candidate-app-data.pkl"
    with output_graph.open("wb") as stream:
        pickle.dump(data, stream, protocol=4)
    save_json(args.output / "graph-verification.json", {
        "base_sha256": sha256_file(base), "candidate_sha256": sha256_file(output_graph), "gtfs_sha256": version,
        "before": before.to_dict(), "after": after.to_dict(), "patterns_added": len(patterns),
        "nodes_added": nodes, "edges_added": edges, "affected_cases": examples,
    })
    print(f"Topology aligned across {after.gtfs_adjacencies} adjacencies and {len(examples)} concrete ride checks")


def regression_cases(corpus):
    for case in read_json(corpus)["matrix_cases"]:
        for objective in ("time", "fewTransfers"):
            yield f"{case['name']}_{objective}", route_payload(case["origin"], case["destination"],
                "2026-12-14", case["time"], case["scope"], objective, limit=2)
    yield "monitoring_upper_23", route_payload((35.710941, 139.795197), (35.714891, 139.842325),
                                               "2026-12-14", "10:00", ["toei_bus"])
    yield "metro_overnight", route_payload((35.667882, 139.758512), (35.710746, 139.797774),
                                           "2026-12-14", "23:59", ["tokyo_metro"], "time", limit=2)


def probe(args):
    base, old, new, active, latest = graph_inputs(args)
    audit = read_json(args.output / "graph-verification.json")
    candidate = args.mode == "candidate"
    graph_path = verified(args.output / "candidate-app-data.pkl", audit["candidate_sha256"]) if candidate else base
    version, compiled = (latest, new) if candidate else (active, old)
    manifest = {"sha256": version, "compiled_state_key": f"gtfs/toei/compiled/v2/{version}.pkl.gz",
                "compiled_state_schema_version": 2, "compiled_state_sha256": sha256_file(compiled)}
    manifest_bytes = json.dumps(manifest).encode()
    pin = f"gtfs/toei/manifests/{hashlib.sha256(manifest_bytes).hexdigest()}.json"
    graph_key = f"deployments/prebuilt/{sha256_file(graph_path)}/app_data.pkl"
    with tempfile.TemporaryDirectory(prefix="gtfs-topology-test-") as temporary:
        os.environ.update(S3_BUCKET_NAME="offline-evidence", S3_GTFS_STATE_KEY=pin,
                          S3_PREBUILT_KEY=graph_key, GTFS_DATA_VERSION=version, DATA_DIR=temporary)
        import server

        copies = []

        def download(bucket, key, destination):
            assert bucket == "offline-evidence"
            path = {graph_key: graph_path, manifest["compiled_state_key"]: compiled}[key]
            shutil.copyfile(path, destination)
            copies.append(key)

        def get_object(Bucket, Key):
            assert Bucket == "offline-evidence" and Key == pin
            return {"Body": io.BytesIO(manifest_bytes)}

        def call(path, payload=None):
            started = time.monotonic()
            result = server.handler({
                "version": "2.0", "rawPath": path, "rawQueryString": "",
                "requestContext": {"http": {"path": path, "method": "GET" if payload is None else "POST", "sourceIp": "127.0.0.1"}},
                "headers": {"host": "localhost", "content-type": "application/json", "x-app-city": "tokyo"},
                "body": json.dumps(payload) if payload is not None else "", "isBase64Encoded": False,
            }, {})
            return {"status": result["statusCode"], "headers": result["headers"],
                    "body": json.loads(result["body"]), "seconds": time.monotonic() - started}

        with patch("boto3.client", return_value=SimpleNamespace(download_file=download, get_object=get_object)):
            health = {"cold_healthz": call("/healthz"), "warmup": call("/warmup"), "warm_healthz": call("/healthz")}
            assert all(result["status"] == 200 and result["body"]["gtfs_sha256"] == version and
                       result["body"]["status"] == "ready" for result in health.values()), health
            assert copies == [graph_key, manifest["compiled_state_key"]], copies
            cases = dict(regression_cases(args.corpus))
            cases.update({"/".join(case["edge"]): case["payload"] for case in audit["affected_cases"]})
            output = {"version": version, "graph": sha256_file(graph_path), "health": health, "cases": {}}
            for name, payload in cases.items():
                result = call("/route", payload)
                output["cases"][name] = result
                candidates = result["body"].get("candidates", [])
                print(f"{args.mode} {name} HTTP {result['status']} candidates={len(candidates)} seconds={result['seconds']:.3f}", flush=True)
                if result["status"] == 200:
                    assert result["headers"].get("x-toeigo-gtfs-sha256") == version
                if name == "monitoring_upper_23":
                    direct = next(item for item in candidates if [step.get("route_id") for step in item["steps"]
                                  if step.get("kind") in ("bus", "rail")] == ["070"])
                    output["fare"] = call("/fare/apply", {"policy_id": "tokyo_toei_transport_pass", "candidates": [direct]})
                save_json(args.output / f"{args.mode}-api.json", output)


def route_signature(response):
    keys = ("kind", "route_id", "trip_id", "departure_time", "arrival_time", "from_", "to")
    return [{"minutes": candidate["total_time"], "boards": candidate["boards"],
             "steps": [[step.get(key) for key in keys] for step in candidate["steps"]]}
            for candidate in response["body"]["candidates"]]


def matching_runs(response, route, origin, destination):
    matches = []
    for rank, candidate in enumerate(response["body"]["candidates"], 1):
        for step in candidate["steps"]:
            if step.get("route_id") != route or step["kind"] != "bus":
                continue
            stops = [stop["id"] for stop in step["stops"]]
            if (origin, destination) in zip(stops, stops[1:]):
                matches.append({"rank": rank, "trip_id": step["trip_id"], "total_minutes": candidate["total_time"]})
    return matches


def check_bus_steps(response, active_services, repo):
    def minute(clock):
        hours, minutes = map(int, clock.split(":"))
        return (hours * 60 + minutes) % (24 * 60)

    checked = 0
    for candidate in response["body"]["candidates"]:
        for step in candidate["steps"]:
            if step["kind"] != "bus":
                continue
            trip_id = step["trip_id"]
            trip = repo.trips[trip_id]
            assert trip["route_id"] == step["route_id"] and trip["service_id"] in active_services, trip_id
            rows = sorted(repo.stop_times[trip_id].items())
            stops = [stop["id"] for stop in step["stops"]]
            assert stops[0] == step["departureStopId"] and stops[-1] == step["arrivalPoleId"], step
            assert any(
                [row[0] for _, row in rows[i:i + len(stops)]] == stops
                and int(first[2]) % (24 * 60) == minute(step["departure_time"])
                and int(rows[i + len(stops) - 1][1][1]) % (24 * 60) == minute(step["arrival_time"])
                and repo.get_stop_time_boarding(trip_id, sequence)[0] == 0
                and repo.get_stop_time_boarding(trip_id, rows[i + len(stops) - 1][0])[1] == 0
                for i, (sequence, first) in enumerate(rows[:len(rows) - len(stops) + 1])
            ), (trip_id, stops, step["departure_time"], step["arrival_time"])
            checked += 1
    return checked


def compare(args):
    base_path, _, new, _, latest = graph_inputs(args)
    old_api, new_api, graph = (read_json(args.output / filename) for filename in
        ("baseline-api.json", "candidate-api.json", "graph-verification.json"))
    assert set(old_api["cases"]) == set(new_api["cases"])
    assert all(case["status"] == 200 for result in (old_api, new_api) for case in result["cases"].values())
    assert new_api["version"] == latest and new_api["graph"] == graph["candidate_sha256"]
    repo = GtfsRepository("toei_bus")
    load_compiled_state(repo, str(new), expected_source_sha256=latest)
    cases = dict(regression_cases(args.corpus))
    regression = {}
    for name, payload in cases.items():
        old_routes = route_signature(old_api["cases"][name])
        new_routes = route_signature(new_api["cases"][name])
        assert old_routes and new_routes
        if "toei_bus" not in payload["transport_scope"]:
            assert old_routes == new_routes, name
        regression[name] = {"matching_routes": old_routes == new_routes, "before": old_routes, "after": new_routes}
    affected = []
    for case in graph["affected_cases"]:
        name = "/".join(case["edge"])
        assert not matching_runs(old_api["cases"][name], *case["edge"]), name
        found = matching_runs(new_api["cases"][name], *case["edge"])
        assert any(match["trip_id"] == case["trip_id"] for match in found), name
        cases[name] = case["payload"]
        affected.append({"edge": case["edge"], "day": case["payload"]["target_date_str"], "matches": found})
    checked = sum(check_bus_steps(new_api["cases"][name], repo.get_active_service_ids(date.fromisoformat(payload["target_date_str"])), repo)
                  for name, payload in cases.items())
    with zipfile.ZipFile(verified(args.incident / "odpt-current-gtfs.zip", latest)) as archive:
        adult_fare = reviewed_adult_fare(archive)
    fare_result = new_api["fare"]
    fare_candidate, = fare_result["body"]["candidates"]
    assert fare_result["status"] == 200 and fare_candidate["fare"]["effectiveFareYen"] == 0 and adult_fare == 210
    candidate_path = verified(args.output / "candidate-app-data.pkl", graph["candidate_sha256"])
    base = load_tokyo_prebuilt(base_path)
    updated = load_tokyo_prebuilt(candidate_path)
    before_graph, after_graph = base["G"], updated["G"]
    assert before_graph.graph == after_graph.graph
    assert all(after_graph.nodes[node] == attrs for node, attrs in before_graph.nodes(data=True))
    assert all(after_graph.get_edge_data(a, b) == attrs for a, b, attrs in before_graph.edges(data=True))
    added_nodes = set(after_graph) - set(before_graph)
    added_edges = [attrs for a, b, attrs in after_graph.edges(data=True) if not before_graph.has_edge(a, b)]
    assert all(node[0] == "line" and after_graph.nodes[node]["mode"] == "bus" for node in added_nodes)
    assert all(attrs["etype"] in ("board", "alight") or attrs["etype"] == "ride" and attrs["mode"] == "bus"
               for attrs in added_edges)
    for mapping in ("pattern_stops_map", "route_patterns_map"):
        old_patterns = getattr(base["TM"], mapping)
        new_patterns = getattr(updated["TM"], mapping)
        assert all(new_patterns[key][:len(value)] == value for key, value in old_patterns.items())
    save_json(args.output / "graph-preservation.json", {"existing_nodes_identical": len(before_graph),
        "existing_edges_identical": before_graph.number_of_edges(), "new_bus_line_nodes": len(added_nodes),
        "new_bus_board_alight_or_ride_edges": len(added_edges)})
    save_json(args.output / "comparison.json", {"affected": affected, "regression": regression,
        "verified_bus_steps": checked, "monitor_route": {"minutes": fare_candidate["total_time"],
            "pass_fare_yen": 0, "adult_fare_yen": adult_fare}})
    print(f"Verified {len(affected)} affected adjacencies in API results and audited {checked} bus segments")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("build", "baseline", "candidate", "compare"))
    parser.add_argument("--incident", type=Path, required=True)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    args = parser.parse_args()
    {"build": build, "baseline": probe, "candidate": probe, "compare": compare}[args.mode](args)


if __name__ == "__main__":
    main()
