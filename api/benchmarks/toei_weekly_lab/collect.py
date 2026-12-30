"""Archive this run's CloudWatch events, including the two negative-test causes."""
import time, re
import lab as a
a.start()
logs={}
stamp=str(time.time_ns())
cost=0.0
for k in a.roles:
    group='/aws/lambda/'+a.name(k)
    pages=a.logs.get_paginator('filter_log_events').paginate(logGroupName=group)
    rows=[r for page in pages for r in page['events']]
    a.save(k+'-logs-'+stamp+'.json',rows)
    logs[k]=''.join(row['message'] for row in rows)
    matches=re.findall(r'Billed Duration: (\d+) ms\s+Memory Size: (\d+) MB',logs[k])
    print(k,len(matches),'invocations')
    cost+=sum(int(ms)*int(mb)/1024000 for ms,mb in matches)
a.save('compute-'+stamp+'.json',dict(gb_seconds=cost,lambda_usd_before_free_tier=cost*0.0000166667))
print('GB seconds',cost)
a.check('Reviewed fare mismatch' in logs['reviewer'],'unexpected validation failure')
from verify import verify
verify(logs)
a.check(all((a.d/(n+'.json')).exists() for n in ('scheduled','duplicate-pins','invalid-pins',
    'notification-invalid','interrupted-pins','notification-interrupted','recovery-pins')),'cases incomplete')
print('failure causes confirmed')
