"""Compile reviewed group data, never infer membership from coordinate distance.

--inventory --supplement --base --network --network-sha256 --review --output
(new directory). Reuses frozen inventory and ground tiles. Writes audit,
facilities.json and a metadata-enriched network; no tile/PBF regeneration.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from display_walk_facilities import entrance_anchor
from display_walk_geometry import load_network, write_network


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def closure(relations, group):
    pending, seen, areas = [group], set(), set()
    while pending:
        rid = pending.pop()
        if rid in seen:
            continue
        seen.add(rid)
        row = relations[rid]  # Missing evidence fails closed.
        if row['tags'].get('public_transport') == 'stop_area_group':
            pending.extend(m['ref'] for m in row['members'] if m['type'] == 'r')
        elif row['tags'].get('public_transport') == 'stop_area':
            areas.add(rid)
        else:
            raise ValueError('unsupported group member relation')
    return areas


def reject_reasons(entry, roles, foreign, excluded):
    tags = entry['tags']
    reasons = []
    if not entry['ground_node_present']:
        reasons.append('absent_from_ground_network')
    if tags.get('railway') not in {'subway_entrance', 'train_station_entrance'}:
        reasons.append('not_explicit_railway_entrance')
    if foreign:
        reasons.append('other_railway_stop_area_membership')
    if tags.get('entrance') in {'entrance', 'exit', 'no'} or set(roles) & {'entry_only', 'exit_only'}:
        reasons.append('direction_limited_or_closed')
    if any(tags.get(k) in {'no', 'private', 'customers', 'permit'} for k in ('access', 'foot')):
        reasons.append('restricted_access')
    if tags.get('level', '0') != '0' or tags.get('layer', '0') != '0' or tags.get('indoor') == 'yes':
        reasons.append('non_ground_or_indoor_tag')
    if (any(k.startswith(('disused:', 'abandoned:', 'construction:')) for k in tags)
            or any(v in ' '.join(tags.values()).lower() for v in ('閉鎖', 'closed', 'construction'))):
        reasons.append('closure_or_construction')
    if excluded:
        reasons.append('explicit_review_exclusion')
    return reasons


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('inventory', 'supplement', 'base', 'network', 'review', 'output'):
        p.add_argument('--' + n, type=Path, required=True)
    p.add_argument('--network-sha256', required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('use a new output directory')
    read = lambda path: json.loads(path.read_text(encoding='utf-8-sig'))
    data, supplement, base, review = map(read, (a.inventory, a.supplement, a.base, a.review))
    if sha(a.inventory) != review['inventory_sha256'] or sha(a.inventory) != supplement['inventory_sha256']:
        raise ValueError('inventory SHA mismatch')
    net = load_network(a.network, a.network_sha256)
    if not data['pbf_sha256'] == supplement['pbf_sha256'] == base['osm_source_sha256'] == net['source']['sha256']:
        raise ValueError('OSM source mismatch')
    relations = {r['id']: r for r in data['relations'] + supplement['relations']}
    nodes = {n['id']: n for n in data['nodes']}
    entrances = {n['id']: n for n in data['entrances']}
    memberships = defaultdict(set)
    for rid, row in relations.items():
        if row['tags'].get('public_transport') == 'stop_area' and any(
            m['type'] == 'n' and nodes.get(m['ref'], {}).get('tags', {}).get('railway') == 'station'
            for m in row['members']
        ):
            for m in row['members']:
                if m['type'] == 'n':
                    memberships[m['ref']].add(rid)
    groups, audits = [], []
    for decision in review['stations']:
        gid = decision['osm_relation']
        if not decision['rationale'].strip():
            raise ValueError('review rationale required')
        areas = set(decision['reviewed_stop_areas'])
        all_areas = closure(relations, gid)
        if not areas <= all_areas:
            raise ValueError('reviewed area is not a group member')
        members, station_ids = defaultdict(list), set()
        for rid in areas:
            stations = [m['ref'] for m in relations[rid]['members'] if m['type'] == 'n'
                        and nodes.get(m['ref'], {}).get('tags', {}).get('railway') == 'station']
            if not stations:
                raise ValueError('railway station membership required')
            station_ids.update(stations)
            for m in relations[rid]['members']:
                if m['type'] == 'n' and m['ref'] in entrances:
                    members[m['ref']].append((rid, m['role']))
        selected, rows = [], []
        for nid, membership in sorted(members.items()):
            entry = entrances[nid]
            foreign = sorted(memberships[nid] - areas)
            exclusion = decision['excluded_entrances'].get(str(nid))
            reasons = reject_reasons(entry, [r for _, r in membership], foreign, exclusion)
            if not reasons:
                entrance_anchor(net, dict(node=nid, point=entry['point']))
                selected.append(nid)
            rows.append(dict(node=nid, point=entry['point'], tags=entry['tags'],
                             stop_areas=[r for r, _ in membership], foreign_areas=foreign,
                             rejected=reasons, exclusion=exclusion))
        if not selected:
            raise ValueError('no verified ground entrances: ' + decision['name'])
        point = lambda nid: dict(node=nid, point=nodes[nid]['point'],
                                 evidence_url=f'https://www.openstreetmap.org/node/{nid}')
        group = dict(id=f'osm-stop-area-group-{gid}', osm_relation=gid, name=decision['name'] + '駅（地上出入口）',
                     evidence_url=f'https://www.openstreetmap.org/relation/{gid}',
                     request_radius_m=decision['request_radius_m'],
                     station_points=[point(n) for n in sorted(station_ids)],
                     entrances=[point(n) for n in selected])
        previous = next((g for g in base.get('groups', []) if g['id'] == group['id']), None)
        if previous:
            if {e['node'] for e in previous['entrances']} != set(selected):
                raise ValueError('previous reviewed entrance set would change')
            group = previous
        groups.append(group)
        audits.append(dict(name=decision['name'], group=gid, reviewed_stop_areas=sorted(areas),
                           excluded_child_areas=sorted(all_areas - areas), selected=selected, rows=rows))
    manifest = dict(schema='display_walk_facilities/v2', osm_source_sha256=data['pbf_sha256'],
                    facilities=base['facilities'], groups=groups)
    a.output.mkdir(parents=True)
    (a.output / 'facilities.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf8')
    digest = write_network(net, a.output / 'network.json.gz', facilities=manifest)
    result = dict(inputs=[dict(path=str(x), sha256=sha(x)) for x in
                          (a.inventory, a.supplement, a.base, a.network, a.review)],
                  network_sha256=digest, facilities_sha256=sha(a.output / 'facilities.json'), stations=audits)
    (a.output / 'audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(dict(network_sha256=digest, stations=[dict(name=r['name'], selected=len(r['selected']),
                       rejected=len(r['rows'])-len(r['selected'])) for r in audits]), ensure_ascii=False))


if __name__ == '__main__':
    main()
