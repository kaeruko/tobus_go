"""Compare actual production image vs display-only overlay, local Docker only.

python -X utf8 api/benchmarks/osm_existing_lambda_2026_11_30/probe.py
Read-only traffic files must match traffic-inputs/verification.json. Real app
factory and existing /route are used; no network credentials or graph changes.
All output is preserved beneath .automation/osm-existing-lambda-deploy-2026-11-30.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import urllib.request
import urllib.parse
import urllib.error

ROOT=Path(__file__).resolve().parents[3]
FOLDER=ROOT/'.automation/osm-existing-lambda-deploy-2026-11-30'
HERE=Path(__file__).resolve().parent
BASE='314267685786.dkr.ecr.us-west-2.amazonaws.com/toeigo-api@sha256:ad4b8353231439eaaee7cdb2eb3f87eb97ad0825f153511b3eb898a0cfc1bb29'
QUERIES=[dict(alat=35.666884,alon=139.758506,blat=35.681236,blon=139.767125),
         dict(alat=35.710716,alon=139.797222,blat=35.710063,blon=139.812753),
         dict(alat=35.666884,alon=139.758506,blat=35.654214,blon=139.796514,bus_only=True)]
QUERIES=[dict(row,pref='shortTime',start_time='10:00',target_date_str='2026-11-30') for row in QUERIES]


def command(*args):
    p=subprocess.run(args,capture_output=True,text=True,encoding='utf8')
    if p.returncode:raise RuntimeError(f'{args[0]} {args[1]}: {p.stderr[-2000:]}')
    return p.stdout.strip()


def normalized(value):
    if isinstance(value,dict):
        return {key:normalized(item) for key,item in value.items() if key not in {'elapsed_seconds'}}
    if isinstance(value,list):return [normalized(item) for item in value]
    # Only presentation step UUIDs are non-deterministic; retain every other
    # identifier, stop, candidate ordering, metric, fare and timetable field.
    if isinstance(value,str) and re.fullmatch(r'step-[a-z_]+-[0-9a-f]{32}',value):
        return value.rsplit('-',1)[0]+'-<uuid>'
    return value


def trial(label,image,geometry, *, geometry_cases=None, facility_catalog=False,
          output_dir=None, expected_catalog=None, geometry_comparator=None):
    output_dir = FOLDER if output_dir is None else Path(output_dir)
    out=output_dir/(label+'.json')
    assert not out.exists(), 'Use a fresh label; preserve previous trials'
    args=['docker','run','-d','--memory','3008m','--memory-swap','3008m','--cpus','1.7',
          '--read-only','--tmpfs','/tmp:rw,nosuid,size=512m','--cap-drop','ALL',
          '--security-opt','no-new-privileges','-p','127.0.0.1::8080',
          '--mount',f'type=bind,source={FOLDER / "traffic-inputs"},target=/inputs,readonly',
          '--mount',f'type=bind,source={HERE / "serve.py"},target=/benchmark.py,readonly',
          '--entrypoint','/var/lang/bin/python',image,'/benchmark.py']
    started=time.perf_counter();cid=command(*map(str,args));result=dict(label=label,image=image)
    try:
        port=json.loads(command('docker','inspect',cid))[0]['NetworkSettings']['Ports']['8080/tcp'][0]['HostPort']
        def request(path,payload=None):
            req=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=json.dumps(payload).encode() if payload is not None else None,
                headers={'Content-Type':'application/json'} if payload is not None else {})
            start=time.perf_counter()
            try:
                with urllib.request.urlopen(req,timeout=120) as response:status,body=response.status,json.load(response)
            except urllib.error.HTTPError as error:status,body=error.code,json.load(error)
            return dict(http=status,body=body,ms=(time.perf_counter()-start)*1000)
        for attempt in range(300):
            state=json.loads(command('docker','inspect',cid))[0]['State']
            if not state['Running']:raise RuntimeError('Container exited before startup: '+json.dumps(state))
            try:
                ready=request('/profile/health')
                if ready['body']['ready']=='ready':break
            except OSError:
                if attempt==299:raise
                time.sleep(.2)
        result['startup_ms']=(time.perf_counter()-started)*1000;result['before']=ready['body']
        result['search_before']=[request('/route',query) for query in QUERIES]
        assert all(row['http']==200 and row['body'].get('candidates') for row in result['search_before']), result['search_before']
        if geometry:
            result['offset_ulp_differences']=[]
            def compare(expected,actual,stage,index):
                if geometry_comparator is None:
                    assert actual==expected
                else:
                    differences=geometry_comparator(expected,actual)
                    result['offset_ulp_differences'].extend(dict(stage=stage,case_index=index,**d) for d in differences)
            cases=geometry_cases if geometry_cases is not None else json.loads((ROOT/'.automation/osm-display-review-2026-11-29/full-area-integration/fixed-case-responses.json').read_text())
            def path(row):
                a,b=row['start'],row['end']
                query=dict(start_lat=a[0],start_lon=a[1],end_lat=b[0],end_lon=b[1])
                query.update({k:row[k] for k in ('start_facility_id','end_facility_id') if row.get(k)})
                return '/display/walk-geometry?'+urllib.parse.urlencode(query)
            result['geometry_cold']=request(path(cases[0]))
            assert result['geometry_cold']['http']==200
            compare(cases[0]['response'],result['geometry_cold']['body'],'cold',0)
            result['geometry_cases']=[]
            for index,expected in enumerate(cases):
                actual=request(path(expected))
                result['geometry_cases'].append(actual)
                assert actual['http']==200
                compare(expected['response'],actual['body'],'sequential',index)
            if facility_catalog:
                result['facility_catalog']=request('/display/walk-facilities')
                catalog=result['facility_catalog']
                assert catalog['http']==200 and catalog['body']['schema']=='display_walk_facilities_catalog/v1'
                assert catalog['body']['source']=='openstreetmap'
                assert catalog['body']['attribution']==cases[0]['response']['attribution']
                assert catalog['body']['license_url']==cases[0]['response']['license_url']
                if expected_catalog is not None:
                    if geometry_comparator is None:
                        if catalog['body'] != expected_catalog:
                            raise ValueError('candidate catalog response differs from validated artifact')
                    elif geometry_comparator(expected_catalog,catalog['body']):
                        raise ValueError('catalog must be entirely exact')
                known={g['id'] for g in catalog['body']['groups']}
                assert all(row[k] in known for row in cases for k in ('start_facility_id','end_facility_id') if row.get(k))
                result['unknown_facility']=request(path(dict(cases[0],end_facility_id='unknown')))
                assert result['unknown_facility']['http']==422 and result['unknown_facility']['body']=={'status':'unreviewed_facility'}
            result['ordinary_warm']=[]
            for index,row in enumerate(cases):
                if not any(row.get(k) for k in ('start_facility_id','end_facility_id')):
                    actual=request(path(row))
                    assert actual['http']==200
                    compare(row['response'],actual['body'],'ordinary_warm',index)
                    result['ordinary_warm'].append(actual)
            with ThreadPoolExecutor(max_workers=8) as pool:
                futures=[pool.submit(request,path(cases[i%len(cases)])) for i in range(32)]
                futures.append(pool.submit(request,'/route',QUERIES[0]))
                indices={future:index for index,future in enumerate(futures)}
                result['concurrent']=[None]*len(futures)
                try:
                    for future in as_completed(futures):
                        index=indices[future];actual=future.result()
                        result['concurrent'][index]=actual
                        assert actual['http']==200
                        if index<32:
                            compare(cases[index%len(cases)]['response'],actual['body'],'concurrent',index%len(cases))
                except BaseException:
                    for future in futures:future.cancel()
                    raise
            result['concurrent_geometry_validated']=32
        result['search_after']=[request('/route',query) for query in QUERIES]
        assert all(normalized(a['body'])==normalized(b['body']) for a,b in zip(result['search_before'],result['search_after'],strict=True)), 'Journey payload changed'
        result['after']=request('/profile/health')['body']
        result['passed']=True
    except Exception as error:
        result['passed']=False;result['error']=str(error);raise
    finally:
        log=subprocess.run(['docker','logs',cid],capture_output=True,text=True,encoding='utf8',check=True)
        (output_dir/(label+'.container.log')).write_text(log.stdout+log.stderr,encoding='utf8')
        result['state']=json.loads(command('docker','inspect',cid))[0]['State']
        out.write_text(json.dumps(result,indent=2),encoding='utf8')
        command('docker','stop','-t','2',cid);command('docker','rm',cid)
    print(json.dumps(dict(label=label,passed=True,startup_ms=result['startup_ms'],after=result['after'])))
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--repeat',type=int,default=1)
    parser.add_argument('--candidate-image',default='toeigo-osm-coexisting:20261130')
    args=parser.parse_args()
    repeat=args.repeat
    baseline=trial(f'baseline-prod{repeat}',BASE,False)
    candidate=trial(f'candidate-coexisting{repeat}',args.candidate_image,True)
    assert [normalized(row['body']) for row in baseline['search_before']]==[normalized(row['body']) for row in candidate['search_before']], 'Baseline/candidate journey difference'
    (FOLDER/f'coexistence-result-{repeat}.json').write_text(json.dumps(dict(passed=True,baseline_and_candidate_search_equal=True,
        before_after_search_equal=True,normalized_only=['elapsed_seconds','step UUID']),indent=2),encoding='utf8')


if __name__=='__main__':main()
