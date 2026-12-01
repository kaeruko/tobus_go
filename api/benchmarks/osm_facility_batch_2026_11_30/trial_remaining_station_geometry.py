"""Replay saved walk segments against two explicit in-memory facility views.

Preserve the 424 catalog entries, all 242 mappings and all graph edges.
The Shinjuku view deliberately shares two entrances with the existing broad
catalog group for this diagnostic only. No output files or runtime promotion.
"""
from collections import Counter
import json

from check_remaining_station_anchors import (
    ROOT, FOLDER, GID, SIDS, NETWORK, NETWORK_SHA, load, require, load_network,
)
from display_walk_facilities import validate_manifest, validate_entrances
from display_walk_geometry import DisplayWalkGeometry

SHIN = "osm-relation-7929876"
EAST = "osm-relation-9268551"
ADDED = {SIDS[0]: SHIN, SIDS[1]: SHIN, SIDS[2]: EAST}
ENTRANCES = {SHIN: {2389061781: "6", 6307906006: "7"},
             EAST: {7600507529: "B4", 7600507530: "B3",
                    7600507531: "B2", 7600507532: "B1"}}


def build_trial():
    inventory = load("osm-facility-ground-review-2026-11-30/inventory-with-areas/inventory.json",
                     "e66ce562b3a10f8de93a1d3781530c201fa77790a4caa68dbe4ddeb1e5ae254e")
    plan = load("station-release-plan-2026-11-30.json",
                "c02506a146b7c84ab93a4a3f83e975f4ba0185de973dbbdf5ac72cd692da3508")
    candidate = load("station-facility-identity-candidate-2026-12-01-morishita.json",
                     "571b3328ae070d9ef927cea3a7eb74368da7e09922b90ef75b507729420d3fe5")
    old = candidate["mapping"]
    require(candidate["production_mapping_approved"] is False and len(old) == 242
            and not set(ADDED) & old.keys(), "unexpected identity base")
    network = load_network(NETWORK, NETWORK_SHA)
    manifest = network["facilities"]
    require(manifest == plan["manifest"], "network/plan mismatch")
    require(network["source"]["sha256"] == inventory["pbf_sha256"], "network/OSM mismatch")
    groups = {g["id"]: g for g in manifest["groups"]}
    require(len(groups) == 424 and not set(ENTRANCES) & groups.keys(), "unexpected catalog")
    nodes = {n["id"]: n for n in inventory["nodes"]}
    relations = {r["id"]: r for r in inventory["relations"]}
    trial_groups = []
    for gid, rid, code, station, name in (
        (SHIN, 7929876, "E27", 2389826024, "新宿（都営新宿線・大江戸線）"),
        (EAST, 9268551, "A15", 7791591074, "東日本橋（浅草線）"),
    ):
        rel = relations[rid]
        require(rel["tags"]["ref"] == code and rel["tags"]["public_transport"] == "stop_area",
                f"unexpected relation: {rid}")
        members = {m["ref"] for m in rel["members"] if m["type"] == "n"}
        require({station, *ENTRANCES[gid]} <= members, f"missing members: {rid}")
        require(nodes[station]["tags"]["railway"] == "station", f"invalid station node: {station}")
        def entry(nid):
            return dict(node=nid, point=nodes[nid]["point"],
                        evidence_url=f"https://www.openstreetmap.org/node/{nid}")
        for nid, number in ENTRANCES[gid].items():
            tags = nodes[nid]["tags"]
            require(tags["railway"] == "subway_entrance" and tags["ref"] == number,
                    f"entrance mismatch: {nid}")
            owners = {g["id"] for g in groups.values() if nid in {e["node"] for e in g["entrances"]}}
            require(owners == ({GID} if gid == SHIN else set()), f"unexpected owner: {nid}")
        trial_groups.append(dict(id=gid, name=name,
            osm_object=dict(type="relation", id=rid),
            evidence_url=f"https://www.openstreetmap.org/relation/{rid}",
            station_points=[entry(station)],
            entrances=[entry(nid) for nid in sorted(ENTRANCES[gid])],
            request_radius_m=groups[GID]["request_radius_m"] if gid == SHIN else 300))
    trial_manifest = dict(manifest, groups=manifest["groups"] + trial_groups)
    validate_manifest(network, trial_manifest)
    validate_entrances(network, dict(trial_manifest, facilities=[], groups=trial_groups))
    service = DisplayWalkGeometry(dict(network, facilities=trial_manifest))
    require(all(service.facilities.groups[k] == v for k, v in groups.items()),
            "existing group changed")
    mapping = dict(old, **ADDED)
    require(len(mapping) == 245 and all(mapping[k] == v for k, v in old.items()), "mapping changed")
    return network, service, old, mapping


def main():
    network, service, old, mapping = build_trial()
    report = FOLDER / "few-transfers-arrival-comparison-2026-12-01.jsonl"
    records = [json.loads(line) for line in report.read_text(encoding="utf-8").splitlines()]
    require(records[0]["mapping_sha256"] ==
            "45daab9e8f77bed7e2ba1731dc47a00a003b98a146a387b4e9c1397882e17d14",
            "unexpected report base")
    require(records[-1]["kind"] == "summary" and records[-1]["status"] == "pass",
            "incomplete report")
    selected = [r for r in records if r["kind"] == "response"
                and r["server"] == "after" and r["pref"] == "fewTransfers"]
    require(len(selected) == 10, "expected 10 recorded cases")
    total = before = after = 0
    targets = Counter()
    outcomes = []
    for case_index, row in enumerate(selected):
        for candidate_index, cand in enumerate(row["payload"]["candidates"]):
            for segment_index, seg in enumerate(cand["route_geometry"]):
                if seg["kind"] != "walk":
                    continue
                sids = [seg.get(f"{side}_station_id") for side in ("start", "end")]
                total += sum(sid is not None for sid in sids)
                before += sum(sid in old for sid in sids)
                after += sum(sid in mapping for sid in sids)
                if not any(sid in ADDED for sid in sids):
                    continue
                targets.update(sid for sid in sids if sid in ADDED)
                args = {f"{side}_facility_id": mapping[sid] for side, sid in
                        zip(("start", "end"), sids) if sid in mapping}
                start, end = seg["points"][0], seg["points"][-1]
                result = service.geometry(start, end, **args)
                status = result["status"]
                if status in {"available", "same_ground_node"}:
                    for side, access in zip(("start", "end"), result["endpoint_access"], strict=True):
                        gid = args.get(f"{side}_facility_id")
                        if gid is not None:
                            require(access["facility_id"] == gid, "wrong facility selected")
                            require(access["osm_node_id"] in
                                    {e["node"] for e in service.facilities.groups[gid]["entrances"]},
                                    "wrong entrance selected")
                outcomes.append(dict(case=case_index, candidate=candidate_index, segment=segment_index,
                                     station_ids=sids, args=args, status=status,
                                     endpoint_access=result.get("endpoint_access"),
                                     endpoint_offsets_m=result.get("endpoint_offsets_m"),
                                     point_count=len(result.get("points", []))))
    require((total, before, after) == (79, 65, 79), f"unexpected endpoint totals: {total}, {before}, {after}")
    require(targets == Counter({SIDS[0]: 6, SIDS[1]: 6, SIDS[2]: 2}),
            f"unexpected target counts: {targets}")
    print(json.dumps(dict(status="PASS", station_ids=245, mapped_before=before, mapped_trial=after,
                          target_occurrences=dict(targets), segments=len(outcomes),
                          geometry_statuses=dict(Counter(r["status"] for r in outcomes)),
                          outcomes=outcomes, production_mapping_approved=False),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
