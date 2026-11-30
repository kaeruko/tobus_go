"""Preserve OSM facility multipolygon rings/holes and explicit group membership.

--inventory --inventory-sha256 --output NEW_DIRECTORY [--diagnostic-cases LOCAL]
No convex hull, rectangle or gap connector is inferred. GeoJSON is a candidate
inventory, not an approved access manifest. Diagnostic points never enter it.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from display_walk_facilities import contains, _polygon, _intersects


def rings(members, ways, coordinates):
    pending = {}
    for m in members:
        if m['ref'] in pending:
            raise ValueError('duplicate way member')
        pending[m['ref']] = list(ways[m['ref']]['refs'])
    result = []
    while pending:
        key = min(pending)
        chain = pending.pop(key)
        while chain[0] != chain[-1]:
            candidates = [(i, seq if seq[0] == chain[-1] else seq[::-1])
                          for i, seq in pending.items()
                          if seq[0] == chain[-1] or seq[-1] == chain[-1]]
            if len(candidates) != 1:
                raise ValueError('unclosed or ambiguous OSM ring')
            key, seq = candidates[0]
            pending.pop(key)
            chain.extend(seq[1:])
        polygon = [coordinates[n] for n in chain]
        _polygon(polygon, [-180, -85, 180, 85])
        result.append((chain, polygon))
    return result


def intersects(a, b):
    return any(_intersects(p, q, r, s) for p, q in zip(a, a[1:])
               for r, s in zip(b, b[1:]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('inventory', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--inventory-sha256', required=True)
    p.add_argument('--diagnostic-cases', type=Path)
    a = p.parse_args()
    if a.output.exists():
        p.error('use a new directory')
    raw = a.inventory.read_bytes()
    if hashlib.sha256(raw).hexdigest() != a.inventory_sha256:
        raise ValueError('inventory SHA mismatch')
    data = json.loads(raw)
    ways = {w['id']: w for w in data['ways']}
    coordinates = {n: point for w in ways.values() for n, point in zip(w['refs'], w['polygon'])}
    entries = {e['id']: e for e in data['entrances']}
    features, rejected, geometry = [], [], []
    for relation in data['area_relations']:
        try:
            if any(m['type'] != 'w' or m['role'] not in {'outer', 'inner'}
                   for m in relation['members']):
                raise ValueError('unsupported member type or ring role')
            outer = rings([m for m in relation['members'] if m['role'] == 'outer'], ways, coordinates)
            inner = rings([m for m in relation['members'] if m['role'] == 'inner'], ways, coordinates)
            if not outer:
                raise ValueError('missing outer ring')
            holes = [[] for _ in outer]
            for _, hole in inner:
                owners = [i for i, (_, ring) in enumerate(outer)
                          if contains(ring, hole[0]) and not intersects(ring, hole)]
                if len(owners) != 1:
                    raise ValueError('hole has no unique containing outer ring')
                holes[owners[0]].append(hole)
            for row in holes:
                for i, one in enumerate(row):
                    if any(intersects(one, two) or contains(one, two[0]) or contains(two, one[0])
                           for two in row[i + 1:]):
                        raise ValueError('overlapping/nested holes require further review')
            boundary = {n for ids, _ in outer + inner for n in ids}
            ground = [n for n in sorted(boundary & entries.keys()) if entries[n]['ground_node_present']]
            polygons = [[ring] + holes[i] for i, (_, ring) in enumerate(outer)]
            features.append(dict(type='Feature', properties=dict(osm_relation=relation['id'],
                tags=relation['tags'], evidence_url=f'https://www.openstreetmap.org/relation/{relation["id"]}',
                outer_rings=len(outer), inner_rings=len(inner), shared_ground_entrances=ground,
                policy='unapproved_geometry_candidate'),
                geometry=dict(type='MultiPolygon', coordinates=[[[[pt[1], pt[0]] for pt in ring] for ring in poly] for poly in polygons])))
            geometry.append((relation['id'], polygons))
        except (KeyError, ValueError) as error:
            rejected.append(dict(relation=relation['id'], tags=relation['tags'], reason=str(error)))
    groups = [r for r in data['relations'] if r['tags'].get('public_transport') == 'stop_area_group']
    a.output.mkdir(parents=True)
    (a.output / 'areas.geojson').write_text(json.dumps(dict(type='FeatureCollection',
        attribution='© OpenStreetMap contributors', license='https://opendatacommons.org/licenses/odbl/1-0/',
        osm_source_sha256=data['pbf_sha256'], features=features), ensure_ascii=False, indent=2), encoding='utf8')
    (a.output / 'groups.json').write_text(json.dumps(groups, ensure_ascii=False, indent=2), encoding='utf8')
    (a.output / 'rejected.json').write_text(json.dumps(rejected, ensure_ascii=False, indent=2), encoding='utf8')
    if a.diagnostic_cases:
        diagnostics = []
        for case in json.loads(a.diagnostic_cases.read_text(encoding='utf-8-sig')):
            for key in ('start', 'end'):
                point = case[key]
                areas = [rid for rid, polys in geometry if any(
                    contains(poly[0], point) and not any(contains(hole, point) for hole in poly[1:]) for poly in polys)]
                station_ways = [w['id'] for w in ways.values() if w['tags'].get('building') == 'train_station'
                                and len(w['polygon']) >= 4 and w['refs'][0] == w['refs'][-1]
                                and contains(w['polygon'], point)]
                diagnostics.append(dict(id=case['id'], endpoint=key, area_relations=areas, station_building_ways=station_ways))
        (a.output / 'local-diagnostic-membership.json').write_text(json.dumps(diagnostics, indent=2), encoding='utf8')
    print(json.dumps(dict(assembled=len(features), rejected=len(rejected), groups=len(groups))))


if __name__ == '__main__':
    main()
