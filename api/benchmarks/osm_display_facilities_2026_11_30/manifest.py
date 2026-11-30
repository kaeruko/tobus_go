"""Compile explicit review decisions against the saved OSM proposal.

--proposal --decisions --output (new manifest). Decisions contain proposal SHA,
facility IDs, selected entrance node IDs and review rationale/evidence URLs.
An unreviewed station or entrance is never accepted by proximity or by default.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('proposal','decisions','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--inventory',type=Path)
    a=p.parse_args()
    if a.output.exists():
        p.error('use new output')
    raw=a.proposal.read_bytes()
    decisions=json.loads(a.decisions.read_text(encoding='utf8'))
    if hashlib.sha256(raw).hexdigest()!=decisions['proposal_sha256']:
        raise ValueError('proposal SHA mismatch')
    manifest=json.loads(raw)
    by_id={r['id']:r for r in manifest['facilities']}
    approved=[]
    seen=set()
    for decision in decisions['approved']:
        fid=decision['id']
        if fid in seen or not decision['rationale'] or not decision['evidence_urls']:
            raise ValueError('duplicate or incomplete review decision')
        seen.add(fid)
        row=copy.deepcopy(by_id[fid])
        if 'access_policy' in decision:
            if decision['access_policy'] != 'reviewed_entrances':
                raise ValueError('unsupported reviewed access policy')
            row['access_policy']=decision['access_policy']
            if not a.inventory:
                raise ValueError('priority decisions require pinned OSM inventory')
            inventory_raw=a.inventory.read_bytes()
            if hashlib.sha256(inventory_raw).hexdigest()!=decisions['inventory_sha256']:
                raise ValueError('inventory SHA mismatch')
            inventory=json.loads(inventory_raw)
            if inventory['pbf_sha256']!=manifest['osm_source_sha256']:
                raise ValueError('inventory PBF source mismatch')
            nodes={n['id']:n for n in inventory['nodes']}
            row['priority_points']=[]
            for nid in decision['priority_osm_nodes']:
                node=nodes[nid]
                if node['tags'].get('railway')!='station':
                    raise ValueError('priority requires explicit OSM station node')
                row['priority_points'].append(dict(node=nid,point=node['point'],
                    evidence_url=f'https://www.openstreetmap.org/node/{nid}'))
        selected=decision['entrance_nodes']
        if not selected or len(selected)!=len(set(selected)):
            raise ValueError('entrance selection must be nonempty and unique')
        row['entrances']=[e for e in row['entrances'] if e['node'] in selected]
        if {e['node'] for e in row['entrances']}!=set(selected):
            raise ValueError('selected entrance absent from proposal')
        if 'access_policy' in decision:
            relation=next(r for r in inventory['relations'] if r['id']==decision['stop_area_relation'])
            if relation['tags'].get('public_transport')!='stop_area':
                raise ValueError('priority requires explicit stop_area membership')
            members={m['ref'] for m in relation['members'] if m['type']=='n'
                     and m['role'] not in {'entry_only','exit_only'}}
            if not (set(selected)|set(decision['priority_osm_nodes'])) <= members:
                raise ValueError('station/entrances must share the reviewed stop_area')
            entrance_tags={e['id']:e['tags'] for e in inventory['entrances']}
            if any(entrance_tags[n].get('entrance') in {'entrance','exit'} for n in selected):
                raise ValueError('direction-limited entrances need a separate reviewed policy')
        approved.append(row)
    if not approved:
        raise ValueError('no approved facilities')
    manifest['facilities']=approved
    with a.output.open('x',encoding='utf8') as stream:
        json.dump(manifest,stream,ensure_ascii=False,indent=2)
    print(hashlib.sha256(a.output.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
