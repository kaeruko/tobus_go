"""Verify evidence offline. Lambda records the wrapped exception type, not its inner message."""
import lab as a
import json


def verify(logs):
    prior = a.read("interrupted-pins.json")
    recovered = a.read("recovery-pins.json")
    before, after = prior['before'], prior['after']
    a.check(before['revision'] != after['revision'] and before['release'] == after['release']
            and after == recovered['before'], "compensation")
    expected = "Reconcile manually before retry: previous=" + before['release'] + " candidate=" + recovered['after']['release'] + " cause=RuntimeError"
    lines = (a.d/'image/adapter.py').read_text().splitlines()
    injection, = [n+1 for n,line in enumerate(lines) if 'LAB_AFTER_API_UPDATE' in line]
    a.check(expected in logs['publisher'] and
            f'File "/var/task/adapter.py", line {injection+1}, in publish' in logs['publisher'],
            'expected injection branch and exact recovery candidate')
    a.check('Reviewed fare mismatch' in logs['reviewer'], 'expected fare rejection')
    for label,phase in [('invalid','review'), ('interrupted','publish')]:
        r = a.read(label+'.json')
        msg = a.read('notification-'+label+'.json')['detail']
        a.check(msg['phase']==phase and msg['request_id']==r['request']==r['body']['requestId'],'notification')
    for label in ('duplicate','invalid'):
        pair=a.read(label+'-pins.json')
        a.check(pair['before']==pair['after']==a.read('scheduled.json'),'generation changed')
    print('confirmed rejection, compensation, exact recovered candidate and notifications')


if __name__=='__main__':
    logs = {}
    for k in ('publisher','reviewer'):
        rows = json.loads(sorted(a.d.glob(k+'-logs-*.json'))[-1].read_bytes())
        logs[k] = ''.join(r['message'] for r in rows)
    verify(logs)
