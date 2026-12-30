"""Offline Explore migration audit with pinned real inputs (no publication).

The legacy graph is used as a *draft* editorial catalog. The original
ODPT master/catalog and published image bytes must be checked separately.
"""
import argparse
from collections import defaultdict
import gc
import json
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
import app.routes as routes
from app.explore_content_routes import register_explore_content_routes
from app.services.explore_editorial_content import read_authoring_references
from gtfs_loader import GtfsRepository
from gtfs_state import sha256_file, load_compiled_state
from tokyo_static_compatibility import load_tokyo_prebuilt
from toei_gtfs_topology_v2 import extract_rail_base, build_direct_toei_bus_topology
from toei_gtfs_legacy_aliases import capture_reference_aliases, activate_legacy_aliases
from toei_gtfs_explore import capture_editorial_reference, build_native_explore_snapshot, render_editorial


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "candidate", "legacy", "csv"):
        p.add_argument("--" + name, required=True, type=Path)
        p.add_argument("--" + name + "-sha256", required=True)
    for name in ("reference", "candidate"):
        p.add_argument("--" + name + "-source-sha256", required=True)
    p.add_argument("--output-dir", required=True, type=Path)
    a = p.parse_args()
    for name in ("reference", "candidate", "legacy", "csv"):
        require(sha256_file(str(getattr(a, name))) == getattr(a, name + "_sha256"), f"{name} checksum mismatch")
    a.output_dir.mkdir(parents=True, exist_ok=False)
    groups = read_authoring_references(a.csv)
    legacy = load_tokyo_prebuilt(str(a.legacy))
    old_catalog = defaultdict(set)
    for node, attrs in legacy["G"].nodes(data=True):
        if node[0] == "line" and attrs.get("mode") == "bus":
            old_catalog[(legacy["G"].nodes["phys", node[1]]["name"], attrs["route_id"])].add(node[1])
    reference = GtfsRepository("toei_bus", schema_version=3)
    load_compiled_state(reference, str(a.reference), expected_source_sha256=a.reference_source_sha256)
    aliases = capture_reference_aliases(legacy["G"], reference)
    bindings = capture_editorial_reference(groups, old_catalog, aliases, reference)
    require(len(bindings) == 15 and sum(len(g["members"]) for g in bindings) == 27,
            "Unexpected legacy editorial group/stop counts")
    base = extract_rail_base(legacy["G"])
    manager = legacy["TM"]
    del reference, legacy
    gc.collect()
    repo = GtfsRepository("toei_bus", schema_version=3)
    load_compiled_state(repo, str(a.candidate), expected_source_sha256=a.candidate_source_sha256)
    result = build_direct_toei_bus_topology(base, manager, repo)
    active = activate_legacy_aliases(aliases, repo, result.manager)
    start = perf_counter()
    snapshot = build_native_explore_snapshot(repo, result.manager, bindings, a.candidate_source_sha256)
    seconds = perf_counter() - start
    # Independent comparison: all stored pairs must have at least one single
    # trip witness, and every eligible pair must be represented (raw sequences).
    witnesses = set()
    seen = set()
    for trip_id, trip in repo.trips.items():
        rows = repo.stop_times[trip_id]
        seq = tuple((rows[k][0], *repo.stop_time_boarding[trip_id][k]) for k in sorted(rows))
        identity = trip["route_id"], seq
        if identity in seen:
            continue
        seen.add(identity)
        for i, (origin, pickup, _) in enumerate(seq):
            if pickup != 0:
                continue
            for dest, _, dropoff in seq[i+1:]:
                if origin != dest and dropoff == 0:
                    witnesses.add((origin, dest, trip["route_id"]))
    actual = {(origin, dest, route) for origin, dests in snapshot.reachable.items()
              for dest, rs in dests.items() for route in rs}
    require(actual == witnesses, "Explore reachability differs from actual single-trip witnesses")
    draft = {"schema": "toei-explore-bindings/v1", "reference_source_sha256": a.reference_source_sha256,
             "legacy_graph_sha256": a.legacy_sha256, "authoring_csv_sha256": a.csv_sha256,
             "catalog_origin": "legacy_graph_draft_not_published_catalog", "image_bytes_verified": False,
             "bindings": bindings}
    for name, obj in (("editorial-bindings-draft", draft), ("gtfs-content", snapshot.native_content),
                      ("odpt-content", snapshot.legacy_content), ("editorial-review", snapshot.review)):
        (a.output_dir / (name + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {"groups": len(bindings), "bound_poles": sum(len(b["members"]) for b in bindings),
              "native_published_poles": len(snapshot.native_content["spots"]),
              "legacy_published_poles": len(snapshot.legacy_content["spots"]),
              "review": snapshot.review, "direct_origin_destination_route_triples": len(actual),
              "independent_witness_difference": len(actual ^ witnesses), "explore_build_seconds": seconds,
              "image_bytes_verified": False, "published_catalog_verified": False, "samples": {}}
    with patch.object(routes, "gtfs_repo", repo):
        app = FastAPI()
        app.state.G, app.state.TM = result.graph, result.manager
        app.state.loading_status = "ready"
        app.state.validated_gtfs_sha256 = a.candidate_source_sha256
        app.state.native_explore = snapshot
        routes.register_routes(app)
        register_explore_content_routes(app)
        with TestClient(app) as client:
            for namespace in ("gtfs", "odpt"):
                resp = client.get("/explore/content", params={"id_namespace": namespace})
                require(resp.status_code == 200 and resp.json() == snapshot.content(namespace), resp.text)
            for pole in ("2598-04", "2589-03", "0131-02", "1025-05"):
                row = repo.stops[pole]
                for namespace in ("gtfs", "odpt"):
                    resp = client.get("/explore/reachable", params={"lat": row["lat"], "lon": row["lon"], "id_namespace": namespace})
                    require(resp.status_code == 200, resp.text)
                    out = resp.json()
                    require(out["found"] and out["count"] == len(out["reachable_stops"]), str(out))
                    for entry in [out["nearest_stop"], *out["reachable_stops"]]:
                        require(entry["id"] in (repo.stops if namespace == "gtfs" else active.poles), f"mixed ID: {entry!r}")
                        if "via_route" in entry:
                            require(entry["via_route"] in (repo.routes if namespace == "gtfs" else active.routes), f"mixed route: {entry!r}")
                    report["samples"][pole + "/" + namespace] = {"nearest": out["nearest_stop"]["id"], "count": out["count"]}
    (a.output_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
