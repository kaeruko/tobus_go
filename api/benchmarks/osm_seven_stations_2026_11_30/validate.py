"""Compare identical seven-station OD pools and preserved walking regressions.

--baseline --baseline-sha256 --candidate --candidate-sha256 --coverage
--previous --review --output NEW_DIRECTORY. All results stay in .automation.
Bus proximity selects diagnostic cases only, never entrance membership.
--profile GROUP_ID --point LAT LON --bus LAT LON runs one fresh-process profile.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
sys.path.insert(0, str(ROOT / 'api/benchmarks/osm_display_ground_2026_11_30'))
from display_walk_geometry import load_network
from benchmarks.osm_facility_batch_2026_11_30.review_batch import GroundOnlyFacilityTrial
from walking_access import haversine_m
from validate import ground_audit


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stats(values):
    return dict(median=statistics.median(values), p95=sorted(values)[int((len(values)-1)*.95)], max=max(values))


def main():
    import psutil
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('baseline', 'candidate', 'coverage', 'previous', 'review', 'output'):
        p.add_argument('--' + n, type=Path)
    for n in ('baseline', 'candidate'):
        p.add_argument('--' + n + '-sha256')
    p.add_argument('--profile')
    p.add_argument('--point', nargs=2, type=float)
    p.add_argument('--bus', nargs=2, type=float)
    a = p.parse_args()
    if a.profile:
        started = time.perf_counter()
        net = load_network(a.candidate, a.candidate_sha256)
        loaded = time.perf_counter()
        service = GroundOnlyFacilityTrial(net)
        options = {} if a.profile == 'coordinate' else dict(end_facility_id=a.profile)
        first = service.geometry(a.bus, a.point, **options)
        finished = time.perf_counter()
        warm = []
        for _ in range(20):
            tick = time.perf_counter(); result = service.geometry(a.bus, a.point, **options)
            warm.append((time.perf_counter()-tick)*1000)
            if result != first: raise ValueError('warm result changed')
        print(json.dumps(dict(load_ms=(loaded-started)*1000, first_route_ms=(finished-loaded)*1000,
            cold_total_ms=(finished-started)*1000, warm_ms=stats(warm),
            rss_bytes=psutil.Process().memory_info().rss, status=first['status'])))
        return
    if not all((a.baseline, a.candidate, a.coverage, a.previous, a.review, a.output)):
        p.error('all comparison inputs required')
    if a.output.exists(): p.error('use a new output directory')
    oldnet = load_network(a.baseline, a.baseline_sha256)
    net = load_network(a.candidate, a.candidate_sha256)
    if oldnet['tiles'] != net['tiles'] or oldnet['source'] != net['source']:
        raise ValueError('OSM source tiles changed')
    before, after = GroundOnlyFacilityTrial(oldnet), GroundOnlyFacilityTrial(net)
    coverage = read(a.coverage)['points']
    buses = [r for r in coverage if r['id'].startswith('odpt.BusstopPole:')]
    rows, summary, profiles = [], [], []
    successful_cases = []
    for group in net['facilities']['groups']:
        gid = group['id']; name = group['name']; points = group['station_points']
        center = [statistics.mean(p['point'][i] for p in points) for i in (0, 1)]
        nearby = sorted(buses, key=lambda b: (haversine_m(*center, *b['point']), b['id']))
        nearby = [b for b in nearby if haversine_m(*center, *b['point']) <= 800][:15]
        if not nearby: raise ValueError('no actual diagnostic bus poles')
        local = []
        for station in points:
            for bus in nearby:
                for direction in ('to_group', 'from_group'):
                    start, end = (bus['point'], station['point']) if direction == 'to_group' else (station['point'], bus['point'])
                    options = {('end_facility_id' if direction == 'to_group' else 'start_facility_id'): gid}
                    times = {}; results = {}
                    modes = [('coordinate', before, {}), ('previous', before, options if gid in before.facilities.groups else {}), ('candidate', after, options)]
                    for mode, service, kwargs in modes:
                        tick = time.perf_counter(); results[mode] = service.geometry(start, end, **kwargs)
                        times[mode] = (time.perf_counter()-tick)*1000
                    tick = time.perf_counter(); warm = after.geometry(start, end, **options)
                    times['candidate_cached'] = (time.perf_counter()-tick)*1000
                    if warm != results['candidate']: raise ValueError('warm response mismatch')
                    response = results['candidate']; missing = ground_audit(net, response.get('points', []))
                    if missing: raise ValueError('non-ground candidate path')
                    access = response.get('endpoint_access', [None, None])[1 if direction == 'to_group' else 0]
                    selected = access.get('osm_node_id') if access else None
                    if response['status'] == 'available' and selected not in {e['node'] for e in group['entrances']}:
                        raise ValueError('wrong facility or entrance')
                    opposite = False
                    if response['status'] == 'available':
                        endpoint = next(e['point'] for e in group['entrances'] if e['node'] == selected)
                        opposite = sum((bus['point'][i]-center[i])*(endpoint[i]-center[i]) for i in (0, 1)) < 0
                    row = dict(group=gid, name=name, station_node=station['node'], bus=bus['id'], direction=direction,
                        start=start, end=end, **options, **results, ms=times, non_ground_legs=missing,
                        selected_entrance=selected, opposite_center_heuristic=opposite)
                    local.append(row); rows.append(row)
                    if response['status'] == 'available':
                        successful_cases.append(dict(id=f'{gid}/{station["node"]}/{bus["id"]}/{direction}',
                            start=start, end=end, **options))
        available = lambda mode: sum(r[mode]['status'] == 'available' for r in local)
        summary.append(dict(name=name, group=gid, station_points=len(points), bus_poles=len(nearby), cases=len(local),
            coordinate_available=available('coordinate'), previous_available=available('previous'), candidate_available=available('candidate'),
            lost_coordinate_success=sum(r['coordinate']['status']=='available' and r['candidate']['status']!='available' for r in local),
            opposite_center_flags=sum(r['opposite_center_heuristic'] for r in local),
            selected_entrances=dict(Counter(r['selected_entrance'] for r in local if r['selected_entrance'])),
            route_ms={mode: stats([r['ms'][mode] for r in local]) for mode in ('coordinate','candidate','candidate_cached')}))
        # Cold/warm profiles use separate processes: tile/cache and RSS cannot leak across stations/modes.
        for mode, path, digest, profile in [('coordinate', a.baseline, a.baseline_sha256, 'coordinate'),
                                            ('candidate', a.candidate, a.candidate_sha256, gid)]:
            command=[sys.executable, '-X', 'utf8', str(Path(__file__).resolve()), '--candidate', str(path),
                '--candidate-sha256', digest, '--profile', profile, '--point', *map(str, points[0]['point']),
                '--bus', *map(str, nearby[0]['point'])]
            result=subprocess.run(command,capture_output=True,text=True,encoding='utf8',check=True)
            profiles.append(dict(group=gid, mode=mode, **json.loads(result.stdout)))
    regression = {}
    endpoints = read(a.previous/'compared-exact/endpoints.json')
    regression['endpoints'] = dict(total=len(endpoints), changed=sum(
        before._access(tuple(r['point'])) != after._access(tuple(r['point'])) for r in endpoints))
    for name, cases in [('real_walks',read(a.previous/'compared-exact/walks.json')),
                        ('saved_ods',read(a.previous/'policies-exact.json')['rows']),
                        ('original_explicit_30',read(ROOT/'.automation/osm-facility-ground-review-2026-11-30/local-explicit-group-cases.json'))]:
        changed=0; counts=Counter()
        for r in cases:
            kwargs={k:r[k] for k in ('start_facility_id','end_facility_id') if r.get(k)}
            old=before.geometry(r['start'],r['end'],**kwargs);new=after.geometry(r['start'],r['end'],**kwargs)
            changed += old != new; counts[new['status']] += 1
        regression[name]=dict(total=len(cases),changed=changed,statuses=dict(counts))
    if any(r['changed'] for r in regression.values()): raise ValueError('existing geometry regression')
    a.output.mkdir(parents=True)
    report=dict(inputs=[dict(path=str(x),sha256=sha(x)) for x in (a.baseline,a.candidate,a.coverage,a.review)],
        stations=summary,profiles=profiles,regression=regression,tiles_unchanged=True,
        non_ground_legs=0,limitations=['OSM ground flags do not certify current field conditions',
        'Opposite-center flags are diagnostic, not a certified wrong-exit detector',
        'Outdoor group access is not an indoor or platform transfer route',
        'Cold/warm are local fresh-process measurements, not AWS cold/p99 guarantees'])
    for name, data in [('summary',report),('rows',rows),('successful-cases',successful_cases)]:
        (a.output/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(stations=summary,profiles=profiles,regression=regression),ensure_ascii=False))


if __name__=='__main__':main()
