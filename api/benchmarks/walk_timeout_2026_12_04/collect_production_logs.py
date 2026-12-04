"""Join exact HTTP request IDs to Lambda REPORT and display phase logs.

Usage: python .../collect_production_logs.py --deployment DIR --output NEW_DIR
Read-only CloudWatch; retain native AWS CLI output and normalized summaries.
"""
import argparse
import datetime
import json
import re
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--deployment', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    measurements = []
    for group in ['before-http', 'after-first-parallel', 'after-warm']:
        for r in json.loads((a.deployment/group/'summary.json').read_text()):
            measurements.append(dict(r, group=group))
    earliest = min(datetime.datetime.fromisoformat(r['started']) for r in measurements)
    start = int(earliest.timestamp()*1000)-30000
    raw = subprocess.check_output(['aws', 'logs', 'filter-log-events',
        '--log-group-name', '/aws/lambda/toeigo-api', '--region', 'us-west-2',
        '--start-time', str(start), '--output', 'json', '--no-cli-pager'])
    (a.output/'cloudwatch-native.json').write_bytes(raw)
    try:
        data = json.loads(raw.decode('utf-8-sig'))
    except UnicodeDecodeError:
        data = json.loads(raw.decode('cp932'))
    reports, messages, streams = {}, {}, {}
    for e in data['events']:
        stream, msg = e['logStreamName'], e['message'].strip()
        match = re.search(r'^START RequestId: ([\w-]+)', msg)
        if match:
            streams[stream] = match[1]
        request = streams.get(stream)
        if request:
            messages.setdefault(request, []).append(msg)
        match = re.search(r'^REPORT RequestId: ([\w-]+)', msg)
        if match:
            row = dict(stream=stream)
            for label, key in [('Duration', 'duration_ms'), ('Init Duration', 'init_ms'),
                    ('Max Memory Used', 'max_memory_mb')]:
                match_value = re.search(r'(?:^|\t)'+label+r': ([0-9.]+)', msg)
                if match_value:
                    row[key] = float(match_value[1])
            reports[match[1]] = row
        if msg.startswith('END RequestId:'):
            streams[stream] = None
    result = []
    for m in measurements:
        request = m['headers']['x-amzn-RequestId']
        assert request in reports, f'CloudWatch REPORT not available: {request}'
        r = dict(group=m['group'], mode=m['mode'], case=m['case'],
            request_id=request, http_seconds=m['seconds'], status=m['status'],
            points=m['points'], **reports[request])
        r['transit_startup_observed'] = any('Tokyo static data ready' in x for x in messages.get(request, []))
        r['phase_logs'] = [x for x in messages.get(request, []) if 'Display walking geometry status=' in x]
        if m['group'] == 'after-first-parallel':
            assert r.get('init_ms', 0) > 0, 'First request was not a proven cold start'
            assert not r['transit_startup_observed'], 'Transit startup entered walking handler'
            assert m['seconds'] < 10, 'Product deadline missed'
        result.append(r)
    for before in (a.deployment/'before-http').glob('*.json'):
        if before.name in {'inputs.json', 'summary.json'} or before.name.endswith('-measurement.json'):
            continue
        after = a.deployment/'after-warm'/before.name
        assert json.loads(before.read_text()) == json.loads(after.read_text()), before
    (a.output/'request-timings.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps([r for r in result if r['group']=='after-first-parallel' or
        (r['group']=='before-http' and r.get('init_ms'))], indent=2))


if __name__ == '__main__':
    main()
