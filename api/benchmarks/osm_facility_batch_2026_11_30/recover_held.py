"""Audit unnamed station buildings using frozen OSM evidence, not proximity naming.

No catalog publication: a named entrance, direct relation or shared station
identity corroborates a footprint; a footprint alone remains review-only.
Existing facility IDs, station points and entrances are never modified here.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

INPUTS = {
    'manifest': '143c4e0734519f5c714a02f06b8eb3ff2835246e756ccf4f2bb79d1fe5ef1979',
    'inventory': 'e66ce562b3a10f8de93a1d3781530c201fa77790a4caa68dbe4ddeb1e5ae254e',
    'supplement': '64e69591ff9a6bf022f7fcfa74f08427b778257dacc4d7103963306d5536ec84',
    'audit': '35088d3d8d82805f53d314705daec02991b6ce2b8ad7d0623ed6d3e15123564e',
    'bus': 'a3c5019da36b01e5a0a2f1687d52c381c2f76ae4c9a563606f0195a54aad3963',
    'road': '25da778b76c5fccccf54d92b007bb6615347e5e8185ff8d04eeed6149d83175d',
}


def name(tags):
    return next((tags[k].strip() for k in ('name:ja', 'name', 'name:en', 'name:ja-Hira', 'name:ja_rm')
                 if isinstance(tags.get(k), str) and tags[k].strip()), None)


def station(row):
    t = row['tags']
    return (t.get('railway') in {'station', 'halt'} or t.get('amenity') == 'bus_station') and name(t)


def e7(point):
    out = tuple(round(x * 10**7) for x in point)
    if len(out) != 2 or tuple(x / 10**7 for x in out) != tuple(point):
        raise ValueError(f'coordinate is not an exact E7 point: {point}')
    return out


def cross(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def on(a, b, p):
    return cross(a, b, p) == 0 and all(min(x, y) <= z <= max(x, y) for x, y, z in zip(a, b, p))


def intersects(a, b, c, d):
    if on(a, b, c) or on(a, b, d) or on(c, d, a) or on(c, d, b):
        return True
    return cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0


def ring(points):
    r = [e7(p) for p in points]
    if len(r) < 4 or r[0] != r[-1] or len(set(r[:-1])) != len(r) - 1:
        return None
    if not sum(cross(r[0], a, b) for a, b in zip(r, r[1:])):
        return None
    edges = list(zip(r, r[1:]))
    for i, (a, b) in enumerate(edges):
        for j in range(i + 2, len(edges)):
            if i == 0 and j == len(edges) - 1:
                continue
            if intersects(a, b, *edges[j]):
                return None
    return r


def strict_contains(r, point):
    p = e7(point)
    inside = False
    for a, b in zip(r, r[1:]):
        if on(a, b, p):
            return False
        if (a[0] > p[0]) != (b[0] > p[0]):
            if (cross(a, b, p) < 0) == (b[0] > a[0]):
                inside = not inside
    return inside


def unique_identity(rows):
    if not rows:
        return None
    names = {name(r['tags']) for r in rows}
    if len(names) != 1 or None in names:
        return None
    if len(rows) > 1:
        ids = {r['tags'].get('wikidata') for r in rows}
        if len(ids) != 1 or None in ids:
            return None
    return next(iter(names))


def entrance_names_station(label, station_name):
    if not label:
        return False
    prefix = station_name if station_name.endswith('駅') else station_name + '駅'
    return label == prefix or any(label.startswith(prefix + s) for s in (' ', '　', '(', '（'))


def audit_held(manifest, inventory, supplement, audit, bus, road):
    if not manifest['osm_source_sha256'] == inventory['pbf_sha256'] == supplement['pbf_sha256']:
        raise ValueError('source mismatch')
    nodes = {r['id']: r for r in inventory['nodes']}
    stations = [r for r in nodes.values() if station(r)]
    entries = {r['id']: r for r in inventory['entrances']}
    ways = {r['id']: r for r in inventory['ways']}
    relations = {r['id']: r for r in inventory['relations'] + supplement['relations']}
    members = defaultdict(list)
    for r in relations.values():
        for m in r['members']:
            members[m['type'], m['ref']].append(r)
    records = {r['catalog_id']: r for r in audit if r['status'] == 'adopted'}
    if set(records) != {g['id'] for g in manifest['groups']}:
        raise ValueError('catalog mismatch')
    saved = defaultdict(list)
    for r in bus + road:
        saved[r['group']].append(r['existing_pedestrian']['status'])
    results = []
    for g in manifest['groups']:
        rec = records[g['id']]
        if rec['category'] != 'transport_boundary' or name(rec['tags']):
            continue
        if any(n['node'] in nodes and station(nodes[n['node']]) for n in g['station_points']):
            continue
        if set(rec['selected']) != {e['node'] for e in g['entrances']}:
            raise ValueError('entrance audit mismatch')
        item = dict(id=g['id'], entrances=rec['selected'], status='held', evidence=[],
                    saved_cases=dict(Counter(saved[g['id']])))
        if rec['osm_type'] != 'way':
            item['reason'] = 'multipolygon_needs_separate_review'
            results.append(item)
            continue
        way = ways[rec['osm_id']]
        r = ring(way['polygon'])
        if r is None or not set(rec['selected']) <= set(way['refs']):
            item['reason'] = 'invalid_or_unproven_footprint'
            results.append(item)
            continue
        contained = [s for s in stations if strict_contains(r, s['point'])]
        candidate = unique_identity(contained)
        item['contained_station_nodes'] = [s['id'] for s in contained]
        if candidate:
            item.update(status='footprint_only', name=candidate)
            item['evidence'].append(dict(kind='strict_station_node_containment', nodes=item['contained_station_nodes']))
            tags = rec['tags']
            for key in ('wikidata', 'wikipedia', 'website'):
                value = tags.get(key)
                if value and all(s['tags'].get(key) == value for s in contained):
                    item['evidence'].append(dict(kind='shared_station_tag', key=key, value=value))
            for nid in rec['selected']:
                label = name(entries[nid]['tags'])
                if entrance_names_station(label, candidate):
                    item['evidence'].append(dict(kind='explicit_entrance_station_name', node=nid, label=label))
                for rel in members['n', nid]:
                    if rel['tags'].get('public_transport') == 'stop_area' and name(rel['tags']) == candidate:
                        item['evidence'].append(dict(kind='named_stop_area_member', node=nid, relation=rel['id']))
            for rel in members['w', way['id']]:
                if rel['tags'].get('public_transport') != 'stop_area_group':
                    continue
                child = [relations[m['ref']] for m in rel['members'] if m['type'] == 'r']
                if not child or any(c['tags'].get('public_transport') != 'stop_area' for c in child):
                    continue
                child_stations = [nodes[m['ref']] for c in child for m in c['members']
                                  if m['type'] == 'n' and m['ref'] in nodes and station(nodes[m['ref']])]
                child_stations = list({s['id']: s for s in child_stations}.values())
                if unique_identity(child_stations) == candidate and set(item['contained_station_nodes']) <= {s['id'] for s in child_stations}:
                    item['evidence'].append(dict(kind='explicit_building_group_membership', relation=rel['id']))
            if len(item['evidence']) > 1:
                item['status'] = 'corroborated_candidate'
        elif contained:
            item['reason'] = 'ambiguous_station_nodes_in_footprint'
        else:
            website = rec['tags'].get('website')
            linked = [s for s in stations if website and s['tags'].get('website') == website]
            linked_name = unique_identity(linked)
            if linked_name:
                item.update(status='website_only', name=linked_name)
                item['evidence'].append(dict(kind='same_website_tag', value=website, nodes=[s['id'] for s in linked]))
            else:
                item['reason'] = 'no_named_station_identity'
        results.append(item)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in INPUTS:
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('use new output')
    data = {}
    for key, expected in INPUTS.items():
        raw = getattr(args, key).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f'input SHA mismatch: {key}')
        data[key] = json.loads(raw)
    if data['supplement']['inventory_sha256'] != INPUTS['inventory']:
        raise ValueError('inventory/supplement mismatch')
    rows = audit_held(**data)
    summary = {status: dict(facilities=len(rs), entrances=sum(len(r['entrances']) for r in rs),
                            saved_cases=dict(sum((Counter(r['saved_cases']) for r in rs), Counter())))
               for status in sorted({r['status'] for r in rows})
               for rs in [[r for r in rows if r['status'] == status]]}
    with args.output.open('x', encoding='utf8') as f:
        json.dump(dict(summary=summary, inputs=INPUTS, rows=rows, production_ready=False),
                  f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
