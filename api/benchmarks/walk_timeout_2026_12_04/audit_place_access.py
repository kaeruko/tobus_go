"""Inspect the actual selected Google place without changing production code.

discover --query ... uses the existing application autocomplete API.
details --place-id ... makes ONE Place Details (New) request for entrance fields.
The existing Maps key is read into memory from the authorized Lambda config,
sent only in the Google API header, never retained, printed or placed in argv.
Use --output NEW_JSON for each stage. Do not publish returned Google geometry
as an OSM artifact or treat a candidate entrance as proven public connectivity.
"""
import argparse
import datetime
import json
from pathlib import Path
import subprocess
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = 'https://bzmpzqtr7kvczwgmyxlbrfkx6q0cldpy.lambda-url.us-west-2.on.aws'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=['discover', 'details'])
    p.add_argument('--query')
    p.add_argument('--place-id')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    assert not a.output.exists(), 'Keep earlier evidence; use a new output'
    key = None
    if a.stage == 'discover':
        assert a.query
        url = BASE+'/autocomplete?'+urlencode(dict(q=a.query, lang='ja', include_main_text='true'))
        headers = {'X-App-City':'tokyo'}
    else:
        assert a.place_id
        raw = subprocess.check_output(['aws', 'lambda', 'get-function-configuration',
            '--function-name', 'toeigo-api', '--region', 'us-west-2', '--query',
            'Environment.Variables.GOOGLE_MAPS_API_KEY', '--output', 'json', '--no-cli-pager'])
        key = json.loads(raw)
        assert isinstance(key, str) and key.strip(), 'Existing Maps key is unavailable; no alternate credential lookup'
        url = 'https://places.googleapis.com/v1/places/'+quote(a.place_id, safe='')+'?languageCode=ja'
        headers = {'X-Goog-Api-Key':key,
            'X-Goog-FieldMask':'id,displayName,location,entrances,navigationPoints'}
    result = dict(stage=a.stage, query=a.query, place_id=a.place_id,
                  observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    try:
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            result.update(http_status=response.status, payload=json.load(response))
    except HTTPError as error:
        # Fail fast; no automatic legacy-field retry or alternative credentials.
        message = error.read().decode('utf8', errors='replace')
        result.update(http_status=error.code, error=message.replace(key, '[redacted]') if key else message)
        with a.output.open('x', encoding='utf8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        raise RuntimeError(f'Places audit stopped with HTTP {error.code}') from None
    finally:
        key = None
    with a.output.open('x', encoding='utf8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
