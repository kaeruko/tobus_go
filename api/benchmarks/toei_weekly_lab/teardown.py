import lab as a
import time
a.start()
def active(key):return a.made(key) and not a.made("removed-"+key)
def done(key):a.note("removed-"+key)
if active('group'):
    schedules=a.schedule.list_schedules(GroupName=a.prefix)
    a.check('NextToken' not in schedules,'too many schedules')
    for row in schedules['Schedules']:
        a.check(row['Name'].startswith(a.prefix+'-once') and row['Target']['Arn']==a.arn('coordinator'),'foreign schedule')
        a.schedule.delete_schedule(GroupName=a.prefix,Name=row['Name'])
    a.schedule.delete_schedule_group(Name=a.prefix)
    done('group')
if active('topic'):
    if (a.d/'subscription.json').exists():
        sub=a.read('subscription.json')
        a.check(sub.startswith(a.topic()+':'),'subscription ownership')
        a.sns.unsubscribe(SubscriptionArn=sub)
    a.sns.delete_topic(TopicArn=a.topic())
    done('topic')
if active('queue'):
    a.sqs.delete_queue(QueueUrl=a.queue())
    done('queue')
for k in ('timer','coordinator','publisher','reviewer','builder','api'):
    name=a.prefix+"-"+k
    if active(k):
        cfg=a.lam.get_function_configuration(FunctionName=name)
        a.check(cfg["Environment"]["Variables"]["S3_BUCKET_NAME"]==a.dest,"function ownership")
        a.lam.delete_function(FunctionName=name)
        done(k)
    try:a.lam.get_function_configuration(FunctionName=name)
    except a.lam.exceptions.ResourceNotFoundException:pass
    else:raise RuntimeError("function remains")
    if active("role-"+k):
        if "rehearsal" in a.iam.list_role_policies(RoleName=name)["PolicyNames"]:
            a.iam.delete_role_policy(RoleName=name,PolicyName="rehearsal")
        a.iam.delete_role(RoleName=name)
        done("role-"+k)
    if active("log-"+k):
        a.logs.delete_log_group(logGroupName="/aws/lambda/"+name)
        done("log-"+k)
    try:a.iam.get_role(RoleName=name)
    except a.iam.exceptions.NoSuchEntityException:pass
    else:raise RuntimeError("role remains")
for name in (a.source,a.dest):
    if not active(name):continue
    opts=dict(Bucket=name,ExpectedBucketOwner=a.account)
    objects=a.s3.list_object_versions(**opts)
    a.check(not objects["IsTruncated"],"unexpected object count")
    a.save("objects-"+name+"-"+str(time.time_ns())+".json",objects)
    rows=[dict(Key=o["Key"],VersionId=o["VersionId"]) for group in ("Versions","DeleteMarkers") for o in objects.get(group,[])]
    a.check(all(o["Key"].startswith(("gtfs/toei/","deployments/prebuilt/")) for o in rows),"foreign data")
    uploads=a.s3.list_multipart_uploads(**opts)
    a.check(not uploads["IsTruncated"],"unexpected uploads")
    for r in uploads.get("Uploads",[]):
        a.check(r["Key"] in a.read("inputs.json"),"foreign upload")
        a.s3.abort_multipart_upload(**opts,Key=r["Key"],UploadId=r["UploadId"])
    if rows:a.check(not a.s3.delete_objects(**opts,Delete={"Objects":rows}).get("Errors"),"delete failed")
    a.s3.delete_bucket(**opts)
    done(name)
if active("repo"):
    images=a.ecr.list_images(repositoryName=a.prefix)["imageIds"]
    a.check(all(i.get("imageTag") in [*a.versions.values(),"3.14-fix"] for i in images),"unexpected images")
    if images:a.check(not a.ecr.batch_delete_image(repositoryName=a.prefix,imageIds=images)["failures"],"delete failed")
    a.ecr.delete_repository(repositoryName=a.prefix)
    done("repo")
try:a.ecr.describe_repositories(repositoryNames=[a.prefix])
except a.ecr.exceptions.RepositoryNotFoundException:pass
else:raise RuntimeError("ECR remains")
a.check(not a.s3.list_buckets(Prefix=a.prefix)["Buckets"],"buckets remain")
a.check(not a.logs.describe_log_groups(logGroupNamePrefix="/aws/lambda/"+a.prefix)["logGroups"],"logs remain")
for _ in range(48):
    try:a.schedule.get_schedule_group(Name=a.prefix)
    except a.schedule.exceptions.ResourceNotFoundException:break
    time.sleep(3)
else:raise RuntimeError('group remains')
a.check(not a.sqs.list_queues(QueueNamePrefix=a.prefix).get('QueueUrls'),'queue remains')
try:a.sns.get_topic_attributes(TopicArn=a.topic())
except a.sns.exceptions.NotFoundException:pass
else:raise RuntimeError('topic remains')
a.save("cleanup.json",dict(confirmed_absent=a.prefix,when=time.time()))
