"""Trace the closed walking components to the original, pinned OSM PBF.

Diagnostic only. No network edits, new connectors, changed access permissions,
or production retries. The original builder supplies the way/node predicates.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))

from display_walk_geometry import load_network
from benchmarks.osm_facility_batch_2026_11_30.diagnose_failures import (
    NETWORK_SHA, INPUTS, closed_reachable, investigate, projected_candidates,
)
from benchmarks.osm_facility_batch_2026_11_30.review_batch import HistoricalGeometryTrial
from tokyo_osm_build import way_profile, _blocked_node
from tokyo_osm_walk import cell, inside, snap, unpack_tile

PBF_SHA = '951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4'


def read_pinned(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f'input SHA mismatch: {path}')
    return json.loads(raw)


def components(service, failed):
    result = {}
    for row in failed:
        diagnosis = investigate(service, row)
        category = diagnosis['category']
        if category not in {'ordinary_component_closed', 'entrance_components_closed'}:
            continue
        reverse = diagnosis['reverse']
        point = tuple(row['end'] if reverse else row['start'])
        station = tuple(row['start'] if reverse else row['end'])
        ordinary = snap(service.network, point)
        resolved, _ = service._access(station, row['group'])
        if category == 'ordinary_component_closed':
            anchors = [(ordinary, reverse, 'ordinary')]
        else:
            anchors = [(a, not reverse, str(access['osm_node_id'])) for a, access in resolved]
        for anchor, traversal, side in anchors:
            ids = closed_reachable(service.network, anchor, traversal)
            if ids is None:
                raise ValueError('closed component no longer reproduced')
            key = (tuple(sorted(ids)), traversal)
            entry = result.setdefault(key, dict(nodes=sorted(ids), reverse=traversal, cases=[]))
            entry['cases'].append(dict(group=row['group'], name=row['name'], side=side,
                start=row['start'], end=row['end'], origin_kind=row['origin_kind'],
                anchor_edge=[anchor.segment.u, anchor.segment.v],
                ordinary_point=point,
                nearby_ground_candidates=[
                    dict(edge=[a.segment.u, a.segment.v], offset_m=a.offset)
                    for a in projected_candidates(service.network, point)
                ]))
    return list(result.values())


def extract_pbf(path, component_nodes):
    import osmium

    links, ways, node_ids = [], {}, set(component_nodes)
    for way in osmium.FileProcessor(str(path), osmium.osm.WAY).with_filter(
            osmium.filter.KeyFilter('highway')):
        refs = [n.ref for n in way.nodes]
        if not component_nodes.intersection(refs):
            continue
        ways[way.id] = dict(id=way.id, tags=dict(way.tags))
        for a, b in zip(refs, refs[1:]):
            if a in component_nodes or b in component_nodes:
                links.append(dict(way=way.id, a=a, b=b))
                node_ids.update((a, b))
    nodes = {}
    for node in osmium.FileProcessor(str(path), osmium.osm.NODE):
        if node.id in node_ids:
            if not node.location.valid():
                raise ValueError(f'invalid location: {node.id}')
            nodes[node.id] = dict(id=node.id, point=[node.location.lat, node.location.lon],
                                  tags=dict(node.tags))
    if set(nodes) != node_ids:
        raise ValueError(f'missing PBF nodes: {sorted(node_ids - nodes.keys())[:20]}')
    restrictions = []
    blocked_nodes, blocked_ways = set(), set()
    for rel in osmium.FileProcessor(str(path), osmium.osm.RELATION).with_filter(
            osmium.filter.KeyFilter('restriction:foot', 'restriction:foot:conditional')):
        via = [(m.type, m.ref) for m in rel.members if m.role == 'via']
        relevant = [(kind, ident) for kind, ident in via
                    if (kind == 'n' and ident in node_ids) or (kind == 'w' and ident in ways)]
        if relevant:
            restrictions.append(dict(id=rel.id, tags=dict(rel.tags), via=via))
            blocked_nodes.update(i for k, i in relevant if k == 'n')
            blocked_ways.update(i for k, i in relevant if k == 'w')
    return links, ways, nodes, restrictions, blocked_nodes, blocked_ways


def explain_pair(net, link, ways, nodes, blocked_nodes, blocked_ways):
    a, b, wid = link['a'], link['b'], link['way']
    way = ways[wid]
    aa, bb = nodes[a], nodes[b]
    reasons = []
    profile = way_profile(way['tags'])
    if profile is None:
        reasons.append('way_profile_excluded')
    if wid in blocked_ways:
        reasons.append('foot_restriction_via_way')
    for node in (aa, bb):
        if not inside(net['bounds'], node['point']):
            reasons.append(f'outside_bounds:{node["id"]}')
        if _blocked_node(node['tags']):
            reasons.append(f'node_access_excluded:{node["id"]}')
        if node['id'] in blocked_nodes:
            reasons.append(f'foot_restriction_via_node:{node["id"]}')
    if a == b or aa['point'] == bb['point']:
        reasons.append('degenerate_segment')
    u, v = sorted((a, b))
    matches = {}
    for node in (aa, bb):
        payload = net['tiles'].get(cell(node['point']))
        if payload is None:
            continue
        for s in unpack_tile(payload)[0]:
            if (s.u, s.v) == (u, v):
                matches[(s.directions, s.ground)] = dict(directions=s.directions, ground=s.ground)
    expected = None
    if profile is not None and not reasons:
        direction, ground = profile
        if a > b:
            direction = ((direction & 1) << 1) | ((direction & 2) >> 1)
        expected = dict(directions=direction, ground=ground)
    if expected is not None and not any(
        m['directions'] & expected['directions'] == expected['directions']
        and (not expected['ground'] or m['ground']) for m in matches.values()
    ):
        verdict = 'eligible_source_link_missing_or_direction_mismatch'
    elif reasons:
        verdict = 'excluded_source_link'
    else:
        verdict = 'included_source_link'
    return dict(**link, verdict=verdict, reasons=reasons,
                expected_profile=expected, graph_profiles=list(matches.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('network', 'review', 'pbf', 'output'):
        parser.add_argument('--' + arg, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('use new output')
    with args.pbf.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != PBF_SHA:
            raise ValueError('PBF SHA mismatch')
    net = load_network(args.network, NETWORK_SHA)
    if net['source']['sha256'] != PBF_SHA:
        raise ValueError('network/PBF mismatch')
    failed = [r for name, digest in INPUTS.items()
              for r in read_pinned(args.review / name, digest)
              if r['existing_pedestrian']['status'] != 'available']
    groups = components(HistoricalGeometryTrial(net), failed)
    all_nodes = {n for c in groups for n in c['nodes']}
    if not all_nodes:
        raise ValueError('no closed components to audit')
    print(f'closed sets: {len(groups)}, unique nodes: {len(all_nodes)}', flush=True)
    links, ways, nodes, restrictions, blocked_nodes, blocked_ways = extract_pbf(args.pbf, all_nodes)
    evidence = [explain_pair(net, l, ways, nodes, blocked_nodes, blocked_ways) for l in links]
    for group in groups:
        ids = set(group['nodes'])
        boundary = [i for i, l in enumerate(evidence) if (l['a'] in ids) != (l['b'] in ids)]
        group['boundary_link_indices'] = boundary
        group['boundary_verdicts'] = dict(Counter(evidence[i]['verdict'] for i in boundary))
    summary = dict(closed_sets=len(groups), unique_nodes=len(all_nodes), source_ways=len(ways),
                   source_links=len(evidence), verdicts=dict(Counter(l['verdict'] for l in evidence)),
                   production_changed=False)
    with args.output.open('x', encoding='utf8') as f:
        json.dump(dict(summary=summary, pbf_sha256=PBF_SHA, network_sha256=NETWORK_SHA,
                       components=groups, links=evidence, ways=list(ways.values()),
                       nodes=list(nodes.values()), restrictions=restrictions),
                  f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
