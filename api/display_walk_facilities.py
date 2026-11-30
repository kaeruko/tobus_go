"""Reviewed facility access for map display only; never changes transit anchors.

A polygon describes a reviewed facility area, not a routable indoor surface.
Entrance IDs must already be ground nodes in the pinned OSM display network.
"""
from __future__ import annotations

import math
from urllib.parse import urlsplit

from tokyo_osm_walk import Anchor, cell, inside, unpack_tile

FACILITY_SCHEMA = 'display_walk_facilities/v1'
GROUP_SCHEMA = 'display_walk_facilities/v2'
OBJECT_SCHEMA = 'display_walk_facilities/v3'
PARTITION_SCHEMA = 'display_walk_facilities/v4'
GROUP_SCHEMAS = {GROUP_SCHEMA, OBJECT_SCHEMA, PARTITION_SCHEMA}


def _entries(entries, bounds):
    if not isinstance(entries, list) or not entries:
        raise ValueError('reviewed OSM points must be nonempty')
    seen = set()
    for entry in entries:
        if (not isinstance(entry, dict) or set(entry) != {'node', 'point', 'evidence_url'}
                or type(entry['node']) is not int or entry['node'] <= 0 or entry['node'] in seen):
            raise ValueError('invalid reviewed OSM point')
        seen.add(entry['node'])
        _point(entry['point'], bounds)
        _evidence(entry['evidence_url'])


def _point(raw, bounds):
    if (not isinstance(raw, list) or len(raw) != 2
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in raw)
            or not inside(bounds, raw)):
        raise ValueError(f'invalid facility coordinate: {raw!r}')
    return tuple(raw)


def _evidence(raw):
    if not isinstance(raw, str):
        raise ValueError('facility evidence URL must be a string')
    url = urlsplit(raw)
    if url.scheme != 'https' or not url.hostname:
        raise ValueError('facility evidence must be an HTTPS URL')


def _cross(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _on_segment(a, b, p):
    return (abs(_cross(a, b, p)) <= 1e-14
            and all(min(x, y) - 1e-10 <= z <= max(x, y) + 1e-10
                    for x, y, z in zip(a, b, p)))


def contains(polygon, point):
    """Inclusive boundary test for a reviewed simple, closed lat/lon ring."""
    y, x = point
    hit = False
    for a, b in zip(polygon, polygon[1:]):
        if _on_segment(a, b, point):
            return True
        if (a[0] > y) != (b[0] > y):
            crossing = a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0])
            if x < crossing:
                hit = not hit
    return hit


def _intersects(a, b, c, d):
    if any((_on_segment(a, b, c), _on_segment(a, b, d),
            _on_segment(c, d, a), _on_segment(c, d, b))):
        return True
    return ((_cross(a, b, c) > 0) != (_cross(a, b, d) > 0)
            and (_cross(c, d, a) > 0) != (_cross(c, d, b) > 0))


def _polygon(raw, bounds):
    if not isinstance(raw, list) or len(raw) < 4:
        raise ValueError('facility polygon must be a closed ring')
    ring = [_point(p, bounds) for p in raw]
    if ring[0] != ring[-1] or len(set(ring[:-1])) != len(ring) - 1:
        raise ValueError('facility polygon must be closed with unique vertices')
    origin = ring[0]
    if abs(sum(_cross(origin, a, b) for a, b in zip(ring, ring[1:]))) <= 1e-14:
        raise ValueError('facility polygon has no area')
    edges = list(zip(ring, ring[1:]))
    for i, (a, b) in enumerate(edges):
        for j in range(i + 2, len(edges)):
            if i == 0 and j == len(edges) - 1:
                continue
            if _intersects(a, b, *edges[j]):
                raise ValueError('facility polygon is self-intersecting')
    return ring


def validate_manifest(network, manifest):
    """Validate reviewed metadata; entrance topology is checked independently."""
    if not isinstance(manifest, dict):
        raise ValueError('invalid facility manifest')
    grouped = manifest.get('schema') in GROUP_SCHEMAS
    if (set(manifest) != ({'schema', 'osm_source_sha256', 'facilities', 'groups'} if grouped
                         else {'schema', 'osm_source_sha256', 'facilities'})
            or manifest['schema'] not in {FACILITY_SCHEMA, *GROUP_SCHEMAS}
            or manifest['osm_source_sha256'] != network['source']['sha256']
            or not isinstance(manifest['facilities'], list)
            or (not manifest['facilities'] and not grouped)):
        raise ValueError('invalid facility manifest or OSM source mismatch')
    seen = set()
    if grouped:
        if not isinstance(manifest['groups'], list) or (not manifest['groups'] and manifest['schema'] == GROUP_SCHEMA):
            raise ValueError('station groups must be nonempty')
        partition_areas = set()
        partition_parents = set()
        for group in manifest['groups']:
            partition = manifest['schema'] == PARTITION_SCHEMA and isinstance(group, dict) and 'osm_partition' in group
            object_group = manifest['schema'] in {OBJECT_SCHEMA, PARTITION_SCHEMA} and isinstance(group, dict) and 'osm_object' in group
            identity_keys = {'osm_partition'} if partition else {'osm_object'} if object_group else {'osm_relation'}
            if (not isinstance(group, dict)
                    or set(group) != {'id', 'name', 'evidence_url',
                                     'station_points', 'entrances', 'request_radius_m'} | identity_keys
                    or group['id'] in seen or not isinstance(group['name'], str) or not group['name'].strip()
                    or type(group['request_radius_m']) is not int or not 0 < group['request_radius_m'] <= 1500):
                raise ValueError('invalid reviewed station group')
            if partition:
                obj = group['osm_partition']
                if (not isinstance(obj, dict) or set(obj) != {'parent_relation', 'stop_area_ids'}
                        or type(obj['parent_relation']) is not int or obj['parent_relation'] <= 0
                        or not isinstance(obj['stop_area_ids'], list) or not obj['stop_area_ids']
                        or any(type(x) is not int or x <= 0 for x in obj['stop_area_ids'])
                        or obj['stop_area_ids'] != sorted(set(obj['stop_area_ids']))):
                    raise ValueError('invalid explicit station partition')
                parent, areas = obj['parent_relation'], obj['stop_area_ids']
                expected = f'osm-station-partition-{parent}-' + '-'.join(map(str, areas))
                keys = {(parent, area) for area in areas}
                if (group['id'] != expected or len(expected) > 100
                        or group['evidence_url'] != f'https://www.openstreetmap.org/relation/{parent}'
                        or keys & partition_areas or parent in areas):
                    raise ValueError('invalid or overlapping station partition identity')
                partition_areas.update(keys)
                partition_parents.add(parent)
            elif object_group:
                obj = group['osm_object']
                if (not isinstance(obj, dict) or set(obj) != {'type', 'id'}
                        or obj['type'] not in {'node', 'way', 'relation'}
                        or type(obj['id']) is not int or obj['id'] <= 0
                        or group['id'] != f'osm-{obj["type"]}-{obj["id"]}'
                        or group['evidence_url'] != f'https://www.openstreetmap.org/{obj["type"]}/{obj["id"]}'):
                    raise ValueError('invalid explicit OSM object identity')
            elif (type(group['osm_relation']) is not int or group['osm_relation'] <= 0
                  or group['id'] != f'osm-stop-area-group-{group["osm_relation"]}'):
                raise ValueError('invalid explicit station group identity')
            seen.add(group['id'])
            _evidence(group['evidence_url'])
            _entries(group['station_points'], network['bounds'])
            _entries(group['entrances'], network['bounds'])
        if any(f'osm-relation-{p}' in seen or f'osm-stop-area-group-{p}' in seen
               for p in partition_parents):
            raise ValueError('unsplit parent cannot coexist with station partitions')
    for row in manifest['facilities']:
        if (not isinstance(row, dict)
                or not {'id', 'polygon', 'evidence_url', 'entrances'} <= set(row)
                or set(row) - {'id', 'polygon', 'evidence_url', 'entrances', 'access_policy', 'priority_points'}
                or ('access_policy' in row and row['access_policy'] != 'reviewed_entrances')
                or ('access_policy' in row) != ('priority_points' in row)
                or not isinstance(row['id'], str) or not row['id'].strip()
                or row['id'] in seen
                or not isinstance(row['entrances'], list) or not row['entrances']):
            raise ValueError('invalid or duplicate reviewed facility')
        seen.add(row['id'])
        _evidence(row['evidence_url'])
        ring = _polygon(row['polygon'], network['bounds'])
        if 'priority_points' in row:
            points = row['priority_points']
            if not isinstance(points, list) or not points:
                raise ValueError('entrance priority requires reviewed representative points')
            point_ids, coordinates = set(), set()
            for point in points:
                if (not isinstance(point, dict) or set(point) != {'node', 'point', 'evidence_url'}
                        or type(point['node']) is not int or point['node'] <= 0
                        or point['node'] in point_ids):
                    raise ValueError('invalid reviewed representative point')
                coordinate = _point(point['point'], network['bounds'])
                if coordinate in coordinates or not contains(ring, coordinate):
                    raise ValueError('duplicate or outside representative point')
                _evidence(point['evidence_url'])
                point_ids.add(point['node'])
                coordinates.add(coordinate)
        nodes = set()
        for entry in row['entrances']:
            if (not isinstance(entry, dict)
                    or set(entry) != {'node', 'point', 'evidence_url'}
                    or type(entry['node']) is not int or entry['node'] <= 0
                    or entry['node'] in nodes):
                raise ValueError(f'invalid entrance for facility {row["id"]}')
            nodes.add(entry['node'])
            _evidence(entry['evidence_url'])
            if not contains(ring, _point(entry['point'], network['bounds'])):
                raise ValueError(f'entrance outside reviewed area: {row["id"]}')
    return manifest


def entrance_anchor(network, entry):
    """An entrance is a real OSM node, not a projection onto a nearby road."""
    point, node = tuple(entry['point']), entry['node']
    payload = network['tiles'].get(cell(point))
    segments = unpack_tile(payload)[0] if payload is not None else ()
    matches = [s for s in segments if s.ground and
               ((s.u == node and s.a == point) or (s.v == node and s.b == point))]
    if not matches:
        raise ValueError(f'reviewed entrance {node} is absent from the ground network at {point}')
    seg = min(matches, key=lambda s: (s.u, s.v))
    return Anchor(point, point, 0.0, seg, float(seg.v == node))


def validate_entrances(network, manifest):
    for row in manifest['facilities'] + manifest.get('groups', []):
        for entry in row['entrances']:
            entrance_anchor(network, entry)


class ReviewedFacilityAccess:
    def __init__(self, network, manifest):
        self.network = network
        self.rows = []
        self.groups = {}
        if manifest is not None:
            validate_manifest(network, manifest)
            self.groups = {row['id']: row for row in manifest.get('groups', [])}
            for row in manifest['facilities']:
                ring = row['polygon']
                ys, xs = zip(*ring)
                self.rows.append((min(ys), min(xs), max(ys), max(xs), row))

    def matching(self, point):
        y, x = point
        return [row for south, west, north, east, row in self.rows
                if south <= y <= north and west <= x <= east
                and contains(row['polygon'], point)]

    def anchors(self, row):
        return [(entrance_anchor(self.network, entry),
                 {'kind': 'reviewed_facility_entrance', 'facility_id': row['id'],
                  'osm_node_id': entry['node']})
                for entry in sorted(row['entrances'], key=lambda e: e['node'])]

    def explicit_group(self, group_id):
        if group_id not in self.groups:
            raise ValueError('unknown reviewed station group')
        return self.groups[group_id]

    def group_catalog(self):
        return [dict(id=row['id'], name=row['name'],
                     station_points=[p['point'] for p in row['station_points']],
                     entrance_points=[p['point'] for p in row['entrances']],
                     request_radius_m=row['request_radius_m'])
                for row in sorted(self.groups.values(), key=lambda r: r['id'])]

    @staticmethod
    def prioritizes(row, point):
        # Exact reviewed OSM station points only: a polygon can also contain a
        # different operator's entrance or a shop. Never use distance here.
        return (row.get('access_policy') == 'reviewed_entrances'
                and any(tuple(p['point']) == tuple(point) for p in row['priority_points']))
