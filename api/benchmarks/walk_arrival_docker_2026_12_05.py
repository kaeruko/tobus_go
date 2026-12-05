"""Docker Lambda regression with current product source and pinned Places capture.

Host: --output NEW_DIR --image validated-image. Cold singles, warm sequential,
three independent cold containers in parallel. Network is disabled: Google
HTTP is the only substituted display dependency; live Google timing is measured
separately by walk_arrival_2026_12_05.py. Inputs and source hashes are recorded.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def inside():
    sys.path[:0] = ['/var/task', '/probe']
    import httpx
    import app.services.walk_place_arrival as arrival
    from probe_http import CASES
    import probe_lambda
    CASES[2]['end_place_id'] = 'ChIJCcnfSPOLGGART71iQ-NarM8'
    payload = json.loads(Path('/places.json').read_text())['payload']
    original_client = httpx.Client
    arrival._api_key = lambda: 'fixture-only'
    arrival.httpx.Client = lambda **kw: original_client(**kw,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload)))
    sys.argv = [sys.argv[0], *sys.argv[2:]]
    probe_lambda.main()


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'inside':
        return inside()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--image', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    root = Path(__file__).resolve().parents[2]
    a.output.mkdir(parents=True, exist_ok=False)
    out = a.output.resolve()
    inputs = root / '.automation/osm-existing-lambda-deploy-2026-11-30/traffic-inputs'
    places = root / '.automation/walk-production-2026-12-04/court-building-place-access.json'
    files = [root / 'api' / name for name in ('display_walk_geometry.py',
        'app/display_walk_routes.py', 'app/services/walk_place_arrival.py')]
    image = subprocess.check_output(['docker','image','inspect',a.image,'--format','{{.Id}}'],text=True).strip()
    evidence = dict(image=image, cpus=1.7, memory_mib=3008, network='none',
        google='captured response, not live latency',
        sha256={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [*files,places]})
    (out/'inputs.json').write_text(json.dumps(evidence,indent=2))
    def run(label,cases):
        mounts = [(inputs,'/inputs'),(out,'/evidence'),(places,'/places.json'),
            (Path(__file__).resolve().parent/'walk_timeout_2026_12_04','/probe'),
            (Path(__file__).resolve(),'/arrival.py')]
        mounts += [(f,'/var/task/'+f.relative_to(root/'api').as_posix()) for f in files]
        cmd=['docker','run','--rm','--pull=never','--network','none','--memory','3008m',
             '--memory-swap','3008m','--cpus','1.7']
        for source,target in mounts:
            cmd += ['--mount',f'type=bind,source={source},target={target}' + ('' if target=='/evidence' else ',readonly')]
        cmd += ['--entrypoint','python',a.image,'/arrival.py','inside','--label',label,'--cases',*map(str,cases)]
        with (out/f'{label}.log').open('xb') as log:
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
        rows=json.loads((out/f'{label}-measurements.json').read_text())
        for row in rows:
            if row['status'] != 'available' or row['points'] != [7,34,20][row['case']]:
                raise ValueError(f'Unexpected geometry: {row}')
            if 'transit_startup_s' in row['phases']:
                raise ValueError('Display request started transit')
        print(label, json.dumps(rows), flush=True)
    for i in range(3):
        run(f'single-{i}',[i,i])
    run('sequential',[0,1,2,0,1,2])
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda i:run(f'parallel-{i}',[i,i]), range(3)))


if __name__ == '__main__':
    main()
