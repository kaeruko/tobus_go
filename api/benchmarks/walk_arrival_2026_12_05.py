"""Fixed three-leg arrival verification and local app validation backend.

local --output NEW_DIR: cold network / warm / parallel, original and Place-aware.
serve --output NEW_DIR: localhost:8797 display app, read-only production proxies
for existing search/Places endpoints. adb reverse may expose it to a test device.
Google key is read into process memory only; no environment/config dump is saved.
All inputs and responses are private evidence, never OSM source artifacts.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'api'), str(ROOT / 'api/benchmarks/walk_timeout_2026_12_04')]
from probe_http import CASES

NETWORK = ROOT / '.automation/station-identity-245-local-2026-12-01/network.json.gz'
DIGEST = '8cdeb7c65e88879b5e635167b67d710f94b2438fc5b7df199227d65f37dbea99'
PLACE = 'ChIJCcnfSPOLGGART71iQ-NarM8'
BASE = 'https://bzmpzqtr7kvczwgmyxlbrfkx6q0cldpy.lambda-url.us-west-2.on.aws'


def configure():
    if hashlib.sha256(NETWORK.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Pinned network hash mismatch')
    key = json.loads(subprocess.check_output(['aws', 'lambda', 'get-function-configuration',
        '--function-name', 'toeigo-api', '--region', 'us-west-2', '--query',
        'Environment.Variables.GOOGLE_MAPS_API_KEY', '--output', 'json', '--no-cli-pager']))
    if not isinstance(key, str) or not key.strip():
        raise ValueError('Existing Maps key unavailable')
    os.environ.update(APP_CITY='tokyo', GOOGLE_MAPS_API_KEY=key,
        OSM_DISPLAY_NETWORK_PATH=str(NETWORK), OSM_DISPLAY_NETWORK_SHA256=DIGEST)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['local', 'serve'])
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    configure()
    from app.app_factory import create_display_app
    app = create_display_app()
    if a.mode == 'serve':
        import httpx
        import uvicorn
        from fastapi import Request
        from fastapi.responses import Response
        @app.api_route('/{path:path}', methods=['GET', 'POST'])
        async def proxy(path: str, request: Request):
            if path not in {'route', 'details', 'autocomplete', 'warmup', 'train/resolve-route-identities'}:
                return Response(status_code=404)
            async with httpx.AsyncClient(timeout=60) as client:
                body = await request.body()
                headers = {'X-App-City': 'tokyo', 'Content-Type': 'application/json'}
                capability = request.headers.get('X-ToeiGo-Walk-Display')
                if capability:
                    headers['X-ToeiGo-Walk-Display'] = capability
                upstream = await client.request(request.method, f'{BASE}/{path}',
                    params=request.query_params, content=body, headers=headers)
            if path == 'route':
                name = f'route-{time.time_ns()}'
                (a.output / f'{name}-request.json').write_bytes(body)
                (a.output / f'{name}-response.json').write_bytes(upstream.content)
            return Response(content=upstream.content, status_code=upstream.status_code,
                            media_type='application/json')
        # Record every final display response, including failures; no credentials.
        @app.middleware('http')
        async def capture(request, call_next):
            started = time.perf_counter()
            response = await call_next(request)
            # Initial device trials reported ClientDisconnect on large POSTs.
            # Isolate connection reuse in this local probe; retain failed logs.
            response.headers['Connection'] = 'close'
            if request.url.path == '/display/walk-geometry':
                content = b''.join([part async for part in response.body_iterator])
                name = f'{time.time_ns()}'
                (a.output / f'{name}.json').write_bytes(content)
                (a.output / f'{name}-request.json').write_text(json.dumps(dict(
                    params=dict(request.query_params), http_status=response.status_code,
                    seconds=time.perf_counter()-started)), encoding='utf8')
                return Response(content=content, status_code=response.status_code,
                                media_type='application/json', headers={'Connection':'close'})
            return response
        uvicorn.run(app, host='127.0.0.1', port=8797, log_level='info', http='h11', timeout_keep_alive=0)
        return
    from fastapi.testclient import TestClient
    from display_walk_geometry import configured_service
    client = TestClient(app)
    rows = []
    def run(label, i, aware):
        params = dict(CASES[i])
        if aware and i == 2:
            params['end_place_id'] = PLACE
        started = time.perf_counter()
        response = client.get('/display/walk-geometry', params=params,
            headers={'X-App-City':'tokyo','X-ToeiGo-Walk-Display':'nonblocking-v1'})
        seconds = time.perf_counter()-started
        data = response.json()
        row = dict(label=label, case=i, seconds=seconds, http_status=response.status_code,
                   status=data.get('status'), points=len(data.get('points', [])), params=params)
        (a.output / f'{label}-{i}.json').write_text(json.dumps(dict(row, response=data), indent=2), encoding='utf8')
        expected = 'available' if i < 2 or aware else 'no_ground_match'
        if response.status_code != 200 or data['status'] != expected:
            raise RuntimeError(f'Unexpected final walking response: {row}')
        if i == 2 and aware and (len(data['points']) != 20 or
                data['place_arrivals'][1]['unverified_connection'] is not True):
            raise ValueError('Court arrival contract changed')
        return row
    for aware in (False, True):
        version = 'after' if aware else 'before'
        for i in range(3):
            configured_service.cache_clear()
            rows.append(run(version+'-cold-single', i, aware))
        for i in range(3):
            rows.append(run(version+'-warm-sequential', i, aware))
        configured_service.cache_clear()
        with ThreadPoolExecutor(max_workers=3) as pool:
            rows.extend(pool.map(lambda i: run(version+'-cold-parallel', i, aware), range(3)))
        with ThreadPoolExecutor(max_workers=3) as pool:
            rows.extend(pool.map(lambda i: run(version+'-warm-parallel', i, aware), range(3)))
    (a.output / 'summary.json').write_text(json.dumps(dict(network_sha256=DIGEST, rows=rows), indent=2), encoding='utf8')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
