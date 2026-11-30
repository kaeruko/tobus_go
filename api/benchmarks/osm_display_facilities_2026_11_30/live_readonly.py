"""Read-only production reproduction. No deployment or configuration writes.

Use --cases local-public-cases.json --output new-result.json. Stores public
diagnostic requests only, never user's current location or Lambda body logs.
"""
import argparse
import json
from pathlib import Path
import subprocess
import time
import urllib.parse
import urllib.request


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cases', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('use new output')
    def aws(*args):
        return json.loads(subprocess.check_output(['aws', *args, '--region', 'us-west-2', '--output', 'json'], text=True))
    flag = subprocess.check_output(['gh', 'variable', 'get', 'TOKYO_API_AUTO_DEPLOY', '--repo', 'kaeruko/tobus_go'], text=True).strip()
    if flag != 'false':
        raise ValueError('auto deploy must remain false')
    info = aws('lambda', 'get-function', '--function-name', 'toeigo-api',
               '--query', '{image:Code.ResolvedImageUri,revision:Configuration.RevisionId,state:Configuration.State,memory:Configuration.MemorySize}')
    url = aws('lambda', 'get-function-url-config', '--function-name', 'toeigo-api')['FunctionUrl'].rstrip('/')
    result = dict(auto_deploy=flag, function=info, rows=[])
    for case in json.loads(a.cases.read_text(encoding='utf-8-sig')):
        query = dict(zip(('start_lat', 'start_lon', 'end_lat', 'end_lon'), case['start']+case['end']))
        started = time.perf_counter()
        with urllib.request.urlopen(url+'/display/walk-geometry?'+urllib.parse.urlencode(query), timeout=120) as response:
            result['rows'].append(dict(id=case['id'], request=query, http=response.status,
                body=json.load(response), ms=(time.perf_counter()-started)*1000))
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(dict(statuses=[r['body']['status'] for r in result['rows']], auto_deploy=flag)))


if __name__ == '__main__':
    main()
