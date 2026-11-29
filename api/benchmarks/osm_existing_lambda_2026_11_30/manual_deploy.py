"""Explicit, gated update of ONLY the existing Tokyo Lambda image.

Run only under the user's manual deployment authorization. Existing account,
function, base image, CI revision, data SHA, license offer and local tests are
pinned. No function/config/alias/resource creation or S3 writes. Any failure
stops; a failed post-deploy check rolls this image back with a revision guard.
Raw operational evidence stays in .automation, never stdout credentials.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

from probe import QUERIES, normalized

ROOT=Path(__file__).resolve().parents[3]
FOLDER=ROOT/'.automation/osm-existing-lambda-deploy-2026-11-30'
REGION='us-west-2'
FUNCTION='toeigo-api'
ACCOUNT='314267685786'
REVISION='a082658ca25d3172f718a85aef5cd6a95dbc5ade'
CI_REVISION='4a3fa860c6c570f4a6e4d8c6741da1ab0d28f954'
CI='46278218158'
REGISTRY=ACCOUNT+'.dkr.ecr.'+REGION+'.amazonaws.com'
OLD=REGISTRY+'/toeigo-api@sha256:ad4b8353231439eaaee7cdb2eb3f87eb97ad0825f153511b3eb898a0cfc1bb29'
LOCAL='toeigo-osm-coexisting-release:20261130'
TAG='osm-display-4a3fa86-747819f7-20261130'
CONFIG_QUERY='{Memory:MemorySize,Timeout:Timeout,Architecture:Architectures,EphemeralStorage:EphemeralStorage,RevisionId:RevisionId,LastModified:LastModified,S3:{Bucket:Environment.Variables.S3_BUCKET_NAME,PrebuiltKey:Environment.Variables.S3_PREBUILT_KEY,CompiledKey:Environment.Variables.S3_GTFS_STATE_KEY,Version:Environment.Variables.GTFS_DATA_VERSION},Runtime:Runtime}'


def command(*args, input=None):
    process=subprocess.run(args,input=input,capture_output=True,text=True,encoding='utf8')
    if process.returncode:raise RuntimeError(f'{args[0]} {args[1]} failed: {process.stderr[-1500:]}')
    return process.stdout.strip()


def aws(*args):
    raw=command('aws',*args,'--region',REGION,'--output','json')
    return json.loads(raw) if raw else {}


def save(name,data):
    (FOLDER/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')


def source_gate():
    assert command('git','branch','--show-current')=='main'
    assert command('git','rev-parse','HEAD')==REVISION
    assert command('git','ls-remote','origin','refs/heads/main').split()[0]==REVISION
    ci=json.loads(command('gh','run','view',CI,'--repo','kaeruko/tobus_go','--json','conclusion,headSha,status,jobs'))
    assert ci['conclusion']=='success' and ci['status']=='completed' and ci['headSha']==CI_REVISION,ci
    assert len(ci['jobs'])==8 and all(job['status']=='completed' and job['conclusion']=='success' for job in ci['jobs'])
    # Explicitly authorized metadata-only fast-forward, not a generic exception:
    # retain the successful CI SHA, prove ancestry, the exact one-line version
    # change, and identity of the ENTIRE API tree on every gate invocation.
    command('git','merge-base','--is-ancestor',CI_REVISION,REVISION)
    assert command('git','rev-list','--count',CI_REVISION+'..'+REVISION)=='1'
    assert command('git','diff','--name-only',CI_REVISION,REVISION).splitlines()==['pubspec.yaml']
    old_lines=command('git','show',CI_REVISION+':pubspec.yaml').splitlines()
    new_lines=command('git','show',REVISION+':pubspec.yaml').splitlines()
    assert len(old_lines)==len(new_lines)
    assert [(old,new) for old,new in zip(old_lines,new_lines) if old!=new]==[('version: 1.0.46+56','version: 1.0.47+56')]
    api_tree=command('git','rev-parse',CI_REVISION+':api')
    assert api_tree==command('git','rev-parse',REVISION+':api')
    pinned_image=json.loads((FOLDER/'candidate-release-image.json').read_text(encoding='utf-8-sig'))[0]['Id']
    assert command('docker','image','inspect',LOCAL,'--format','{{.Id}}')==pinned_image
    assert command('gh','variable','get','TOKYO_API_AUTO_DEPLOY','--repo','kaeruko/tobus_go')=='false'
    # Preserve the original worktree and staged review, rather than demand a
    # destructive clean checkout to deploy the separately prepared context.
    for args,name in [(('diff','--cached','--binary'),'staged-before.patch'),(('diff','--binary'),'android-before.patch')]:
        raw=subprocess.check_output(['git',*args],cwd=ROOT)
        assert raw==(FOLDER/name).read_bytes(),name
    with (FOLDER/'resume-a082658/source-gates.jsonl').open('a',encoding='utf8') as file:
        file.write(json.dumps(dict(checked_at=datetime.now(timezone.utc).isoformat(),main_revision=REVISION,
            ci_revision=CI_REVISION,ci_run=CI,ci_jobs=8,api_tree=api_tree,image=pinned_image,
            exact_version_only_change=True,auto_deploy=False))+'\n')


def image_config():
    return aws('lambda','get-function','--function-name',FUNCTION,'--query','{Image:Code.ResolvedImageUri,Revision:Configuration.RevisionId}')


def request(url,payload=None):
    req=urllib.request.Request(url,data=json.dumps(payload).encode() if payload is not None else None,
        headers={'Content-Type':'application/json'} if payload is not None else {})
    started=time.perf_counter()
    try:
        with urllib.request.urlopen(req,timeout=120) as response:status,body=response.status,json.load(response)
    except urllib.error.HTTPError as error:status,body=error.code,json.load(error)
    return dict(http=status,body=body,ms=(time.perf_counter()-started)*1000)


def main():
    assert not (FOLDER/'manual-deploy-result.json').exists(), 'Never overwrite a deployment record'
    source_gate()
    assert aws('sts','get-caller-identity','--query','Account')==ACCOUNT
    before=json.loads((FOLDER/'production-config-before.json').read_text(encoding='utf-8-sig'))
    config=aws('lambda','get-function-configuration','--function-name',FUNCTION,'--query',CONFIG_QUERY)
    assert config==before,'Production configuration drifted'
    old=image_config();assert old['Image']==OLD and old['Revision']==before['RevisionId']
    for name in ('coexistence-result.json','coexistence-result-2.json','coexistence-result-3.json','coexistence-result-4.json'):
        assert json.loads((FOLDER/name).read_text())['passed'],name
    offer=json.loads((FOLDER/'public-distribution-check.json').read_text())
    assert offer['anonymous_download_verified'] and offer['odbl_notice_published']
    digest='747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d'
    assert offer['sha256']==digest
    assert hashlib.sha256((FOLDER/'context/osm/network.json.gz').read_bytes()).hexdigest()==digest
    s3=aws('s3api','get-object','--bucket',before['S3']['Bucket'],'--key',before['S3']['CompiledKey'],str(FOLDER/'gtfs-state-predeploy.json'))
    state=json.loads((FOLDER/'gtfs-state-predeploy.json').read_text())
    approved=json.loads((FOLDER/'traffic-inputs/state.json').read_text())
    for key in ('sha256','compiled_state_key','compiled_state_sha256'):
        assert state[key]==approved[key],'GTFS data changed'
    base=aws('lambda','get-function-url-config','--function-name',FUNCTION)['FunctionUrl'].rstrip('/')
    queries=[dict(row,target_date_str='2026-11-27') for row in QUERIES]
    health=request(base+'/healthz');assert health['http']==200 and health['body']['ok'] is True and health['body']['status']=='ready'
    searches=[request(base+'/route',row) for row in queries]
    assert all(row['http']==200 and row['body'].get('candidates') for row in searches)
    save('production-smoke-before.json',dict(health=health,queries=queries,searches=searches))
    auth=FOLDER/'docker-auth';auth.mkdir(exist_ok=True)
    password=command('aws','ecr','get-login-password','--region',REGION)
    try:
        command('docker','--config',str(auth),'login','--username','AWS','--password-stdin',REGISTRY,input=password)
        del password
        destination=REGISTRY+'/toeigo-api:'+TAG
        command('docker','tag',LOCAL,destination)
        # Preserve full push output but never credentials.
        log=command('docker','--config',str(auth),'push',destination)
        (FOLDER/'manual-image-push.log').write_text(log,encoding='utf8')
    finally:
        command('docker','--config',str(auth),'logout',REGISTRY)
    image=aws('ecr','describe-images','--repository-name','toeigo-api','--image-ids','imageTag='+TAG)['imageDetails'][0]
    media=aws('ecr','batch-get-image','--repository-name','toeigo-api','--image-ids','imageTag='+TAG)['images'][0]['imageManifestMediaType']
    assert media in ('application/vnd.docker.distribution.manifest.v2+json','application/vnd.oci.image.manifest.v1+json')
    new=REGISTRY+'/toeigo-api@'+image['imageDigest']
    save('rollback-plan.json',dict(function=FUNCTION,region=REGION,old_image=OLD,new_image=new,
        method='update-function-code using the current RevisionId; never modify configuration or data',source_revision=REVISION,ci_revision=CI_REVISION,ci_run=CI))
    source_gate();assert image_config()==old,'Lambda changed before update'
    result=dict(source_revision=REVISION,ci_revision=CI_REVISION,ci_run=CI,old_image=OLD,new_image=new)
    updated=False
    try:
        # The sole production mutation: image only, protected against drift.
        update=aws('lambda','update-function-code','--function-name',FUNCTION,'--image-uri',new,'--revision-id',old['Revision'],
                   '--query','{RevisionId:RevisionId,LastModified:LastModified}')
        updated=True
        command('aws','lambda','wait','function-updated','--function-name',FUNCTION,'--region',REGION)
        assert image_config()['Image']==new
        health=request(base+'/healthz');assert health['http']==200 and health['body']['ok'] is True and health['body']['status']=='ready'
        cases=json.loads((ROOT/'.automation/osm-display-review-2026-11-29/full-area-integration/fixed-case-responses.json').read_text())
        geometry=[]
        import urllib.parse
        for row in cases:
            a,b=row['start'],row['end']
            response=request(base+'/display/walk-geometry?'+urllib.parse.urlencode(dict(start_lat=a[0],start_lon=a[1],end_lat=b[0],end_lon=b[1])))
            assert response['http']==200 and response['body']==row['response'],response
            geometry.append(response)
        after_search=[request(base+'/route',row) for row in queries]
        assert all(row['http']==200 and row['body'].get('candidates') for row in after_search)
        assert [normalized(row['body']) for row in searches]==[normalized(row['body']) for row in after_search], 'Production journey payload changed'
        current=aws('lambda','get-function-configuration','--function-name',FUNCTION,'--query',CONFIG_QUERY)
        for key in ('Memory','Timeout','Architecture','EphemeralStorage','S3','Runtime'):
            assert current[key]==before[key],key
        assert command('gh','variable','get','TOKYO_API_AUTO_DEPLOY','--repo','kaeruko/tobus_go')=='false'
        source_gate()
        save('production-smoke-after.json',dict(health=health,geometry=geometry,queries=queries,searches=after_search,config=current))
        result.update(passed=True,search_equal=True,osm_four_cases_equal=True,configuration_and_data_references_unchanged=True,auto_deploy=False)
    except Exception as error:
        result.update(passed=False,error=str(error),production_update_started=updated)
        if updated:
            current=image_config()
            if current['Image']==new:
                aws('lambda','update-function-code','--function-name',FUNCTION,'--image-uri',OLD,'--revision-id',current['Revision'],
                    '--query','{RevisionId:RevisionId,LastModified:LastModified}')
                command('aws','lambda','wait','function-updated','--function-name',FUNCTION,'--region',REGION)
                result['rolled_back']=image_config()['Image']==OLD
            else:
                result['rollback_blocked']='Concurrent image change; do not overwrite another deployment'
        raise
    finally:
        save('manual-deploy-result.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
