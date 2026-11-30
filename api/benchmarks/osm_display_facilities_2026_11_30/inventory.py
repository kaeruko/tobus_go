"""Inventory pinned PBF facilities without proximity-based entrance assignment.

Run with --pbf --pbf-sha256 --network --network-sha256 --output (new directory).
All geometry is OSM-derived; relation membership and shared building nodes are
evidence candidates, not automatic authorization of indoor access or a manifest.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from display_walk_geometry import load_network
from display_walk_facilities import entrance_anchor
from tokyo_osm_walk import inside


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def related_relations(relations, nodes, ways):
    """Retain explicit parent membership, including relation-only groups."""
    included = {i for i, r in relations.items() if any(
        (m['type'] == 'n' and m['ref'] in nodes) or
        (m['type'] == 'w' and m['ref'] in ways) for m in r['members'])}
    while True:
        parents = {i for i, r in relations.items() if any(
            m['type'] == 'r' and m['ref'] in included for m in r['members'])}
        if parents <= included:
            return {i: r for i, r in relations.items() if i in included}
        included.update(parents)


def main():
    import osmium
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('pbf', 'network', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    for name in ('pbf', 'network'):
        p.add_argument('--' + name + '-sha256', required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('output directory must be new')
    if sha(a.pbf) != a.pbf_sha256:
        raise ValueError('PBF SHA mismatch')
    net = load_network(a.network, a.network_sha256)
    if net['source']['sha256'] != a.pbf_sha256:
        raise ValueError('network/PBF source mismatch')
    start = time.perf_counter()
    nodes, ways, relations, coordinates = {}, {}, {}, {}

    class Features(osmium.SimpleHandler):
        def node(self, n):
            t = dict(n.tags)
            if (t.get('entrance') or t.get('railway') in
                    {'station', 'halt', 'subway_entrance', 'train_station_entrance'}
                    or t.get('amenity') == 'bus_station'):
                point = (n.location.lat, n.location.lon)
                if inside(net['bounds'], point):
                    nodes[n.id] = dict(id=n.id, point=point, tags=t,
                                       version=n.version)

        def way(self, w):
            t = dict(w.tags)
            if (t.get('railway') == 'station' or t.get('building') in
                    {'train_station', 'transportation'} or t.get('amenity') == 'bus_station'):
                ways[w.id] = dict(id=w.id, refs=[n.ref for n in w.nodes],
                                  tags=t, version=w.version)

        def relation(self, r):
            t = dict(r.tags)
            if (t.get('public_transport') in {'stop_area', 'stop_area_group', 'station'}
                    or t.get('site') == 'railway' or t.get('railway') == 'station'
                    or t.get('building') in {'train_station', 'transportation'}
                    or t.get('amenity') == 'bus_station'):
                relations[r.id] = dict(id=r.id, tags=t, version=r.version,
                    members=[dict(type=m.type, ref=m.ref, role=m.role) for m in r.members])

    # Filter in libosmium before crossing into Python. Calling a Python handler
    # for every untagged Kanto node takes minutes and provides no evidence.
    features = Features()
    for n in osmium.FileProcessor(a.pbf, osmium.osm.NODE).with_filter(
            osmium.filter.KeyFilter('entrance', 'railway', 'amenity')):
        features.node(n)
    for w in osmium.FileProcessor(a.pbf, osmium.osm.WAY).with_filter(
            osmium.filter.TagFilter(('railway', 'station'), ('building', 'train_station'),
                                   ('building', 'transportation'), ('amenity', 'bus_station'))):
        features.way(w)
    for r in osmium.FileProcessor(a.pbf, osmium.osm.RELATION).with_filter(
            osmium.filter.KeyFilter('public_transport', 'site', 'railway', 'building', 'amenity')):
        features.relation(r)
    # Facility multipolygons may have untagged outer/inner ways. Preserve their
    # exact rings and roles, without inventing a single polygon or filling holes.
    area_relations = {i: r for i, r in relations.items() if r['tags'].get('type') == 'multipolygon'}
    member_ways = {m['ref'] for r in area_relations.values() for m in r['members'] if m['type'] == 'w'}
    for w in osmium.FileProcessor(a.pbf, osmium.osm.WAY).with_filter(osmium.filter.IdFilter(member_ways)):
        if w.id not in ways:
            ways[w.id] = dict(id=w.id, refs=[n.ref for n in w.nodes], tags=dict(w.tags),
                             version=w.version, facility_relation_member=True)
    needed = {n for w in ways.values() for n in w['refs']}

    class Coordinates(osmium.SimpleHandler):
        def node(self, n):
            if n.id in needed:
                coordinates[n.id] = (n.location.lat, n.location.lon)

    coords = Coordinates()
    for n in osmium.FileProcessor(a.pbf, osmium.osm.NODE).with_filter(osmium.filter.IdFilter(needed)):
        coords.node(n)
    ways = {i: w for i, w in ways.items() if all(n in coordinates for n in w['refs'])
            and any(inside(net['bounds'], coordinates[n]) for n in w['refs'])}
    # Parent stop_area_group relations often contain only relation members.
    # Dropping them loses explicit station-complex membership.
    relations = related_relations(relations, nodes, ways)
    entrances = {i: n for i, n in nodes.items() if n['tags'].get('entrance') or
                 n['tags'].get('railway') in {'subway_entrance', 'train_station_entrance'}}
    for n in entrances.values():
        n['relations'] = [i for i, r in relations.items() if any(
            m['type'] == 'n' and m['ref'] == n['id'] for m in r['members'])]
        n['building_ways'] = [i for i, w in ways.items() if n['id'] in w['refs']]
        try:
            entrance_anchor(net, dict(node=n['id'], point=n['point']))
            n['ground_node_present'] = True
        except ValueError:
            n['ground_node_present'] = False
    for w in ways.values():
        w['polygon'] = [coordinates[n] for n in w['refs']]
    a.output.mkdir(parents=True)
    result = dict(pbf_sha256=a.pbf_sha256, network_sha256=a.network_sha256,
                  seconds=time.perf_counter()-start, nodes=list(nodes.values()),
                  ways=list(ways.values()), relations=list(relations.values()),
                  entrances=list(entrances.values()),
                  area_relations=[r for r in relations.values() if r['tags'].get('type') == 'multipolygon'],
                  policy='explicit_membership_candidates_require_review')
    (a.output/'inventory.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(dict(nodes=len(nodes), ways=len(ways), relations=len(relations),
                         entrances=len(entrances), ground=sum(n['ground_node_present'] for n in entrances.values()))))


if __name__ == '__main__':
    main()
