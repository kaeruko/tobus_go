"""Measure 15/30/50/100m ground projection and connectivity on the pinned v1 artifact.

Diagnostic only. Does not change SNAP_M or authorize a wider production snap.
Inputs: network, its SHA, case JSON [{"id": "...", "start": [lat,lon], "end": [lat,lon]}].
Use public/reviewed coordinates, not user location or persisted Google Places content.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))

from display_walk_geometry import load_network, MAX_DISPLAY_METERS
from tokyo_osm_walk import inside, nearby_cells, project, routes, unpack_tile, _snap_identity


def candidates(network, point, radius):
    if not inside(network['bounds'], point):
        return []
    unique = {}
    for key in nearby_cells(point, radius):
        tile = network['tiles'].get(key)
        if tile is None:
            continue
        for seg in unpack_tile(tile)[0]:
            if seg.ground:
                a = project(point, seg)
                if a.offset <= radius:
                    unique[_snap_identity(a)] = a
    return sorted(unique.values(), key=lambda a: (a.offset, a.segment.u, a.segment.v))


def unique_nearest(rows):
    if not rows or (len(rows) > 1 and rows[1].offset - rows[0].offset <= .01):
        return None
    return rows[0]


def describe(anchor):
    return dict(offset_m=anchor.offset, foot=anchor.foot,
                nodes=[anchor.segment.u, anchor.segment.v],
                segment=[anchor.segment.a, anchor.segment.b],
                directions=anchor.segment.directions,
                ground=anchor.segment.ground)


def compare(network, cases):
    """Keep every projection/path for map review; connectivity is not access proof."""
    rows = []
    for case in cases:
        for radius in (15, 30, 50, 100):
            start = time.perf_counter()
            a, b = (candidates(network, tuple(case[k]), radius) for k in ('start', 'end'))
            sa, sb = unique_nearest(a), unique_nearest(b)
            path = routes(network, sa, {'end': sb}, MAX_DISPLAY_METERS) if sa and sb else {}
            rows.append(dict(id=case['id'], radius_m=radius,
                start_candidates=len(a), end_candidates=len(b),
                start_nearest_m=a[0].offset if a else None,
                end_nearest_m=b[0].offset if b else None,
                start_unique=sa is not None, end_unique=sb is not None,
                connected='end' in path, seconds=time.perf_counter()-start,
                start_projections=[describe(x) for x in a],
                end_projections=[describe(x) for x in b],
                path=path.get('end'), verified_access=False))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--network', type=Path, required=True)
    p.add_argument('--network-sha256', required=True)
    p.add_argument('--cases', type=Path, required=True)
    p.add_argument('--cases-sha256', required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('use a new output path')
    raw = args.cases.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.cases_sha256:
        raise ValueError('case input SHA mismatch')
    cases = json.loads(raw)
    network = load_network(args.network, args.network_sha256)
    rows = compare(network, cases)
    result = dict(network_sha256=args.network_sha256, cases_sha256=args.cases_sha256,
                  policy='diagnostic_only_not_verified_access', rows=rows)
    with args.output.open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2)


if __name__ == '__main__':
    main()
