"""Compare retained raw responses and summarize measurements; never alter inputs.

python .../summarize.py --root .automation/walk-timeout-2026-12-04
The final run must contain every baseline response. Equality is full JSON,
including geometry, source version, offsets and access metadata.
"""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    root = args.root
    count = 0
    for before in sorted((root / 'docker-before').glob('*-response.json')):
        assert json.loads(before.read_text()) == json.loads(
            (root / 'docker-after-final' / before.name).read_text()), before
        count += 1
    assert count == 18, count
    comparisons = []
    for name in ['single-0', 'single-1', 'single-2', 'sequential',
                 'parallel-0', 'parallel-1', 'parallel-2']:
        before = json.loads((root / 'docker-before' / f'{name}-measurements.json').read_text())
        after = json.loads((root / 'docker-after-final' / f'{name}-measurements.json').read_text())
        assert len(before) == len(after)
        for a, b in zip(before, after):
            assert (a['case'], a['status'], a['points']) == (b['case'], b['status'], b['points'])
            assert 'transit_startup_s' not in b['phases'], b
            comparisons.append(dict(condition=name, case=a['case'], iteration=a['iteration'],
                status=b['status'], points=b['points'], before_s=a['handler_s'],
                after_s=b['handler_s'], before_import_s=a['import_s'],
                after_import_s=b['import_s'], before_phases=a['phases'], after_phases=b['phases']))
    result = dict(equal_responses=count, comparisons=comparisons)
    (root / 'final-comparison.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    # Hash every retained artifact, excluding this manifest's own bytes.
    hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(root.rglob('*')) if p.is_file() and p.name != 'sha256-manifest.json'}
    (root / 'sha256-manifest.json').write_text(json.dumps(hashes, indent=2), encoding='utf8')
    print(json.dumps(dict(equal_responses=count, artifacts=len(hashes))))


if __name__ == '__main__':
    main()
