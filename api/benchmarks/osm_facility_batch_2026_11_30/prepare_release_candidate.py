"""Materialize and verify the fixed offline station release plan.

The plan is an explicitly reviewed input, not a remote release or deployment.
Compare every fixed case with the independent trial, including held cases.
No new routing edges, no migration of stale station IDs, no automatic fallback.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from display_walk_geometry import DisplayWalkGeometry, load_network, write_network
from display_walk_facilities import validate_manifest, validate_entrances
from benchmarks.osm_facility_batch_2026_11_30.verify_review_policy import NETWORK_SHA, INPUTS

PLAN_SHA = 'c02506a146b7c84ab93a4a3f83e975f4ba0185de973dbbdf5ac72cd692da3508'


def read(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f'checksum mismatch: {path}')
    return json.loads(raw)


def validate_plan(net, plan):
    if (plan['schema'] != 'offline_station_release_plan/v1'
            or plan['network_sha256'] != NETWORK_SHA):
        raise ValueError('unexpected release plan provenance')
    manifest = plan['manifest']
    if manifest['facilities'] != net['facilities']['facilities']:
        raise ValueError('automatic polygon policy changed')
    validate_manifest(net, manifest)
    validate_entrances(net, manifest)
    old = {g['id']: g for g in net['facilities']['groups']}
    new = {g['id']: g for g in manifest['groups']}
    mappings = {m['id']: m for m in plan['mapping']}
    if set(mappings) != set(new) or len(mappings) != len(plan['mapping']):
        raise ValueError('release plan identity mismatch')
    by_source = defaultdict(list)
    for gid, row in new.items():
        sources = mappings[gid]['source_ids']
        if not sources or len(sources) != len(set(sources)):
            raise ValueError(f'invalid source mapping: {gid}')
        for source in sources:
            if old[source]['request_radius_m'] != row['request_radius_m']:
                raise ValueError(f'changed radius: {gid}')
            by_source[source].append(row)
        for field in ('station_points', 'entrances'):
            if any(not any(p in old[s][field] for s in sources) for p in row[field]):
                raise ValueError(f'new or modified source point: {gid}/{field}')
        if 'osm_partition' in row:
            if f'osm-relation-{row["osm_partition"]["parent_relation"]}' not in sources:
                raise ValueError(f'partition parent missing: {gid}')
        elif gid not in sources:
            raise ValueError(f'nonpartition identity changed: {gid}')
    entries = [e['node'] for g in new.values() for e in g['entrances']]
    if len(new) != 424 or len(entries) != 1486 or len(set(entries)) != len(entries):
        raise ValueError('unexpected candidate coverage')
    if len({g['name'] for g in new.values()}) != len(new):
        raise ValueError('ambiguous candidate label')
    if sum('osm_partition' in g for g in new.values()) != 48:
        raise ValueError('unexpected partition count')
    return old, new, by_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('network', 'review', 'plan', 'output', 'report'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.report.exists() or args.output.resolve() == args.report.resolve():
        parser.error('use distinct new output and report files')
    plan = read(args.plan, PLAN_SHA)
    net = load_network(args.network, NETWORK_SHA)
    old, new, by_source = validate_plan(net, plan)
    candidate = dict(net, facilities=plan['manifest'])
    trial = DisplayWalkGeometry(candidate)
    saved = [r for filename, digest in INPUTS.items()
             for r in read(args.review / filename, digest)]
    if len(saved) != len(plan['fixed']) or len(saved) != 2744 or len(plan['extra']) != 96:
        raise ValueError('unexpected evaluation coverage')
    counts, extras = Counter(), Counter()
    successful, tested = set(), set()
    for i, (row, expected) in enumerate(zip(saved, plan['fixed'])):
        reverse = bool(row.get('start_facility_id'))
        arg = 'start_facility_id' if reverse else 'end_facility_id'
        gid = row['group']
        if row.get(arg) != gid or expected['index'] != i:
            raise ValueError(f'invalid frozen case identity: {i}')
        if row['before'] is not None:
            ordinary = trial.geometry(row['start'], row['end'])
            if ordinary != row['before']:
                raise ValueError(f'ordinary coordinate regression: {i}')
        station = row['start'] if reverse else row['end']
        nodes = {e['node'] for e in old[gid]['station_points'] if e['point'] == station}
        if not nodes:
            raise ValueError(f'unknown source station point: {i}')
        matched = [g for g in by_source[gid]
                   if nodes & {p['node'] for p in g['station_points']}]
        if len(matched) != 1:
            status, actual_id = 'not_offered', None
        else:
            group, = matched
            actual_id = group['id']
            tested.add(actual_id)
            result = trial.geometry(row['start'], row['end'], **{arg: actual_id})
            status = result['status']
            if status in {'available', 'same_ground_node'}:
                access = result['endpoint_access'][0 if reverse else 1]
                if (access['facility_id'] != actual_id or
                        access['osm_node_id'] not in {e['node'] for e in group['entrances']}):
                    raise ValueError(f'wrong destination entrance: {i}')
                successful.add(actual_id)
        if (status, actual_id) != (expected['status'], expected['id']):
            raise ValueError(f'fixed case {i}: expected {expected}, got {actual_id} / {status}')
        counts[status] += 1
        if (i + 1) % 100 == 0:
            print(f'fixed cases {i+1}/{len(saved)}', flush=True)
    for i, row in enumerate(plan['extra']):
        gid = row['id']
        arg = 'start_facility_id' if row['reverse'] else 'end_facility_id'
        if gid not in new:
            raise ValueError(f'unknown extra candidate: {i}')
        result = trial.geometry(row['start'], row['end'], **{arg: gid})
        if result['status'] != row['status']:
            raise ValueError(f'extra case {i}: expected {row["status"]}, got {result["status"]}')
        tested.add(gid)
        extras[result['status']] += 1
        if result['status'] in {'available', 'same_ground_node'}:
            access = result['endpoint_access'][0 if row['reverse'] else 1]
            if access['facility_id'] != gid or access['osm_node_id'] not in {e['node'] for e in new[gid]['entrances']}:
                raise ValueError(f'wrong extra destination entrance: {i}')
            successful.add(gid)
    if tested != set(new):
        raise ValueError('untested destination')
    # No artifact is written until all actual product-class cases match.
    sha = write_network(net, args.output, facilities=plan['manifest'])
    loaded = load_network(args.output, sha)
    if (loaded['tiles'] != net['tiles'] or loaded['source'] != net['source']
            or loaded['bounds'] != net['bounds'] or loaded['facilities'] != plan['manifest']):
        raise ValueError('artifact roundtrip mismatch')
    summary = dict(candidate_sha256=sha, plan_sha256=PLAN_SHA, source_network_sha256=NETWORK_SHA,
                   groups=len(new), entrances=1486, tested=len(tested), successful=len(successful),
                   fixed=dict(counts), extra=dict(extras), unchanged_tiles=len(net['tiles']),
                   ordinary_exact_matches=sum(r['before'] is not None for r in saved),
                   production_changed=False, deployment_authorized=False)
    with args.report.open('x', encoding='utf8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
