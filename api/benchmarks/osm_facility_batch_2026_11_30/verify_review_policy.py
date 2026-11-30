"""Replay the frozen review with the actual production display class.

No PBF scan, alternative routing, or data regeneration. Verify exact reviewed
facility outputs plus unchanged ordinary-coordinate outputs for all bus cases.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from display_walk_geometry import DisplayWalkGeometry, load_network

NETWORK_SHA = 'faed6039f01912e7a91be5f38f4c27b48abbc56886d139eb81a5696c1114e66e'
INPUTS = {
    'bus-comparison.json': 'a3c5019da36b01e5a0a2f1687d52c381c2f76ae4c9a563606f0195a54aad3963',
    'road-probe-comparison.json': '25da778b76c5fccccf54d92b007bb6615347e5e8185ff8d04eeed6149d83175d',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--network', required=True, type=Path)
    parser.add_argument('--review', required=True, type=Path)
    args = parser.parse_args()
    saved = {}
    for name, expected in INPUTS.items():
        raw = (args.review / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f'review checksum mismatch: {name}')
        saved[name] = json.loads(raw)
    service = DisplayWalkGeometry(load_network(args.network, NETWORK_SHA))
    changed = []
    for name, rows in saved.items():
        counts = Counter()
        for i, row in enumerate(rows, 1):
            kwargs = {k: row[k] for k in ('start_facility_id', 'end_facility_id') if row.get(k)}
            result = service.geometry(row['start'], row['end'], **kwargs)
            if result != row['existing_pedestrian']:
                a, b = row['start'], row['end']
                expected_pair = sorted([[35.626266, 139.724003], [35.6262562, 139.7236303]])
                if not (name == 'bus-comparison.json' and row['group'] == 'osm-relation-9716492'
                        and sorted([a, b]) == expected_pair
                        and row['existing_pedestrian']['status'] == 'no_walkable_connection'
                        and result['status'] == 'same_ground_node'
                        and len(result['points']) == 1
                        and any(x.get('osm_node_id') == 6672836449
                                for x in result['endpoint_access'])):
                    raise ValueError(f'candidate mismatch: {name}:{i} {row["group"]}')
                changed.append((tuple(a), tuple(b)))
            if row['before'] is not None:
                ordinary = service.geometry(row['start'], row['end'])
                if ordinary != row['before']:
                    raise ValueError(f'ordinary route changed: {name}:{i} {row["group"]}')
            counts[result['status']] += 1
        print(json.dumps(dict(input=name, cases=len(rows), statuses=dict(counts)),
                         ensure_ascii=False), flush=True)
    if len(changed) != 2 or changed[0] != changed[1][::-1]:
        raise ValueError(f'expected the two reviewed opposite-direction changes: {changed}')
    print(json.dumps(dict(exact_matches=sum(map(len, saved.values()))-len(changed),
                          expected_shared_node_changes=len(changed)), ensure_ascii=False))


if __name__ == '__main__':
    main()
