"""Prepare the four pinned Shimbashi cases for local API/Flutter integration.

python api/benchmarks/osm_display_2026_11_29/prepare_cases.py --evidence .automation/osm-display-implementation-2026-11-29
Requires the display artifact built from the documented Nov 29 Shimbashi XML.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from display_walk_geometry import DisplayWalkGeometry, load_network


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', type=Path, required=True)
    directory = parser.parse_args().evidence
    artifact = directory / 'display-network.json.gz'
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    network = load_network(artifact, digest)
    if network['source']['sha256'] != 'ca50db07da1a1f420542d4a10632b5ea04d545b479ede0d3a6399411bda4ec8c':
        raise ValueError('Use the reviewed Shimbashi XML, not another OSM snapshot')
    service = DisplayWalkGeometry(network)
    cases = [
        ('737.1 to 737.5', (35.666884, 139.758506), (35.665937, 139.759243), 'available', 16),
        ('north 2034.1 to 737.5', (35.668054, 139.756858), (35.665937, 139.759243), 'available', 39),
        ('JR station representative to 737.5', (35.6661713, 139.7582202), (35.665937, 139.759243), 'no_walkable_connection', 0),
        ('mapped Ginza exit to 737.1', (35.6671562, 139.7583819), (35.666884, 139.758506), 'available', 3),
    ]
    results = []
    for label, start, end, status, count in cases:
        response = service.geometry(start, end)
        if response['status'] != status or len(response.get('points', [])) != count:
            raise AssertionError('Pinned endpoint geometry changed: ' + label)
        results.append(dict(case=label, start=start, end=end, response=response))
    (directory / 'fixed-case-responses.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf8')
    print('Prepared four fixed cases; artifact SHA-256:', digest)


if __name__ == '__main__':
    main()
