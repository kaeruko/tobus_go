"""Benchmark-only restoration from corroborated building evidence."""
import copy


def restore_candidates(candidates, recovery, manifest):
    result = copy.deepcopy(candidates)
    originals = {g['id']: g for g in manifest['groups']}
    additions = []
    for row in recovery:
        if row['status'] != 'corroborated_candidate':
            continue
        gid = row['id']
        original = originals[gid]
        if set(row['entrances']) != {e['node'] for e in original['entrances']}:
            raise ValueError(f'recovered entrance evidence mismatch: {gid}')
        matches = [p for p in result
                   if set(row['contained_station_nodes']) & set(p['station_nodes'])]
        if len(matches) > 1:
            raise ValueError(f'ambiguous existing station identity: {gid}')
        if matches:
            p, = matches
            if p['name'] != row['name'] or p['request_radius_m'] != original['request_radius_m']:
                raise ValueError(f'recovered station identity/radius mismatch: {gid}')
            for field, points in (('station_points', original['station_points']),
                                  ('entrances', original['entrances'])):
                old = {point['node']: point for point in p[field]}
                for point in points:
                    if point['node'] in old and old[point['node']] != point:
                        raise ValueError(f'conflicting recovered point: {gid}')
                    old[point['node']] = point
                p[field] = [old[n] for n in sorted(old)]
            p['station_nodes'] = [point['node'] for point in p['station_points']]
            p['entrance_nodes'] = [point['node'] for point in p['entrances']]
            p['retains_original_scope'] = False
            mode = 'extend'
        else:
            p = dict(name=row['name'], label=row['name'], key=gid + '/original',
                     source_id=gid, area_ids=[], station_points=original['station_points'],
                     entrances=original['entrances'],
                     station_nodes=[point['node'] for point in original['station_points']],
                     entrance_nodes=row['entrances'],
                     request_radius_m=original['request_radius_m'], retains_original_scope=True)
            result.append(p)
            mode = 'new'
        p.setdefault('recovered_source_ids', []).append(gid)
        additions.append(dict(source=gid, target=p['key'], mode=mode, entrances=row['entrances']))
    if len({p['key'] for p in result}) != len(result):
        raise ValueError('duplicate destination key after recovery')
    if len({p['label'] for p in result}) != len(result):
        raise ValueError('duplicate destination label after recovery')
    return result, additions
