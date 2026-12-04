"""Fixed display-only probes; diagnostic timeout never changes product settings.

Run with --base URL --output NEW_DIRECTORY [--timeout 60]. Raw bodies, headers,
UTC windows and summaries are retained. An HTTP/transport/protocol failure is
recorded then raised; no retries or substitute geometry. Coldness is established
separately using container lifecycle / CloudWatch, never inferred from latency.
"""
import argparse
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request

CASES = [
    dict(start_lat='35.7085984', start_lon='139.8045672', end_lat='35.708565',
         end_lon='139.804397', end_facility_id='osm-relation-9437649'),
    dict(start_lat='35.669915', start_lon='139.76735', end_lat='35.670568',
         end_lon='139.76569', start_facility_id='osm-relation-9346050'),
    dict(start_lat='35.677192', start_lon='139.751773', end_lat='35.674949',
         end_lon='139.752703'),
]


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def run(base, output, timeout, modes=('single', 'sequential', 'parallel')):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'inputs.json').write_text(json.dumps(dict(base=base, timeout=timeout,
        cases=CASES, modes=modes), indent=2), encoding='utf8')

    def request(mode, i):
        name = f'{mode}-{i}'
        row = dict(mode=mode, case=i, started=utc(), params=CASES[i])
        start = time.perf_counter()
        try:
            req = urllib.request.Request(base.rstrip('/') + '/display/walk-geometry?' +
                urllib.parse.urlencode(CASES[i]), headers={
                    'X-ToeiGo-Walk-Display': 'nonblocking-v1', 'X-App-City': 'tokyo'})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                body = response.read()
                row.update(http_status=response.status, headers=dict(response.headers),
                           bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
            (output / f'{name}.json').write_bytes(body)
            data = json.loads(body)
            row.update(status=data.get('status'), points=len(data.get('points', [])))
            # A documented negative routing result is data, not a transport failure.
            if data.get('status') not in {'available', 'same_ground_node', 'no_ground_match',
                    'outside_coverage', 'no_walkable_connection', 'unreviewed_facility'}:
                raise ValueError(f'Unexpected geometry: {data.get("status")}')
        except Exception as exc:
            row.update(error_type=type(exc).__name__, error=str(exc))
            raise
        finally:
            row.update(seconds=time.perf_counter()-start, finished=utc())
            (output / f'{name}-measurement.json').write_text(json.dumps(row, indent=2), encoding='utf8')
            print(json.dumps(row), flush=True)
        return row

    rows = []
    for mode in modes:
        if mode == 'parallel':
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                rows.extend(pool.map(lambda i: request(mode, i), range(3)))
        else:
            rows.extend(request(mode, i) for i in range(3))
    (output / 'summary.json').write_text(json.dumps(rows, indent=2), encoding='utf8')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--timeout', type=float, default=60)
    parser.add_argument('--modes', nargs='+', choices=['single', 'sequential', 'parallel'],
                        default=['single', 'sequential', 'parallel'])
    args = parser.parse_args()
    run(args.base, args.output, args.timeout, args.modes)
