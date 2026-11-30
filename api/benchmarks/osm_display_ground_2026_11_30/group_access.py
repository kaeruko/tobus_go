"""Diagnostic outdoor-only access for an explicitly selected OSM station group.

--inventory/--inventory-sha256 --coverage/--coverage-sha256
--network/--network-sha256 --group ID --bus-prefix PREFIX --output NEW.json.
Never maps a coordinate to the group, creates a facility polygon, or connects
the outdoor segment to an unverified indoor destination. Not a production route.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from display_walk_facilities import entrance_anchor
from display_walk_geometry import DisplayWalkGeometry, load_network, MAX_DISPLAY_METERS
from tokyo_osm_walk import snap, routes


def read(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('input SHA mismatch: ' + str(path))
    return json.loads(raw)


def line(path, start, end):
    if start.foot not in path or end.foot not in path:
        return None
    first = path.index(start.foot)
    last = len(path) - 1 - path[::-1].index(end.foot)
    result = path[first:last + 1]
    return result if len(result) >= 2 and start.foot != end.foot else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('inventory', 'coverage', 'network'):
        p.add_argument('--' + name, type=Path, required=True)
        p.add_argument('--' + name + '-sha256', required=True)
    p.add_argument('--group', type=int, required=True)
    p.add_argument('--bus-prefix', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('use a new output')
    data = read(a.inventory, a.inventory_sha256)
    coverage = read(a.coverage, a.coverage_sha256)
    net = load_network(a.network, a.network_sha256)
    if data['pbf_sha256'] != net['source']['sha256']:
        raise ValueError('inventory/network source mismatch')
    relations = {r['id']: r for r in data['relations']}
    group = relations[a.group]
    if group['tags'].get('public_transport') != 'stop_area_group':
        raise ValueError('explicit station group required')
    children, unresolved, pending = {}, [], [a.group]
    seen = set()
    while pending:
        rid = pending.pop()
        if rid in seen:
            continue
        seen.add(rid)
        relation = relations.get(rid)
        if relation is None:
            unresolved.append(rid)
        elif relation['tags'].get('public_transport') == 'stop_area':
            children[rid] = relation
        elif relation['tags'].get('public_transport') == 'stop_area_group':
            pending.extend(m['ref'] for m in relation['members'] if m['type'] == 'r')
    entries = {e['id']: e for e in data['entrances']}
    membership, restricted = {}, set()
    for rid, r in children.items():
        for m in r['members']:
            if m['type'] != 'n' or m['ref'] not in entries:
                continue
            membership.setdefault(m['ref'], []).append(rid)
            if m['role'] in {'entry_only', 'exit_only'}:
                restricted.add(m['ref'])
    eligible, rejected = {}, []
    for nid in sorted(membership):
        e = entries[nid]
        reason = None
        if not e['ground_node_present']:
            reason = 'absent_from_ground_network'
        elif e['tags'].get('railway') not in {'subway_entrance', 'train_station_entrance'}:
            reason = 'not_explicit_railway_entrance'
        elif nid in restricted or e['tags'].get('entrance') in {'entrance', 'exit'}:
            reason = 'direction_limited_not_authorized'
        if reason:
            rejected.append(dict(node=nid, reason=reason, stop_areas=membership[nid]))
        else:
            eligible[nid] = entrance_anchor(net, dict(node=nid, point=e['point']))
    if not eligible:
        raise ValueError('no explicitly related ground entrances')
    buses = [r for r in coverage['points'] if r['id'].startswith(a.bus_prefix)]
    if not buses:
        raise ValueError('no diagnostic bus endpoints')
    ground = DisplayWalkGeometry(net).ground_network
    results = []
    for bus in buses:
        anchor = snap(net, tuple(bus['point']))
        for direction in ('to_group', 'from_group'):
            best = None
            if anchor is not None:
                if direction == 'to_group':
                    options = [(nid, distance, points, anchor, eligible[nid]) for nid, (distance, points)
                               in routes(ground, anchor, eligible, MAX_DISPLAY_METERS).items()]
                else:
                    options = [(nid, found['bus'][0], found['bus'][1], entrance, anchor)
                               for nid, entrance in eligible.items()
                               if 'bus' in (found := routes(ground, entrance, {'bus': anchor}, MAX_DISPLAY_METERS))]
                for nid, distance, points, start, end in options:
                    outdoor = line(points, start, end)
                    if outdoor is None:
                        continue
                    score = (distance - anchor.offset, nid)
                    if best is None or score < best[0]:
                        best = (score, outdoor, nid)
            row = dict(bus=bus['id'], direction=direction, product_route=False,
                       status='outdoor_segment_available' if best else 'no_verified_outdoor_segment')
            if best:
                row.update(entrance_node=best[2], points=best[1],
                           outdoor_m=best[0][0], bus_projection_offset_m=anchor.offset,
                           entrance_tags=entries[best[2]]['tags'],
                           entrance_stop_areas=membership[best[2]])
            results.append(row)
    output = dict(policy='explicit_group_diagnostic_only_no_indoor_or_point_assignment',
        group=group, source_sha256=data['pbf_sha256'], inventory_sha256=a.inventory_sha256,
        network_sha256=a.network_sha256, coverage_sha256=a.coverage_sha256,
        eligible_entrances=[dict(node=n, point=entries[n]['point'], tags=entries[n]['tags'],
            stop_areas=membership[n]) for n in eligible], rejected=rejected,
        unresolved_child_relations=unresolved, rows=results,
        summary=dict(available=sum(r['status']=='outdoor_segment_available' for r in results), total=len(results)))
    a.output.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(dict(summary=output['summary'], eligible=len(eligible), unresolved=unresolved)))


if __name__ == '__main__':
    main()
