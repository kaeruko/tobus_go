"""Read-only courtyard/entrance audit from the pinned PBF and display network.

Run using the existing osm-build-venv with --pbf --network --output NEW_DIRECTORY.
No data modifications, inferred connectors, endpoint changes or publication.
Store actual node/way membership, access tags and present ground connectivity.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from display_walk_geometry import DisplayWalkGeometry, load_network
from display_walk_facilities import contains, entrance_anchor
from tokyo_osm_build import way_profile, _blocked_node
from walking_access import haversine_m

NETWORK_SHA = '8cdeb7c65e88879b5e635167b67d710f94b2438fc5b7df199227d65f37dbea99'
START = (35.677192, 139.751773)
END = (35.674949, 139.752703)
BBOX = (139.748, 35.672, 139.757, 35.679)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    import osmium
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pbf', type=Path, required=True)
    p.add_argument('--network', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    assert not a.output.exists(), 'Use a new output directory'
    network = load_network(a.network, NETWORK_SHA)
    pbf_sha = sha(a.pbf)
    assert pbf_sha == network['source']['sha256'], 'PBF/network mismatch'
    a.output.mkdir(parents=True)
    nodes, ways, relations = {}, {}, {}
    started = time.perf_counter()
    class LocalNodes(osmium.SimpleHandler):
        def node(self, n):
            lat, lon = n.location.lat, n.location.lon
            if BBOX[0] <= lon <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]:
                nodes[n.id] = dict(id=n.id, point=[lat, lon], tags=dict(n.tags), version=n.version)
    LocalNodes().apply_file(str(a.pbf))
    print(f'Local nodes retained: {len(nodes)} in {time.perf_counter()-started:.2f}s', flush=True)
    for w in osmium.FileProcessor(str(a.pbf), osmium.osm.WAY).with_filter(
            osmium.filter.KeyFilter('highway', 'building', 'amenity', 'barrier')):
        refs = [n.ref for n in w.nodes]
        if any(i in nodes for i in refs):
            ways[w.id] = dict(id=w.id, refs=refs, tags=dict(w.tags), version=w.version)
    print(f'Local ways retained: {len(ways)}', flush=True)
    for r in osmium.FileProcessor(str(a.pbf), osmium.osm.RELATION).with_filter(
            osmium.filter.KeyFilter('building', 'amenity', 'site')):
        members = [dict(type=m.type, ref=m.ref, role=m.role) for m in r.members]
        if any(m['type'] == 'w' and m['ref'] in ways for m in members):
            relations[r.id] = dict(id=r.id, tags=dict(r.tags), members=members)
    buildings = []
    for w in ways.values():
        refs = w['refs']
        if w['tags'].get('building') and refs[0] == refs[-1] and all(i in nodes for i in refs):
            polygon = [nodes[i]['point'] for i in refs]
            if contains(polygon, END):
                buildings.append(dict(w, polygon=polygon))
    footprints = {n for w in buildings for n in w['refs']}
    service = DisplayWalkGeometry(network)
    entrances = []
    for node in nodes.values():
        if 'entrance' not in node['tags'] and 'routing:entrance' not in node['tags']:
            continue
        if haversine_m(*END, *node['point']) > 250:
            continue
        entry = dict(node=node['id'], point=node['point'],
                     evidence_url=f'https://www.openstreetmap.org/node/{node["id"]}')
        row = dict(node, distance_from_representative_m=haversine_m(*END, *node['point']),
            on_containing_building=node['id'] in footprints,
            building_memberships=[w['id'] for w in ways.values()
                                  if w['tags'].get('building') and node['id'] in w['refs']],
            incident_ways=[w['id'] for w in ways.values() if node['id'] in w['refs']],
            node_blocked_by_compiler=_blocked_node(node['tags']))
        try:
            entrance_anchor(network, entry)
        except ValueError as exc:
            row.update(ground_anchor=False, ground_anchor_error=str(exc))
        else:
            row['ground_anchor'] = True
            row['route_from_police_stop'] = service.geometry(START, tuple(node['point']))
        entrances.append(row)
    for w in ways.values():
        w['compiler_profile'] = way_profile(w['tags'])
        w['blocked_local_nodes'] = [n for n in w['refs'] if n in nodes and _blocked_node(nodes[n]['tags'])]
    result = dict(inputs=dict(pbf=str(a.pbf.resolve()), pbf_sha256=pbf_sha,
        network=str(a.network.resolve()), network_sha256=NETWORK_SHA, bbox=BBOX,
        start=START, representative=END), seconds=time.perf_counter()-started,
        counts=dict(nodes=len(nodes), ways=len(ways), relations=len(relations)),
        containing_buildings=buildings, entrances=sorted(entrances,
            key=lambda x:(not x['on_containing_building'], x['distance_from_representative_m'])),
        matched_existing_facilities=service.facilities.matching(END))
    for name, value in [('summary.json', result), ('nodes.json', nodes), ('ways.json', ways), ('relations.json', relations)]:
        (a.output/name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(dict(counts=result['counts'], containing_buildings=[w['id'] for w in buildings],
        entrance_count=len(entrances), matched_existing_facilities=len(result['matched_existing_facilities']),
        seconds=result['seconds'])), flush=True)


if __name__ == '__main__':
    main()
