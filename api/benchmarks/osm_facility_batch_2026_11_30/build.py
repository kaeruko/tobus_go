"""Batch explicit OSM facility access across the complete frozen inventory.

--inventory --supplement --base --network --network-sha256 --output NEW_DIR.
Optional --inventory-sha256/--supplement-sha256/--base-sha256 pin reruns.
No name/distance identity inference, download, transit edits or tile rebuilding.
Outputs every in-scope source object with adopted/represented/held reasons.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
sys.path.insert(0, str(ROOT / 'api/benchmarks/osm_seven_stations_2026_11_30'))
from compile import reject_reasons
from display_walk_facilities import entrance_anchor
from display_walk_geometry import load_network, write_network


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def transport(tags):
    return (tags.get('railway') in {'station', 'halt'} or tags.get('amenity') == 'bus_station'
            or tags.get('building') in {'train_station', 'transportation'})


def ancestry(relations):
    """Relation membership only. Missing/cyclic paths are explicit blockers."""
    groups = {i for i, r in relations.items() if r['tags'].get('public_transport') == 'stop_area_group'}
    parents = defaultdict(set)
    for gid in groups:
        for m in relations[gid]['members']:
            if m['type'] == 'r':
                parents[m['ref']].add(gid)
    def roots(rid, trail=frozenset()):
        if rid in trail:
            return set(), {'cyclic_group_ancestry'}
        if rid not in relations:
            return set(), {'missing_group_relation'}
        if not parents[rid]:
            return {rid}, set()
        owners, issues = set(), set()
        for parent in parents[rid]:
            found, problems = roots(parent, trail | {rid})
            owners.update(found); issues.update(problems)
        if len(owners) > 1:
            issues.add('multiple_unrelated_parent_groups')
        return owners, issues
    return {rid: roots(rid) for rid in relations}


def generate(data, supplement, base, net):
    relations = {r['id']: r for r in data['relations'] + supplement['relations']}
    nodes = {n['id']: n for n in data['nodes']}
    entries = {e['id']: e for e in data['entrances']}
    ways = {w['id']: w for w in data['ways']}
    ancestry_map = ancestry(relations)
    records, entities, area_owner = {}, {}, {}
    key = lambda kind, oid: f'osm-{kind}-{oid}'
    def add(kind, row, category, reps, members, reasons=()):
        oid = key(kind, row['id'])
        rec = dict(id=oid, osm_type=kind, osm_id=row['id'], category=category,
                   name=row['tags'].get('name', f'OSM {kind} {row["id"]}'),
                   tags=row['tags'], status='candidate', reasons=sorted(reasons),
                   entrance_candidates=sorted(members), selected=[], represented_by=None)
        records[oid] = rec
        entities[oid] = dict(record=rec, representatives=reps, members=members)
        return oid
    rail_areas = set()
    for rid, r in relations.items():
        if r['tags'].get('public_transport') == 'stop_area' and any(
            (m['type'] == 'n' and m['ref'] in nodes and transport(nodes[m['ref']]['tags']))
            or (m['type'] == 'w' and m['ref'] in ways and transport(ways[m['ref']]['tags']))
            for m in r['members']
        ):
            rail_areas.add(rid)
    for rid in sorted(rail_areas):
        roots, issues = ancestry_map[rid]
        owner = next(iter(roots)) if len(roots) == 1 and not issues else rid
        area_owner[rid] = key('relation', owner)
    # Root complexes and standalone station/terminal areas share one algorithm.
    by_owner = defaultdict(list)
    for rid in rail_areas:
        by_owner[area_owner[rid]].append(rid)
    for oid, areas in sorted(by_owner.items()):
        rid = int(oid.rsplit('-', 1)[1]); row = relations[rid]
        members, reps, issues = defaultdict(list), {}, set(ancestry_map[rid][1])
        for aid in areas:
            for m in relations[aid]['members']:
                if m['type'] != 'n':
                    continue
                nid = m['ref']
                if nid in nodes and transport(nodes[nid]['tags']):
                    reps[nid] = nodes[nid]
                if nid in entries:
                    members[nid].append(dict(relation=aid, role=m['role']))
        # Check every declared child relation, including branches lacking inventory nodes.
        pending, visited = [rid], set()
        while pending:
            child = pending.pop()
            if child in visited:
                continue
            visited.add(child)
            if child not in relations:
                issues.add('missing_group_relation'); continue
            if relations[child]['tags'].get('public_transport') == 'stop_area_group':
                pending.extend(m['ref'] for m in relations[child]['members'] if m['type'] == 'r')
        add('relation', row, 'station_group' if row['tags'].get('public_transport') == 'stop_area_group'
            else 'stop_area', reps, members, issues)
    # Leaf/group source records remain accounted for; never count them as new facilities.
    for rid in sorted(relations):
        roots, issues = ancestry_map[rid]
        oid = key('relation', rid)
        owners = {area_owner[a] for a in rail_areas if rid in ancestry_map[a][0]}
        if rid in rail_areas:
            owners = {area_owner[rid]}
        elif relations[rid]['tags'].get('public_transport') != 'stop_area_group':
            continue
        if oid not in records:
            add('relation', relations[rid], 'relation_member', {}, {}, issues)
            target = area_owner.get(rid)
            if not target and len(roots) == 1:
                target = key('relation', next(iter(roots)))
            if target in entities and target != oid:
                records[oid].update(status='represented', represented_by=target)
            else:
                records[oid]['reasons'].append('no_transport_members_in_coverage')
    # Exact shared OSM boundary IDs, never polygon containment or nearby points.
    for kind, sources in [('way', list(ways.values())), ('relation', data['area_relations'])]:
        for row in sources:
            if not transport(row['tags']):
                continue
            oid = key(kind, row['id'])
            if oid in records:
                continue
            problems = []
            if kind == 'way':
                refs = row['refs']
                if len(refs) < 4 or refs[0] != refs[-1]:
                    problems.append('open_facility_boundary')
                boundary = set(refs)
            else:
                if any(m['type'] != 'w' or m['role'] not in {'outer', 'inner'} or m['ref'] not in ways for m in row['members']):
                    problems.append('incomplete_facility_boundary')
                boundary = {n for m in row['members'] if m['type'] == 'w' and m['ref'] in ways for n in ways[m['ref']]['refs']}
                # Ring topology is independently assembled by the existing OSM area workflow.
                if not problems:
                    from benchmarks.osm_display_ground_2026_11_30.areas import rings
                    coords = {n:p for m in row['members'] for n,p in zip(ways[m['ref']]['refs'],ways[m['ref']]['polygon'])}
                    try:
                        for role in ('outer','inner'):
                            rings([m for m in row['members'] if m['role']==role],ways,coords)
                    except ValueError:
                        problems.append('ambiguous_facility_rings')
            members = {n:[dict(boundary=oid,role='')] for n in boundary & entries.keys()}
            reps = {n:nodes[n] for n in boundary & nodes.keys() if transport(nodes[n]['tags'])}
            if not reps and members:
                n = min(members); reps = {n:entries[n]}
            add(kind,row,'transport_boundary',reps,members,problems)
            owners = {area_owner[r['id']] for r in relations.values() if r['id'] in area_owner and any(
                (m['type']==kind[0] and m['ref']==row['id']) or
                (m['type']=='n' and m['ref'] in boundary and m['ref'] in reps)
                for m in r['members'])}
            if len(owners)==1:
                records[oid].update(status='represented',represented_by=next(iter(owners)))
    for nid, node in sorted(nodes.items()):
        if not transport(node['tags']):
            continue
        oid = add('node',node,'transport_node',{nid:node},
                  {nid:[dict(node=nid,role='')]} if nid in entries else {})
        owners = {area_owner[rid] for rid in rail_areas if any(
            m['type']=='n' and m['ref']==nid for m in relations[rid]['members'])}
        if len(owners)==1:
            records[oid].update(status='represented',represented_by=next(iter(owners)))
        elif len(owners)>1:
            records[oid]['reasons'].append('multiple_facility_owners')
    # Relation membership has priority over an independently mapped footprint;
    # footprints are represented only with shared object IDs, never nearest names.
    member_owners = defaultdict(set)
    for oid, entity in entities.items():
        rec = entity['record']
        if rec['status']=='candidate' and rec['category'] in {'station_group','stop_area'}:
            for nid in entity['members']:
                member_owners[nid].add(oid)
    for oid, entity in entities.items():
        rec = entity['record']
        if rec['status']=='candidate' and rec['category']=='transport_boundary' and entity['members']:
            owners = set().union(*(member_owners[n] for n in entity['members']))
            if len(owners)==1 and all(member_owners[n]==owners for n in entity['members']):
                rec.update(status='represented',represented_by=next(iter(owners)))
    active_owners = defaultdict(set)
    for oid, entity in entities.items():
        if entity['record']['status']=='candidate':
            for nid in entity['members']:
                if entity['record']['category']=='transport_boundary' and member_owners[nid]:
                    continue
                active_owners[nid].add(oid)
    groups, entrance_audit = [], []
    previous = {g['osm_relation']:g for g in base.get('groups',[]) if 'osm_relation' in g}
    for oid, entity in sorted(entities.items()):
        rec = entity['record']
        if rec['status']!='candidate':
            continue
        generic = (rec['tags'].get('amenity')=='bus_station' or rec['tags'].get('building')=='transportation')
        for nid, proof in sorted(entity['members'].items()):
            entry = entries[nid]
            reasons = reject_reasons(entry,[m['role'] for m in proof],active_owners[nid]-{oid},None)
            if generic and entry['tags'].get('entrance') in {'yes','main','service'}:
                reasons = [x for x in reasons if x!='not_explicit_railway_entrance']
                if entry['tags'].get('entrance')=='service':
                    reasons.append('service_entrance_not_public')
            if not reasons and not rec['reasons']:
                entrance_anchor(net,dict(node=nid,point=entry['point']))
                rec['selected'].append(nid)
            entrance_audit.append(dict(facility=oid,node=nid,proof=proof,rejected=reasons,
                                       owners=sorted(active_owners[nid]),tags=entry['tags']))
        if rec['reasons'] or not rec['selected']:
            rec['status']='held'
            if not entity['members']:
                rec['reasons'].append('no_explicit_entrance_membership')
            elif not rec['selected']:
                rec['reasons'].append('no_eligible_ground_entrance')
            continue
        if not entity['representatives']:
            rec.update(status='held');rec['reasons'].append('no_explicit_facility_point');continue
        point = lambda n: dict(node=n,point=nodes[n]['point'],evidence_url=f'https://www.openstreetmap.org/node/{n}')
        old = previous.get(rec['osm_id']) if rec['osm_type']=='relation' else None
        if old and set(rec['selected'])=={e['node'] for e in old['entrances']}:
            group = old  # Preserve reviewed public IDs and exact entrance sets.
        else:
            group = dict(id=oid,osm_object=dict(type=rec['osm_type'],id=rec['osm_id']),
                name=rec['name'],evidence_url=f'https://www.openstreetmap.org/{rec["osm_type"]}/{rec["osm_id"]}',
                request_radius_m=500,station_points=[point(n) for n in sorted(entity['representatives'])],
                entrances=[point(n) for n in rec['selected']])
        rec.update(status='adopted',catalog_id=group['id']);groups.append(group)
    for rec in records.values():
        if rec['status']=='candidate':
            rec.update(status='held');rec['reasons'].append('no_eligible_facility_evidence')
        if rec['status']=='represented' and records[rec['represented_by']]['status']!='adopted':
            rec.update(status='held');rec['reasons'].append('parent_facility_held')
    return dict(schema='display_walk_facilities/v3',osm_source_sha256=data['pbf_sha256'],
                facilities=base['facilities'],groups=groups), list(records.values()), entrance_audit


def main():
    import psutil
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('inventory','supplement','base','network','output'):
        p.add_argument('--'+n,type=Path,required=True)
        if n!='output':p.add_argument('--'+n+'-sha256',required=n=='network')
    a=p.parse_args()
    if a.output.exists():p.error('use new output')
    started=time.perf_counter();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
    for n in ('inventory','supplement','base','network'):
        expected=getattr(a,n+'_sha256')
        if expected and sha(getattr(a,n))!=expected:raise ValueError('input SHA mismatch: '+n)
    data,supplement,base=map(read,(a.inventory,a.supplement,a.base))
    if sha(a.inventory)!=supplement['inventory_sha256']:raise ValueError('inventory/supplement mismatch')
    net=load_network(a.network,a.network_sha256)
    if not data['pbf_sha256']==supplement['pbf_sha256']==base['osm_source_sha256']==net['source']['sha256']:
        raise ValueError('source mismatch')
    manifest,records,audit=generate(data,supplement,base,net)
    a.output.mkdir(parents=True)
    for name,value in [('facilities',manifest),('facilities-audit',records),('entrances-audit',audit)]:
        (a.output/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
    digest=write_network(net,a.output/'network.json.gz',facilities=manifest)
    summary=dict(policy='explicit_OSM_identity_and_membership_only/v1',
        inputs=[dict(path=str(x),sha256=sha(x)) for x in (a.inventory,a.supplement,a.base,a.network)],
        network_sha256=digest,facilities_sha256=sha(a.output/'facilities.json'),
        objects=len(records),status=dict(Counter(r['status'] for r in records)),
        held_reasons=dict(Counter(x for r in records if r['status']=='held' for x in r['reasons'])),
        rejected_entrance_reasons=dict(Counter(x for r in audit for x in r['rejected'])),
        catalog_facilities=len(manifest['groups']),entrances=sum(len(g['entrances']) for g in manifest['groups']),
        seconds=time.perf_counter()-started,rss_bytes=psutil.Process().memory_info().rss,
        tiles_rebuilt=False,production_ready=False)
    (a.output/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':main()
