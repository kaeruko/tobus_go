"""Diagnostic only: classify the remaining failed explicit facility display ODs.

Read the reviewed artifact and comparison results, all pinned by SHA-256.
Do not modify the production snap radius, distance limit, graph or catalog.
The 5 km / 1000-node bounds are investigative, not new routing policies.
"""
import argparse
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))

from display_walk_geometry import MAX_DISPLAY_METERS, load_network
from benchmarks.osm_facility_batch_2026_11_30.review_batch import HistoricalGeometryTrial
from tokyo_osm_walk import SNAP_M, _snap_identity, cell, nearby_cells, project, routes, snap, unpack_tile

NETWORK_SHA = 'faed6039f01912e7a91be5f38f4c27b48abbc56886d139eb81a5696c1114e66e'
INPUTS = {
    'bus-comparison.json': 'a3c5019da36b01e5a0a2f1687d52c381c2f76ae4c9a563606f0195a54aad3963',
    'road-probe-comparison.json': '25da778b76c5fccccf54d92b007bb6615347e5e8185ff8d04eeed6149d83175d',
}
DIAGNOSTIC_METERS = 5000
COMPONENT_NODE_LIMIT = 1000


def closed_reachable(network, anchor, reverse, limit=COMPONENT_NODE_LIMIT):
    """Return all directionally reachable node IDs if traversal closes within limit."""
    starts = [(node, pos) for node, pos, _ in anchor.ends(reverse)]
    seen = {node for node, _ in starts}
    pending = deque(starts)
    bit = 2 if reverse else 1
    while pending:
        node, position = pending.popleft()
        adjacent = unpack_tile(network['tiles'][cell(position)])[1][node]
        for neighbor, pos, _, directions in adjacent:
            if directions & bit and neighbor not in seen:
                seen.add(neighbor)
                if len(seen) > limit:
                    return None
                pending.append((neighbor, pos))
    return seen


def projected_candidates(network, point):
    """Enumerate the existing strict-radius candidates, not a replacement snap."""
    best = {}
    for key in nearby_cells(point, SNAP_M):
        payload = network['tiles'].get(key)
        if payload is None:
            continue
        for seg in unpack_tile(payload)[0]:
            if seg.ground:
                anchor = project(point, seg)
                if anchor.offset <= SNAP_M:
                    best[_snap_identity(anchor)] = anchor
    return sorted(best.values(), key=lambda a: (a.offset, a.segment.u, a.segment.v))


def investigate(service, row):
    reverse = bool(row.get('start_facility_id'))
    gid = row.get('start_facility_id') if reverse else row.get('end_facility_id')
    if not gid or gid != row['group']:
        raise ValueError('unexpected explicit facility identity')
    options = {('start_facility_id' if reverse else 'end_facility_id'): gid}
    if service.geometry(row['start'], row['end'], **options) != row['existing_pedestrian']:
        raise ValueError(f'saved response mismatch: {gid}')
    point = tuple(row['end'] if reverse else row['start'])
    station = tuple(row['start'] if reverse else row['end'])
    network = service.network
    ordinary = snap(network, point)
    resolved, facility = service._access(station, gid)
    if ordinary is None or facility != gid or not resolved:
        raise ValueError(f'unexpected endpoint resolution: {gid}')
    targets = {access['osm_node_id']: anchor for anchor, access in resolved}
    found = routes(network, ordinary, targets, DIAGNOSTIC_METERS, reverse=reverse)
    shortest = min((distance for distance, _ in found.values()), default=None)
    record = dict(group=gid, name=row['name'], origin_kind=row['origin_kind'],
                  start=row['start'], end=row['end'], reverse=reverse,
                  ordinary_offset_m=ordinary.offset, shortest_m=shortest,
                  entrance_count=len(targets))
    if shortest is not None:
        if shortest <= MAX_DISPLAY_METERS:
            same_foot = [node for node, anchor in targets.items()
                         if node in found and anchor.foot == ordinary.foot]
            if not same_foot:
                raise ValueError(f'within-limit failure requires separate geometry review: {gid}')
            record.update(category='same_projected_entrance', shared_entrances=same_foot)
        else:
            record.update(category='beyond_display_limit')
        return record

    ordinary_nodes = closed_reachable(network, ordinary, reverse)
    entrance_nodes = set(targets)
    if ordinary_nodes is not None:
        if ordinary_nodes & entrance_nodes:
            raise ValueError(f'closed component contains a target: {gid}')
        alternatives = []
        for candidate in projected_candidates(network, point):
            paths = routes(network, candidate, targets, MAX_DISPLAY_METERS, reverse=reverse)
            if paths:
                alternatives.append(dict(
                    offset_m=candidate.offset,
                    edge=[candidate.segment.u, candidate.segment.v],
                    shortest_m=min(distance for distance, _ in paths.values()),
                ))
        record.update(category='ordinary_component_closed', component_nodes=len(ordinary_nodes),
                      alternate_strict_candidates=alternatives)
        return record

    source_ids = {node for node, _, _ in ordinary.ends(reverse)}
    other_components = [closed_reachable(network, a, not reverse) for a in targets.values()]
    if any(nodes is not None and nodes & source_ids for nodes in other_components):
        # A closed but long path may exist beyond the distance diagnostic bound.
        record.update(category='unresolved_within_bounds')
    elif all(nodes is not None for nodes in other_components):
        record.update(category='entrance_components_closed',
                      component_nodes=[len(nodes) for nodes in other_components])
    else:
        record.update(category='unresolved_within_bounds')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--network', type=Path, required=True)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('use a new output file')
    failed = []
    for name, digest in INPUTS.items():
        raw = (args.review / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'review checksum mismatch: {name}')
        failed.extend(row for row in json.loads(raw)
                      if row['existing_pedestrian']['status'] != 'available')
    service = HistoricalGeometryTrial(load_network(args.network, NETWORK_SHA))
    results = [investigate(service, row) for row in failed]
    report = dict(cases=len(results), categories=dict(Counter(r['category'] for r in results)),
                  with_alternate_strict_candidate=sum(bool(r.get('alternate_strict_candidates'))
                                                      for r in results),
                  diagnostic_m=DIAGNOSTIC_METERS, component_node_limit=COMPONENT_NODE_LIMIT,
                  production_changed=False, rows=results)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({k: v for k, v in report.items() if k != 'rows'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
