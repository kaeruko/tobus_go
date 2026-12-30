"""Scoped AWS lab. No production resources, tokens or endpoint."""
import base64,hashlib,json,re,subprocess,sys,tempfile,uuid
from pathlib import Path
import boto3
from botocore.config import Config
from boto3.s3.transfer import TransferConfig
sys.path.insert(0,str(Path("infra").resolve()))
from toei_v3_iam import policy,TRUST
d=Path(sys.argv[1]).resolve()
v=d.parent/'toei-gtfs-publication-2026-12-30/verified'
region='us-west-2'
account='314267685786'
versions={'all':'weekly'}
def check(x,msg):
    if not x:raise RuntimeError(msg)
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,default=str)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def save(k,x):
    with (d/k).open('xb') as f:f.write(canonical(x))
def read(k):return json.loads((d/k).read_bytes())
def note(k):
    (d/('created-'+k)).touch(exist_ok=False)
def made(k):return (d/('created-'+k)).exists()
def prepare():
    save('scope.json',dict(prefix='toeigo-v3check-'+uuid.uuid4().hex[:12],account=account,region=region))
def load():
    global prefix,dest,source,api,publisher,roles,registry
    scope=read('scope.json')
    check(scope['account']==account and scope['region']==region,'account or region changed')
    prefix=scope['prefix']
    check(re.fullmatch('toeigo-v3check-[a-f0-9]{12}',prefix),'scope')
    dest,source,api,publisher=[prefix+'-'+k for k in ('dest','source','api','publisher')]
    roles=policy(account,source,dest,api,publisher,direct_probe=True,builder=prefix+'-builder',reviewer=prefix+'-reviewer',coordinator=prefix+'-coordinator',alert_topic=prefix+'-alerts')
    registry=account+'.dkr.ecr.'+region+'.amazonaws.com'
def connect():
    global s3,iam,logs,ecr,lam,sns,sqs,schedule
    session=boto3.Session(region_name=region)
    check(session.client('sts').get_caller_identity()['Account']==account,'account')
    sns,sqs,schedule=[session.client(n) for n in ('sns','sqs','scheduler')]
    s3,iam,logs,ecr=[session.client(n) for n in ('s3','iam','logs','ecr')]
    lam=session.client('lambda',config=Config(read_timeout=400,retries={'total_max_attempts':1}))
def stage(label):
    key=read_path(v/(label+'.json'))['manifest_sha256']
    raw=(v/'s3/source/gtfs/toei/staging/manifests'/(key+'.json')).read_bytes()
    check(sha(raw)==key and json.loads(raw)['mode']=='native-v3-staging','stage')
    return key,json.loads(raw)
def read_path(p):return json.loads(p.read_bytes())
def create():
    ecr.create_repository(repositoryName=prefix,imageTagMutability='IMMUTABLE')
    note('repo')
    for bucket in (source,dest):
        s3.create_bucket(Bucket=bucket,CreateBucketConfiguration={'LocationConstraint':region})
        note(bucket)
        s3.put_public_access_block(Bucket=bucket,PublicAccessBlockConfiguration=dict(BlockPublicAcls=True,IgnorePublicAcls=True,BlockPublicPolicy=True,RestrictPublicBuckets=True))
        s3.put_bucket_encryption(Bucket=bucket,ServerSideEncryptionConfiguration={'Rules':[{'ApplyServerSideEncryptionByDefault':{'SSEAlgorithm':'AES256'}}]})
        s3.put_bucket_versioning(Bucket=bucket,VersioningConfiguration={'Status':'Enabled'})
        check(s3.get_bucket_versioning(Bucket=bucket)['Status']=='Enabled' and all(s3.get_public_access_block(Bucket=bucket)['PublicAccessBlockConfiguration'].values()),'bucket')
    for kind,doc in roles.items():
        fn=prefix+'-'+kind
        group='/aws/lambda/'+fn
        logs.create_log_group(logGroupName=group)
        note('log-'+kind)
        logs.put_retention_policy(logGroupName=group,retentionInDays=7)
        iam.create_role(RoleName=fn,AssumeRolePolicyDocument=json.dumps(TRUST))
        note('role-'+kind)
        iam.put_role_policy(RoleName=fn,PolicyName='rehearsal',PolicyDocument=json.dumps(doc))
        check(iam.get_role_policy(RoleName=fn,PolicyName='rehearsal')['PolicyDocument']==doc,'policy')
def put(key,raw):
    check(made(dest),'destination')
    s3.put_object(Bucket=dest,Key=key,Body=raw,IfNoneMatch='*',ChecksumSHA256=base64.b64encode(hashlib.sha256(raw).digest()).decode())
def state():
    return s3.get_object(Bucket=dest,Key='gtfs/toei/state.json')['Body'].read()


def name(kind):return prefix+'-'+kind
def arn(kind):return f'arn:aws:lambda:{region}:{account}:function:'+name(kind)
def role(kind):return f'arn:aws:iam::{account}:role/'+name(kind)
def topic():return f'arn:aws:sns:{region}:{account}:'+name('alerts')
def queue():
    url=read('queue.json')['QueueUrl']
    check(url.endswith('/'+account+'/'+name('alerts')),'queue scope')
    return url
def start():
    load()
    check(sys.argv[2:]==[prefix],'scope mismatch')
    if Path(sys.argv[0]).name!='teardown.py':
        check(roles==read('policies.json'),'policy drift')
    connect()

def setup():
    create()
    image=read('build.json')
    check(re.fullmatch(r'toeigo-weekly-lab:[a-f0-9]{12}',image['tag']),'image')
    tag=registry+'/'+prefix+':weekly'
    auth=ecr.get_authorization_token()['authorizationData'][0]
    check(auth['proxyEndpoint']=='https://'+registry,'registry')
    with tempfile.TemporaryDirectory() as config:
        Path(config,'config.json').write_bytes(canonical({'auths':{registry:{'auth':auth['authorizationToken']}}}))
        subprocess.run(['docker','tag',image['tag'],tag],check=True)
        with (d/'upload.log').open('w') as log:
            subprocess.run(['docker','--config',config,'push',tag],stdout=log,check=True)
    check(ecr.describe_images(repositoryName=prefix)['imageDetails'][0]['imageDigest']==image['image'],'digest')
    print('image ready')
    for key,expected in read('inputs.json').items():
        root=(v/'s3/source').resolve()
        p=(root/key).resolve()
        check(p.is_relative_to(root) and key.startswith(('gtfs/toei/native/','deployments/prebuilt/'))
              and sha(p.read_bytes())==expected,'reference')
        s3.upload_file(str(p),source,key,Config=TransferConfig(max_concurrency=6))
    print('references ready')

if __name__=='__main__':
    if sys.argv[2]=='plan':
        prepare()
        load()
        save('policies.json',roles)
        refs=stage('current')[1]['draft']['artifacts']
        save('inputs.json',{refs[k]['key']:refs[k]['sha256'] for k in ('rail_reference_graph','editorial_bindings','legacy_alias_reference')})
        print(prefix)
    else:
        start()
        setup()
