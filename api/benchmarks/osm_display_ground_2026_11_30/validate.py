"""Compare frozen pre-review display code and ground-only facility routing.

Run with --before-source --before-sha256 --network --network-sha256
--previous-evidence --output (new directory). Reuses saved 186 ODs, four HTTP
cases, seven real-search walks and 4024 anchors; no OSM/transit regeneration.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from display_walk_geometry import DisplayWalkGeometry, load_network
from tokyo_osm_walk import cell, project, unpack_tile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ground_audit(net, points):
    missing = []
    for a, b in zip(points, points[1:]):
        segments = []
        for key in {cell(a), cell(b)}:
            payload = net['tiles'].get(key)
            if payload is not None:
                segments.extend(unpack_tile(payload)[0])
        if not any(s.ground and project(a, s).offset < .001
                   and project(b, s).offset < .001 for s in segments):
            missing.append([a, b])
    return missing


def main():
    import psutil
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('before-source', 'network', 'previous-evidence', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    for name in ('before', 'network'):
        p.add_argument('--' + name + '-sha256', required=True)
    p.add_argument('--explicit-cases', type=Path)
    a = p.parse_args()
    if a.output.exists():
        p.error('use a new output directory')
    if sha(a.before_source) != a.before_sha256:
        raise ValueError('frozen baseline source SHA mismatch')
    spec = importlib.util.spec_from_file_location('frozen_display_before', a.before_source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    net = load_network(a.network, a.network_sha256)
    before, after = module.DisplayWalkGeometry(net), DisplayWalkGeometry(net)
    read = lambda name: json.loads((a.previous_evidence / name).read_text(encoding='utf8'))
    inputs = [a.before_source, a.network,
              a.previous_evidence / 'policies-exact.json',
              a.previous_evidence / 'compared-exact/walks.json',
              a.previous_evidence / 'compared-exact/endpoints.json']
    rows = []
    for row in read('policies-exact.json')['rows']:
        times, results = {}, {}
        for name, service in (('before', before), ('after', after)):
            started = time.perf_counter()
            results[name] = service.geometry(row['start'], row['end'])
            times[name] = (time.perf_counter() - started) * 1000
        if results['before'] != row['configured']:
            raise ValueError('frozen code does not reproduce saved policy result')
        result = dict(station=row['station'], name=row['name'], bus=row['bus'],
            start=row['start'], end=row['end'], **results, ms=times,
            non_ground_legs=ground_audit(net, results['after'].get('points', []))
                if 'endpoint_access' in results['after'] else None)
        rows.append(result)
    walks = []
    for row in read('compared-exact/walks.json'):
        old = before.geometry(row['start'], row['end'])
        new = after.geometry(row['start'], row['end'])
        walks.append(dict(id=row['id'], before=old, after=new))
    endpoints = []
    for row in read('compared-exact/endpoints.json'):
        old, old_facility = before._access(tuple(row['point']))
        new, new_facility = after._access(tuple(row['point']))
        endpoints.append(dict(id=row['id'], before=bool(old), after=bool(new),
                              before_facility=old_facility, after_facility=new_facility))
    fixed_path = ROOT / '.automation/osm-display-review-2026-11-29/full-area-integration/fixed-case-responses.json'
    inputs.append(fixed_path)
    fixed = []
    for row in json.loads(fixed_path.read_text()):
        old = before.geometry(row['start'], row['end'])
        new = after.geometry(row['start'], row['end'])
        fixed.append(dict(start=row['start'], end=row['end'], before=old, after=new))
    summary = dict(inputs=[dict(path=str(p.resolve()), sha256=sha(p)) for p in inputs],
        status_counts={k: dict(Counter(r[k]['status'] for r in rows)) for k in ('before', 'after')},
        changed=sum(r['before'] != r['after'] for r in rows),
        became_unavailable=sum(r['before']['status'] == 'available' and r['after']['status'] != 'available' for r in rows),
        retained_available_changed=sum(r['before']['status'] == r['after']['status'] == 'available'
                                      and r['before'] != r['after'] for r in rows),
        facility_non_ground_after=sum(bool(r['non_ground_legs']) for r in rows),
        real_walk_changes=sum(r['before'] != r['after'] for r in walks),
        endpoint_changes=sum(r['before'] != r['after'] or r['before_facility'] != r['after_facility'] for r in endpoints),
        fixed_case_changes=sum(r['before'] != r['after'] for r in fixed),
        rss=psutil.Process().memory_info().rss,
        limitations=['186 saved diagnostic ODs, not full OD coverage',
                      'Single-process local timings include shared tile-cache effects'])
    diagnostic_path = a.previous_evidence / 'local-diagnostic-bus-cases.json'
    diagnostic = []
    for row in json.loads(diagnostic_path.read_text(encoding='utf8')):
        old = before.geometry(row['start'], row['end'])
        new = after.geometry(row['start'], row['end'])
        diagnostic.append(dict(id=row['id'], before=old, after=new))
    summary['inputs'].append(dict(path=str(diagnostic_path.resolve()), sha256=sha(diagnostic_path)))
    summary['ikebukuro_diagnostic'] = dict(total=len(diagnostic),
        status_counts=dict(Counter(r['after']['status'] for r in diagnostic)),
        changed=sum(r['before'] != r['after'] for r in diagnostic))
    explicit = []
    if a.explicit_cases:
        summary['inputs'].append(dict(path=str(a.explicit_cases.resolve()),sha256=sha(a.explicit_cases)))
        for row in json.loads(a.explicit_cases.read_text(encoding='utf8')):
            old=before.geometry(row['start'],row['end'])
            new=after.geometry(row['start'],row['end'],start_facility_id=row.get('start_facility_id'),
                end_facility_id=row.get('end_facility_id'))
            explicit.append(dict(id=row['id'],before=old,after=new,
                non_ground_legs=ground_audit(net,new.get('points',[]))))
        summary['explicit_group'] = dict(total=len(explicit),
            before=dict(Counter(r['before']['status'] for r in explicit)),
            after=dict(Counter(r['after']['status'] for r in explicit)),
            non_ground=sum(bool(r['non_ground_legs']) for r in explicit))
    a.output.mkdir(parents=True)
    for name, data in [('summary', summary), ('policies', rows), ('walks', walks), ('endpoints', endpoints), ('fixed', fixed), ('diagnostic', diagnostic), ('explicit', explicit)]:
        (a.output / (name + '.json')).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
