"""Freeze the already tested local-only 245-ID / 426-group pair.

No runtime approval, production deployment, network download or overwrite.
The two shared Shinjuku entrance records are intentional trial views, not
a published catalog with unique entrance ownership.
"""
from collections import Counter
import hashlib
import json

from trial_remaining_station_geometry import build_trial, ADDED, ENTRANCES, SHIN, EAST
from check_remaining_station_anchors import FOLDER, GID, NETWORK_SHA, load, require
from display_walk_geometry import load_network, write_network

PARENT_SHA = "571b3328ae070d9ef927cea3a7eb74368da7e09922b90ef75b507729420d3fe5"
OUTPUT = FOLDER / "station-identity-245-local-2026-12-01"


def main():
    require(not OUTPUT.exists(), f"output already exists: {OUTPUT}")
    network, trial, old, mapping = build_trial()
    manifest = trial.network["facilities"]
    groups = manifest["groups"]
    counts = Counter(e["node"] for g in groups for e in g["entrances"])
    require(len(groups) == 426 and sum(counts.values()) == 1492 and len(counts) == 1490,
            "unexpected trial catalog size")
    require({nid: n for nid, n in counts.items() if n > 1} ==
            {nid: 2 for nid in ENTRANCES[SHIN]}, "unexpected shared entrance ownership")
    require(set(mapping.values()) <= {g["id"] for g in groups}, "mapping to absent group")
    candidate = load("station-facility-identity-candidate-2026-12-01-morishita.json", PARENT_SHA)
    require(candidate["mapping"] == old and candidate["production_mapping_approved"] is False,
            "unexpected candidate parent")
    rows = {r["station_id"]: r for r in candidate["rows"]}
    require(len(rows) == len(candidate["rows"]) == 334, "unexpected station row count")
    for sid, gid in ADDED.items():
        row = rows[sid]
        require(row["status"] != "candidate_unique", f"unexpected already mapped row: {sid}")
        row["status"] = "candidate_unique"
        row["manual_review"] = dict(
            kind="explicit_local_stop_area_view",
            facility_id=gid,
            stop_area_relation=int(gid.rsplit("-", 1)[1]),
            official_station_url=(
                "https://www.kotsu.metro.tokyo.jp/subway/stations/shinjuku.html"
                if gid == SHIN else
                "https://www.kotsu.metro.tokyo.jp/subway/stations/higashi-nihombashi.html"
            ),
            osm_entrance_refs={str(k): v for k, v in ENTRANCES[gid].items()},
            scope="local surface entrance view only; no indoor geometry inferred",
        )
    candidate["mapping"] = mapping
    candidate["parent_candidate_sha256"] = PARENT_SHA
    candidate["policy"]["manual_review"] += (
        " Three explicitly reviewed local trial station IDs for Shinjuku and Higashi-Nihombashi;"
        " no generic name or proximity fallback."
    )
    candidate["summary"] = dict(
        counts=dict(Counter(r["status"] for r in candidate["rows"])),
        unique_facilities_in_mapping=len(set(mapping.values())),
        operator_counts=dict(Counter(k.split(":")[1].split(".")[0] for k in mapping)),
        added_station_ids=sorted(ADDED),
    )
    require({r["station_id"] for r in candidate["rows"] if r["status"] == "candidate_unique"}
            == set(mapping), "candidate evidence mismatch")
    require(len(mapping) == 245 and set(mapping) - set(old) == set(ADDED)
            and all(mapping[k] == v for k, v in old.items()), "mapping changed")
    # A new exclusive directory guarantees the existing frozen artifacts cannot
    # be overwritten. On failure preserve the partial diagnostic files.
    OUTPUT.mkdir()
    network_path = OUTPUT / "network.json.gz"
    mapping_path = OUTPUT / "station-facility-identity-candidate.json"
    network_sha = write_network(network, network_path, facilities=manifest)
    restored = load_network(network_path, network_sha)
    require(restored["tiles"] == network["tiles"] and restored["source"] == network["source"]
            and restored["bounds"] == network["bounds"] and restored["facilities"] == manifest,
            "network roundtrip mismatch")
    candidate["trial_network_sha256"] = network_sha
    raw = (json.dumps(candidate, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    with mapping_path.open("xb") as stream:
        stream.write(raw)
    require(mapping_path.read_bytes() == raw and json.loads(raw) == candidate,
            "candidate roundtrip mismatch")
    print(json.dumps(dict(status="PASS", output=str(OUTPUT), station_ids=len(mapping),
                          facility_groups=len(groups), entrance_records=sum(counts.values()),
                          unique_entrance_nodes=len(counts), network_sha256=network_sha,
                          mapping_sha256=hashlib.sha256(raw).hexdigest(),
                          parent_network_sha256=NETWORK_SHA,
                          parent_mapping_sha256=PARENT_SHA,
                          production_mapping_approved=False),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
