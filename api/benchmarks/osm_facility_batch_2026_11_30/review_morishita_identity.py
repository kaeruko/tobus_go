"""Prepare one explicitly reviewed station alias; no runtime or production change."""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / ".automation"
BASE = "station-facility-identity-candidate-2026-12-01-multiref.json"
OUT = FOLDER / "station-facility-identity-candidate-2026-12-01-morishita.json"
SID = "odpt.Station:Toei.Shinjuku.Morishita"
PEER = "odpt.Station:Toei.Oedo.Morishita"
FID = "osm-relation-8267434"
OFFICIAL = "https://www.kotsu.metro.tokyo.jp/subway/stations/morishita.html"
ENTRANCES = {3387102847: "A2", 3387102850: "A1", 4411043362: "A4",
             7599042702: "A6", 7599042703: "A5", 7599042704: "A7",
             7775663700: "A3"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def load(path, sha):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha, f"SHA mismatch: {path}")
    return json.loads(raw)


def main():
    candidate = load(FOLDER / BASE, "be37026a56e4c187c437e54b20b8b5b52451f9646e3f301758f0699d76853752")
    audit = load(FOLDER / "station-identity-audit-2026-12-01.json",
                 "cef7ccac811a6a99c4633bbf93ec45cc9f04e8c26b8ce9cbfeb98586ed08d102")
    plan = load(FOLDER / "station-release-plan-2026-11-30.json",
                "c02506a146b7c84ab93a4a3f83e975f4ba0185de973dbbdf5ac72cd692da3508")
    inventory = load(FOLDER / "osm-facility-ground-review-2026-11-30/inventory-with-areas/inventory.json",
                     "e66ce562b3a10f8de93a1d3781530c201fa77790a4caa68dbe4ddeb1e5ae254e")
    require(candidate["production_mapping_approved"] is False, "unexpected approval state")
    original = dict(candidate["mapping"])
    require(len(original) == 241 and SID not in original and original.get(PEER) == FID,
            "unexpected parent station mapping")
    rows = {r["station_id"]: r for r in audit["stations"]}
    for sid, code in ((SID, "S-11"), (PEER, "E-13")):
        require(rows[sid]["name"] == "森下" and rows[sid]["station_code"] == code,
                f"ODPT station identity mismatch: {sid}")
    require(rows[SID]["candidate_facilities"] == [FID], "ambiguous Morishita facility")
    facility = audit["facilities"][FID]
    require(facility["name"] == "森下" and len(facility["station_points"]) == 1,
            "unexpected facility identity")
    point = facility["station_points"][0]
    require(point["node"] == 5594511143 and point["tags"]["operator"] == "東京都交通局"
            and point["tags"]["ref"] == "E13", "OSM station evidence mismatch")
    group, = [g for g in plan["manifest"]["groups"] if g["id"] == FID]
    require(group["name"] == "森下" and len(group["entrances"]) == 7,
            "unexpected entrance group")
    nodes = {n["id"]: n for n in inventory["nodes"]}
    actual = {e["node"]: nodes[e["node"]]["tags"]["ref"] for e in group["entrances"]}
    require(actual == ENTRANCES, "entrance number mismatch")
    require(all(nodes[n]["tags"]["railway"] == "subway_entrance" for n in ENTRANCES),
            "non-subway entrance")
    row, = [r for r in candidate["rows"] if r["station_id"] == SID]
    require(row["status"] != "candidate_unique", "unexpected existing approval")
    row["status"] = "candidate_unique"
    row["manual_review"] = {"kind": "official_shared_station_identity", "peer_station_id": PEER,
                            "facility_id": FID, "official_station_url": OFFICIAL,
                            "official_station_codes": ["S11", "E13"],
                            "osm_station_node": 5594511143,
                            "osm_entrance_refs": {str(k): v for k, v in ENTRANCES.items()},
                            "scope": "surface entrance group only; no indoor path inferred"}
    candidate["mapping"][SID] = FID
    require(len(candidate["mapping"]) == 242 and all(candidate["mapping"][k] == v for k,v in original.items()),
            "existing mapping changed")
    candidate["parent_candidate_sha256"] = "be37026a56e4c187c437e54b20b8b5b52451f9646e3f301758f0699d76853752"
    candidate["policy"]["manual_review"] = "Only explicitly reviewed Morishita shared station identity; no generic name or proximity fallback."
    candidate["summary"] = {"counts": dict(Counter(r["status"] for r in candidate["rows"])),
                            "unique_facilities_in_mapping": len(set(candidate["mapping"].values())),
                            "operator_counts": dict(Counter(k.split(":")[1].split(".")[0] for k in candidate["mapping"])),
                            "added_station_ids": [SID]}
    raw = (json.dumps(candidate, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    with OUT.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({"station_ids": 242, "added": SID, "facility": FID,
                      "sha256": hashlib.sha256(raw).hexdigest(),
                      "production_mapping_approved": False}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
