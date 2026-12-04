"""Verify the final local image source and immutable OSM input against main files.

Usage: python .../verify_image.py --image IMAGE --output NEW_JSON
No image/container mutation, credentials, network calls or environment dump.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
PRODUCT = ['server.py', 'app/app_factory.py', 'app/display_walk_routes.py']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--image', required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    image = subprocess.check_output(['docker', 'image', 'inspect', args.image,
        '--format', '{{.Id}}'], text=True).strip()
    script = """import os,json,hashlib,pathlib
result={'source':{},'networks':{}}
for name in ['server.py','app/app_factory.py','app/display_walk_routes.py']:
 result['source'][name]=hashlib.sha256(pathlib.Path('/var/task',name).read_bytes()).hexdigest()
for prefix in ['OSM_DISPLAY_NETWORK','OSM_DISPLAY_LEGACY_NETWORK']:
 path=os.environ[prefix+'_PATH']; actual=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
 assert actual==os.environ[prefix+'_SHA256'],prefix
 result['networks'][prefix]={'path':path,'sha256':actual}
print(json.dumps(result))
"""
    result = json.loads(subprocess.check_output(['docker', 'run', '--rm', '--pull=never',
        '--network', 'none', '--entrypoint', 'python', image, '-c', script], text=True))
    for name in PRODUCT:
        assert result['source'][name] == hashlib.sha256((ROOT / 'api' / name).read_bytes()).hexdigest(), name
    result.update(image=image, matches_workspace=True)
    with args.output.open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
