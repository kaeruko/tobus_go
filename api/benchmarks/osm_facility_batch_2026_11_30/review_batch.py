"""Offline comparison of explicit facility walking policies; never a production fallback.

Run against the pinned batch network and saved comparison rows. The alternative
uses the existing pedestrian graph for intermediate links but the same reviewed
ground entrance/ordinary 15m anchors. Results are diagnostics, not an approval.
The frozen PBF is read only to identify the source ways of non-ground links.
Also sample independent public-network origins for facilities lacking bus samples.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))

from display_walk_geometry import DisplayWalkGeometry, load_network
from tokyo_osm_build import way_profile
from tokyo_osm_walk import cell, nearby_cells, project, snap, unpack_tile
from walking_access import haversine_m


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf8')


class HistoricalGeometryTrial(DisplayWalkGeometry):
    """Preserve the pre-shared-node comparison contract."""

    def _same_ground_node(self, starts, ends, start_facility_id, end_facility_id):
        return None


class GroundOnlyFacilityTrial(HistoricalGeometryTrial):
    """Frozen historical ground-only policy for independent replay."""

    def _routing_network(self, *, facility_route, explicit_facility):
        return self.ground_network if facility_route else self.network


class ExistingPedestrianGraphTrial(HistoricalGeometryTrial):
    """Independent alternative: retain legacy ground anchoring, use all walk edges."""

    def _routing_network(self, *, facility_route, explicit_facility):
        return self.network if explicit_facility else super()._routing_network(
            facility_route=facility_route, explicit_facility=explicit_facility,
        )


def segment_matches(network, a, b):
    """Identify directed graph edges matching a drawn segment (1mm tolerance).

    Multiple matches remain visible; geometry alone does not prove way identity.
    """
    matches = {}
    for key in {cell(a), cell(b)}:
        payload = network['tiles'].get(key)
        if payload is None:
            continue
        for seg in unpack_tile(payload)[0]:
            p, q = project(a, seg), project(b, seg)
            if p.offset >= .001 or q.offset >= .001:
                continue
            if p.fraction == q.fraction:
                continue
            bit = 1 if q.fraction > p.fraction else 2
            if seg.directions & bit:
                matches[(seg.u, seg.v, bit)] = dict(
                    u=seg.u, v=seg.v, direction=bit, ground=seg.ground,
                )
    return list(matches.values())


def nonground_segments(network, response):
    result = []
    points = response.get('points', [])
    for a, b in zip(points, points[1:]):
        if a == b:
            continue
        matches = segment_matches(network, a, b)
        if not matches:
            raise ValueError(f'line segment not matched to directed graph: {a!r} -> {b!r}')
        if not any(edge['ground'] for edge in matches):
            result.append(dict(start=a, end=b, edges=matches))
    return result


def pbf_way_evidence(path, pairs):
    """Find all original OSM highway ways sharing the exact node-ID pair."""
    import osmium

    found = defaultdict(list)
    processor = osmium.FileProcessor(str(path), osmium.osm.WAY).with_filter(
        osmium.filter.KeyFilter('highway')
    )
    for way in processor:
        refs = [node.ref for node in way.nodes]
        for a, b in zip(refs, refs[1:]):
            pair = tuple(sorted((a, b)))
            if pair not in pairs:
                continue
            tags = dict(way.tags)
            profile = way_profile(tags)
            if profile is not None:
                directions, ground = profile
                if a > b:
                    directions = ((directions & 1) << 1) | ((directions & 2) >> 1)
                profile = dict(directions=directions, ground=ground)
            found[pair].append(dict(way=way.id, tags=tags, profile=profile))
    missing = pairs - found.keys()
    if missing:
        raise ValueError(f'graph edges missing from pinned PBF: {sorted(missing)[:20]}')
    return [
        dict(u=u, v=v, ways=found[u, v])
        for u, v in sorted(pairs)
    ]


def road_probes(network, point, entrances):
    """Two fixed spatial bands, independent of any successful route.

    Sample ground-edge midpoints, not facility entrances, bus stops or
    invented locations. Try the nearest 30 ranked candidates per band only
    to establish an unambiguous ordinary snap; record empty bands explicitly.
    """
    candidates = {}
    for key in nearby_cells(point, 800):
        payload = network['tiles'].get(key)
        if payload is None:
            continue
        for seg in unpack_tile(payload)[0]:
            if not seg.ground:
                continue
            mid = tuple((a + b) / 2 for a, b in zip(seg.a, seg.b))
            distance = haversine_m(*point, *mid)
            if not 100 <= distance <= 800:
                continue
            if min(haversine_m(*mid, *e['point']) for e in entrances) < 30:
                continue
            candidates[seg.u, seg.v] = (distance, mid, seg.u, seg.v)
    result = []
    for low, high, target in ((100, 400, 250), (400, 800, 600)):
        ranked = sorted(
            (item for item in candidates.values() if low <= item[0] < high),
            key=lambda item: (abs(item[0] - target), item[2], item[3]),
        )
        chosen = None
        for distance, mid, u, v in ranked[:30]:
            anchor = snap(network, mid)
            if anchor is not None and (anchor.segment.u, anchor.segment.v) == (u, v):
                chosen = dict(point=mid, distance_m=distance, u=u, v=v)
                break
        result.append(dict(
            band_m=[low, high], candidate_count=len(ranked), probe=chosen,
            reason=None if chosen is not None else 'no_unique_snap_in_ranked_30',
        ))
    return result


def compare(ground, existing, row, *, replay_saved):
    kwargs = {key: row[key] for key in ('start_facility_id', 'end_facility_id') if row.get(key)}
    if len(kwargs) != 1:
        raise ValueError('expected exactly one explicitly selected facility')
    response, elapsed = {}, {}
    for name, service in (('ground_only', ground), ('existing_pedestrian', existing)):
        started = time.perf_counter()
        response[name] = service.geometry(row['start'], row['end'], **kwargs)
        elapsed[name] = (time.perf_counter() - started) * 1000
    if replay_saved and response['ground_only'] != row['after']:
        raise ValueError(f'saved ground-only response mismatch: {row["group"]}, {row["start"]}, {row["end"]}')
    alternatives = nonground_segments(ground.network, response['existing_pedestrian'])
    return dict(
        group=row['group'], name=row['name'], start=row['start'], end=row['end'],
        **kwargs, before=row.get('before'), **response, ms=elapsed,
        nonground_segments=alternatives, origin_kind=row.get('origin_kind', 'actual_bus_pole'),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('network', 'rows', 'facility-results', 'pbf'):
        p.add_argument('--' + name, type=Path, required=True)
        p.add_argument('--' + name + '-sha256', required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('use a new output directory')
    inputs = {}
    for name in ('network', 'rows', 'facility_results', 'pbf'):
        path = getattr(args, name)
        digest = sha(path)
        if digest != getattr(args, name + '_sha256'):
            raise ValueError(f'input checksum mismatch: {name}')
        inputs[name] = dict(path=str(path), sha256=digest)
    network = load_network(args.network, args.network_sha256)
    if network['source']['sha256'] != args.pbf_sha256:
        raise ValueError('network and PBF source mismatch')
    ground = GroundOnlyFacilityTrial(network)
    existing = ExistingPedestrianGraphTrial(network)
    rows = read(args.rows)
    facility_results = read(args.facility_results)
    groups = {g['id']: g for g in network['facilities']['groups']}
    if set(groups) != {r['id'] for r in facility_results}:
        raise ValueError('facility inventory does not match saved comparison')
    if Counter(row['group'] for row in rows) != Counter(
        {r['id']: r['cases'] for r in facility_results if r['cases']}
    ):
        raise ValueError('saved row count mismatch')
    compared = []
    for i, row in enumerate(rows, 1):
        compared.append(compare(ground, existing, row, replay_saved=True))
        if i % 100 == 0:
            print(f'bus cases {i}/{len(rows)}', flush=True)
    probes, synthetic = [], []
    for item in facility_results:
        if item['cases']:
            continue
        group = groups[item['id']]
        station = group['station_points'][0]['point']
        selected = road_probes(network, station, group['entrances'])
        probes.append(dict(group=item['id'], name=item['name'], bands=selected))
        for band in selected:
            probe = band['probe']
            if probe is None:
                continue
            for origin, destination, arg in (
                (probe['point'], station, 'end_facility_id'),
                (station, probe['point'], 'start_facility_id'),
            ):
                synthetic.append(compare(ground, existing, dict(
                    group=item['id'], name=item['name'], start=origin, end=destination,
                    origin_kind='osm_ground_edge_midpoint', **{arg: item['id']},
                ), replay_saved=False))
        print(f'unsampled facility {len(probes)}: {item["id"]}', flush=True)
    pairs = {
        (edge['u'], edge['v'])
        for row in compared + synthetic
        for segment in row['nonground_segments']
        for edge in segment['edges']
    }
    evidence = pbf_way_evidence(args.pbf, pairs)
    def counts(items):
        return dict(cases=len(items), transitions=[
            dict(ground_only=a, existing_pedestrian=b, count=n)
            for (a, b), n in sorted(Counter(
                (r['ground_only']['status'], r['existing_pedestrian']['status'])
                for r in items
            ).items())
        ])
    summary = dict(
        inputs=inputs, bus=counts(compared), independent_road_probes=counts(synthetic),
        unsampled_facilities=len(probes),
        newly_sampled_facilities=len({row['group'] for row in synthetic}),
        remaining_unsampled_facilities=[r['group'] for r in probes if not any(
            band['probe'] is not None for band in r['bands']
        )],
        nonground_edge_pairs=len(pairs), production_ready=False,
        limitations=[
            'Alternative uses the existing directed pedestrian graph, not newly verified public ways.',
            'All source ways for each edge are retained; coincident edge matches can be ambiguous.',
            'Road probes are structural tests, not actual itineraries or evidence of bus service.',
            'Ground-only and existing pedestrian policies are compared independently, never retried.',
        ],
    )
    args.output.mkdir(parents=True)
    for name, value in (
        ('summary', summary), ('bus-comparison', compared),
        ('road-probe-comparison', synthetic), ('road-probes', probes),
        ('nonground-way-evidence', evidence),
    ):
        write(args.output / (name + '.json'), value)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
