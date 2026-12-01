"""Replay actual saved trial routes against the expanded identity map.

No AWS, no file writes, no route search changes. Exercise the current Python
identity loader and exact station endpoint projection on recorded HTTP data.
"""
import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / ".automation"
OLD = FOLDER / "station-facility-identity-candidate-2026-12-01.json"
NEW = FOLDER / "station-facility-identity-candidate-2026-12-01-multiref.json"
MORISHITA = FOLDER / "station-facility-identity-candidate-2026-12-01-morishita.json"
REPORT = FOLDER / "few-transfers-arrival-comparison-2026-12-01.jsonl"
OLD_SHA = "45daab9e8f77bed7e2ba1731dc47a00a003b98a146a387b4e9c1397882e17d14"
NEW_SHA = "be37026a56e4c187c437e54b20b8b5b52451f9646e3f301758f0699d76853752"
MORISHITA_SHA = "571b3328ae070d9ef927cea3a7eb74368da7e09922b90ef75b507729420d3fe5"
MORISHITA_SID = "odpt.Station:Toei.Shinjuku.Morishita"
MORISHITA_FID = "osm-relation-8267434"


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--morishita", action="store_true",
                        help="validate the 242-ID candidate against the 241-ID parent")
    args = parser.parse_args()
    require("OSM_STATION_IDENTITY_CANDIDATE" not in os.environ, "unexpected host trial setting")
    require(hashlib.sha256(OLD.read_bytes()).hexdigest() == OLD_SHA, "old mapping SHA mismatch")
    require(hashlib.sha256(NEW.read_bytes()).hexdigest() == NEW_SHA, "expanded mapping SHA mismatch")
    candidate_path = NEW
    if args.morishita:
        require(hashlib.sha256(MORISHITA.read_bytes()).hexdigest() == MORISHITA_SHA,
                "Morishita mapping SHA mismatch")
        candidate_path = MORISHITA
    os.environ["OSM_STATION_IDENTITY_CANDIDATE"] = str(candidate_path)
    sys.path.insert(0, str(ROOT / "api"))
    from tokyo_route_geometry import _load_station_identity_candidate, station_display_fields
    old = _load_station_identity_candidate(OLD)
    parent = _load_station_identity_candidate(NEW)
    require(len(old) == 206 and len(parent) == 241, "mapping size mismatch")
    require(all(parent.get(k) == v for k, v in old.items()), "old station identity changed")
    require(len(set(parent) - set(old)) == 35, "new station count mismatch")
    new = parent
    if args.morishita:
        new = _load_station_identity_candidate(MORISHITA)
        require(len(new) == 242, "Morishita mapping size mismatch")
        require(all(new.get(k) == v for k, v in parent.items()), "241-ID parent mapping changed")
        require(set(new) - set(parent) == {MORISHITA_SID}, "unexpected added station ID")
        require(new[MORISHITA_SID] == MORISHITA_FID, "Morishita facility mismatch")
    added = set(new) - set(old)
    require(len(added) == (36 if args.morishita else 35), "new station count mismatch")
    records = [json.loads(line) for line in REPORT.read_text(encoding="utf-8").splitlines()]
    require(records[0]["mapping_sha256"] == OLD_SHA, "report mapping mismatch")
    require(records[-1]["kind"] == "summary" and records[-1]["status"] == "pass",
            "previous comparison did not complete")
    selected = [r for r in records if r["kind"] == "response"
                and r["server"] == "after" and r["pref"] == "fewTransfers"]
    require(len(selected) == 10, "expected ten recorded improved-route responses")
    before = after = total = parent_mapped = 0
    parent_improved = Counter()
    improved = Counter()
    unresolved = Counter()
    for row in selected:
        for cand in row["payload"]["candidates"]:
            for seg in cand["route_geometry"]:
                if seg["kind"] != "walk":
                    continue
                for side in ("start", "end"):
                    sid = seg.get(side + "_station_id")
                    original = seg.get(side + "_facility_id")
                    if sid is None:
                        require(original is None, "facility without station ID")
                        continue
                    require(original == old.get(sid), f"recorded mapping mismatch: {sid}")
                    fields = station_display_fields(("phys", sid), side)
                    require(fields.get(side + "_station_id") == sid, f"station ID changed: {sid}")
                    actual = fields.get(side + "_facility_id")
                    require(actual == new.get(sid), f"expanded runtime mapping mismatch: {sid}")
                    total += 1
                    before += original is not None
                    after += actual is not None
                    parent_mapped += sid in parent
                    if sid not in parent and actual is not None:
                        parent_improved[sid] += 1
                    if original is None and actual is not None:
                        require(sid in added, f"unexpected new match: {sid}")
                        improved[sid] += 1
                    if actual is None:
                        unresolved[sid] += 1
    summary = records[-1]
    require(before == summary["mapped_station_endpoints"]
            and total - before == summary["unmapped_station_endpoints"], "baseline totals mismatch")
    if args.morishita:
        require((total, before, parent_mapped, after) == (79, 43, 63, 65),
                f"unexpected endpoint totals: {total=}, {before=}, {parent_mapped=}, {after=}")
        require(parent_improved == Counter({MORISHITA_SID: 2}),
                f"unexpected parent-to-Morishita matches: {parent_improved}")
    print(json.dumps({"status": "PASS", "station_ids_before": len(old),
                      "station_ids_after": len(new), "recorded_cases": len(selected),
                      "station_endpoint_occurrences": total, "mapped_before": before,
                      "mapped_after": after, "newly_mapped_occurrences": after - before,
                      **({"mapped_241": parent_mapped,
                          "newly_mapped_vs_241": dict(parent_improved)} if args.morishita else {}),
                      "still_unmapped": total - after,
                      "newly_mapped_station_ids": dict(improved),
                      "unresolved_station_ids": dict(unresolved)},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
