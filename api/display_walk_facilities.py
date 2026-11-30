"""Reviewed facility access for map display only; never changes transit anchors.

A polygon describes a reviewed facility area, not a routable indoor surface.
Entrance IDs must already be ground nodes in the pinned OSM display network.
"""
from __future__ import annotations

import math
from urllib.parse import urlsplit

from tokyo_osm_walk import Anchor, cell, inside, unpack_tile

FACILITY_SCHEMA = 'display_walk_facilities/v1'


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
    if (not isinstance(manifest, dict)
            or set(manifest) != {'schema', 'osm_source_sha256', 'facilities'}
            or manifest['schema'] != FACILITY_SCHEMA
            or manifest['osm_source_sha256'] != network['source']['sha256']
            or not isinstance(manifest['facilities'], list)
            or not manifest['facilities']):
        raise ValueError('invalid facility manifest or OSM source mismatch')
    seen = set()
    for row in manifest['facilities']:
        if (not isinstance(row, dict)
                or set(row) != {'id', 'polygon', 'evidence_url', 'entrances'}
                or not isinstance(row['id'], str) or not row['id'].strip()
                or row['id'] in seen
                or not isinstance(row['entrances'], list) or not row['entrances']):
            raise ValueError('invalid or duplicate reviewed facility')
        seen.add(row['id'])
        _evidence(row['evidence_url'])
        ring = _polygon(row['polygon'], network['bounds'])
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
    for row in manifest['facilities']:
        for entry in row['entrances']:
            entrance_anchor(network, entry)


class ReviewedFacilityAccess:
    def __init__(self, network, manifest):
        self.network = network
        self.rows = []
        if manifest is not None:
            validate_manifest(network, manifest)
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
