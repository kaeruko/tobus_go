import lab as a
import json
a.start()
p=a.name('alerts')
a.check(a.sns.create_topic(Name=p)['TopicArn']==a.topic(),'topic')
a.note('topic')
q=a.sqs.create_queue(QueueName=p,Attributes={'SqsManagedSseEnabled':'true'})
a.save('queue.json',dict(QueueUrl=q['QueueUrl']))
a.note('queue')
qa=f'arn:aws:sqs:{a.region}:{a.account}:'+p
doc=dict(Version='2012-10-17',Statement=[dict(Effect='Allow',Principal={'Service':'sns.amazonaws.com'},
    Action='sqs:SendMessage',Resource=qa,Condition={'ArnEquals':{'aws:SourceArn':a.topic()}})])
a.sqs.set_queue_attributes(QueueUrl=a.queue(),Attributes={'Policy':json.dumps(doc)})
sub=a.sns.subscribe(TopicArn=a.topic(),Protocol='sqs',Endpoint=qa)['SubscriptionArn']
a.check(sub.startswith(a.topic()+':'),'subscription')
a.save('subscription.json',sub)
group=a.prefix
a.schedule.create_schedule_group(Name=group)
a.note('group')
trust=dict(Version='2012-10-17',Statement=[dict(Effect='Allow',Principal={'Service':'scheduler.amazonaws.com'},
    Action='sts:AssumeRole',Condition={'StringEquals':{'aws:SourceAccount':a.account,
    'aws:SourceArn':f'arn:aws:scheduler:{a.region}:{a.account}:schedule-group/{group}'}})])
a.iam.create_role(RoleName=a.name('timer'),AssumeRolePolicyDocument=json.dumps(trust))
a.note('role-timer')
a.iam.put_role_policy(RoleName=a.name('timer'),PolicyName='rehearsal',PolicyDocument=json.dumps(
    dict(Version='2012-10-17',Statement=[dict(Effect='Allow',Action='lambda:InvokeFunction',Resource=a.arn('coordinator'))])))
a.check(a.made("repo"),"repository")
image=a.read('build.json')
refs=a.stage('current')[1]['draft']['artifacts']
common=dict(S3_BUCKET_NAME=a.dest,S3_GTFS_NATIVE_STAGING_BUCKET=a.source,MONITORING_EXPECTED_BUS_FARE_YEN='210')
builder=dict(common,LAB_FEED='current',GTFS_SOURCE_URL='https://isolated.invalid/data',ODPT_API_TOKEN='replay',
             TOEI_GTFS_NATIVE_MODE='native-v3-staging',TOEI_STAGE_BUILDER_REVISION='5301227424df0fb0d4026e696c63f5b9b89d7140',
             TOEI_STAGE_BUILDER_CODE_SHA256=image['code'])
for k,v in zip(('RAIL_REFERENCE','LEGACY_ALIAS','EDITORIAL'),('rail_reference_graph','legacy_alias_reference','editorial_bindings')):
    builder['TOEI_STAGE_'+k+'_SHA256']=refs[v]['sha256']
settings={
 'builder':('adapter.build',4096,300,builder),
 'api':('server.handler',3008,180,dict(S3_BUCKET_NAME=a.dest,APP_CITY='tokyo')),
 'reviewer':('toei_gtfs_weekly.review_handler',4096,240,common),
 'publisher':('adapter.publish',3072,300,dict(common,API_FUNCTION_NAME=a.api,MONITORING_API_BASE_URL='https://isolated.invalid')),
 'coordinator':('toei_gtfs_weekly.lambda_handler',512,880,dict(S3_BUCKET_NAME=a.dest,TOEI_WEEKLY_ALERT_TOPIC=a.topic(),
             TOEI_WEEKLY_BUILDER=a.name('builder'),TOEI_WEEKLY_REVIEWER=a.name('reviewer'),TOEI_WEEKLY_PUBLISHER=a.publisher))}
for k,(cmd,mem,timeout,env) in settings.items():
    a.check(a.made('role-'+k),'role')
    a.lam.create_function(FunctionName=a.name(k),PackageType='Image',Role=a.role(k),
        Code={'ImageUri':a.registry+'/'+a.prefix+'@'+image['image']},ImageConfig={'Command':[cmd]},
        MemorySize=mem,Timeout=timeout,EphemeralStorage={'Size':1536},Environment={'Variables':env})
    a.note(k)
    print(k)
for k in settings:
    a.lam.get_waiter('function_active_v2').wait(FunctionName=a.name(k),WaiterConfig=dict(Delay=2,MaxAttempts=90))
a.lam.put_function_event_invoke_config(FunctionName=a.name('coordinator'),MaximumRetryAttempts=0,MaximumEventAgeInSeconds=300)
a.lam.put_function_concurrency(FunctionName=a.name('coordinator'),ReservedConcurrentExecutions=1)
print('ready')
