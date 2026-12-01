"""Verify the exact frozen local pair and runtime station projection.

Read-only; no Docker or AWS changes. The station loader is configured before
import and the actual network is independently checksum-validated.
"""
import hashlib
import json
import os
from collections import Counter

from check_remaining_station_anchors import FOLDER, require, load
from trial_remaining_station_geometry import ADDED, ENTRANCES
from display_walk_geometry import load_network

OUTPUT = FOLDER / "station-identity-245-local-2026-12-01"
MAPPING = OUTPUT / "station-facility-identity-candidate.json"
NETWORK = OUTPUT / "network.json.gz"
MAPPING_SHA = "917bf3d93c453f1d5d7c5ae072ffb1dc801c91628c13c658c3bd1dcb4c67c384"
NETWORK_SHA = "8cdeb7c65e88879b5e635167b67d710f94b2438fc5b7df199227d65f37dbea99"
PARENT_SHA = "571b3328ae070d9ef927cea3a7eb74368da7e09922b90ef75b507729420d3fe5"


def main():
    for key in ("OSM_STATION_IDENTITY_CANDIDATE", "OSM_DISPLAY_NETWORK_PATH",
                "OSM_DISPLAY_NETWORK_SHA256"):
        require(key not in os.environ, f"unexpected host trial setting: {key}")
    candidate = load(str(MAPPING.relative_to(FOLDER)), MAPPING_SHA)
    parent = load("station-facility-identity-candidate-2026-12-01-morishita.json", PARENT_SHA)
    old, new = parent["mapping"], candidate["mapping"]
    require(candidate["trial_network_sha256"] == NETWORK_SHA
            and candidate["parent_candidate_sha256"] == PARENT_SHA
            and candidate["production_mapping_approved"] is False, "candidate provenance mismatch")
    require(len(old) == 242 and len(new) == 245 and dict(old, **ADDED) == new, "mapping changed")
    network = load_network(NETWORK, NETWORK_SHA)
    groups = {g["id"]: g for g in network["facilities"]["groups"]}
    require(len(groups) == 426 and set(new.values()) <= groups.keys(), "catalog mismatch")
    for gid, expected in ENTRANCES.items():
        require({e["node"] for e in groups[gid]["entrances"]} == expected.keys(), f"entrance mismatch: {gid}")
    os.environ["OSM_DISPLAY_NETWORK_PATH"] = str(NETWORK)
    os.environ["OSM_DISPLAY_NETWORK_SHA256"] = NETWORK_SHA
    os.environ["OSM_STATION_IDENTITY_CANDIDATE"] = str(MAPPING)
    from tokyo_route_geometry import station_display_fields, station_identity_trial_enabled
    require(station_identity_trial_enabled(), "identity trial disabled")
    for row in candidate["rows"]:
        sid = row["station_id"]
        for side in ("start", "end"):
            expected = {f"{side}_station_id": sid}
            if sid in new:
                expected[f"{side}_facility_id"] = new[sid]
            require(station_display_fields(("phys", sid), side) == expected,
                    f"runtime projection mismatch: {sid}/{side}")
    report = FOLDER / "few-transfers-arrival-comparison-2026-12-01.jsonl"
    records = [json.loads(line) for line in report.read_text(encoding="utf-8").splitlines()]
    require(records[0]["mapping_sha256"] ==
            "45daab9e8f77bed7e2ba1731dc47a00a003b98a146a387b4e9c1397882e17d14",
            "unexpected report base")
    require(records[-1]["kind"] == "summary" and records[-1]["status"] == "pass", "incomplete report")
    selected = [r for r in records if r["kind"] == "response"
                and r["server"] == "after" and r["pref"] == "fewTransfers"]
    require(len(selected) == 10, "expected ten recorded cases")
    occurrences = Counter()
    before = after = total = 0
    for row in selected:
        for cand in row["payload"]["candidates"]:
            for seg in cand["route_geometry"]:
                if seg["kind"] != "walk":
                    continue
                for side in ("start", "end"):
                    sid = seg.get(f"{side}_station_id")
                    if sid is None:
                        require(f"{side}_facility_id" not in seg, "facility without station")
                        continue
                    total += 1
                    before += sid in old
                    fields = station_display_fields(("phys", sid), side)
                    after += f"{side}_facility_id" in fields
                    if sid not in old and sid in new:
                        occurrences[sid] += 1
    require((total, before, after) == (79, 65, 79), f"endpoint totals mismatch: {total}, {before}, {after}")
    require(occurrences == Counter({sid: (2 if gid == "osm-relation-9268551" else 6)
                                    for sid, gid in ADDED.items()}), "new occurrence mismatch")
    print(json.dumps(dict(status="PASS", station_ids=len(new), audited_station_ids=len(candidate["rows"]),
                          facility_groups=len(groups), endpoint_occurrences=total, mapped_before=before,
                          mapped_after=after, new_occurrences=dict(occurrences),
                          production_mapping_approved=False), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
