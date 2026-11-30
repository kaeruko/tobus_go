"""Read-only geometry sidecar. Never binds to or reads a transit graph."""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

from tokyo_osm_walk import CREDIT, CREDIT_URL, inside, routes, snap
from walking_access import haversine_m
from display_walk_facilities import ReviewedFacilityAccess, validate_manifest, validate_entrances

SCHEMA = 'display_walk_geometry/v1'
FACILITY_ARTIFACT_SCHEMA = 'display_walk_geometry/v2'
MAX_DISPLAY_METERS = 1500


def write_network(network, output, *, facilities=None):
    """Safe JSON artifact; raw OSM input is independently pinned by its config."""
    payload = dict(schema=SCHEMA, bounds=network['bounds'], source=network['source'],
                   tiles=[[y, x, base64.b64encode(v).decode('ascii')]
                          for (y, x), v in sorted(network['tiles'].items())])
    if facilities is not None:
        validate_manifest(network, facilities)
        validate_entrances(network, facilities)
        payload.update(schema=FACILITY_ARTIFACT_SCHEMA, facilities=facilities)
    data = gzip.compress(json.dumps(payload, sort_keys=True).encode(), mtime=0)
    Path(output).write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def load_network(path, expected_sha256):
    raw = Path(path).read_bytes()
    if not expected_sha256 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError('Display geometry artifact checksum mismatch')
    data = json.loads(gzip.decompress(raw))
    if data['schema'] not in {SCHEMA, FACILITY_ARTIFACT_SCHEMA} or len(data['bounds']) != 4:
        raise ValueError('Invalid display geometry artifact')
    expected_keys = {'schema', 'bounds', 'source', 'tiles'}
    if data['schema'] == FACILITY_ARTIFACT_SCHEMA:
        expected_keys.add('facilities')
    if set(data) != expected_keys:
        raise ValueError('Invalid display geometry artifact fields')
    tiles = {(y, x): base64.b64decode(v, validate=True) for y, x, v in data['tiles']}
    # The exact artifact SHA is checked above. Decode pedestrian records lazily
    # through the existing bounded tile cache; expanding every service-area tile
    # here delays the first display request without helping that request.
    network = dict(bounds=data['bounds'], source=data['source'], tiles=tiles)
    if data['schema'] == FACILITY_ARTIFACT_SCHEMA:
        network['facilities'] = validate_manifest(network, data['facilities'])
    return network


class DisplayWalkGeometry:
    def __init__(self, network):
        self.network = network
        self.facilities = ReviewedFacilityAccess(network, network.get('facilities'))
        # Per-instance cache is bound to this immutable artifact/version. Ordered
        # endpoint pairs are exact floats; reverse walks have distinct entries.
        self._cached = lru_cache(maxsize=512)(self._route)

    def geometry(self, start, end):
        if not all(math.isfinite(v) for v in (*start, *end)):
            raise ValueError('Non-finite coordinates')
        # JSON round-trip gives each request its own result, including point lists.
        return json.loads(self._cached(tuple(start), tuple(end)))

    def _route(self, start, end):
        result = dict(schema=SCHEMA, status='no_walkable_connection',
                      source='openstreetmap', attribution=CREDIT,
                      license_url=CREDIT_URL, version=self.network['source']['sha256'])
        if not inside(self.network['bounds'], start) or not inside(self.network['bounds'], end):
            result['status'] = 'outside_coverage'
            return json.dumps(result)
        starts, start_facility = self._access(start)
        ends, end_facility = self._access(end)
        if not starts or not ends:
            result['status'] = 'no_ground_match'
            return json.dumps(result)
        # We do not know the indoor path between points in a facility.
        if start_facility is not None and start_facility == end_facility:
            return json.dumps(result)
        targets = {i: anchor for i, (anchor, _) in enumerate(ends)}
        best = None
        for i, (a, start_access) in enumerate(starts):
            found = routes(self.network, a, targets, MAX_DISPLAY_METERS)
            for j, (distance, points) in found.items():
                b, end_access = ends[j]
                # Never draw a projected connector or an invented indoor route.
                if a.foot not in points or b.foot not in points:
                    continue
                first = points.index(a.foot)
                last = len(points) - 1 - points[::-1].index(b.foot)
                line = points[first:last + 1]
                if len(line) < 2:
                    continue
                facility_route = start_facility is not None or end_facility is not None
                if facility_route and a.foot == b.foot:
                    continue
                score = (distance - a.offset - b.offset, i, j)
                if best is None or score < best[0]:
                    best = (score, line, a, b, start_access, end_access)
        if best is not None:
            _, line, a, b, start_access, end_access = best
            result.update(status='available', points=line,
                          endpoint_offsets_m=[a.offset, b.offset])
            if start_facility is not None or end_facility is not None:
                result['endpoint_offsets_m'] = [
                    haversine_m(*start, *a.foot), haversine_m(*end, *b.foot)]
                result['endpoint_access'] = [start_access, end_access]
        return json.dumps(result)

    def _access(self, point):
        # Preserve every successful strict snap (including bus stops). A
        # reviewed facility is a separate access policy for otherwise
        # unmatched coordinates, not a wider nearest-road search.
        anchor = snap(self.network, point)
        if anchor is not None:
            return [(anchor, {'kind': 'ground_projection'})], None
        matches = self.facilities.matching(point)
        if len(matches) != 1:
            return [], None
        row = matches[0]
        return self.facilities.anchors(row), row['id']


@lru_cache(maxsize=1)
def configured_service(path, sha256):
    return DisplayWalkGeometry(load_network(path, sha256))
