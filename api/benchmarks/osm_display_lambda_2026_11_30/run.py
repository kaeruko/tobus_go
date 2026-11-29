"""Local Linux container probes; never creates/updates AWS resources.

Run from repo root with Python 3.12 and Docker Desktop (Linux engine):
  python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/run.py build
  python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/run.py test --trial trial1
Logs/results/context go beneath .automation/osm-display-lambda-2026-11-30.
The only mounted input is the SHA-pinned display artifact, read only. Container
has no AWS credentials, no transit graph, and no repository directory mount.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import shutil
import socket
import statistics
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
EVIDENCE = ROOT / '.automation/osm-display-lambda-2026-11-30'
OLD = ROOT / '.automation/osm-display-review-2026-11-29'
ARTIFACT = OLD / 'baseline-network.json.gz'
DIGEST = '747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d'
IMAGE = 'toeigo-osm-display-local:20261130'


def command(*args):
    result = subprocess.run(args, capture_output=True, text=True, encoding='utf8')
    if result.returncode:
        raise RuntimeError(f'{args[0]} {args[1]} failed ({result.returncode}): {result.stderr[-2000:]}')
    return result.stdout.strip()


def save(path, value):
    path.write_text(json.dumps(value, indent=2), encoding='utf8')


def request(port, path, payload=None):
    req = urllib.request.Request(f'http://127.0.0.1:{port}{path}',
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={'Content-Type': 'application/json'} if payload is not None else {})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            status, body = response.status, json.load(response)
    except urllib.error.HTTPError as error:
        status, body = error.code, json.load(error)
    return dict(http=status, body=body, milliseconds=(time.perf_counter()-start)*1000)


def url(a, b):
    return '/display/walk-geometry?' + urllib.parse.urlencode(dict(
        start_lat=a[0], start_lon=a[1], end_lat=b[0], end_lon=b[1]))


def event(path):
    parsed = urllib.parse.urlsplit(path)
    return dict(version='2.0', routeKey='$default', rawPath=parsed.path, rawQueryString=parsed.query,
        headers={'host': 'localhost'}, requestContext=dict(accountId='local', apiId='local',
            domainName='localhost', domainPrefix='localhost', requestId='local-probe', routeKey='$default',
            stage='$default', timeEpoch=0, http=dict(method='GET', path=parsed.path, protocol='HTTP/1.1',
                sourceIp='127.0.0.1', userAgent='local-probe')), isBase64Encoded=False)


def build():
    context = EVIDENCE / 'context'
    context.mkdir(exist_ok=False)
    code = context / 'code'
    (code / 'app').mkdir(parents=True)
    for name in ('display_walk_geometry.py', 'tokyo_osm_walk.py', 'walking_access.py', 'route_engine.py', 'app/display_walk_routes.py'):
        shutil.copyfile(ROOT / 'api' / name, code / name)
    shutil.copyfile(HERE / 'bench_server.py', code / 'bench_server.py')
    for name in ('Dockerfile', 'requirements.txt'):
        shutil.copyfile(HERE / name, context / name)
    with (EVIDENCE / 'docker-build.log').open('w', encoding='utf8') as log:
        result = subprocess.run(['docker','build','--platform','linux/amd64','--progress=plain',
            '-t',IMAGE,str(context)],stdout=log,stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError('Docker build failed; see docker-build.log')
    save(EVIDENCE / 'image.json', json.loads(command('docker','image','inspect',IMAGE)))
    print('Built local Linux image; no push or AWS resource modification.')


def probe(label, memory, cpus, mode='http', cold_parallel=1, bad_sha=False):
    target = EVIDENCE / f'{label}.json'
    if target.exists():
        raise ValueError('Use a new trial name')
    mount = f'type=bind,source={ARTIFACT.resolve()},target=/opt/osm/network.json.gz,readonly'
    args = ['docker','run','-d','--read-only','--tmpfs','/tmp:rw,nosuid,size=64m',
        '--memory',f'{memory}m','--memory-swap',f'{memory}m','--cpus',str(cpus),
        '--cap-drop','ALL','--security-opt','no-new-privileges',
        '-p','127.0.0.1::8080','--mount',mount,
        '-e','OSM_DISPLAY_NETWORK_PATH=/opt/osm/network.json.gz',
        '-e','OSM_DISPLAY_NETWORK_SHA256='+('0'*64 if bad_sha else DIGEST)]
    if mode=='http':
        args += ['--entrypoint','/var/lang/bin/python',IMAGE,'bench_server.py']
    else:
        args += [IMAGE]
    started = time.perf_counter()
    cid = command(*args)
    result = dict(label=label, memory_mb=memory, cpus=cpus, mode=mode, cold_parallel=cold_parallel)
    def call(path):
        if mode=='http':
            return request(port,path)
        outer = request(port,'/2015-03-31/functions/function/invocations',event(path))
        assert outer['http']==200, outer
        response = outer['body']
        return dict(http=response['statusCode'], body=json.loads(response['body']), milliseconds=outer['milliseconds'])
    try:
        inspect = json.loads(command('docker','inspect',cid))[0]
        port = int(inspect['NetworkSettings']['Ports']['8080/tcp'][0]['HostPort'])
        # RIE startup readiness uses the first real invocation; HTTP uses /profile.
        if mode=='http':
            for attempt in range(200):
                if not json.loads(command('docker','inspect',cid))[0]['State']['Running']:
                    raise RuntimeError('Container stopped before ready')
                try:
                    before = call('/profile/health'); break
                except (OSError, ValueError):
                    if attempt==199: raise
                    time.sleep(.05)
            result['ready_ms'] = (time.perf_counter()-started)*1000
            result['before'] = before['body']
        else:
            for attempt in range(200):
                try:
                    with socket.create_connection(('127.0.0.1',port),timeout=.25):
                        break
                except OSError:
                    if attempt==199: raise
                    time.sleep(.05)
        cases = json.loads((OLD/'full-area-integration/fixed-case-responses.json').read_text())
        first = url(cases[0]['start'],cases[0]['end'])
        with ThreadPoolExecutor(max_workers=cold_parallel) as pool:
            cold = list(pool.map(lambda _:call(first),range(cold_parallel)))
        result['cold'] = cold
        result['start_to_first_result_ms'] = (time.perf_counter()-started)*1000
        if bad_sha:
            assert all(row['http']==503 and row['body']=={'status':'unavailable'} for row in cold)
        else:
            for row in cold:
                assert row['http']==200 and row['body']==cases[0]['response'], row
            # Real production display endpoint: all four pinned cases.
            checked = [call(url(row['start'],row['end'])) for row in cases]
            for expected,actual in zip(cases,checked,strict=True):
                assert actual['http']==200 and actual['body']==expected['response']
            result['four_cases'] = checked
            # Samples include available and unavailable paths, not just cache hits.
            reference = json.loads((OLD/'baseline-isolated-after.runtime.json').read_text())
            paths = ['/display/walk-geometry?'+urllib.parse.urlencode(row['parameters'])
                for row in reference['samples'] if row['phase']!='cached']
            result['mixed'] = [call(path) for path in paths]
            if mode=='http':
                for concurrency in (1, 8, 16):
                    batch_start = time.perf_counter()
                    with ThreadPoolExecutor(max_workers=concurrency) as pool:
                        rows = list(pool.map(lambda i:call(paths[i%len(paths)]),range(64)))
                    assert all(row['http']==200 for row in rows)
                    result[f'warm_c{concurrency}'] = dict(wall_ms=(time.perf_counter()-batch_start)*1000, samples=rows)
                result['outside'] = call(url([0,0],cases[0]['end']))
                assert result['outside']['body']['status']=='outside_coverage'
                result['invalid'] = call(first.replace('start_lat=35.666884','start_lat=nan'))
                assert result['invalid']['http']==422
        result['after'] = call('/profile/health')['body']
        assert result['after']['loads']['loads']>=1
        result['passed'] = True
    except Exception as error:
        result['passed'] = False
        result['error'] = str(error)
        raise
    finally:
        result['container_state'] = json.loads(command('docker','inspect',cid))[0]['State']
        log = subprocess.run(['docker','logs',cid], capture_output=True, text=True, encoding='utf8', check=True)
        (EVIDENCE / f'{label}.container.log').write_text(log.stdout + log.stderr,encoding='utf8')
        save(target,result)
        command('docker','stop','-t','2',cid)
        command('docker','rm',cid)
    print(json.dumps({key:value for key,value in result.items() if key in ('label','passed','ready_ms','start_to_first_result_ms','after')}))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['build','test'])
    parser.add_argument('--trial',default='first')
    args=parser.parse_args()
    assert hashlib.sha256(ARTIFACT.read_bytes()).hexdigest()==DIGEST
    assert command('git','branch','--show-current')=='main'
    if args.mode=='build':
        build();return
    for memory, cpus in ((512,.29),(1024,.58)):
        for repeat in range(3):
            probe(f'{args.trial}-{memory}-cold{repeat}',memory,cpus)
    # HTTP multi-thread environment exposes duplicate lazy loads; distinct from
    # ordinary Event Lambda, which handles one synchronous invocation per env.
    probe(f'{args.trial}-1024-parallel-cold2',1024,.58,cold_parallel=2)
    probe(f'{args.trial}-1024-rie',1024,.58,mode='rie')
    probe(f'{args.trial}-1024-bad-sha',1024,.58,bad_sha=True)
    started=time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i:probe(f'{args.trial}-env4-{i}',512,.29,mode='rie'),range(4)))
    save(EVIDENCE/f'{args.trial}-env4-group.json',dict(environments=4,wall_ms=(time.perf_counter()-started)*1000))


if __name__=='__main__':
    main()
