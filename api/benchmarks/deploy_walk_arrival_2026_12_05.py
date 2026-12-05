"""Approved Place WALK-arrival release. prepare/deploy/validate --output NEW_DIR.

Reuse the proven image/RevisionId/configuration release guards. Never rebuild,
change Lambda configuration, retry a failing route, or fabricate geometry.
The first post-update requests are the three Place-aware legs in parallel.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent/'walk_timeout_2026_12_04'))
import deploy_production as release
import probe_http

ROOT = release.ROOT
PRODUCT = 'd4592e005ff4242637fb7783eee76b171dfe14f2'
CI = '47480044570'
IMAGE = 'sha256:608fdd94331dc668c5a71b7c9d66f26c37d0fd4a431f42b76e84eeea53d26344'
OLD = release.REGISTRY + '/toeigo-api@sha256:bd390cebdb16e3a409f878bbfe953c726d15e86e5b63ce77ec8c23e79beca719'
PLACE = 'ChIJCcnfSPOLGGART71iQ-NarM8'
EVIDENCE = ROOT/'.automation/walk-arrival-2026-12-05'
_http_run = probe_http.run
ORIGINAL_CASES = [dict(row) for row in probe_http.CASES]


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def source_gate():
    check(release.command('git','branch','--show-current') == 'main', 'Work must stay on main')
    head = release.command('git','rev-parse','HEAD')
    check(head == release.command('git','ls-remote','origin','refs/heads/main').split()[0], 'Remote/main differs')
    subprocess.run(['git','merge-base','--is-ancestor',PRODUCT,head],cwd=ROOT,check=True)
    for file in ('api/server.py','api/app/app_factory.py','api/app/display_walk_routes.py',
                 'api/app/services/walk_place_arrival.py','api/app/services/google_places.py',
                 'api/display_walk_geometry.py'):
        subprocess.run(['git','diff','--exit-code',PRODUCT,'--',file],cwd=ROOT,check=True)
    ci = json.loads(release.command('gh','api',f'repos/kaeruko/tobus_go/actions/runs/{CI}'))
    check(ci['head_sha'] == PRODUCT and ci['conclusion'] == 'success', 'Product CI not successful')
    check(release.command('gh','variable','get','TOKYO_API_AUTO_DEPLOY','--repo','kaeruko/tobus_go') == 'false', 'Auto deploy enabled')
    check(release.command('docker','image','inspect',IMAGE,'--format','{{.Id}}') == IMAGE, 'Tested image missing')
    sealed = json.loads((EVIDENCE/'sha256-manifest.json').read_text(encoding='utf8'))
    for file, expected in sealed.items():
        check(hashlib.sha256((EVIDENCE/file).read_bytes()).hexdigest() == expected, 'Validation evidence changed: '+file)
    proof = json.loads((EVIDENCE/'lambda-image-source.json').read_text(encoding='utf8'))
    for file, expected in proof['source_sha256'].items():
        check(hashlib.sha256((ROOT/'api'/file).read_bytes()).hexdigest() == expected, 'Image/source mismatch: '+file)
    return head


def aware_run(base, output, timeout=30, modes=('single','sequential','parallel')):
    check(probe_http.CASES == ORIGINAL_CASES, 'Probe inputs changed unexpectedly')
    try:
        probe_http.CASES[2] = dict(ORIGINAL_CASES[2], end_place_id=PLACE)
        return _http_run(base,output,30,modes)
    finally:
        probe_http.CASES[:] = [dict(row) for row in ORIGINAL_CASES]


def check_aware(folder, *, expected=True):
    rows = json.loads((folder/'summary.json').read_text(encoding='utf8'))
    for row in rows:
        wanted = 'available' if row['case'] < 2 or expected else 'no_ground_match'
        count = [7,34,20 if expected else 0][row['case']]
        check(row['http_status'] == 200 and row['status'] == wanted and row['points'] == count,
              'Unexpected walking response: '+str(row))
        check(row['seconds'] < 10, 'Product deadline exceeded')
        if row['case'] == 2 and expected:
            response = json.loads((folder/f"{row['mode']}-2.json").read_text(encoding='utf8'))
            arrival = response['place_arrivals'][1]
            check(arrival['place_id'] == PLACE and arrival['source'] == 'google_places'
                  and arrival['kind'] == 'provider_walk_arrival'
                  and arrival['unverified_connection'] is True
                  and 0 <= arrival['ground_projection_offset_m'] <= 15,
                  'Unverified arrival contract')
            check([35.674949,139.752703] not in response['points'], 'Invented building connector')


def prepare(out):
    check(not out.exists(), 'Keep prior evidence; use a new directory')
    source = source_gate()
    check(release.aws('sts','get-caller-identity','--query','Account') == '314267685786', 'Wrong AWS account')
    old,cfg = release.state(),release.config()
    check(old['Image'] == OLD and old['State'] == 'Active' and old['Update'] == 'Successful', 'Unexpected production state')
    check(cfg['Memory'] == 3008 and cfg['Timeout'] == 900 and cfg['Architecture'] == ['x86_64'], 'Unexpected resources')
    check(release.aws('lambda','get-function-url-config','--function-name',release.FUNCTION)['FunctionUrl'].rstrip('/') == release.BASE, 'Wrong production URL')
    out.mkdir(parents=True)
    release.save(out/'prepare.json',dict(source=source,product=PRODUCT,ci=CI,image=IMAGE,
        old=old,configuration_sha256=release.digest(cfg),
        resources=dict(memory=cfg['Memory'],timeout=cfg['Timeout']),
        rollback=dict(function=release.FUNCTION,region=release.REGION,image=OLD,use_current_revision_id=True)))
    _http_run(release.BASE,out/'before-http',30)
    aware_run(release.BASE,out/'before-aware',30)
    check_aware(out/'before-aware',expected=False)
    for capability,name in ((True,'new'),(False,'legacy')):
        search = release.http('/route',release.QUERY,capability=capability)
        check(bool(search['payload']['candidates']), 'Search candidates missing')
        release.save(out/f'before-search-{name}.json',search)
        release.save(out/f'before-catalog-{name}.json',release.http('/display/walk-facilities',capability=capability))
    check(release.state() == old and release.digest(release.config()) == release.digest(cfg), 'Production changed during prepare')
    release.save(out/'prepared.json',dict(status='PASS'))
    print('Preparation PASS; original and Place-aware baseline retained',flush=True)


def deploy(out):
    release.deploy(out)
    check_aware(out/'after-first-parallel')


def validate(out):
    prep = json.loads((out/'prepare.json').read_text(encoding='utf8'))
    installed = json.loads((out/'installed.json').read_text(encoding='utf8'))
    check(release.state() == installed and release.digest(release.config()) == prep['configuration_sha256'], 'Deployment drift')
    aware_run(release.BASE,out/'after-warm',30)
    check_aware(out/'after-warm')
    _http_run(release.BASE,out/'after-coordinate-only',30)
    for name in ('single','sequential','parallel'):
        for i in range(3):
            before = json.loads((out/f'before-http/{name}-{i}.json').read_text(encoding='utf8'))
            after = json.loads((out/f'after-coordinate-only/{name}-{i}.json').read_text(encoding='utf8'))
            check(before == after, 'Coordinate-only response changed')
            if i < 2:
                aware = json.loads((out/f'after-warm/{name}-{i}.json').read_text(encoding='utf8'))
                check(before == aware,'Existing walking geometry changed')
    for capability,name in ((True,'new'),(False,'legacy')):
        search = release.http('/route',release.QUERY,capability=capability)
        release.save(out/f'after-search-{name}.json',search)
        before = json.loads((out/f'before-search-{name}.json').read_text(encoding='utf8'))
        check(release.normalized(before['payload']) == release.normalized(search['payload']), 'Search results changed')
        catalog = release.http('/display/walk-facilities',capability=capability)
        release.save(out/f'after-catalog-{name}.json',catalog)
        check(catalog['payload'] == json.loads((out/f'before-catalog-{name}.json').read_text(encoding='utf8'))['payload'], 'Station catalog changed')
    check(release.state() == installed and release.digest(release.config()) == prep['configuration_sha256'], 'Post-validation drift')
    release.save(out/'result.json',dict(status='PASS',installed=installed,configuration_unchanged=True,
        coordinate_only_equal=9,existing_walk_equal=6,new_and_legacy_search_equal=True,catalogs_equal=True,
        court='available / 20 points / unverified entrance connection',rollback_image=OLD))
    print('Production validation PASS',flush=True)


# The reused deployment implementation performs the same RevisionId leases,
# temporary ECR authentication and immutable runnable-manifest verification.
release.IMAGE,release.OLD,release.PRODUCT,release.CI = IMAGE,OLD,PRODUCT,CI
release.DEST = release.REGISTRY+'/toeigo-api:walk-place-arrival-20261205'
release.source_gate,release.run = source_gate,aware_run

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['prepare','deploy','validate'])
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    globals()[args.stage](args.output)
