"""Local co-resident performance check for the exact validated 424-station artifact.

Uses only the previously saved local production image and traffic evidence.
No AWS calls, pull, push, deployment, dependency installation or data publication.
A missing image or evidence file is a hard failure, not a reason to substitute.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from benchmarks.osm_existing_lambda_2026_11_30 import probe
from benchmarks.osm_facility_batch_2026_11_30.prepare_release_candidate import PLAN_SHA, read
from benchmarks.osm_facility_batch_2026_11_30.verify_review_policy import INPUTS
from display_walk_geometry import DisplayWalkGeometry, load_network
from tokyo_osm_walk import CREDIT, CREDIT_URL
from benchmarks.osm_facility_batch_2026_11_30.http_compare import compare_geometry

CANDIDATE_SHA = '916ec00092fb085a7ef0018c07d4b8503194899b390b17c6062960da698bcba9'
BASELINE = 'toeigo-osm-coexisting-release:20261130'
BASELINE_REVISION = '4a3fa860c6c570f4a6e4d8c6741da1ab0d28f954'
PRODUCT_REVISION = '5f29ac88f859883dbe379249986d66c417dab07e'
OVERLAY = ('app/display_walk_routes.py', 'display_walk_facilities.py', 'display_walk_geometry.py')
TRAFFIC_SHA = {'app_data.pkl': 'ca84a9727f181c9cf0df481515d3bf533ff9126a04329584d0d4d918774132e2',
               'compiled.pkl.gz': 'bcfc2b446ab2ad2a8bfafa153cd7a68cc555c6b08cfac83b1a59dfc438e32100'}


def command(*args):
    return subprocess.check_output(args, cwd=ROOT)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def save(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)


def make_cases(plan, review, network):
    service = DisplayWalkGeometry(network)
    saved = [r for name, sha in INPUTS.items() for r in read(review / name, sha)]
    if len(saved) != 2744 or len(plan['fixed']) != 2744 or len(plan['extra']) != 96:
        raise ValueError('unexpected replay coverage')
    pool = defaultdict(list)
    for index, (row, expected) in enumerate(zip(saved, plan['fixed'], strict=True)):
        if expected['index'] != index:
            raise ValueError('frozen index mismatch')
        if expected['status'] == 'not_offered':
            continue
        arg = 'start_facility_id' if row.get('start_facility_id') else 'end_facility_id'
        group = expected['id']
        case = dict(start=row['start'], end=row['end'], **{arg: group})
        pool[expected['status'], row['origin_kind'], arg].append((case, expected['status']))
    # Deterministic spread across both directions and real/synthetic origins.
    selected = []
    for (status, kind, arg), rows in sorted(pool.items()):
        count = len(rows) if status == 'same_ground_node' else min(len(rows), 8 if status == 'available' else 2)
        indices = [i * len(rows) // count for i in range(count)]
        selected.extend(rows[i] for i in indices)
    # All 96 extra cases were already replayed in release validation. Include
    # a spread of new partition requests and ordinary coordinates in HTTP probes.
    for row in plan['extra'][::8]:
        arg = 'start_facility_id' if row['reverse'] else 'end_facility_id'
        selected.append((dict(start=row['start'], end=row['end'], **{arg: row['id']}), row['status']))
    ordinary = [r for r in saved if r['before'] is not None]
    for row in ordinary[::max(1, len(ordinary)//12)][:12]:
        selected.append((dict(start=row['start'], end=row['end']), row['before']['status']))
    cases, seen = [], set()
    for row, expected in selected:
        key = json.dumps(row, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        args = {k: row[k] for k in ('start_facility_id', 'end_facility_id') if k in row}
        result = service.geometry(row['start'], row['end'], **args)
        if result['status'] != expected:
            raise ValueError(f'candidate status mismatch: {row}')
        cases.append(dict(**row, response=result))
    if sum(r['response']['status'] == 'same_ground_node' for r in cases) != 2:
        raise ValueError('shared node fixtures missing')
    if not any(any(r.get(k, '').startswith('osm-station-partition-')
                   for k in ('start_facility_id', 'end_facility_id')) for r in cases):
        raise ValueError('partition fixture missing')
    # Cold request must actually load the candidate network and return geometry.
    cases.sort(key=lambda r: r['response']['status'] != 'available')
    if cases[0]['response']['status'] != 'available':
        raise ValueError('no cold success fixture')
    catalog = dict(schema='display_walk_facilities_catalog/v1', source='openstreetmap',
                   attribution=CREDIT, license_url=CREDIT_URL,
                   groups=service.facilities.group_catalog())
    if len(catalog['groups']) != 424:
        raise ValueError('candidate catalog size mismatch')
    return cases, catalog


def timing(rows):
    values = sorted(r['ms'] for r in rows)
    return dict(n=len(values), p50_ms=values[math.ceil(.5*len(values))-1],
                p95_ms=values[math.ceil(.95*len(values))-1],
                max_ms=values[-1], over_4000ms=sum(x > 4000 for x in values))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('network', 'review', 'plan', 'output'):
        p.add_argument('--'+key, type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('use a new output directory')
    if command('git', 'branch', '--show-current').decode().strip() != 'main':
        raise ValueError('main required')
    # New documentation/benchmark commits are allowed, but every product
    # overlay file must equal the already validated product revision.
    for path in OVERLAY:
        if command('git', 'show', 'HEAD:api/'+path) != command('git', 'show', PRODUCT_REVISION+':api/'+path):
            raise ValueError(f'product revision changed: {path}')
    changes = command('git', 'diff', '--name-only', BASELINE_REVISION, 'HEAD', '--', 'api').decode().splitlines()
    allowed = {'api/'+p for p in OVERLAY} | {'api/enrich_display_walk_network.py'}
    unexpected = [p for p in changes if not p.startswith(('api/tests/', 'api/benchmarks/')) and p not in allowed]
    if unexpected:
        raise ValueError(f'unreviewed product differences: {unexpected}')
    saved = json.loads((probe.FOLDER/'candidate-release-image.json').read_text(encoding='utf-8-sig'))[0]
    baseline = json.loads(command('docker', 'image', 'inspect', BASELINE))[0]
    if baseline['Id'] != saved['Id'] or baseline['Architecture'] != 'amd64' or baseline['Os'] != 'linux':
        raise ValueError('local baseline image identity mismatch')
    for name, sha in TRAFFIC_SHA.items():
        if digest(probe.FOLDER/'traffic-inputs'/name) != sha:
            raise ValueError(f'traffic checksum mismatch: {name}')
    network = load_network(args.network, CANDIDATE_SHA)
    plan = read(args.plan, PLAN_SHA)
    if network['facilities'] != plan['manifest']:
        raise ValueError('candidate manifest mismatch')
    cases, catalog = make_cases(plan, args.review, network)
    if len(cases) != 66:
        raise ValueError('frozen 66 HTTP cases required')
    previous = ROOT/'.automation/osm-facility-batch-2026-11-30/docker-validation-1/http-expectations.json'
    if json.dumps(json.loads(previous.read_text(encoding='utf8')),sort_keys=True) != json.dumps(dict(cases=cases,catalog=catalog),sort_keys=True):
        raise ValueError('frozen HTTP expected values changed')
    args.output.mkdir(parents=True)
    out = args.output.resolve()
    save(out/'http-expectations.json', dict(cases=cases, catalog=catalog))
    if digest(out/'http-expectations.json') != digest(previous):
        raise ValueError('frozen expected-value bytes changed')
    context = out/'context'
    context.mkdir()
    for path in OVERLAY:
        target = context/'code'/path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(command('git', 'show', PRODUCT_REVISION+':api/'+path))
    (context/'osm').mkdir()
    shutil.copyfile(args.network, context/'osm/network.json.gz')
    if digest(context/'osm/network.json.gz') != CANDIDATE_SHA:
        raise ValueError('context copy checksum mismatch')
    (context/'Dockerfile').write_text(
        f'FROM {BASELINE}\nCOPY code/ /var/task/\nCOPY osm/ /opt/osm-display/\n'
        f'ENV OSM_DISPLAY_NETWORK_PATH=/opt/osm-display/network.json.gz\n'
        f'ENV OSM_DISPLAY_NETWORK_SHA256={CANDIDATE_SHA}\n', encoding='utf8')
    # Local-only build. No RUN commands or dependency downloads.
    image = 'toeigo-osm-424-local:916ec000'
    with (out/'build.log').open('xb') as log:
        subprocess.run(['docker','build','--pull=false','--network=none','--platform=linux/amd64',
                        '-t',image,str(context)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    built = json.loads(command('docker','image','inspect',image))[0]
    save(out/'image-identities.json', dict(baseline=baseline['Id'],candidate=built['Id']))
    ordinary = [{k:v for k,v in row.items() if k!='response'} for row in cases
                if not any(row.get(k) for k in ('start_facility_id','end_facility_id'))]
    if len(ordinary) != 12:
        raise ValueError('12 identical ordinary performance requests required')
    reference_script = '''import json,os,sys
sys.path.insert(0,'/var/task')
from display_walk_geometry import DisplayWalkGeometry,load_network
s=DisplayWalkGeometry(load_network(os.environ['OSM_DISPLAY_NETWORK_PATH'],os.environ['OSM_DISPLAY_NETWORK_SHA256']))
rows=json.load(sys.stdin)
for r in rows:r['response']=s.geometry(r['start'],r['end'])
print(json.dumps(rows))
'''
    reference=subprocess.run(['docker','run','--rm','-i','--network=none','--read-only',
        '--entrypoint','/var/lang/bin/python',baseline['Id'],'-c',reference_script],
        input=json.dumps(ordinary),capture_output=True,text=True,encoding='utf8',check=True)
    old_cases=json.loads(reference.stdout)
    if [{k:v for k,v in r.items() if k!='response'} for r in old_cases] != ordinary:
        raise ValueError('baseline performance inputs changed')
    save(out/'baseline-http-expectations.json',old_cases)
    old = probe.trial('baseline', baseline['Id'], True, geometry_cases=old_cases,
                      output_dir=out,geometry_comparator=compare_geometry)
    new = probe.trial('candidate', built['Id'], True, geometry_cases=cases,
                      facility_catalog=True, expected_catalog=catalog, output_dir=out,
                      geometry_comparator=compare_geometry)
    if [probe.normalized(r['body']) for r in old['search_before']] != [probe.normalized(r['body']) for r in new['search_before']]:
        raise ValueError('baseline/candidate journey difference')
    if new['concurrent_geometry_validated'] != 32:
        raise ValueError('concurrent geometry not fully validated')
    if probe.normalized(new['concurrent'][-1]['body']) != probe.normalized(new['search_before'][0]['body']):
        raise ValueError('concurrent search mismatch')
    summary = dict(passed=True, production_changed=False, deployment_authorized=False,
                   candidate_sha256=CANDIDATE_SHA, cases=len(cases), statuses=dict(Counter(r['response']['status'] for r in cases)),
                   catalog_groups=424, search_equal=True,
                   baseline_startup_ms=old['startup_ms'], candidate_startup_ms=new['startup_ms'],
                   baseline_memory=old['after']['memory'], candidate_memory=new['after']['memory'],
                   candidate_first_geometry_ms=new['geometry_cold']['ms'],
                   candidate_catalog_ms=new['facility_catalog']['ms'],
                   # First case was already requested; omit it from uncached aggregate.
                   uncached_geometry=timing(new['geometry_cases'][1:]),
                   cached_concurrent_geometry=timing(new['concurrent'][:32]),
                   concurrent_search_ms=new['concurrent'][-1]['ms'],
                   baseline_search_ms=[r['ms'] for r in old['search_before']],
                   candidate_search_ms=[r['ms'] for r in new['search_before']])
    summary['comparison_policy']='endpoint_offsets_m elements only: adjacent finite float <= 1 ULP; all other geometry JSON strict'
    summary['accepted_offset_differences']=new['offset_ulp_differences']
    summary['baseline_accepted_offset_differences']=old['offset_ulp_differences']
    summary['baseline_first_geometry_ms']=old['geometry_cold']['ms']
    summary['shared_ordinary_cases']=len(ordinary)
    summary['baseline_ordinary_uncached']=timing(old['geometry_cases'][1:])
    shared_new=[actual for row,actual in zip(cases,new['geometry_cases'],strict=True)
                if not any(row.get(k) for k in ('start_facility_id','end_facility_id'))]
    # The baseline's first ordinary OD was its cold request. Compare the same
    # remaining 11 ODs, not 11 old requests against 12 new requests.
    summary['candidate_ordinary_uncached']=timing(shared_new[1:])
    summary['shared_ordinary_uncached_indices']=list(range(1,len(ordinary)))
    summary['baseline_ordinary_warm']=timing(old['ordinary_warm'])
    summary['candidate_ordinary_warm']=timing(new['ordinary_warm'])
    save(out/'summary.json', summary)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
