"""Read-only evidence extraction for Shinjuku and Higashi-Nihombashi.

No mapping promotion, proximity assignment, network changes or file writes.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / ".automation"
GID = "osm-station-partition-11641027-7929876-9186264-9186325-9186369-9330445"
SIDS = ("odpt.Station:Toei.Shinjuku.Shinjuku",
        "odpt.Station:Toei.Oedo.Shinjuku",
        "odpt.Station:Toei.Asakusa.HigashiNihombashi")
NAME_KEYS = ("name", "name:ja", "name:en", "official_name", "alt_name")
CODE_KEYS = ("ref", "railway:ref", "ref:station", "station:ref")
NAMES = {"東日本橋", "東日本橋駅", "higashinihombashi", "higashinihonbashi"}
CODES = {"A15"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def load(name, expected):
    path = FOLDER / name
    raw = path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    require(actual == expected, f"SHA mismatch: {path}: {actual}")
    return json.loads(raw)


def norm(value):
    return "".join(value.casefold().replace("-", "").split())


def east_match(row):
    tags = row["tags"]
    for key in NAME_KEYS:
        if any(norm(v) in NAMES for v in tags.get(key, "").split(";")):
            return True
    for key in CODE_KEYS:
        if any(norm(v).upper() in CODES for v in tags.get(key, "").split(";")):
            return True
    return any(tags.get(k) == SIDS[2] for k in ("ref:odpt", "odpt:Station"))


def main():
    candidate = load("station-facility-identity-candidate-2026-12-01-morishita.json",
                     "571b3328ae070d9ef927cea3a7eb74368da7e09922b90ef75b507729420d3fe5")
    audit = load("station-identity-audit-2026-12-01.json",
                 "cef7ccac811a6a99c4633bbf93ec45cc9f04e8c26b8ce9cbfeb98586ed08d102")
    plan = load("station-release-plan-2026-11-30.json",
                "c02506a146b7c84ab93a4a3f83e975f4ba0185de973dbbdf5ac72cd692da3508")
    inventory = load("osm-facility-ground-review-2026-11-30/inventory-with-areas/inventory.json",
                     "e66ce562b3a10f8de93a1d3781530c201fa77790a4caa68dbe4ddeb1e5ae254e")
    require(candidate["production_mapping_approved"] is False and len(candidate["mapping"]) == 242,
            "unexpected candidate state")
    require(not set(SIDS) & candidate["mapping"].keys(), "target station already mapped")
    require(plan["manifest"]["osm_source_sha256"] == inventory["pbf_sha256"], "OSM source mismatch")
    groups = plan["manifest"]["groups"]
    group, = [g for g in groups if g["id"] == GID]
    require(len(group["entrances"]) == 31, "unexpected Shinjuku entrance count")
    nodes = {n["id"]: n for n in inventory["nodes"]}
    require(len(nodes) == len(inventory["nodes"]), "duplicate inventory nodes")
    rows = {r["station_id"]: r for r in audit["stations"]}
    ids = {e["node"] for e in group["entrances"] + group["station_points"]}
    require(len({e["node"] for e in group["entrances"]}) == 31, "duplicate entrances")
    require(ids <= nodes.keys(), f"missing group inventory nodes: {sorted(ids - nodes.keys())}")
    relations = inventory["relations"]
    relation_hits = []
    for r in relations:
        members = [m for m in r["members"] if m["type"] == "n" and m["ref"] in ids]
        if members:
            relation_hits.append(dict(id=r["id"], tags=r["tags"], matched_members=members))
    east = {}
    for key in ("nodes", "entrances", "ways", "relations"):
        east[key] = [dict(id=r["id"], tags=r["tags"], **({"point": r["point"]} if "point" in r else {}))
                     for r in inventory[key] if east_match(r)]
    east_nodes = {r["id"] for key in ("nodes", "entrances") for r in east[key]}
    east_relations = {r["id"] for r in east["relations"]}
    east_memberships = []
    for r in relations:
        members = [m for m in r["members"] if (m["type"] == "n" and m["ref"] in east_nodes)
                   or (m["type"] == "r" and m["ref"] in east_relations)]
        if members or r["id"] in east_relations:
            east_memberships.append(dict(id=r["id"], tags=r["tags"],
                                        members=r["members"] if r["id"] in east_relations else members))
    east_groups = [dict(id=g["id"], name=g["name"], station_points=g["station_points"],
                        entrance_nodes=[e["node"] for e in g["entrances"]])
                   for g in groups if any(e["node"] in east_nodes for e in g["entrances"] + g["station_points"])]
    result = dict(status="PASS", station_rows=[rows[s] for s in SIDS],
                  shinjuku=dict(group=GID, station_points=[nodes[e["node"]] for e in group["station_points"]],
                                entrances=[nodes[e["node"]] for e in group["entrances"]],
                                relations=relation_hits),
                  higashi_nihombashi=dict(matches=east, relations=east_memberships, reviewed_groups=east_groups),
                  production_mapping_approved=False)
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
