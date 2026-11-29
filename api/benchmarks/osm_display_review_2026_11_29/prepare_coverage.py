"""Reproduce service-area bounds from pinned physical stops without changing them.

python -X utf8 api/benchmarks/osm_display_review_2026_11_29/prepare_coverage.py --directory NEW_EVIDENCE_DIR
Copy the pinned PBF to NEW_EVIDENCE_DIR/input/kanto-261124.osm.pbf before build.
Requires the preserved Nov 25 graph and Nov 27 bus source beneath the repo root.
Only SHA-verified local pickle is opened; no credentials or live services used.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import pickle
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))


def verified(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f'Input checksum mismatch: {path.name}')
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, required=True)
    folder = parser.parse_args().directory
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / 'coverage-config.json').exists() or (folder / 'coverage-points.json').exists():
        raise ValueError('Use a new directory; do not overwrite evidence')
    graph = verified(ROOT / '.cache/tokyo-v3-release-20261125/app_data.pkl',
        '074952198fe859eb32e8c455a2eaf54ae687a291fea14f2d78a59d47a86c8f86')
    bus = verified(ROOT / '.automation/toei-bus-review-2026-11-29/input/2026-11-27/odpt_BusstopPole.json',
        'ac2606700e38145eb2b4ac5163c3bfaa179e73835580f66c9ded112d0b3343a0')
    with graph.open('rb') as file:
        data = pickle.load(file)
    points = {node[1]: dict(id=node[1], name=attr.get('name'), point=[attr['lat'], attr['lon']])
        for node, attr in data['G'].nodes(data=True)
        if node[0] == 'phys' and node[1].startswith(('odpt.BusstopPole:Toei.', 'odpt.Station:Toei.', 'odpt.Station:TokyoMetro.'))}
    for row in json.loads(bus.read_text(encoding='utf8')):
        key = row['owl:sameAs']
        points[key] = dict(id=key, name=row.get('dc:title'), point=[row['geo:lat'], row['geo:long']])
    coordinates = [p['point'] for p in points.values()]
    padding = 2200
    dy = padding / 110000
    north = max(p[0] for p in coordinates) + dy
    dx = dy / math.cos(math.radians(north))
    bounds = [min(p[1] for p in coordinates)-dx, min(p[0] for p in coordinates)-dy,
              max(p[1] for p in coordinates)+dx, north]
    bounds = [round(v, 6) for v in bounds]
    evidence = dict(basis='Nov 27 bus poles + SHA-verified Nov 25 Toei/Metro station physical nodes',
        count=len(points), padding_m=padding, bounds=bounds, points=list(points.values()))
    config = dict(pbf='input/kanto-261124.osm.pbf', source_url='https://download.geofabrik.de/asia/japan/kanto-261124.osm.pbf',
        source_date='2026-11-24', sha256='951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4',
        bounds=bounds, station_nodes={})
    for name, content in [('coverage-points.json', evidence), ('coverage-config.json', config)]:
        (folder / name).write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(dict(count=len(points), bounds=bounds)))


if __name__ == '__main__':
    main()
