"""Run sequentially after timer.py. Stop immediately on an unexpected state."""
from control import a,pins,event,update,call
import json,time
a.start()

def notify(response,phase,label):
    for _ in range(3):
        result=a.sqs.receive_message(QueueUrl=a.queue(),WaitTimeSeconds=10,VisibilityTimeout=60)
        if result.get('Messages'):
            msg=result['Messages'][0]
            payload=json.loads(msg['Body'])
            detail=json.loads(payload['Message'])
            a.save('notification-'+label+'.json',dict(topic=payload['TopicArn'],sns=payload['MessageId'],
                  queue=msg['MessageId'],time=payload['Timestamp'],detail=detail))
            a.check(payload['TopicArn']==a.topic() and detail['phase']==phase and detail['request_id']==response['request'],'notification correlation')
            a.sqs.delete_message(QueueUrl=a.queue(),ReceiptHandle=msg['ReceiptHandle'])
            print('SNS to SQS confirmed',phase)
            return
    raise TimeoutError('SNS delivery')

def run(label,status,phase=None):
    before=pins()
    r=call('coordinator',event,label,fail=bool(phase))
    after=pins()
    a.save(label+'-pins.json',dict(before=before,after=after))
    if phase:
        notify(r,phase,label)
        a.check(after['release']==before['release'] and after['stage']==before['stage'],'failed run changed state')
        a.check((after['revision']==before['revision'])==(phase=='review'),'unexpected API revision')
    else:
        a.check(r['body']['status']==status,label)
        if status=='unchanged':
            a.check(before==after,'duplicate change')
        else:
            a.check(after['source']==a.read_path(a.v/'current.json')['source_sha256'] and
                    json.loads(a.state())['approval']['previous_sha256']==before['release'],'recovery failed')
    print('passed',label)

a.check(pins()==a.read('scheduled.json'),'expected scheduled state')
run('duplicate','unchanged')
update('builder',LAB_FEED='current')
update('reviewer',MONITORING_EXPECTED_BUS_FARE_YEN='211')
run('invalid',None,'review')
update('reviewer',MONITORING_EXPECTED_BUS_FARE_YEN='210')
update('publisher',LAB_FAIL_PROBE='1')
run('interrupted',None,'publish')
update('publisher',LAB_FAIL_PROBE='0')
run('recovery','published')
