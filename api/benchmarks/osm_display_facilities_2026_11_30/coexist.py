"""Prepare a local-only image overlay and reuse the real app coexistence probe.

Run from repository root with --output NEW_DIRECTORY. No ECR push, AWS writes,
resource creation or production deployment. Reuses verified local traffic files
through hard links. Only two display modules and the display artifact change.
The resulting image is an experimental candidate, not a release authorization.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import subprocess

ROOT=Path(__file__).resolve().parents[3]
OLD=ROOT/'.automation/osm-existing-lambda-deploy-2026-11-30'
HERE=Path(__file__).resolve().parent
BASE='toeigo-osm-coexisting-release:20261130'
BASE_ID='sha256:b06cbb0ac58618fbd664147abc995d8eddbbad775d026a9ec84cf6d841279a46'
IMAGE='toeigo-osm-facility-review:20261130-exact-notices'
NETWORK_SHA='8fe36bd1474237a917c450e58c46f60a930226c21247614e88cd2c6b0b447add'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--image',default=IMAGE)
    p.add_argument('--package',type=Path,default=ROOT/'.automation/osm-facility-access-2026-11-30/public-candidate-hold')
    p.add_argument('--network',type=Path,default=ROOT/'.automation/osm-facility-access-2026-11-30/reviewed-network-exact-v2.json.gz')
    p.add_argument('--network-sha256',default=NETWORK_SHA)
    p.add_argument('--extra-cases',type=Path)
    a=p.parse_args();out=a.output.resolve()
    image=a.image
    network_sha=a.network_sha256
    if out.exists() or ROOT/'.automation' not in out.parents:
        p.error('output must be a new .automation directory')
    spec=importlib.util.spec_from_file_location('original_probe',ROOT/'api/benchmarks/osm_existing_lambda_2026_11_30/probe.py')
    probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
    if json.loads(probe.command('docker','image','inspect',BASE))[0]['Id']!=BASE_ID:
        raise ValueError('local baseline image mismatch')
    out.mkdir(parents=True)
    inputs=out/'traffic-inputs';inputs.mkdir()
    for f in (OLD/'traffic-inputs').iterdir():
        if f.is_file():
            os.link(f,inputs/f.name)
    context=out/'context';context.mkdir()
    for name in ('display_walk_geometry.py','display_walk_facilities.py'):
        shutil.copy2(ROOT/'api'/name,context/name)
    (context/'app').mkdir()
    shutil.copy2(ROOT/'api/app/display_walk_routes.py',context/'app/display_walk_routes.py')
    artifact=a.network
    if hashlib.sha256(artifact.read_bytes()).hexdigest()!=network_sha:
        raise ValueError('candidate network SHA mismatch')
    shutil.copy2(artifact,context/'network.json.gz')
    package=a.package
    for name in ('OSM-DATA-NOTICE.txt','artifact-manifest.json'):
        shutil.copy2(package/name,context/name)
    (context/'Dockerfile').write_text(f'''FROM {BASE}
COPY display_walk_geometry.py display_walk_facilities.py /var/task/
COPY app/display_walk_routes.py /var/task/app/
COPY network.json.gz /opt/osm-display/network.json.gz
COPY OSM-DATA-NOTICE.txt artifact-manifest.json /opt/osm-display/
ENV OSM_DISPLAY_NETWORK_SHA256={network_sha}
''',encoding='utf8')
    build=probe.command('docker','build','--pull=false','--network=none','-t',image,str(context))
    (out/'build.log').write_text(build,encoding='utf8')
    (out/'image.json').write_text(probe.command('docker','image','inspect',image),encoding='utf8')
    if a.prepare_only:
        previous=ROOT/'.automation/osm-facility-access-2026-11-30/coexist-final/context'
        for name in ('display_walk_geometry.py','display_walk_facilities.py','network.json.gz'):
            if hashlib.sha256((previous/name).read_bytes()).digest()!=hashlib.sha256((context/name).read_bytes()).digest():
                raise ValueError('tested source/data changed during notice packaging')
        checks=probe.command('docker','run','--rm','--network=none','--read-only','--entrypoint','sha256sum',image,
            '/var/task/display_walk_geometry.py','/var/task/display_walk_facilities.py',
            '/opt/osm-display/network.json.gz','/opt/osm-display/artifact-manifest.json','/opt/osm-display/OSM-DATA-NOTICE.txt')
        for name in ('display_walk_geometry.py','display_walk_facilities.py','network.json.gz','artifact-manifest.json','OSM-DATA-NOTICE.txt'):
            expected_sha=hashlib.sha256((context/name).read_bytes()).hexdigest()
            if not any(line.startswith(expected_sha+' ') and line.endswith('/'+name) for line in checks.splitlines()):
                raise ValueError('packaged image content mismatch: '+name)
        (out/'content-sha256.txt').write_text(checks+'\n',encoding='utf8')
        (out/'result.json').write_text(json.dumps(dict(no_deployment=True,release_ready=False,
            image=image,content_verified=True,source_and_network_identical_to_coexist_final=True,
            note='Metadata-only packaging; real app tests remain in coexist-final.'),indent=2),encoding='utf8')
        return
    probe.FOLDER=out
    baseline=probe.trial('baseline-current',BASE,True)
    sys.path.insert(0,str(ROOT/'api'))
    from display_walk_geometry import DisplayWalkGeometry,load_network
    expected=json.loads((ROOT/'.automation/osm-display-review-2026-11-29/full-area-integration/fixed-case-responses.json').read_text())
    service=DisplayWalkGeometry(load_network(artifact,network_sha))
    for i,row in enumerate(expected):
        result=service.geometry(row['start'],row['end'])
        if i!=2 and result!=row['response']:
            raise ValueError(f'previously normal geometry case {i} changed')
        if i==2 and (result['status']!='available' or result['endpoint_access'][0]['facility_id']!='osm-way-181032491'):
            raise ValueError('reviewed JR representative did not use a confirmed entrance')
        row['response']=result
    if a.extra_cases:
        for row in json.loads(a.extra_cases.read_text(encoding='utf-8-sig')):
            result=service.geometry(row['start'],row['end'],
                start_facility_id=row.get('start_facility_id'),end_facility_id=row.get('end_facility_id'))
            if result['status']!='available':
                raise ValueError('expected explicit group access is unavailable')
            expected.append(dict(row,response=result))
    # Reference math must use the same Linux/Python runtime as HTTP. Windows
    # libm can differ by a few ulps in the diagnostic haversine offsets.
    reference_script = '''import json,os,sys
from display_walk_geometry import DisplayWalkGeometry,load_network
s=DisplayWalkGeometry(load_network(os.environ['OSM_DISPLAY_NETWORK_PATH'],os.environ['OSM_DISPLAY_NETWORK_SHA256']))
rows=json.load(sys.stdin)
for r in rows:
 r['response']=s.geometry(r['start'],r['end'],start_facility_id=r.get('start_facility_id'),end_facility_id=r.get('end_facility_id'))
print(json.dumps(rows))
'''
    reference_process=subprocess.run(['docker','run','--rm','-i','--network=none','--read-only',
        '--entrypoint','/var/lang/bin/python',image,'-c',reference_script],
        input=json.dumps(expected),capture_output=True,text=True,encoding='utf8',check=True)
    reference=json.loads(reference_process.stdout)
    for i,(local,linux) in enumerate(zip(expected,reference,strict=True)):
        if i<4 and i!=2 and linux['response']!=local['response']:
            raise ValueError('normal reference changed across runtime')
        if linux['response']['status']!='available':
            raise ValueError('reference outdoor path unavailable')
    expected=reference
    (out/'candidate-expected-geometry.json').write_text(json.dumps(expected,ensure_ascii=False,indent=2),encoding='utf8')
    candidate=probe.trial('candidate-priority',image,True,geometry_cases=expected,facility_catalog=bool(a.extra_cases))
    equal=[probe.normalized(r['body']) for r in baseline['search_before']]==[probe.normalized(r['body']) for r in candidate['search_before']]
    result=dict(baseline_and_candidate_search_equal=equal,baseline=BASE_ID,
        candidate_image=image,network_sha256=network_sha,
        normalization=['elapsed_seconds','presentation step UUID'],
        expected_geometry_runtime='same candidate Linux image; exact JSON, no offset tolerance',
        no_deployment=True,coverage=f'3 fixed real searches, {len(expected)} geometry cases, concurrent 32 geometry + 1 search')
    (out/'result.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    if not equal:
        raise ValueError('journey payload mismatch')
    print(json.dumps(result))


if __name__=='__main__':
    main()
