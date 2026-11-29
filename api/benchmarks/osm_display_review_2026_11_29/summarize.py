"""Save final read-only checks and aggregate measured evidence; run from repo root.

python -X utf8 api/benchmarks/osm_display_review_2026_11_29/summarize.py
Does not stage, commit, push, change settings, or connect to AWS.
"""
import collections
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / '.automation/osm-display-review-2026-11-29'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def load(name):
    return json.loads((FOLDER / name).read_text(encoding='utf8'))


def main():
    branch = git('branch', '--show-current').decode().strip()
    if branch != 'main':
        raise ValueError('Expected main')
    before = (FOLDER / 'staged-before.patch').read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    after = git('diff', '--cached', '--binary').decode('utf8').replace('\r\n', '\n')
    if before != after:
        raise ValueError('Existing staged changes changed')
    protected = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
        for name, expected in load('protected-before.json').items()}
    if not all(protected.values()):
        raise ValueError('A protected file changed')
    subprocess.run(['git', 'diff', '--check'], cwd=ROOT, check=True)
    original = load('coverage-points.json')
    reproduced = load('reproduction-inputs-corrected/coverage-points.json')
    if original != reproduced:
        raise ValueError('Coverage preparation did not reproduce original input')
    coverage = load('baseline-coverage.json')
    groups = collections.defaultdict(collections.Counter)
    for row in coverage['points']:
        category = 'bus' if 'BusstopPole:' in row['id'] else 'rail'
        groups[category]['total'] += 1
        groups[category]['matched' if row['matched'] else 'unmatched'] += 1
    runtime = {}
    for suffix in ('', '-with-transit'):
        item = load('baseline' + suffix + '-isolated-after.runtime.json')
        cases = [row for row in item['samples'] if row['phase'] != 'cached']
        runtime[suffix or 'standalone'] = dict(cold=item['cold'], distinct=item['distinct'], cached=item['cached'],
            statuses=dict(collections.Counter(row['status'] for row in cases)),
            memory_before=item['memory_before']['memory'], memory_after=item['memory_after']['memory'])
    result = dict(branch=branch, head=git('rev-parse', 'HEAD').decode().strip(),
        staged_unchanged=True, staged_file_count=len(git('diff','--cached','--name-only').decode().splitlines()),
        protected_unchanged=protected, coverage_input_reproduced=True, coverage_groups=groups,
        runtime=runtime, python=sys.version, platform=platform.platform(),
        artifacts=[dict(path=str(path.relative_to(FOLDER)), bytes=path.stat().st_size,
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            for path in (FOLDER/'input/kanto-261124.osm.pbf', FOLDER/'baseline-network.json.gz')])
    (FOLDER / 'final-checks.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
