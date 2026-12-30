"""Seed only the synthetic initial release in the disposable bucket."""
from control import a, call, cfg, update, pins, event
import json
a.start()
result=call("builder",event,"initial-build")["body"]
key=result["manifest_sha256"]
raw=a.s3.get_object(Bucket=a.source,Key='gtfs/toei/staging/manifests/'+key+'.json')['Body'].read()
a.check(a.sha(raw)==key,'stage')
stage=json.loads(raw)
draft=stage['draft']
a.check(draft['sha256']==a.read_path(a.v/'current.json')['source_sha256'],'fixture')
for ref in draft['artifacts'].values():
    k=ref['key']
    a.s3.copy_object(Bucket=a.dest,Key=k,CopySource=dict(Bucket=a.source,Key=k),IfNoneMatch='*')
evidence={}
for label in draft['publication']['blockers']:
    proof=a.canonical(dict(check=label,stage_sha256=key,passed=True,simulation=a.prefix))
    evidence[label]=a.sha(proof)
    a.put('gtfs/toei/production/evidence/'+a.sha(proof)+'.json',proof)
receipt=dict(decision='approved',bucket=a.dest,function_arn=a.arn('api'),api_code_sha256=cfg('api')['CodeSha256'],
    previous_sha256=a.sha(b'isolated-bootstrap'),stage_sha256=key,evidence=evidence)
a.put('gtfs/toei/production/approvals/'+a.sha(a.canonical(receipt))+'.json',a.canonical(receipt))
manifest=a.canonical(dict(schema='toei-gtfs-production/v1',sha256=draft['sha256'],object_key=draft['object_key'],stage=stage,approval=receipt))
anchor=a.sha(manifest)
snapshot='gtfs/toei/production/manifests/'+anchor+'.json'
a.put(snapshot,manifest)
a.put('gtfs/toei/state.json',manifest)
update('api',TOEI_GTFS_NATIVE_MODE='native-v3-production',GTFS_DATA_VERSION=draft['sha256'],S3_GTFS_STATE_KEY=snapshot,
       S3_PREBUILT_KEY=draft['artifacts']['completed_graph']['key'])
for k in ('reviewer','publisher'):update(k,TOEI_WEEKLY_ANCHOR=anchor)
update('builder',LAB_FEED='incident')
a.save('anchor.json',pins())
print('seed ready')
