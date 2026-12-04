"""Deploy only the already tested walking startup image, then compare production.

Run prepare / deploy / validate sequentially with --output NEW_EVIDENCE_DIRECTORY
(prepare creates it). Failed stages stop; never rebuild, change configuration,
retry routes, or roll back automatically. User authorized this release separately.
The rollback image and expected RevisionId are retained before the update.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen

from probe_http import run, CASES

if not __debug__:
    raise RuntimeError('Release gates require assertions; do not use optimized Python')

ROOT = Path(__file__).resolve().parents[3]
REGION = 'us-west-2'
FUNCTION = 'toeigo-api'
REGISTRY = '314267685786.dkr.ecr.us-west-2.amazonaws.com'
BASE = 'https://bzmpzqtr7kvczwgmyxlbrfkx6q0cldpy.lambda-url.us-west-2.on.aws'
IMAGE = 'sha256:35713641657415f4f6f320b2040fb5172c7cc778b63181f217f3a7761381dd6a'
OLD = REGISTRY + '/toeigo-api@sha256:505febc9454ee5f247b2f03ba0ce7ef4e70f4a3fc80efb54ea96ff7fdf6835e0'
DEST = REGISTRY + '/toeigo-api:walk-startup-isolation-20261204'
PRODUCT = '381ebad411505d2efae06f47fb99d3fb17e1f1fa'
CI = '47334029375'
QUERY = dict(alat='35.7085984', alon='139.8045672', blat='35.6749492',
    blon='139.75270279999998', pref='fewTransfers', bus_only=False,
    transport_scope=['toei_bus', 'toei_subway'], start_time='11:53', target_date_str='2026-12-04')


def command(*args):
    raw = subprocess.check_output(args, cwd=ROOT)
    try:
        return raw.decode('utf-8-sig').strip()
    except UnicodeDecodeError:
        return raw.decode('cp932').strip()  # AWS CLI native Windows stdout encoding.


def aws(*args):
    return json.loads(command('aws', *args, '--region', REGION, '--output', 'json', '--no-cli-pager'))


def save(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)


def state():
    return aws('lambda', 'get-function', '--function-name', FUNCTION,
        '--query', '{Image:Code.ResolvedImageUri,Revision:Configuration.RevisionId,State:Configuration.State,Update:Configuration.LastUpdateStatus}')


def config():
    # Never persist environment values or credentials; compare a digest only.
    return aws('lambda', 'get-function-configuration', '--function-name', FUNCTION,
        '--query', '{Memory:MemorySize,Timeout:Timeout,Architecture:Architectures,Storage:EphemeralStorage,Role:Role,Environment:Environment,ImageConfig:ImageConfigResponse,Vpc:VpcConfig,Tracing:TracingConfig}')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def source_gate():
    assert command('git', 'branch', '--show-current') == 'main'
    head = command('git', 'rev-parse', 'HEAD')
    assert head == command('git', 'ls-remote', 'origin', 'refs/heads/main').split()[0]
    subprocess.run(['git', 'merge-base', '--is-ancestor', PRODUCT, head], cwd=ROOT, check=True)
    for p in ('api/server.py', 'api/app/app_factory.py', 'api/app/display_walk_routes.py'):
        subprocess.run(['git', 'diff', '--exit-code', PRODUCT, '--', p], cwd=ROOT, check=True)
    ci = json.loads(command('gh', 'api', f'repos/kaeruko/tobus_go/actions/runs/{CI}'))
    assert ci['head_sha'] == PRODUCT and ci['conclusion'] == 'success'
    assert command('gh', 'variable', 'get', 'TOKYO_API_AUTO_DEPLOY', '--repo', 'kaeruko/tobus_go') == 'false'
    assert command('docker', 'image', 'inspect', IMAGE, '--format', '{{.Id}}') == IMAGE
    return head


def http(path, body=None, *, capability=True):
    headers = {'Content-Type': 'application/json', 'X-App-City': 'tokyo'}
    if capability:
        headers['X-ToeiGo-Walk-Display'] = 'nonblocking-v1'
    req = Request(BASE + path, data=None if body is None else json.dumps(body).encode(), headers=headers)
    t = time.perf_counter()
    with urlopen(req, timeout=60) as response:
        result = json.load(response)
        assert response.status == 200
        return dict(payload=result, seconds=time.perf_counter()-t,
                    request_id=response.headers.get('x-amzn-RequestId'))


def normalized(value):
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items() if k != 'step_id'}
    if isinstance(value, list):
        return [normalized(v) for v in value]
    return value


def manifest(selector):
    result = aws('ecr', 'batch-get-image', '--repository-name', FUNCTION, '--image-ids', selector)
    assert not result.get('failures') and len(result['images']) == 1, 'ECR lookup failed'
    row = result['images'][0]
    raw = row['imageManifest']
    assert 'sha256:' + hashlib.sha256(raw.encode()).hexdigest() == row['imageId']['imageDigest']
    return row, json.loads(raw)


def prepare(out):
    assert not out.exists(), 'Existing attempt; inspect evidence before resuming'
    source = source_gate()
    assert aws('sts', 'get-caller-identity', '--query', 'Account') == '314267685786'
    old, cfg = state(), config()
    assert old['Image'] == OLD and old['State'] == 'Active' and old['Update'] == 'Successful'
    assert cfg['Memory'] == 3008 and cfg['Timeout'] == 900 and cfg['Architecture'] == ['x86_64']
    actual_url = aws('lambda', 'get-function-url-config', '--function-name', FUNCTION)['FunctionUrl']
    assert actual_url.rstrip('/') == BASE
    out.mkdir(parents=True)
    save(out/'prepare.json', dict(source=source, ci=CI, image=IMAGE, old=old,
        configuration_sha256=digest(cfg), resources=dict(memory=cfg['Memory'], timeout=cfg['Timeout']),
        rollback=dict(function=FUNCTION, region=REGION, image=OLD, use_current_revision_id=True)))
    run(BASE, out/'before-http', 60)
    for capability, name in ((True, 'new'), (False, 'legacy')):
        search = http('/route', QUERY, capability=capability)
        assert search['payload']['candidates']
        save(out/f'before-search-{name}.json', search)
        save(out/f'before-catalog-{name}.json', http('/display/walk-facilities', capability=capability))
    assert state() == old and digest(config()) == digest(cfg), 'Production changed during prepare'
    save(out/'prepared.json', dict(status='PASS'))
    print('Preparation PASS; fixed production baseline and rollback retained', flush=True)


def deploy(out):
    assert json.loads((out/'prepared.json').read_text())['status'] == 'PASS'
    assert not (out/'deployment-plan.json').exists(), 'Existing deployment attempt; inspect state'
    prep = json.loads((out/'prepare.json').read_text())
    assert source_gate() == prep['source'] and state() == prep['old']
    assert digest(config()) == prep['configuration_sha256']
    # Auth is temporary and never written into retained evidence or command args.
    with tempfile.TemporaryDirectory(prefix='toeigo-walk-ecr-') as auth:
        password = subprocess.check_output(['aws', 'ecr', 'get-login-password', '--region', REGION])
        try:
            subprocess.run(['docker', '--config', auth, 'login', '--username', 'AWS',
                            '--password-stdin', REGISTRY], input=password, check=True)
            subprocess.run(['docker', 'tag', IMAGE, DEST], check=True)
            subprocess.run(['docker', '--config', auth, 'push', DEST], check=True)
        finally:
            del password
            subprocess.run(['docker', '--config', auth, 'logout', REGISTRY], check=True)
    outer, data = manifest('imageTag=walk-startup-isolation-20261204')
    child = outer
    if 'manifests' in data:
        runnable = [x for x in data['manifests'] if x.get('platform') == {'architecture':'amd64', 'os':'linux'}]
        assert len(runnable) == 1
        for item in data['manifests']:
            if item is not runnable[0]:
                assert item.get('platform') == {'architecture':'unknown','os':'unknown'}
                assert item.get('annotations', {}).get('vnd.docker.reference.type') == 'attestation-manifest'
                assert item['annotations']['vnd.docker.reference.digest'] == runnable[0]['digest']
        child, data = manifest('imageDigest='+runnable[0]['digest'])
    assert data.get('schemaVersion') == 2 and 'config' in data and 'layers' in data
    assert IMAGE in (outer['imageId']['imageDigest'], child['imageId']['imageDigest'], data['config']['digest'])
    new = REGISTRY + '/toeigo-api@' + child['imageId']['imageDigest']
    save(out/'manifest-proof.json', dict(tested=IMAGE, outer=outer['imageId']['imageDigest'],
        runnable=child['imageId']['imageDigest'], config=data['config']['digest']))
    assert source_gate() == prep['source'] and state() == prep['old']
    assert digest(config()) == prep['configuration_sha256']
    save(out/'deployment-plan.json', dict(old=prep['old'], new=new, source=prep['source'],
        rollback_image=OLD, configuration_sha256=prep['configuration_sha256']))
    result = aws('lambda', 'update-function-code', '--function-name', FUNCTION,
        '--image-uri', new, '--revision-id', prep['old']['Revision'], '--query', '{RevisionId:RevisionId}')
    save(out/'update-response.json', result)
    print('Lambda code update submitted; waiting for Active/Successful', flush=True)
    deadline = time.monotonic()+180
    while True:
        installed = state()
        assert installed['Update'] != 'Failed' and installed['State'] != 'Failed', installed
        if installed['Update'] == 'Successful' and installed['State'] == 'Active':
            break
        assert time.monotonic() < deadline, 'Lambda update deadline exceeded'
        time.sleep(2)
    assert installed['Image'] == new and digest(config()) == prep['configuration_sha256']
    save(out/'installed.json', installed)
    # FIRST requests after updating: do not warm transit or display before this.
    run(BASE, out/'after-first-parallel', 60, ['parallel'])
    print('First post-update parallel requests retained', flush=True)


def validate(out):
    prep = json.loads((out/'prepare.json').read_text())
    installed = json.loads((out/'installed.json').read_text())
    assert state() == installed and digest(config()) == prep['configuration_sha256']
    run(BASE, out/'after-warm', 60)
    for name in ('parallel-0', 'parallel-1', 'parallel-2'):
        before = json.loads((out/'before-http'/f'{name}.json').read_text())
        after = json.loads((out/'after-first-parallel'/f'{name}.json').read_text())
        assert before == after, f'Geometry changed: {name}'
    for capability, name in ((True, 'new'), (False, 'legacy')):
        search = http('/route', QUERY, capability=capability)
        save(out/f'after-search-{name}.json', search)
        before = json.loads((out/f'before-search-{name}.json').read_text())
        assert normalized(before['payload']) == normalized(search['payload']), f'Search changed: {name}'
        catalog = http('/display/walk-facilities', capability=capability)
        save(out/f'after-catalog-{name}.json', catalog)
        assert catalog['payload'] == json.loads((out/f'before-catalog-{name}.json').read_text())['payload']
    assert state() == installed and digest(config()) == prep['configuration_sha256']
    save(out/'result.json', dict(status='PASS', installed=installed, configuration_unchanged=True,
        geometry_equal=3, new_and_legacy_search_equal=True, catalogs_equal=True,
        negative_case_2='no_ground_match', rollback_image=OLD))
    print('Production response comparison PASS', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['prepare', 'deploy', 'validate'])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    globals()[args.stage](args.output)
