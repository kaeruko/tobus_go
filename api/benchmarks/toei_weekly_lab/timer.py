"""Run exactly one scheduled event and prove the coordinator's log matches state."""
from control import a, event, pins
from datetime import timedelta
from email.utils import parsedate_to_datetime
import time,json
a.start()
a.check(a.made('group') and not a.made('timer-run'),'single schedule')
before=pins()
a.check(before==a.read('anchor.json'),'initial state')
clock=a.schedule.get_schedule_group(Name=a.prefix)
now=parsedate_to_datetime(clock['ResponseMetadata']['HTTPHeaders']['date'])
when=now+timedelta(seconds=75)
args=dict(Name=a.name('once'),GroupName=a.prefix,ScheduleExpression=when.strftime('at(%Y-%m-%dT%H:%M:%S)'),
          ScheduleExpressionTimezone='UTC',FlexibleTimeWindow={'Mode':'OFF'},
          Target=dict(Arn=a.arn('coordinator'),RoleArn=a.role('timer'),Input=json.dumps(event,separators=(',',':')),
                      RetryPolicy=dict(MaximumRetryAttempts=0,MaximumEventAgeInSeconds=300)))
a.note('timer-run')
a.schedule.create_schedule(**args)
config=a.schedule.get_schedule(Name=args['Name'],GroupName=a.prefix)
a.save('schedule.json',config)
a.check(config['State']=='ENABLED' and config['Target']['Arn']==a.arn('coordinator'),'schedule')
print('scheduled',when)
deadline=time.monotonic()+500
while time.monotonic()<deadline:
    time.sleep(8)
    rows=a.logs.filter_log_events(logGroupName='/aws/lambda/'+a.name('coordinator'),startTime=int(now.timestamp()*1000))['events']
    messages=[r['message'] for r in rows]
    if any('REPORT RequestId:' in m for m in messages):
        a.save('scheduled-log.json',rows)
        a.check(any('"status": "published"' in m for m in messages),'scheduled invocation failed')
        after=pins()
        receipt=json.loads(a.state())['approval']
        a.check(receipt['decision']=='weekly-v1' and receipt['previous_sha256']==before['release']==receipt['anchor_sha256']
             and after['source']==a.read_path(a.v/'incident.json')['source_sha256']
             and any(a.sha(a.canonical(receipt)) in m for m in messages),'wrong generation')
        a.save('scheduled.json',after)
        print('automatic publication confirmed',after)
        break
else:raise TimeoutError('scheduled event')
