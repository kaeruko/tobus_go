"""Replay station partition candidates using the real display router.

The proposed catalog lives ONLY in a separate benchmark service instance.
No API IDs, artifact schema, transit data or deployed catalog are changed.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from display_walk_geometry import load_network
from benchmarks.osm_facility_batch_2026_11_30.review_catalog import INPUTS, inspect, prepare_candidates
from benchmarks.osm_facility_batch_2026_11_30.review_batch import HistoricalGeometryTrial, road_probes
from benchmarks.osm_facility_batch_2026_11_30.recover_held import audit_held
from benchmarks.osm_facility_batch_2026_11_30.restore_candidates import restore_candidates
from benchmarks.osm_facility_batch_2026_11_30.verify_review_policy import NETWORK_SHA, INPUTS as REVIEW_INPUTS


def read(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f'input SHA mismatch: {path}')
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (*INPUTS, 'network', 'review', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--restore-corroborated', action='store_true')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('use new output')
    inputs = {key: read(getattr(args, key), digest) for key, digest in INPUTS.items()}
    net = load_network(args.network, NETWORK_SHA)
    if net['facilities'] != inputs['manifest']:
        raise ValueError('candidate network manifest differs from frozen catalog')
    if (inputs['inventory']['pbf_sha256'] != net['source']['sha256']
            or inputs['supplement']['pbf_sha256'] != net['source']['sha256']
            or inputs['supplement']['inventory_sha256'] != INPUTS['inventory']):
        raise ValueError('inventory source mismatch')
    partitions = inspect(**inputs)
    candidates, aliases = prepare_candidates(partitions, inputs['inventory'], inputs['manifest'])
    reviewed = {filename: read(args.review / filename, digest)
                for filename, digest in REVIEW_INPUTS.items()}
    additions = []
    if args.restore_corroborated:
        recovered = audit_held(**inputs, bus=reviewed['bus-comparison.json'],
                               road=reviewed['road-probe-comparison.json'])
        candidates, additions = restore_candidates(candidates, recovered, inputs['manifest'])
    baseline = HistoricalGeometryTrial(net)
    trial = HistoricalGeometryTrial(net)
    # In-memory, benchmark-only identity map: no versioned artifact or public ID.
    trial.facilities.groups = {
        p['key']: dict(id=p['key'], name=p['label'], station_points=p['station_points'],
                       entrances=p['entrances'], request_radius_m=p['request_radius_m'])
        for p in candidates
    }
    by_source = defaultdict(list)
    for p in candidates:
        for source in {p['source_id'], *p.get('recovered_source_ids', [])}:
            by_source[source].append(p)
    original = {g['id']: g for g in inputs['manifest']['groups']}
    old_rows = [r for file_rows in reviewed.values() for r in file_rows]
    rows, tested = [], set()
    for index, r in enumerate(old_rows):
        reverse = bool(r.get('start_facility_id'))
        arg = 'start_facility_id' if reverse else 'end_facility_id'
        gid = r['group']
        if r.get(arg) != gid:
            raise ValueError(f'bad facility identity: {index}')
        old = baseline.geometry(r['start'], r['end'], **{arg: gid})
        if old != r['existing_pedestrian']:
            raise ValueError(f'frozen baseline mismatch: {index}')
        station = r['start'] if reverse else r['end']
        station_ids = {p['node'] for p in original[gid]['station_points'] if p['point'] == station}
        if not station_ids:
            raise ValueError(f'unknown station point: {index}')
        matching = [p for p in by_source[gid] if station_ids & set(p['station_nodes'])]
        item = dict(index=index, group=gid, origin_kind=r['origin_kind'], old=old['status'])
        if len(matching) != 1:
            item.update(new='not_offered', candidates=[p['key'] for p in matching])
        else:
            p, = matching
            response = trial.geometry(r['start'], r['end'], **{arg: p['key']})
            item.update(new=response['status'], candidate=p['key'])
            tested.add(p['key'])
        rows.append(item)
        if (index + 1) % 100 == 0:
            print(f'frozen cases {index+1}/{len(old_rows)}', flush=True)
    extra = []
    for p in candidates:
        if p['key'] in tested:
            continue
        station = min(p['station_points'], key=lambda point: point['node'])['point']
        bands = road_probes(net, station, p['entrances'])
        for band in bands:
            probe = band['probe']
            if probe is None:
                extra.append(dict(candidate=p['key'], band=band['band_m'], status='unsampled'))
                continue
            for reverse in (False, True):
                a, b = (station, probe['point']) if reverse else (probe['point'], station)
                arg = 'start_facility_id' if reverse else 'end_facility_id'
                result = trial.geometry(a, b, **{arg: p['key']})
                extra.append(dict(candidate=p['key'], band=band['band_m'], reverse=reverse,
                                  start=a, end=b, status=result['status']))
                tested.add(p['key'])
    counts = Counter((r['origin_kind'], r['old'], r['new']) for r in rows)
    successful = {r['candidate'] for r in rows if r['new'] == 'available'}
    successful.update(r['candidate'] for r in extra if r['status'] == 'available')
    summary = dict(candidates=len(candidates), entrances=sum(len(p['entrances']) for p in candidates),
                   tested=len(tested), successful=len(successful),
                   old_transitions=[dict(kind=k, old=o, new=n, count=c)
                                    for (k,o,n),c in sorted(counts.items())],
                   extra_status=dict(Counter(r['status'] for r in extra)), production_ready=False)
    with args.output.open('x', encoding='utf8') as f:
        json.dump(dict(summary=summary, candidates=candidates, aliases=aliases,
                       rows=rows, extra=extra, recovered=additions), f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
