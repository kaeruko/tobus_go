"""Read-only identity evidence audit for automatic station entrance display.

The fixed traffic graph and reviewed OSM release plan are not changed.
Name/code/coordinate evidence is reported for review, never promoted to a
production mapping by this command. No network requests or AWS writes.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import pickle
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "api"))

PLAN_SHA = "c02506a146b7c84ab93a4a3f83e975f4ba0185de973dbbdf5ac72cd692da3508"
INVENTORY_SHA = "e66ce562b3a10f8de93a1d3781530c201fa77790a4caa68dbe4ddeb1e5ae254e"
GRAPH_SHA = "ca84a9727f181c9cf0df481515d3bf533ff9126a04329584d0d4d918774132e2"
IDENTITY_TAGS = ("name", "name:ja", "name:en", "operator", "operator:ja",
                 "operator:en", "network", "ref", "railway:ref", "ref:station",
                 "station:ref", "ref:odpt", "odpt:Station", "wikidata", "railway",
                 "public_transport")
CODE_TAGS = ("ref", "railway:ref", "ref:station", "station:ref")
NAME_TAGS = ("name", "name:ja", "name:en")


def verify(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"input SHA-256 mismatch: {path}: {actual}")


def index_groups(plan, inventory):
    groups = plan["manifest"]["groups"]
    if len(groups) != 424 or len({g["id"] for g in groups}) != 424:
        raise ValueError("expected 424 unique reviewed groups")
    if sum(len(g["entrances"]) for g in groups) != 1486:
        raise ValueError("expected 1486 reviewed entrances")
    nodes = {n["id"]: n for n in inventory["nodes"]}
    if len(nodes) != len(inventory["nodes"]):
        raise ValueError("duplicate inventory node")
    by_name, by_code, by_id = (defaultdict(set) for _ in range(3))
    evidence = {}
    for group in groups:
        gid = group["id"]
        by_name[group["name"]].add(gid)
        points = []
        for station in group["station_points"]:
            node = nodes.get(station["node"])
            if node is None:
                points.append({"node": station["node"], "point": station["point"],
                               "inventory_status": "missing"})
                continue
            if node["point"] != station["point"]:
                raise ValueError(f"station point mismatch: {gid}/{station['node']}")
            tags = {k: node["tags"][k] for k in IDENTITY_TAGS if k in node["tags"]}
            points.append({"node": station["node"], "point": station["point"],
                           "tags": tags, "inventory_status": "present"})
            for key in NAME_TAGS:
                if isinstance(tags.get(key), str):
                    by_name[tags[key]].add(gid)
            for key in CODE_TAGS:
                if isinstance(tags.get(key), str):
                    by_code[tags[key]].add(gid)
            for key in ("ref:odpt", "odpt:Station"):
                if isinstance(tags.get(key), str):
                    by_id[tags[key]].add(gid)
        evidence[gid] = {"id": gid, "name": group["name"], "station_points": points}
    return by_name, by_code, by_id, evidence


def audit(graph, plan, inventory):
    names, codes, ids, evidence = index_groups(plan, inventory)
    rows = []
    for node, data in graph.nodes(data=True):
        if not (isinstance(node, tuple) and len(node) == 2 and node[0] == "phys"
                and isinstance(node[1], str) and node[1].startswith("odpt.Station:")):
            continue
        sid = node[1]
        name = data["name"]
        english = data.get("name_en")
        code = data.get("station_code")
        name_ids = set(names.get(name, ())) | set(names.get(english, ()))
        code_ids = set(codes.get(code, ()))
        explicit_ids = set(ids.get(sid, ()))
        candidates = sorted(name_ids | code_ids | explicit_ids)
        rows.append({"station_id": sid, "name": name, "name_en": english,
                     "station_code": code, "point": [data["lat"], data["lon"]],
                     "name_candidates": sorted(name_ids), "code_candidates": sorted(code_ids),
                     "explicit_id_candidates": sorted(explicit_ids),
                     "name_and_code_candidates": sorted(name_ids & code_ids),
                     "candidate_facilities": candidates})
    rows.sort(key=lambda row: row["station_id"])
    if not rows or len({r["station_id"] for r in rows}) != len(rows):
        raise ValueError("expected unique nonempty ODPT station nodes")
    summary = {"station_nodes": len(rows),
               "has_name_candidate": sum(bool(r["name_candidates"]) for r in rows),
               "has_code_candidate": sum(bool(r["code_candidates"]) for r in rows),
               "has_explicit_id_candidate": sum(bool(r["explicit_id_candidates"]) for r in rows),
               "unique_name_and_code_candidate": sum(len(r["name_and_code_candidates"]) == 1 for r in rows),
               "no_candidate": sum(not r["candidate_facilities"] for r in rows),
               "facility_inventory_point_status": dict(Counter(
                   p["inventory_status"] for g in evidence.values() for p in g["station_points"])),
               "production_mapping_approved": False}
    return {"summary": summary, "stations": rows, "facilities": evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "inventory", "graph", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists")
    for path, expected in ((args.plan, PLAN_SHA), (args.inventory, INVENTORY_SHA),
                           (args.graph, GRAPH_SHA)):
        verify(path, expected)
    plan = json.loads(args.plan.read_bytes())
    inventory = json.loads(args.inventory.read_bytes())
    if plan["manifest"]["osm_source_sha256"] != inventory["pbf_sha256"]:
        raise ValueError("OSM source mismatch")
    # Only load the exact locally saved trusted production artifact above.
    with args.graph.open("rb") as stream:
        graph = pickle.load(stream)["G"]
    result = audit(graph, plan, inventory)
    result["inputs"] = {"plan_sha256": PLAN_SHA, "inventory_sha256": INVENTORY_SHA,
                        "graph_sha256": GRAPH_SHA}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    print(json.dumps(result["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
