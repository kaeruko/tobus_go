import lab as a
import json,time,base64
event={"source":"eventbridge-scheduler"}
def cfg(k):
    a.check(a.made(k),'ownership')
    c=a.lam.get_function_configuration(FunctionName=a.name(k))
    a.check(c['FunctionArn']==a.arn(k) and c['Environment']['Variables']['S3_BUCKET_NAME']==a.dest,'scope')
    return c
def update(k,**changes):
    c=cfg(k)
    v=c['Environment']['Variables']
    if all(v.get(key)==value for key,value in changes.items()):return
    v.update(changes)
    a.lam.update_function_configuration(FunctionName=a.name(k),RevisionId=c['RevisionId'],Environment=dict(Variables=v))
    a.lam.get_waiter('function_updated').wait(FunctionName=a.name(k),WaiterConfig=dict(Delay=2,MaxAttempts=60))
    a.check(cfg(k)['Environment']['Variables']==v,'update')
def call(k,payload,label,fail=False):
    cfg(k)
    res=a.lam.invoke(FunctionName=a.name(k),Payload=a.canonical(payload),InvocationType='RequestResponse',LogType='Tail')
    body=json.loads(res['Payload'].read())
    record=dict(body=body,request=res['ResponseMetadata']['RequestId'],tail=base64.b64decode(res['LogResult']).decode(errors='replace'))
    a.save(label+'.json',record)
    print(label,str(body)[:220])
    a.check(('FunctionError' in res)==fail,label)
    return record
def pins():
    raw=a.state()
    c=cfg('api')
    v=c['Environment']['Variables']
    release=json.loads(raw)
    a.check(v['S3_GTFS_STATE_KEY']=='gtfs/toei/production/manifests/'+a.sha(raw)+'.json' and
            v['GTFS_DATA_VERSION']==release['sha256'] and
            v['S3_PREBUILT_KEY']==release['stage']['draft']['artifacts']['completed_graph']['key']
            and v['TOEI_GTFS_NATIVE_MODE']=='native-v3-production','active pin mismatch')
    a.check(a.s3.get_object(Bucket=a.dest,Key=v['S3_GTFS_STATE_KEY'])['Body'].read()==raw,'snapshot mismatch')
    return dict(release=a.sha(raw),revision=c['RevisionId'],source=release['sha256'],stage=release['approval']['stage_sha256'])
