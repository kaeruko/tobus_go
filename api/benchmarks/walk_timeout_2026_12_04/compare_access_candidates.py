"""Compare provider entrance candidates to pinned OSM identity and ground graph.

Read-only diagnostic. --places accepts retained Place Details JSON files;
--audit is the output of audit_building_access.py, --network is the fixed
426-facility artifact. --output must be new. Never adopts a candidate or writes
a connector: a routable road arrival point is distinct from a building door.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'api'))
from display_walk_geometry import load_network, DisplayWalkGeometry
from display_walk_facilities import contains, entrance_anchor
from tokyo_osm_walk import Segment, project, snap
from walking_access import haversine_m

NETWORK_SHA = '8cdeb7c65e88879b5e635167b67d710f94b2438fc5b7df199227d65f37dbea99'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--places', nargs='+', type=Path, required=True)
    p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--network', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    assert not a.output.exists()
    network = load_network(a.network, NETWORK_SHA)
    service = DisplayWalkGeometry(network)
    audit = json.loads((a.audit/'summary.json').read_text(encoding='utf8'))
    nodes = json.loads((a.audit/'nodes.json').read_text(encoding='utf8'))
    buildings = audit['containing_buildings']
    start = tuple(audit['inputs']['start'])

    def inspect(point):
        projected = snap(network, point)
        nearest = sorted(nodes.values(), key=lambda n:haversine_m(*point, *n['point']))[:5]
        raw_nodes = []
        for n in nearest:
            entry = dict(node=n['id'], point=n['point'])
            try:
                entrance_anchor(network, entry)
            except ValueError:
                ground = False
            else:
                ground = True
            raw_nodes.append(dict(n, distance_m=haversine_m(*point,*n['point']),
                on_containing_buildings=[b['id'] for b in buildings if n['id'] in b['refs']],
                in_ground_graph=ground))
        footprints = []
        for b in buildings:
            ring = b['polygon']
            edge_distance = min(project(point, Segment(i,i+1,tuple(x),tuple(y),3,True,
                haversine_m(*x,*y))).offset for i,(x,y) in enumerate(zip(ring,ring[1:])))
            footprints.append(dict(way_id=b['id'], inside=contains(ring,point),
                                   distance_to_outline_m=edge_distance))
        geometry = service.geometry(start, point)
        return dict(point=point, footprints=footprints, nearest_osm_nodes=raw_nodes,
            ground_snap=None if projected is None else dict(offset_m=projected.offset,
                foot=projected.foot, segment=[projected.segment.u,projected.segment.v]),
            geometry_from_police_stop=geometry, adopted_as_entrance=False)

    rows = []
    for path in a.places:
        data = json.loads(path.read_text(encoding='utf8'))['payload']
        row = dict(input=str(path), place_id=data['id'], name=data['displayName']['text'])
        row['representative'] = inspect((data['location']['latitude'],data['location']['longitude']))
        row['entrances'] = [dict(provider_tags=e.get('tags', []), **inspect(
            (e['location']['latitude'],e['location']['longitude']))) for e in data.get('entrances', [])]
        row['walk_navigation_points'] = [dict(name=e.get('displayName'), travel_modes=e['travelModes'],
            **inspect((e['location']['latitude'],e['location']['longitude'])))
            for e in data.get('navigationPoints', []) if 'WALK' in e.get('travelModes', [])]
        rows.append(row)
    a.output.write_text(json.dumps(dict(network_sha256=NETWORK_SHA, comparisons=rows),
                                  ensure_ascii=False, indent=2), encoding='utf8')
    for row in rows:
        print(row['name'], row['place_id'])
        for kind, values in [('representative',[row['representative']]),
                ('entrance',row['entrances']), ('walk_navigation',row['walk_navigation_points'])]:
            for x in values:
                print(kind, x['point'], 'snap',x['ground_snap'],
                      'route',x['geometry_from_police_stop']['status'], 'footprints',x['footprints'])


if __name__ == '__main__':
    main()
