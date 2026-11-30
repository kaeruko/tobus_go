"""Same-input offline display benchmark; never reads or writes transit graphs.

Inputs: SHA-pinned display network, coverage-points, saved public route responses,
and diagnostic cases. Output must be a fresh directory under .automation.
Google Places diagnostic inputs/results must stay local, outside release assets.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from display_walk_geometry import DisplayWalkGeometry, load_network
from tokyo_osm_walk import snap, unpack_tile
from compare_radius import compare


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def walk_cases(obj, prefix='root'):
    if isinstance(obj, dict):
        geometry = obj.get('route_geometry')
        if isinstance(geometry, list):
            for i, leg in enumerate(geometry):
                if leg.get('kind') == 'walk' and len(leg.get('points', [])) >= 2:
                    yield dict(id=f'{prefix}/{i}', start=leg['points'][0], end=leg['points'][-1])
        for key, value in obj.items():
            yield from walk_cases(value, prefix+'/'+key)
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from walk_cases(value, prefix+'/'+str(i))


def main():
    import psutil
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('network', 'coverage', 'responses', 'cases', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--network-sha256', required=True)
    p.add_argument('--candidate', type=Path)
    p.add_argument('--candidate-sha256')
    a = p.parse_args()
    if a.output.exists():
        p.error('use a new output directory')
    a.output.mkdir(parents=True)
    manifest = {k: dict(path=str(getattr(a, k).resolve()), sha256=digest(getattr(a, k)))
                for k in ('network', 'coverage', 'responses', 'cases')}
    proc = psutil.Process()
    rss_before = proc.memory_info().rss
    unpack_tile.cache_clear()
    t = time.perf_counter()
    net = load_network(a.network, a.network_sha256)
    service = DisplayWalkGeometry(net)
    load_ms = (time.perf_counter()-t)*1000
    cases = json.loads(a.cases.read_text(encoding='utf-8-sig'))
    cold = []
    for c in cases:
        t = time.perf_counter()
        result = service.geometry(c['start'], c['end'])
        cold.append(dict(id=c['id'], result=result, ms=(time.perf_counter()-t)*1000))
    radius = compare(net, cases)
    points = json.loads(a.coverage.read_text(encoding='utf-8-sig'))['points']
    endpoints = []
    for point in points:
        anchor = snap(net, tuple(point['point']))
        endpoints.append(dict(point, kind='bus' if 'BusstopPole:' in point['id'] else 'station',
            strict_connected=anchor is not None,
            offset_m=anchor.offset if anchor else None,
            foot=anchor.foot if anchor else None))
    # Deduplicate identical ordered walks, retain all occurrence IDs for multi-leg review.
    unique = {}
    for c in walk_cases(json.loads(a.responses.read_text(encoding='utf-8-sig'))):
        key = (tuple(c['start']), tuple(c['end']))
        if key not in unique:
            unique[key] = dict(c, occurrences=[])
        unique[key]['occurrences'].append(c['id'])
    walks = []
    for c in unique.values():
        t = time.perf_counter()
        result = service.geometry(c['start'], c['end'])
        walks.append(dict(c, baseline=result, uncached_ms=(time.perf_counter()-t)*1000))
    warm = []
    for _ in range(10):
        for c in unique.values():
            t = time.perf_counter()
            service.geometry(c['start'], c['end'])
            warm.append((time.perf_counter()-t)*1000)
    candidate_stats = None
    if a.candidate:
        other = DisplayWalkGeometry(load_network(a.candidate, a.candidate_sha256))
        manifest['candidate'] = dict(path=str(a.candidate.resolve()), sha256=digest(a.candidate))
        for point in endpoints:
            anchors, facility = other._access(tuple(point['point']))
            point.update(candidate_connected=bool(anchors), facility=facility)
        for row in walks:
            row['candidate'] = other.geometry(row['start'], row['end'])
        candidate_stats = dict(statuses=dict(Counter(r['candidate']['status'] for r in walks)),
            changed=sum(r['candidate'] != r['baseline'] for r in walks),
            regressions=sum(r['baseline']['status'] == 'available' and r['candidate']['status'] != 'available' for r in walks))
    summary = dict(inputs=manifest, load_ms=load_ms, diagnostic_cold=cold,
        rss_before=rss_before, rss_after=proc.memory_info().rss,
        peak_working_set=proc.memory_info().peak_wset,
        endpoint_counts={kind: dict(total=sum(r['kind']==kind for r in endpoints),
            strict_connected=sum(r['kind']==kind and r['strict_connected'] for r in endpoints))
            for kind in ('bus', 'station')},
        walks=dict(unique=len(walks), occurrences=sum(len(r['occurrences']) for r in walks),
                   statuses=dict(Counter(r['baseline']['status'] for r in walks))),
        warm_ms=dict(n=len(warm), median=statistics.median(warm),
            p95=sorted(warm)[int((len(warm)-1)*.95)], p99=sorted(warm)[int((len(warm)-1)*.99)]),
        candidate=candidate_stats,
        limitations=['Local Windows measurements, not Lambda cold start.',
                    'Saved route sample is not all possible OD pairs.',
                    'Endpoint snap success does not prove safe physical access.'])
    for name, data in [('summary', summary), ('endpoints', endpoints), ('walks', walks), ('radius', radius)]:
        (a.output/(name+'.json')).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
