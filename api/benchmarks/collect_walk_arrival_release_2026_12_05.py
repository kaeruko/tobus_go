"""Read-only: join all release probes to exact CloudWatch request REPORTs.

--deployment DIR --output NEW_DIR. Keep raw logs and per-request phase timing.
No retries: missing REPORTs fail and retain raw data for a separate later audit.
"""
import argparse
import datetime
import json
from pathlib import Path
import re
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--deployment',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    measurements=[]
    for group in ['before-http','before-aware','after-first-parallel','after-warm','after-coordinate-only']:
        measurements.extend(dict(row,group=group) for row in json.loads((a.deployment/group/'summary.json').read_text(encoding='utf8')))
    first=min(datetime.datetime.fromisoformat(row['started']) for row in measurements)
    last=max(datetime.datetime.fromisoformat(row['finished']) for row in measurements)
    raw=subprocess.check_output(['aws','logs','filter-log-events','--log-group-name','/aws/lambda/toeigo-api',
        '--region','us-west-2','--start-time',str(int(first.timestamp()*1000)-30000),
        '--end-time',str(int(last.timestamp()*1000)+30000),'--output','json','--no-cli-pager'])
    (a.output/'cloudwatch-native.json').write_bytes(raw)
    try:data=json.loads(raw.decode('utf-8-sig'))
    except UnicodeDecodeError:data=json.loads(raw.decode('cp932'))
    active,messages,reports,starts={},{},{},{}
    for event in data['events']:
        msg,stream=event['message'].strip(),event['logStreamName']
        match=re.search(r'^START RequestId: ([\w-]+)',msg)
        if match:
            active[stream]=match[1]
            starts[match[1]]=event['timestamp']
        request=active.get(stream)
        if request:messages.setdefault(request,[]).append(msg)
        match=re.search(r'^REPORT RequestId: ([\w-]+)',msg)
        if match:
            row=dict(stream=stream,report_timestamp_ms=event['timestamp'])
            for label,key in [('Duration','duration_ms'),('Init Duration','init_ms'),('Max Memory Used','max_memory_mb')]:
                value=re.search(r'(?:^|\t)'+label+r': ([0-9.]+)',msg)
                if value:row[key]=float(value[1])
            reports[match[1]]=row
        if msg.startswith('END RequestId:'):active[stream]=None
    result=[]
    for measurement in measurements:
        request=measurement['headers']['x-amzn-RequestId']
        if request not in reports:raise ValueError('CloudWatch REPORT missing: '+request)
        row={key:measurement[key] for key in ['group','mode','case','status','points','seconds']}
        row.update(request_id=request,start_timestamp_ms=starts.get(request),**reports[request])
        logs=messages.get(request,[])
        row['transit_startup_observed']=any('Tokyo static data ready' in line for line in logs)
        row['exceptions']=[line for line in logs if 'Traceback' in line or '[ERROR]' in line]
        row['phase_logs']=[line for line in logs if 'Display walking geometry status=' in line]
        if measurement['group'].startswith('after-') and (row['transit_startup_observed'] or row['exceptions']):
            raise ValueError('Unexpected startup/exception in walking handler: '+str(row))
        result.append(row)
    cold=[row for row in result if row['group']=='after-first-parallel']
    if len({row['stream'] for row in cold})!=3 or not all(row.get('init_ms',0)>0 for row in cold):
        raise ValueError('First three requests were not three proven cold environments')
    boundaries=[]
    for row in cold:
        boundaries += [(row['start_timestamp_ms'],1),(row['report_timestamp_ms'],-1)]
    running=peak=0
    for _,delta in sorted(boundaries):
        running+=delta
        peak=max(peak,running)
    (a.output/'request-timings.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    (a.output/'concurrency.json').write_text(json.dumps(dict(cold_streams=3,
        peak_overlap_start_to_report=peak,request_ids=[r['request_id'] for r in cold]),indent=2),encoding='utf8')
    print(json.dumps(dict(requests=len(result),cold=cold,peak_overlap=peak),indent=2))


if __name__=='__main__':main()
