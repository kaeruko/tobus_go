"""Prepare full-service-area HTTP/Flutter cases and validate every artifact tile.

Run from repo root: python -X utf8 api/benchmarks/osm_display_review_2026_11_29/prepare_integration.py
Uses preserved inputs beneath .automation/osm-display-review-2026-11-29 only;
never overwrites a previous integration run. Reuse the existing integration
harness with --evidence pointing to the printed directory.
"""
import hashlib
import argparse
import json
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from display_walk_geometry import DisplayWalkGeometry, load_network
from tokyo_osm_walk import unpack_tile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-name', default='full-area-integration')
    args = parser.parse_args()
    directory = ROOT / '.automation/osm-display-review-2026-11-29'
    artifact = directory / 'baseline-network.json.gz'
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    if digest != '747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d':
        raise ValueError('Use the measured service-area artifact')
    if Path(args.output_name).name != args.output_name:
        raise ValueError('Use a directory name beneath the evidence directory')
    output = directory / args.output_name
    output.mkdir(exist_ok=False)
    network = load_network(artifact, digest)
    started = time.perf_counter()
    for payload in network['tiles'].values():
        unpack_tile(payload)
    validation_seconds = time.perf_counter() - started
    shutil.copyfile(artifact, output / 'display-network.json.gz')
    reference = ROOT / '.automation/osm-display-implementation-2026-11-29/fixed-case-responses.json'
    cases = json.loads(reference.read_text(encoding='utf8'))
    service = DisplayWalkGeometry(network)
    comparisons = []
    # Independently pinned statuses and counts for the Nov 24 full-area input.
    expected = [('available', 16), ('available', 39), ('no_walkable_connection', 0), ('available', 3)]
    for row, (status, count) in zip(cases, expected, strict=True):
        response = service.geometry(tuple(row['start']), tuple(row['end']))
        if response['status'] != status or len(response.get('points', [])) != count:
            raise AssertionError((row['case'], response))
        same_geometry = response.get('points') == row['response'].get('points')
        if not same_geometry:
            raise AssertionError('Pinned Shimbashi polyline changed: ' + row['case'])
        comparisons.append(dict(case=row['case'], same_points_as_shimbashi_extract=same_geometry,
            same_status=response['status'] == row['response']['status']))
        row['response'] = response
    (output / 'fixed-case-responses.json').write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding='utf8')
    (output / 'validation.json').write_text(json.dumps(dict(sha256=digest, validated_tiles=len(network['tiles']),
        validation_seconds=validation_seconds, reference_cases_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),
        comparisons=comparisons), indent=2), encoding='utf8')
    print(output)


if __name__ == '__main__':
    main()
