"""Audit final saved results, exact OSM memberships and improved path levels.

--evidence --network --network-sha256 --output new.json. Does not infer entrance
membership from proximity. Geometry success denotes the outdoor portion only.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'api'))
from display_walk_geometry import load_network
from tokyo_osm_walk import cell,unpack_tile,project
from review import PRIORITIES


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('evidence','network','output'):
        p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--network-sha256',required=True)
    a=p.parse_args()
    if a.output.exists():p.error('use new output')
    read=lambda s:json.loads((a.evidence/s).read_text(encoding='utf8'))
    net=load_network(a.network,a.network_sha256)
    data=read('inventory-filtered/inventory.json')
    entries={e['id']:e for e in data['entrances']}
    priority=[]
    for name in PRIORITIES:
        stations=[n for n in data['nodes'] if n['tags'].get('railway')=='station'
                  and n['tags'].get('name','').split('〈')[0]==name]
        ids={n['id'] for n in stations}
        relations=[r for r in data['relations'] if r['tags'].get('public_transport')=='stop_area'
                   and any(m['type']=='n' and m['ref'] in ids for m in r['members'])]
        entrance_ids={m['ref'] for r in relations for m in r['members'] if m['type']=='n' and m['ref'] in entries}
        priority.append(dict(name=name,station_nodes=sorted(ids),stop_areas=[r['id'] for r in relations],
            explicit_entrances=len(entrance_ids),explicit_ground_entrances=sum(entries[i]['ground_node_present'] for i in entrance_ids)))
    policy=read('policies-exact.json')
    improved=[]
    for row in policy['rows']:
        if row['baseline']['status']=='available' or row['configured']['status']!='available':continue
        line=row['configured']['points'];legs=[]
        for aa,bb in zip(line,line[1:]):
            aa,bb=tuple(aa),tuple(bb)
            segments=[]
            for key in {cell(aa),cell(bb)}:
                raw=net['tiles'].get(key)
                if raw:
                    segments.extend(unpack_tile(raw)[0])
            matches={ (s.u,s.v,s.ground) for s in segments if project(aa,s).offset<.001 and project(bb,s).offset<.001 }
            legs.append(dict(a=aa,b=bb,ground_matches=sorted(x for x in matches if x[2]),
                             nonground_matches=sorted(x for x in matches if not x[2])))
        improved.append(dict(station=row['station'],bus=row['bus'],start=row['start'],end=row['end'],
            access=row['configured'].get('endpoint_access'),legs=legs,
            every_leg_has_ground_match=all(x['ground_matches'] for x in legs)))
    endpoints=read('compared-exact/endpoints.json')
    walks=read('compared-exact/walks.json')
    result=dict(priority_membership=priority,improved=improved,
        endpoint_changes=sum(e['strict_connected']!=e['candidate_connected'] for e in endpoints),
        known_walk_json_changes=sum(r['baseline']!=r['candidate'] for r in walks),
        known_success_lost=sum(r['baseline']['status']=='available' and r['configured']['status']!='available' for r in policy['rows']),
        configured_statuses=dict(Counter(r['configured']['status'] for r in policy['rows'])),
        release_ready=False,blocking=['Ikebukuro ground entrance association unresolved',
            'Other priority facilities not approved',
            'Full OD quality, field-device validation and AWS cold/p99 are not certified'])
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(priority=priority,improved=len(improved),all_improved_ground=all(r['every_leg_has_ground_match'] for r in improved),
                         endpoint_changes=result['endpoint_changes'],known_success_lost=result['known_success_lost']),ensure_ascii=False))


if __name__=='__main__':main()
