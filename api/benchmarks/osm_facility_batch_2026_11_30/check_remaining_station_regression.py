"""Local regression and exact ground-neighbor probes; no writes or AWS.

Existing cases are compared strictly against the unmodified network in the
same process (not a cross-platform floating-point comparison). The synthetic
probes are not substitutes for real door-to-station journeys.
"""
from collections import Counter
import json

from trial_remaining_station_geometry import build_trial, ENTRANCES
from check_remaining_station_anchors import FOLDER, require
from display_walk_geometry import DisplayWalkGeometry
from tokyo_osm_walk import cell, unpack_tile


def main():
    network, trial, old, mapping = build_trial()
    baseline = DisplayWalkGeometry(network)
    saved = json.loads((FOLDER / "osm-facility-batch-2026-11-30/docker-validation-1/http-expectations.json").read_text(encoding="utf-8"))
    require(len(saved["cases"]) == 66, "expected 66 frozen cases")
    require(saved["catalog"]["groups"] == baseline.facilities.group_catalog(),
            "baseline catalog mismatch")
    for i, row in enumerate(saved["cases"]):
        args = {k: row[k] for k in ("start_facility_id", "end_facility_id") if k in row}
        before = baseline.geometry(row["start"], row["end"], **args)
        after = trial.geometry(row["start"], row["end"], **args)
        require(before == after, f"existing geometry changed: case {i}")
    probes = []
    for gid, allowed in ENTRANCES.items():
        group = trial.facilities.groups[gid]
        station = group["station_points"][0]["point"]
        for entry in group["entrances"]:
            nid, point = entry["node"], tuple(entry["point"])
            payload = network["tiles"][cell(point)]
            segments = unpack_tile(payload)[0]
            neighbors = set()
            for seg in segments:
                if not seg.ground:
                    continue
                if seg.u == nid and seg.a == point and seg.b != point:
                    neighbors.add(seg.b)
                if seg.v == nid and seg.b == point and seg.a != point:
                    neighbors.add(seg.a)
            require(neighbors, f"no ground neighbor: {nid}")
            # Probe every exact directly adjacent ground coordinate, in both
            # directions. No substitute coordinates after a failed request.
            for neighbor in sorted(neighbors):
                for reverse in (False, True):
                    args = {"start_facility_id" if reverse else "end_facility_id": gid}
                    start, end = (station, neighbor) if reverse else (neighbor, station)
                    result = trial.geometry(start, end, **args)
                    if result["status"] in {"available", "same_ground_node"}:
                        access = result["endpoint_access"][0 if reverse else 1]
                        require(access["facility_id"] == gid and access["osm_node_id"] in allowed,
                                f"wrong entrance: {gid}")
                    probes.append(dict(group=gid, source_entrance=nid, ordinary_point=neighbor,
                                       reverse=reverse, status=result["status"],
                                       endpoint_access=result.get("endpoint_access")))
    print(json.dumps(dict(status="PASS", existing_geometry_exact=66,
                          station_ids=len(mapping), probe_count=len(probes),
                          probe_statuses=dict(Counter(p["status"] for p in probes)),
                          probes=probes, production_mapping_approved=False),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
