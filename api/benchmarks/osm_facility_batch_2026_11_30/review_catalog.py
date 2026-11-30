"""Offline catalog partition audit: membership first, names only as a merge veto.

Produces proposed partitions, not a routable manifest or a released catalog.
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
}


def name(tags):
    for k in ('name:ja', 'name', 'name:en', 'name:ja-Hira', 'name:ja_rm'):
        v = tags.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def station_name(tags):
    if tags.get('railway') in {'station', 'halt'} or tags.get('amenity') == 'bus_station':
        return name(tags)
    return None


def leaf_areas(relations, rid, trail=frozenset()):
    if rid in trail or rid not in relations:
        raise ValueError(f'incomplete/cyclic relation {rid}')
    row = relations[rid]
    kind = row['tags'].get('public_transport')
    if kind == 'stop_area':
        return {rid}
    if kind != 'stop_area_group':
        return set()
    return set().union(*(leaf_areas(relations, m['ref'], trail | {rid})
                         for m in row['members'] if m['type'] == 'r'))


def inspect(manifest, inventory, supplement, audit):
    relations = {r['id']: r for r in inventory['relations'] + supplement['relations']}
    nodes = {r['id']: r for r in inventory['nodes']}
    ways = {r['id']: r for r in inventory['ways']}
    records = {r['catalog_id']: r for r in audit if r['status'] == 'adopted'}
    if set(records) != {g['id'] for g in manifest['groups']}:
        raise ValueError('adopted audit and catalog mismatch')
    results = []
    for g in manifest['groups']:
        rec = records[g['id']]
        pp = {p['node']: p for p in g['station_points']}
        ee = {p['node']: p for p in g['entrances']}
        if set(ee) != set(rec['selected']):
            raise ValueError(f'entrance audit mismatch: {g["id"]}')
        item = dict(id=g['id'], original_name=g['name'], category=rec['category'],
                    old_entrances=len(ee), partitions=[], held=[])
        if rec['category'] != 'station_group':
            names = {station_name(nodes[n]['tags']) for n in pp if n in nodes} - {None}
            new_name = name(rec['tags'])
            if rec['category'] == 'stop_area' and len(names) == 1:
                new_name = next(iter(names))
            if not new_name and len(names) == 1:
                new_name = next(iter(names))
            if not new_name or len(names) > 1:
                item['action'] = 'hold_unnamed_or_ambiguous'
            else:
                item['action'] = 'retain' if new_name == g['name'] else 'rename'
                item['partitions'].append(dict(name=new_name, area_ids=[],
                                               station_nodes=sorted(pp), entrance_nodes=sorted(ee)))
        else:
            areas = leaf_areas(relations, rec['osm_id'])
            partition = defaultdict(lambda: dict(areas=set(), points=set(), entries=set()))
            owners = defaultdict(set)
            all_names = set()
            for aid in sorted(areas):
                members = relations[aid]['members']
                node_ids = {m['ref'] for m in members if m['type'] == 'n'}
                points, entries = set(pp) & node_ids, set(ee) & node_ids
                names = {station_name(obj['tags']) for m in members
                         if (obj := (nodes if m['type'] == 'n' else ways if m['type'] == 'w' else {}).get(m['ref']))} - {None}
                all_names.update(names)
                if not points and not entries:
                    continue
                if len(names) != 1:
                    item['held'].append(dict(area=aid, names=sorted(names),
                        station_nodes=sorted(points), entrance_nodes=sorted(entries),
                        reason='missing_or_multiple_station_names'))
                    for n in entries:
                        owners[n].add(None)
                    continue
                key = next(iter(names))
                part = partition[key]
                part['areas'].add(aid)
                part['points'].update(points)
                part['entries'].update(entries)
                for n in entries:
                    owners[n].add(key)
            item['station_names'] = sorted(all_names)
            for key, part in sorted(partition.items()):
                eligible = sorted(n for n in part['entries'] if owners[n] == {key})
                if not part['points'] or not eligible:
                    item['held'].append(dict(areas=sorted(part['areas']), name=key,
                                            reason='no_station_point_or_exclusive_entrance'))
                    continue
                item['partitions'].append(dict(name=key, area_ids=sorted(part['areas']),
                    station_nodes=sorted(part['points']), entrance_nodes=eligible))
            item['action'] = 'split' if len(all_names) > 1 else 'review_group'
            if (len(all_names) == 1 and len(item['partitions']) == 1
                    and set(item['partitions'][0]['entrance_nodes']) == set(ee)
                    and set(item['partitions'][0]['station_nodes']) == set(pp)
                    and not item['held']):
                item['action'] = 'retain' if item['partitions'][0]['name'] == g['name'] else 'rename'
        item['retained_entrances'] = len({n for p in item['partitions'] for n in p['entrance_nodes']})
        results.append(item)
    return results


def prepare_candidates(rows, inventory, manifest):
    """Build diagnostic destinations with stable evidence-derived keys.

    Labels are not identity. No proximity merge, no cross-parent merge, no
    generated station names for unnamed buildings. A literal subtitle can be
    folded only with an exact shared station Wikidata tag.
    """
    import copy
    nodes = {r['id']: r for r in inventory['nodes']}
    groups = {r['id']: r for r in manifest['groups']}
    candidates, aliases = [], []
    for row in rows:
        original = groups[row['id']]
        parts = copy.deepcopy(row['partitions'])
        if len(parts) == 2:
            a, b = sorted(parts, key=lambda p: len(p['name']))
            suffix = b['name'][len(a['name']):]
            if (b['name'].startswith(a['name']) and suffix.startswith('〈')
                    and suffix.endswith('〉') and a['area_ids'] and b['area_ids']):
                identities = [
                    {nodes[n]['tags'].get('wikidata') for n in part['station_nodes']}
                    for part in (a, b)
                ]
                if len(identities[0]) == 1 and identities[0] == identities[1] and None not in identities[0]:
                    parts = [dict(
                        name=a['name'], aliases=[b['name']],
                        **{field: sorted(set(a[field]) | set(b[field]))
                           for field in ('area_ids', 'station_nodes', 'entrance_nodes')},
                    )]
                    aliases.append(dict(source=row['id'], names=[a['name'], b['name']],
                                        wikidata=next(iter(identities[0]))))
        for part in parts:
            areas = part['area_ids']
            # Diagnostic stable key: unchanged original retains its identity,
            # partitions are keyed by the explicit parent + ordered child IDs.
            key = row['id'] + '/' + ('-'.join(map(str, areas)) if areas else 'original')
            station_points = [p for p in original['station_points'] if p['node'] in part['station_nodes']]
            entrances = [p for p in original['entrances'] if p['node'] in part['entrance_nodes']]
            if (len(station_points) != len(part['station_nodes'])
                    or len(entrances) != len(part['entrance_nodes'])
                    or not station_points or not entrances):
                raise ValueError(f'partition evidence mismatch: {key}')
            same_scope = (len(station_points) == len(original['station_points'])
                          and len(entrances) == len(original['entrances'])
                          and row['action'] in {'retain', 'rename'})
            candidates.append(dict(
                **part, key=key, source_id=row['id'], label=part['name'],
                station_points=station_points, entrances=entrances,
                request_radius_m=original['request_radius_m'],
                retains_original_scope=same_scope,
            ))
    names = defaultdict(list)
    for part in candidates:
        names[part['name']].append(part)
    for name, parts in names.items():
        if len(parts) == 1:
            continue
        for part in parts:
            operators = sorted({
                nodes[n]['tags'].get('operator')
                for n in part['station_nodes'] if n in nodes
            } - {None})
            if operators:
                detail = '・'.join(operators)
            else:
                tags = [nodes[n]['tags'] for n in part['entrance_nodes'] if n in nodes]
                entrance_names = sorted({t.get('name:ja') or t.get('name') or t.get('ref')
                                         for t in tags} - {None})
                if not entrance_names:
                    raise ValueError(f'no evidence to distinguish duplicate destination: {part["key"]}')
                detail = '入口：' + '・'.join(entrance_names)
            part['label'] = f'{name}（{detail}）'
    if len({p['key'] for p in candidates}) != len(candidates):
        raise ValueError('duplicate partition key')
    if len({p['label'] for p in candidates}) != len(candidates):
        raise ValueError('duplicate destination labels require additional evidence')
    return candidates, aliases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in INPUTS:
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('use new output')
    inputs = {}
    for key, digest in INPUTS.items():
        raw = getattr(args, key).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'input SHA mismatch: {key}')
        inputs[key] = json.loads(raw)
    if (inputs['manifest']['osm_source_sha256'] != inputs['inventory']['pbf_sha256']
            or inputs['supplement']['pbf_sha256'] != inputs['inventory']['pbf_sha256']
            or inputs['supplement']['inventory_sha256'] != INPUTS['inventory']):
        raise ValueError('OSM evidence source mismatch')
    rows = inspect(**inputs)
    duplicate_names = Counter(p['name'] for r in rows for p in r['partitions'])
    summary = dict(actions=dict(Counter(r['action'] for r in rows)),
        partitions=sum(len(r['partitions']) for r in rows),
        original_entrances=sum(r['old_entrances'] for r in rows),
        retained_entrances=sum(r['retained_entrances'] for r in rows),
        duplicate_names={k: v for k, v in duplicate_names.items() if v > 1},
        production_ready=False)
    with args.output.open('x', encoding='utf8') as output:
        json.dump(dict(summary=summary, inputs=INPUTS, rows=rows), output,
                  ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
