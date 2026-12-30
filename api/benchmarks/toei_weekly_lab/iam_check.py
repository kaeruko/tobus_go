import lab as a
import time
a.start()
a.check(a.made("role-api") and a.made("role-publisher"),"roles")
from toei_v3_iam import ARTIFACTS, MANIFEST, STATE, REVIEWS
source='arn:aws:s3:::'+a.source
dest='arn:aws:s3:::'+a.dest
target='arn:aws:lambda:'+a.region+':'+a.account+':function:'+a.api
results=[]
def evaluate(kind,actions,resources,expected,context=None):
    role='arn:aws:iam::'+a.account+':role/'+a.prefix+'-'+kind
    opts=dict(PolicySourceArn=role,ActionNames=actions,ResourceArns=resources)
    if context:
        opts["ContextEntries"]=[dict(ContextKeyName=k,ContextKeyValues=[v],ContextKeyType="string") for k,v in context.items()]
    outcomes=a.iam.simulate_principal_policy(**opts)
    rows=[]
    for row in outcomes["EvaluationResults"]:
        if row.get('ResourceSpecificResults'):
            for specific in row['ResourceSpecificResults']:
                rows.append(dict(EvalActionName=row['EvalActionName'],EvalResourceName=specific['EvalResourceName'],EvalDecision=specific['EvalResourceDecision']))
        else:
            rows.append(row)
    a.check({(r["EvalActionName"],r["EvalResourceName"]) for r in rows}=={(op,res) for op in actions for res in resources} and not outcomes.get('IsTruncated'),'partial IAM result')
    for row in rows:
        op,resource,decision=row['EvalActionName'],row['EvalResourceName'],row['EvalDecision']
        allow=expected(op,resource) if callable(expected) else expected
        results.append(dict(role=kind,action=op,resource=resource,decision=decision,expected=allow,context=context))
        if (decision=='allowed')!=allow:
            print(results[-1])
            raise ValueError('unexpected decision')
def objects(bucket,patterns):return [bucket+'/'+p.replace('*','a'*64) for p in patterns]

from toei_v3_iam import WEEKLY
try:
    for k in a.roles:
        evaluate(k,['s3:PutObject'],objects(dest,(*REVIEWS,WEEKLY,MANIFEST))+objects(source,('gtfs/toei/staging/manifests/*.json',)),
            lambda op,r:(k=='reviewer' and '/weekly/' in r) or (k=='publisher' and '/production/manifests/' in r)
            or (k=='builder' and r.startswith(source+'/')),{'s3:if-none-match':'*'})
        evaluate(k,['s3:PutObject'],[dest+'/'+STATE],k=='publisher',{'s3:if-match':'"abc"'})
        evaluate(k,['s3:PutObject'],[dest+'/'+STATE]+objects(dest,(WEEKLY,)),False)
        evaluate(k,['lambda:UpdateFunctionConfiguration','lambda:InvokeFunction','lambda:UpdateFunctionCode'],
            [a.arn(x) for x in a.roles],lambda op,r: (k=='publisher' and r==target and op!='lambda:UpdateFunctionCode')
            or (k=='coordinator' and op=='lambda:InvokeFunction' and r in [a.arn(x) for x in ('builder','reviewer','publisher')]))
        evaluate(k,['sns:Publish'],[a.topic()],k=='coordinator')
    print('matched',len(results))
finally:
    a.save('iam-'+str(time.time_ns())+'.json',results)
