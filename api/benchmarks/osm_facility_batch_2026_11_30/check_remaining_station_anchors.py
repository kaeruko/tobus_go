"""Diagnose exact entrance anchors in the frozen 424-facility network.

Read-only: no new facility, no routing fallback, no artifact writes.
"""
import json
from collections import Counter
from pathlib import Path
import sys

from inspect_remaining_station_identity import ROOT, FOLDER, GID, SIDS, load, require

sys.path.insert(0, str(ROOT / "api"))
from display_walk_geometry import load_network
from tokyo_osm_walk import cell, unpack_tile

NETWORK_SHA = "916ec00092fb085a7ef0018c07d4b8503194899b390b17c6062960da698bcba9"
NETWORK = FOLDER / "osm-facility-batch-2026-11-30/docker-validation-1/context/osm/network.json.gz"
SHINJUKU = {2198645196, 2389061781, 2449165898, 2449165899, 2449165900,
            2449165901, 6307906006}
EAST = {4091637827, 4091637840, 7600507529, 7600507530, 7600507531, 7600507532}


def main():
    inventory = load("osm-facility-ground-review-2026-11-30/inventory-with-areas/inventory.json",
                     "e66ce562b3a10f8de93a1d3781530c201fa77790a4caa68dbe4ddeb1e5ae254e")
    plan = load("station-release-plan-2026-11-30.json",
                "c02506a146b7c84ab93a4a3f83e975f4ba0185de973dbbdf5ac72cd692da3508")
    candidate = load("station-facility-identity-candidate-2026-12-01-morishita.json",
                     "571b3328ae070d9ef927cea3a7eb74368da7e09922b90ef75b507729420d3fe5")
    network = load_network(NETWORK, NETWORK_SHA)
    require(network["facilities"] == plan["manifest"], "network/plan mismatch")
    require(network["source"]["sha256"] == inventory["pbf_sha256"], "network/OSM mismatch")
    nodes = {r["id"]: r for r in inventory["nodes"]}
    relations = {r["id"]: r for r in inventory["relations"]}
    groups = network["facilities"]["groups"]
    results = {}
    for label, rid, code, station, expected in (
        ("shinjuku", 7929876, "E27", 2389826024, SHINJUKU),
        ("higashi_nihombashi", 9268551, "A15", 7791591074, EAST),
    ):
        rel = relations[rid]
        require(rel["tags"]["ref"] == code and rel["tags"]["public_transport"] == "stop_area",
                f"unexpected relation identity: {rid}")
        member_ids = {m["ref"] for m in rel["members"] if m["type"] == "n"}
        require(station in member_ids and expected <= member_ids, f"relation members changed: {rid}")
        rows = []
        for nid in sorted(expected):
            row = nodes[nid]
            require(row["tags"]["railway"] == "subway_entrance", f"not subway entrance: {nid}")
            point = tuple(row["point"])
            payload = network["tiles"].get(cell(point))
            segments = unpack_tile(payload)[0] if payload is not None else ()
            exact = [s for s in segments if (s.u == nid and s.a == point)
                     or (s.v == nid and s.b == point)]
            ground = [s for s in exact if s.ground]
            owners = [g["id"] for g in groups if nid in {e["node"] for e in g["entrances"]}]
            rows.append(dict(node=nid, ref=row["tags"].get("ref"), name=row["tags"].get("name"),
                             exact_edges=len(exact), ground_edges=len(ground),
                             ground_anchor_present=bool(ground),
                             reviewed_groups=owners))
        results[label] = dict(relation=rid, station_node=station,
                              entrances=rows, ground_anchors=sum(r["ground_anchor_present"] for r in rows))
    print(json.dumps(dict(status="PASS", network_sha256=NETWORK_SHA,
                          mapped_ids_using_original_shinjuku_group=[
                              sid for sid, gid in candidate["mapping"].items() if gid == GID],
                          evidence=results, production_mapping_approved=False),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
