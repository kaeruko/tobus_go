"""Audit all GTFS trips, or benchmark the Lambda handler in an offline image."""

import argparse
import asyncio
import csv
import hashlib
import io
import json
import os
import shutil
import statistics
import tempfile
import time
import zipfile
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlencode

from gtfs_loader import GtfsRepository
from gtfs_state import load_compiled_state
from gtfs_observability import _table, reviewed_adult_fare, trip_counts
from toei_engine import parse_realtime_gtfs
from toei_gtfs_topology import GTFS_TOPOLOGY_SCHEMA, rebuild_toei_bus_topology
from tokyo_static_compatibility import load_tokyo_prebuilt, validate_toei_bus_graph_gtfs
from verify_toei_gtfs_topology_update import (
    check_bus_steps, matching_runs, read_json, regression_cases, route_signature, save_json, verified,
)


def input_files(args):
    summary = read_json(args.incident / "input-verification.json")
    graph = summary["production_graph"]["sha256"]
    old = summary["feeds"]["active"]
    latest = summary["feeds"]["current_odpt"]
    return (
        verified(args.base / "app_data.pkl", graph), graph,
        {"legacy": (old["sha256"], verified(args.base / f"{old['sha256']}.pkl.gz", old["compiled_sha256"])),
         "same-gtfs": (old["sha256"], verified(args.base / f"{old['sha256']}.pkl.gz", old["compiled_sha256"])),
         "latest": (latest["sha256"], verified(args.incident / "odpt-current-compiled.pkl.gz", latest["compiled_sha256"]))},
    )


def all_trip_data(source):
    def service_minutes(value):
        hours, minutes, seconds = map(int, value.split(":"))
        return (hours * 3600 + minutes * 60 + seconds + 30) // 60

    with zipfile.ZipFile(source) as archive:
        trips = {row["trip_id"]: (row["route_id"], row["service_id"]) for row in _table(archive, "trips.txt")}
        stop_times = defaultdict(list)
        name = next(name for name in archive.namelist() if Path(name).name == "stop_times.txt")
        with archive.open(name) as stream:
            # Independently inspect CSV order and boarding restrictions rather
            # than regenerating the CSV sequence from the compiled repository.
            for row in csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")):
                stop_times[row["trip_id"]].append((int(row["stop_sequence"]), row["stop_id"],
                    int(row.get("pickup_type") or 0), int(row.get("drop_off_type") or 0),
                    service_minutes(row["arrival_time"]), service_minutes(row["departure_time"])))
        calendar = trip_counts(archive, date(2026, 12, 14), 32)
        fares = {table: sorted(_table(archive, table), key=lambda row: tuple(sorted(row.items())))
                 for table in ("fare_attributes.txt", "fare_rules.txt")}
        return trips, stop_times, calendar, fares, reviewed_adult_fare(archive)


def audit(args):
    import resource

    graph_path, graph_sha, feeds = input_files(args)
    output = {}
    official = {"same-gtfs": args.base / f"{feeds['same-gtfs'][0]}.zip",
                "latest": args.incident / "odpt-current-gtfs.zip"}
    for name, source in official.items():
        source_sha, compiled = feeds[name]
        verified(source, source_sha)
        trips, stop_times, official_counts, fares, fare = all_trip_data(source)
        repository = GtfsRepository("toei_bus")
        load_compiled_state(repository, compiled, expected_source_sha256=source_sha)
        data = load_tokyo_prebuilt(graph_path)
        graph, manager = data["G"], data["TM"]
        def is_bus_line(node):
            return node[0] == "line" and graph.nodes[node].get("mode") == "bus"
        nodes = {node: dict(attrs) for node, attrs in graph.nodes(data=True) if not is_bus_line(node)}
        edges = {(a, b): dict(attrs) for a, b, attrs in graph.edges(data=True) if not is_bus_line(a) and not is_bus_line(b)}
        started = time.monotonic()
        counts = rebuild_toei_bus_topology(graph, manager, repository)
        build_seconds = time.monotonic() - started
        topology = validate_toei_bus_graph_gtfs(graph, manager, repository)
        assert nodes == {node: dict(attrs) for node, attrs in graph.nodes(data=True) if not is_bus_line(node)}
        assert edges == {(a, b): dict(attrs) for a, b, attrs in graph.edges(data=True) if not is_bus_line(a) and not is_bus_line(b)}
        assert trips.keys() == stop_times.keys() == repository.trips.keys() == manager.gtfs_bus_trip_patterns.keys()
        assert repository.routes.keys() == {route for route, _ in trips.values()}
        flags = Counter()
        for trip_id, (route, service) in trips.items():
            actual = repository.trips[trip_id]
            assert (actual["route_id"], actual["service_id"]) == (route, service)
            rows = sorted(stop_times[trip_id])
            line = manager.gtfs_bus_trip_patterns[trip_id]
            assert manager.gtfs_bus_patterns[line] == tuple(stop for _, stop, *_ in rows)
            assert tuple(position for position, *_ in rows) == tuple(sorted(repository.stop_times[trip_id]))
            for position, stop, pickup, dropoff, arrival, departure in rows:
                assert repository.get_stop_time_boarding(trip_id, position) == (pickup, dropoff)
                assert repository.stop_times[trip_id][position] == (stop, arrival, departure)
                flags[f"{pickup}/{dropoff}"] += 1
        per_route_days = {}
        for day, count in official_counts.items():
            services = repository.get_active_service_ids(date.fromisoformat(day))
            by_route = Counter(route for route, service in trips.values() if service in services)
            assert sum(by_route.values()) == count
            per_route_days[day] = dict(sorted(by_route.items()))
        output[name] = {"gtfs": source_sha, "base_graph": graph_sha, "build_seconds": build_seconds,
                        "peak_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
                        "counts": counts, "topology": topology.to_dict(), "boarding_flags": dict(flags),
                        "non_bus_nodes": len(nodes), "non_bus_edges": len(edges), "daily_trips": official_counts,
                        "daily_trips_by_route": per_route_days, "reviewed_adult_fare_yen": fare, "fare_tables": fares}
        print(name, counts, topology, f"{build_seconds:.3f}s", flush=True)
        save_json(args.output / "all-trips-audit.json", output)
        del data, graph, manager, repository, stop_times, nodes, edges
    assert output["same-gtfs"]["fare_tables"] == output["latest"]["fare_tables"]


def probe(args):
    import resource

    base, graph_sha, feeds = input_files(args)
    source, compiled = feeds[args.mode]
    graph_key = f"deployments/prebuilt/{graph_sha}/app_data.pkl"
    manifest = {"sha256": source, "compiled_state_key": f"gtfs/toei/compiled/v2/{source}.pkl.gz",
                "compiled_state_schema_version": 2, "compiled_state_sha256": hashlib.sha256(compiled.read_bytes()).hexdigest()}
    if args.mode != "legacy":
        manifest["bus_topology"] = {"schema": GTFS_TOPOLOGY_SCHEMA, "base_graph_sha256": graph_sha}
    raw = json.dumps(manifest).encode()
    pin = f"gtfs/toei/manifests/{hashlib.sha256(raw).hexdigest()}.json"

    def download(bucket, key, destination):
        assert bucket == "offline-data"
        shutil.copyfile({graph_key: base, manifest["compiled_state_key"]: compiled}[key], destination)

    def get_object(Bucket, Key):
        assert Bucket == "offline-data" and Key == pin
        return {"Body": io.BytesIO(raw)}

    with tempfile.TemporaryDirectory(prefix="gtfs-migration-probe-") as tmp:
        os.environ.update(S3_BUCKET_NAME="offline-data", S3_PREBUILT_KEY=graph_key, S3_GTFS_STATE_KEY=pin,
                          GTFS_DATA_VERSION=source, DATA_DIR=tmp)
        import server
        from gtfs_loader import gtfs_repo

        def call(path, payload=None, query=None):
            started = time.monotonic()
            result = server.handler({"version": "2.0", "rawPath": path, "rawQueryString": urlencode(query or {}),
                "requestContext": {"http": {"path": path, "sourceIp": "127.0.0.1", "method": "GET" if payload is None else "POST"}},
                "headers": {"host": "offline.invalid", "content-type": "application/json", "x-app-city": "tokyo",
                            "x-toeigo-walk-display": "nonblocking-v1"},
                "body": "" if payload is None else json.dumps(payload), "isBase64Encoded": False}, {})
            return {"status": result["statusCode"], "body": json.loads(result["body"]), "headers": result["headers"],
                    "seconds": time.monotonic() - started}

        async def replay_vehicle_positions(manager, max_age):
            manager.latest_bus_positions = parse_realtime_gtfs(args.realtime.read_bytes())
            return True

        with patch("boto3.client", return_value=SimpleNamespace(download_file=download, get_object=get_object)), patch(
            "app.tokyo_runtime_fast.refresh_realtime_bus_positions", replay_vehicle_positions
        ):
            health = {"cold": call("/healthz"), "warmup": call("/warmup"), "warm": call("/healthz")}
            assert all(result["status"] == 200 and result["body"]["gtfs_sha256"] == source and
                       result["body"]["status"] == "ready" for result in health.values()), health
            cases = dict(regression_cases(args.corpus))
            affected = read_json(args.affected_cases)["affected_cases"]
            cases.update({"/".join(item["edge"]): item["payload"] for item in affected})
            result = {"mode": args.mode, "gtfs": source, "health": health, "cases": {}, "checks": {}}
            sample_positions = asyncio.get_event_loop().run_until_complete(server.app.state.realtime_provider.vehicle_positions())
            matched = [row for row in sample_positions if row.get("trip_id") in gtfs_repo.trips]
            assert matched, "No vehicle from the captured public feed matched this static edition"
            selected = matched[0]
            live = call("/bus/location", query={"route_id": selected["route_id"], "trip_id": selected["trip_id"]})
            assert live["status"] == 200 and live["body"]["trip_id"] == selected["trip_id"], live
            result["realtime"] = {"positions": len(sample_positions), "matched": len(matched), "probe": live}
            timetable_query = {"date": "2026-12-30", "time": "06:00", "include_all": "true"}
            result["timetable"] = {
                "gtfs": call("/bus/next", query=dict(timetable_query, route_id="003", pole_id="2597-01")),
                "odpt": call("/bus/next", query=dict(timetable_query, route_id="odpt.Busroute:Toei.Ichi01",
                    pole_id="odpt.BusstopPole:Toei.ToyosuShijo.2597.1")),
            }
            if args.mode != "legacy":
                gtfs, odpt = (result["timetable"][label] for label in ("gtfs", "odpt"))
                assert gtfs["status"] == odpt["status"] == 200 and gtfs["body"]["destinations"], result["timetable"]
                assert [row["all_times"] for row in gtfs["body"]["destinations"]] == [
                    row["all_times"] for row in odpt["body"]["destinations"]]
            result["walk"] = call("/display/walk-geometry", query={"start_lat": 35.7085984, "start_lon": 139.8045672,
                "end_lat": 35.708565, "end_lon": 139.804397, "end_facility_id": "osm-relation-9437649"})
            assert result["walk"]["status"] == 200 and result["walk"]["body"]["status"] == "available", result["walk"]
            for name, payload in cases.items():
                samples = []
                for _ in range(args.repetitions):
                    observed = call("/route", payload)
                    assert observed["status"] == 200 and observed["headers"].get("x-toeigo-gtfs-sha256") == source, observed
                    samples.append(observed["seconds"])
                result["cases"][name] = dict(observed, seconds_samples=samples)
                print(args.mode, name, len(observed["body"]["candidates"]), samples, flush=True)
                save_json(args.output / f"api-{args.mode}.json", result)
            upper23 = result["cases"]["monitoring_upper_23"]["body"]["candidates"]
            direct = next(item for item in upper23 if [step.get("route_id") for step in item["steps"]
                          if step["kind"] in ("bus", "rail")] == ["070"])
            result["fare"] = {policy: call("/fare/apply", {"policy_id": policy, "candidates": [direct]})
                              for policy in ("normal", "tokyo_toei_transport_pass")}
            assert result["fare"]["tokyo_toei_transport_pass"]["body"]["candidates"][0]["fare"]["effectiveFareYen"] == 0
            for item in affected:
                matches = matching_runs(result["cases"]["/".join(item["edge"])], *item["edge"])
                if args.mode == "latest":
                    assert any(row["trip_id"] == item["trip_id"] for row in matches), item
                else:
                    assert not matches, item
            result["checks"]["bus_segments_verified"] = sum(check_bus_steps(result["cases"][name],
                gtfs_repo.get_active_service_ids(date.fromisoformat(payload["target_date_str"])), gtfs_repo)
                for name, payload in cases.items())
            result["checks"]["peak_rss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
            save_json(args.output / f"api-{args.mode}.json", result)


def summarize(args):
    names = ("legacy", "same-gtfs", "latest")
    results = {name: read_json(args.output / f"api-{name}.json") for name in names}
    representative = dict(regression_cases(args.corpus))
    base = results["legacy"]
    summary = {}
    for name, result in results.items():
        assert set(result["cases"]) == set(base["cases"]) and "bus_segments_verified" in result["checks"]
        assert result["walk"]["body"] == base["walk"]["body"], name
        assert result["fare"]["tokyo_toei_transport_pass"]["body"]["candidates"][0]["fare"]["effectiveFareYen"] == 0
        matching, changed = [], {}
        samples = {}
        for case, payload in representative.items():
            before = base["cases"][case]
            after = result["cases"][case]
            assert before["body"]["candidates"] and after["body"]["candidates"]
            old, new = route_signature(before), route_signature(after)
            if old == new:
                matching.append(case)
            else:
                assert "toei_bus" in payload["transport_scope"], case
                changed[case] = {"before": old, "after": new}
            samples[case] = statistics.median(after["seconds_samples"])
        summary[name] = {"same_route_cases": matching, "changed_route_cases": changed, "representative_seconds": samples,
                         "median_seconds": statistics.median(samples.values()),
                         "p95_seconds": statistics.quantiles(samples.values(), n=100, method="inclusive")[94],
                         "max_seconds": max(samples.values()),
                         "cold_health_seconds": result["health"]["cold"]["seconds"], "checks": result["checks"],
                         "vehicle_positions": result["realtime"]["positions"], "matched_vehicles": result["realtime"]["matched"],
                         "vehicle_probe_status": result["realtime"]["probe"]["status"]}
    save_json(args.output / "comparison-summary.json", summary)
    for name, stats in summary.items():
        print(name, len(stats["same_route_cases"]), list(stats["changed_route_cases"]),
              f"median={stats['median_seconds']:.3f}s p95={stats['p95_seconds']:.3f}s")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("audit", "legacy", "same-gtfs", "latest", "summary"))
    parser.add_argument("--repetitions", type=int, default=3)
    for name in ("incident", "base", "output", "corpus", "affected-cases", "realtime"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    {"audit": audit, "summary": summarize}.get(args.mode, probe)(args)


if __name__ == "__main__":
    main()
