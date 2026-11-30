"""Compile an explicitly reviewed station-group decision against pinned evidence.

--inventory/--inventory-sha256 --diagnostic/--diagnostic-sha256
--facilities/--facilities-sha256 --decision/--decision-sha256 --output NEW.json.
Only selected proven group members enter the manifest. No location matching.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from group_access import read


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('inventory', 'diagnostic', 'facilities', 'decision'):
        p.add_argument('--'+name, type=Path, required=True)
        p.add_argument('--'+name+'-sha256', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('use a new output')
    data = read(a.inventory, a.inventory_sha256)
    diagnostic = read(a.diagnostic, a.diagnostic_sha256)
    base = read(a.facilities, a.facilities_sha256)
    decision = read(a.decision, a.decision_sha256)
    if not isinstance(decision.get('rationale'), str) or not decision['rationale'].strip():
        raise ValueError('explicit review rationale required')
    if (data['pbf_sha256'] != base['osm_source_sha256']
            or diagnostic['inventory_sha256'] != a.inventory_sha256
            or diagnostic['source_sha256'] != data['pbf_sha256']
            or decision['scope'] != 'station_group_ground_entrances'
            or decision['osm_relation'] != diagnostic['group']['id']):
        raise ValueError('incompatible group review evidence')
    selected = decision['entrance_nodes']
    eligible = {e['node']: e for e in diagnostic['eligible_entrances']}
    if not selected or len(selected) != len(set(selected)) or not set(selected) <= eligible.keys():
        raise ValueError('unreviewed group entrance selected')
    relation_ids = {r for n in selected for r in eligible[n]['stop_areas']}
    relations = {r['id']: r for r in data['relations']}
    station_ids = {m['ref'] for rid in relation_ids for m in relations[rid]['members'] if m['type']=='n'}
    points = [n for n in data['nodes'] if n['id'] in station_ids and n['tags'].get('railway')=='station']
    if not points:
        raise ValueError('group has no explicit station nodes')
    group = dict(id=f'osm-stop-area-group-{decision["osm_relation"]}',
        osm_relation=decision['osm_relation'], name=decision['name'],
        evidence_url=f'https://www.openstreetmap.org/relation/{decision["osm_relation"]}',
        request_radius_m=decision['request_radius_m'],
        station_points=[dict(node=n['id'], point=n['point'],
            evidence_url=f'https://www.openstreetmap.org/node/{n["id"]}') for n in sorted(points,key=lambda n:n['id'])],
        entrances=[dict(node=n, point=eligible[n]['point'],
            evidence_url=f'https://www.openstreetmap.org/node/{n}') for n in sorted(selected)])
    previous=base.get('groups',[])
    if any(g['id']==group['id'] for g in previous):
        raise ValueError('group already reviewed; do not silently replace it')
    output=dict(schema='display_walk_facilities/v2', osm_source_sha256=data['pbf_sha256'],
                facilities=base['facilities'], groups=previous+[group])
    with a.output.open('x',encoding='utf8') as f:
        json.dump(output,f,ensure_ascii=False,indent=2)
    print('reviewed group entrances',len(selected))


if __name__=='__main__':main()
