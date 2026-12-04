"""Verify retained production comparisons and seal their hashes without secrets.

Usage: python .../seal_production_evidence.py --root EVIDENCE_DIRECTORY
Writes NEW final-summary.json and sha256-manifest.json. Do not overwrite an
earlier seal: preserve it and use explicit new evidence names for later work.
"""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    a = p.parse_args()
    root = a.root
    assert not (root/'final-summary.json').exists()
    assert not (root/'sha256-manifest.json').exists()
    deployment = root/'deployment'
    result = read(deployment/'result.json')
    assert result['status'] == 'PASS' and result['configuration_unchanged']
    assert result['new_and_legacy_search_equal'] and result['catalogs_equal']
    count = 0
    for path in (deployment/'before-http').glob('*.json'):
        if path.name in {'inputs.json','summary.json'} or path.name.endswith('-measurement.json'):
            continue
        assert read(path) == read(deployment/'after-warm'/path.name), path
        count += 1
    assert count == 9
    timings = read(root/'production-log-analysis/request-timings.json')
    cold = [r for r in timings if r['group'] == 'after-first-parallel']
    assert len(cold) == 3 and len({r['stream'] for r in cold}) == 3
    assert all(r['init_ms'] > 0 and not r['transit_startup_observed'] and
               r['http_seconds'] < 10 for r in cold)
    arrival = read(root/'candidate-arrival-production-http.json')
    assert arrival['adopted_in_product'] is False
    assert arrival['payload']['status'] == 'available' and len(arrival['payload']['points']) == 20
    image_hash = read(root/'verified-image.json')['image']
    assert image_hash == read(deployment/'manifest-proof.json')['tested']
    summary = dict(deployment=result, proven_parallel_cold=cold,
        warm_responses_equal=count, android_evidence='ui/29-walk-visible/screen.png',
        android_mode='profile', validated_image=image_hash,
        entrance_candidate_adopted=False, investigated_walk_arrival_points=20,
        app_backup_sha256=hashlib.sha256((root/'app-data-before.tar').read_bytes()).hexdigest())
    with (root/'final-summary.json').open('x', encoding='utf8') as f:
        json.dump(summary, f, indent=2)
    hashes = {}
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.name != 'sha256-manifest.json':
            with path.open('rb') as f:
                hashes[str(path.relative_to(root))] = hashlib.file_digest(f, 'sha256').hexdigest()
    with (root/'sha256-manifest.json').open('x', encoding='utf8') as f:
        json.dump(hashes, f, indent=2)
    print(json.dumps(dict(status='PASS', artifacts=len(hashes),
                         proven_cold=3, equal_warm_responses=9)))


if __name__ == '__main__':
    main()
