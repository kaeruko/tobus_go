"""Inside Docker: real server.handler with only S3 download/realtime substituted.

Mount SHA-pinned /inputs (same fixture as prior release validation), this folder
at /probe and a new /evidence directory. No network is needed. Each invocation
retains full response and import/startup/OSM-load/routing times independently.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import time
from types import SimpleNamespace
from urllib.parse import urlencode

sys.path[:0] = ['/var/task', '/probe']
from probe_http import CASES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    parser.add_argument('--cases', nargs='+', type=int, default=[0, 1, 2, 0, 1, 2])
    parser.add_argument('--search', action='store_true')
    args = parser.parse_args()
    out = Path('/evidence')
    started = time.perf_counter()
    import app.tokyo_runtime_fast as runtime
    from gtfs_state import LambdaCompiledAssets
    verification = json.loads(Path('/inputs/verification.json').read_text())
    for row in verification['files']:
        assert hashlib.sha256((Path('/inputs') / row['filename']).read_bytes()).hexdigest() == row['sha256']
    assets = LambdaCompiledAssets('/inputs/app_data.pkl', '/inputs/compiled.pkl.gz',
                                  verification['source_sha256'])
    runtime.download_compiled_lambda_assets = lambda _: assets
    async def no_external_realtime(_):
        pass
    runtime.fetch_realtime_data_loop = no_external_realtime
    phases = {}
    original_startup = runtime.setup_on_startup
    async def startup(*a, **kw):
        t = time.perf_counter()
        try:
            return await original_startup(*a, **kw)
        finally:
            phases['transit_startup_s'] = time.perf_counter() - t
    runtime.setup_on_startup = startup
    import app.display_walk_routes as display
    original_service = display.configured_service
    def service(*a, **kw):
        t = time.perf_counter()
        try:
            return original_service(*a, **kw)
        finally:
            phases['osm_service_s'] = time.perf_counter() - t
    display.configured_service = service
    import display_walk_geometry
    original_geometry = display_walk_geometry.DisplayWalkGeometry.geometry
    def geometry(*a, **kw):
        t = time.perf_counter()
        try:
            return original_geometry(*a, **kw)
        finally:
            phases['geometry_s'] = time.perf_counter() - t
    display_walk_geometry.DisplayWalkGeometry.geometry = geometry
    import server
    import_s = time.perf_counter() - started
    rows = []
    for iteration, i in enumerate(args.cases):
        phases.clear()
        event = dict(version='2.0', routeKey='$default', rawPath='/display/walk-geometry',
            rawQueryString=urlencode(CASES[i]), headers={
                'host': 'localhost', 'x-app-city': 'tokyo',
                'x-toeigo-walk-display': 'nonblocking-v1'},
            requestContext=dict(http=dict(method='GET', path='/display/walk-geometry',
                sourceIp='127.0.0.1', protocol='HTTP/1.1'), requestId=f'{args.label}-{iteration}'),
            isBase64Encoded=False)
        t = time.perf_counter()
        response = server.handler(event, SimpleNamespace(aws_request_id=f'{args.label}-{iteration}'))
        duration = time.perf_counter() - t
        body = json.loads(response['body'])
        assert response['statusCode'] == 200, response
        assert body['status'] in {'available', 'no_ground_match'}, body
        row = dict(label=args.label, iteration=iteration, case=i, import_s=import_s,
                   handler_s=duration, phases=dict(phases), http_status=response['statusCode'],
                   status=body['status'], points=len(body.get('points', [])),
                   max_rss_kb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        (out / f'{args.label}-{iteration}-response.json').write_text(json.dumps(body, indent=2))
        rows.append(row)
        (out / f'{args.label}-measurements.json').write_text(json.dumps(rows, indent=2))
        print(json.dumps(row), flush=True)
    if args.search:
        payload = dict(alat='35.7085984', alon='139.8045672',
            blat='35.6749492', blon='139.75270279999998', pref='fewTransfers',
            bus_only=False, transport_scope=['toei_bus', 'toei_subway'],
            start_time='11:53', target_date_str='2026-12-04')
        event.update(rawPath='/route', rawQueryString='', body=json.dumps(payload))
        event['requestContext']['http'].update(method='POST', path='/route')
        event['headers']['content-type'] = 'application/json'
        response = server.handler(event, SimpleNamespace(aws_request_id=args.label+'-search'))
        assert response['statusCode'] == 200, response
        body = json.loads(response['body'])
        assert body['candidates'], body
        (out / f'{args.label}-search-response.json').write_text(json.dumps(body, indent=2))
        (out / f'{args.label}-search-input.json').write_text(json.dumps(payload, indent=2))
    # Explain a negative snap without changing the fixed endpoints or product policy.
    from tokyo_osm_walk import nearby_cells, unpack_tile, project, snap
    network = original_service(os.environ['OSM_DISPLAY_NETWORK_PATH'],
                               os.environ['OSM_DISPLAY_NETWORK_SHA256']).network
    diagnostics = []
    for side in ('start', 'end'):
        point = tuple(float(CASES[2][f'{side}_{axis}']) for axis in ('lat', 'lon'))
        projections = {}
        for key in nearby_cells(point, 100):
            payload = network['tiles'].get(key)
            if payload is None:
                continue
            for segment in unpack_tile(payload)[0]:
                if segment.ground:
                    anchor = project(point, segment)
                    projections[(segment.u, segment.v)] = (anchor.offset, anchor.foot, segment.u, segment.v)
        diagnostics.append(dict(side=side, snapped=snap(network, point) is not None,
            nearest=sorted(projections.values())[:5]))
    (out / f'{args.label}-snap.json').write_text(json.dumps(diagnostics, indent=2))


if __name__ == '__main__':
    main()
