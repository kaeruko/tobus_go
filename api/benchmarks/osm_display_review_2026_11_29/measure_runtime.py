"""Cold, distinct-pair, repeat-cache HTTP probes; separate child per trial.

python api/benchmarks/osm_display_review_2026_11_29/measure_runtime.py --directory .automation/osm-display-review-2026-11-29 --label baseline [--with-transit]
Requires a built artifact and coverage-points.json. Saves all request results,
latency samples and memory snapshots. No AWS or production startup.
"""
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[3]


def distance(a, b):
    return math.hypot((a[0]-b[0])*111195, (a[1]-b[1])*111195*math.cos(math.radians(a[0])))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--label', default='baseline')
    parser.add_argument('--with-transit', action='store_true')
    parser.add_argument('--trial', default='initial')
    args = parser.parse_args(); folder = args.directory.resolve()
    points = json.loads((folder/'coverage-points.json').read_text(encoding='utf8'))['points']
    cases = [('Shimbashi', [35.666884,139.758506], [35.665937,139.759243])]
    for name, center in [('Shinjuku',(35.69,139.70)),('Shibuya',(35.659,139.702)),
                         ('Ome',(35.79,139.26)),('western_bus',(35.795,139.185)),
                         ('Adachi',(35.78,139.80)),('Nerima',(35.76,139.64)),
                         ('Nishifunabashi',(35.707,139.959)),('Wakoshi',(35.788,139.612))]:
        near = sorted(points,key=lambda p:distance(p['point'],center))
        for start in near[:3]:
            candidates = [p for p in near if 90 < distance(start['point'],p['point']) < 500]
            if candidates:
                end = min(candidates,key=lambda p:distance(start['point'],p['point']))
                cases.append((name+':'+start['id'], start['point'], end['point']))
    suffix = '-with-transit' if args.with_transit else ''
    base = folder/f'{args.label}{suffix}-{args.trial}'
    if base.with_suffix('.runtime.json').exists():
        raise ValueError('Use a new trial name; do not overwrite measurements')
    command = [sys.executable,'-X','utf8',str(Path(__file__).with_name('profile_network.py')),
               'serve','--directory',str(folder),'--label',args.label]
    if args.with_transit:
        command.append('--with-transit')
    def request(path):
        with urllib.request.urlopen('http://127.0.0.1:8769'+path,timeout=120) as response:
            return json.load(response)
    with base.with_suffix('.api.log').open('w',encoding='utf8') as log:
        process = subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        try:
            for attempt in range(100):
                if process.poll() is not None:
                    raise RuntimeError('Profile API exited')
                try:
                    before = request('/profile/health');break
                except OSError:
                    if attempt==99:raise
                    time.sleep(.1)
            samples=[]
            for i,(name,a,b) in enumerate(cases+cases+cases[:1]*30):
                params=dict(start_lat=a[0],start_lon=a[1],end_lat=b[0],end_lon=b[1])
                start=time.perf_counter();result=request('/display/walk-geometry?'+urllib.parse.urlencode(params))
                samples.append(dict(case=name,phase='cold' if i==0 else 'distinct' if i<len(cases) else 'cached',
                                    milliseconds=(time.perf_counter()-start)*1000,parameters=params,
                                    status=result['status'],point_count=len(result.get('points',[]))))
            after=request('/profile/health')
        finally:
            process.terminate();process.wait(timeout=10)
    def summarize(rows):
        values=sorted(x['milliseconds'] for x in rows)
        return dict(count=len(values),p50_ms=statistics.median(values),p95_ms=values[max(0,math.ceil(.95*len(values))-1)],max_ms=max(values))
    result=dict(label=args.label,with_transit=args.with_transit,memory_before=before,memory_after=after,
                cold=summarize(samples[:1]),distinct=summarize([x for x in samples if x['phase']=='distinct']),
                cached=summarize([x for x in samples if x['phase']=='cached']),samples=samples)
    base.with_suffix('.runtime.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='samples'},indent=2))


if __name__=='__main__':main()
