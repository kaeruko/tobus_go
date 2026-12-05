"""Read-only geometry sidecar. Never binds to or reads a transit graph."""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import math
import zlib
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

from tokyo_osm_walk import CREDIT, CREDIT_URL, RECORD, _snap_identity, inside, routes, snap
from walking_access import haversine_m
from display_walk_facilities import GROUP_SCHEMAS, OBJECT_SCHEMA, PARTITION_SCHEMA, ReviewedFacilityAccess, validate_manifest, validate_entrances

SCHEMA = 'display_walk_geometry/v1'
FACILITY_ARTIFACT_SCHEMA = 'display_walk_geometry/v2'
GROUP_ARTIFACT_SCHEMA = 'display_walk_geometry/v3'
OBJECT_ARTIFACT_SCHEMA = 'display_walk_geometry/v4'
PARTITION_ARTIFACT_SCHEMA = 'display_walk_geometry/v5'
MAX_DISPLAY_METERS = 1500


@lru_cache(maxsize=192)
def _ground_tile(payload):
    """Display-only view; retain exact OSM IDs, coordinates and direction bits."""
    records = list(RECORD.iter_unpack(zlib.decompress(payload)))
    if all(row[-1] == 1 for row in records):
        return payload
    return zlib.compress(b''.join(RECORD.pack(*row) for row in records if row[-1] == 1))


class _GroundTiles(Mapping):
    def __init__(self, tiles):
        self._tiles = tiles

    def __getitem__(self, key):
        return _ground_tile(self._tiles[key])

    def __iter__(self):
        return iter(self._tiles)

    def __len__(self):
        return len(self._tiles)


def write_network(network, output, *, facilities=None):
    """Safe JSON artifact; raw OSM input is independently pinned by its config."""
    payload = dict(schema=SCHEMA, bounds=network['bounds'], source=network['source'],
                   tiles=[[y, x, base64.b64encode(v).decode('ascii')]
                          for (y, x), v in sorted(network['tiles'].items())])
    if facilities is not None:
        validate_manifest(network, facilities)
        validate_entrances(network, facilities)
        payload.update(schema=FACILITY_ARTIFACT_SCHEMA, facilities=facilities)
        if facilities['schema'] in GROUP_SCHEMAS:
            payload['schema'] = (PARTITION_ARTIFACT_SCHEMA if facilities['schema'] == PARTITION_SCHEMA else
                                 OBJECT_ARTIFACT_SCHEMA if facilities['schema'] == OBJECT_SCHEMA else GROUP_ARTIFACT_SCHEMA)
    data = gzip.compress(json.dumps(payload, sort_keys=True).encode(), mtime=0)
    Path(output).write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def load_network(path, expected_sha256):
    raw = Path(path).read_bytes()
    if not expected_sha256 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError('Display geometry artifact checksum mismatch')
    data = json.loads(gzip.decompress(raw))
    if data['schema'] not in {SCHEMA, FACILITY_ARTIFACT_SCHEMA, GROUP_ARTIFACT_SCHEMA, OBJECT_ARTIFACT_SCHEMA, PARTITION_ARTIFACT_SCHEMA} or len(data['bounds']) != 4:
        raise ValueError('Invalid display geometry artifact')
    expected_keys = {'schema', 'bounds', 'source', 'tiles'}
    if data['schema'] in {FACILITY_ARTIFACT_SCHEMA, GROUP_ARTIFACT_SCHEMA, OBJECT_ARTIFACT_SCHEMA, PARTITION_ARTIFACT_SCHEMA}:
        expected_keys.add('facilities')
    if set(data) != expected_keys:
        raise ValueError('Invalid display geometry artifact fields')
    tiles = {(y, x): base64.b64decode(v, validate=True) for y, x, v in data['tiles']}
    # The exact artifact SHA is checked above. Decode pedestrian records lazily
    # through the existing bounded tile cache; expanding every service-area tile
    # here delays the first display request without helping that request.
    network = dict(bounds=data['bounds'], source=data['source'], tiles=tiles)
    if data['schema'] in {FACILITY_ARTIFACT_SCHEMA, GROUP_ARTIFACT_SCHEMA, OBJECT_ARTIFACT_SCHEMA, PARTITION_ARTIFACT_SCHEMA}:
        network['facilities'] = validate_manifest(network, data['facilities'])
        expected_schema = (PARTITION_ARTIFACT_SCHEMA if data['facilities']['schema'] == PARTITION_SCHEMA else
                           OBJECT_ARTIFACT_SCHEMA if data['facilities']['schema'] == OBJECT_SCHEMA else
                           GROUP_ARTIFACT_SCHEMA if data['facilities']['schema'] in GROUP_SCHEMAS else FACILITY_ARTIFACT_SCHEMA)
        if data['schema'] != expected_schema:
            raise ValueError('incompatible facility artifact schema')
    return network


class DisplayWalkGeometry:
    def __init__(self, network):
        self.network = network
        # Used only when an endpoint explicitly uses reviewed facility access.
        # Do not alter the shared router, transit graph or the ordinary v1 view.
        self.ground_network = dict(network, tiles=_GroundTiles(network['tiles']))
        self.facilities = ReviewedFacilityAccess(network, network.get('facilities'))
        # Per-instance cache is bound to this immutable artifact/version. Ordered
        # endpoint pairs are exact floats; reverse walks have distinct entries.
        self._cached = lru_cache(maxsize=512)(self._route)

    def geometry(self, start, end, *, start_facility_id=None, end_facility_id=None,
                 start_ground_only=False, end_ground_only=False):
        if not all(math.isfinite(v) for v in (*start, *end)):
            raise ValueError('Non-finite coordinates')
        # JSON round-trip gives each request its own result, including point lists.
        for group_id in (start_facility_id, end_facility_id):
            if group_id is not None:
                self.facilities.explicit_group(group_id)
        return json.loads(self._cached(tuple(start), tuple(end), start_facility_id, end_facility_id,
                                       start_ground_only, end_ground_only))

    def _routing_network(self, *, facility_route, explicit_facility):
        # Explicitly selected station access uses the same directed walking
        # network as ordinary display. Entrance anchors remain ground-only.
        # Preserve legacy automatic polygon access and coordinate behavior.
        if facility_route and not explicit_facility:
            return self.ground_network
        return self.network

    def _same_ground_node(self, starts, ends, start_facility_id, end_facility_id):
        """A shared graph node is a point, not an inferred walking line."""
        if (start_facility_id is None) == (end_facility_id is None):
            return None
        facility_side = starts if start_facility_id is not None else ends
        ordinary_side = ends if start_facility_id is not None else starts
        if len(ordinary_side) != 1:
            return None
        ordinary, ordinary_access = ordinary_side[0]
        if ordinary_access['kind'] != 'ground_projection':
            return None
        identity = _snap_identity(ordinary)
        if len(identity) != 1:
            return None
        for entrance, access in facility_side:
            if (access['osm_node_id'] == identity[0] and entrance.foot == ordinary.foot
                    and _snap_identity(entrance) == identity):
                if start_facility_id is not None:
                    return entrance, ordinary, access, ordinary_access
                return ordinary, entrance, ordinary_access, access
        return None

    def _route(self, start, end, start_facility_id=None, end_facility_id=None,
               start_ground_only=False, end_ground_only=False):
        result = dict(schema=SCHEMA, status='no_walkable_connection',
                      source='openstreetmap', attribution=CREDIT,
                      license_url=CREDIT_URL, version=self.network['source']['sha256'])
        if not inside(self.network['bounds'], start) or not inside(self.network['bounds'], end):
            result['status'] = 'outside_coverage'
            return json.dumps(result)
        starts, start_facility = self._access(start, start_facility_id, ground_only=start_ground_only)
        ends, end_facility = self._access(end, end_facility_id, ground_only=end_ground_only)
        if not starts or not ends:
            result['status'] = 'no_ground_match'
            return json.dumps(result)
        # We do not know the indoor path between points in a facility.
        if start_facility is not None and start_facility == end_facility:
            return json.dumps(result)
        targets = {i: anchor for i, (anchor, _) in enumerate(ends)}
        facility_route = start_facility is not None or end_facility is not None
        route_network = self._routing_network(
            facility_route=facility_route,
            explicit_facility=start_facility_id is not None or end_facility_id is not None,
        )
        best = None
        for i, (a, start_access) in enumerate(starts):
            # One policy per request. No retry, invented connectors, or
            # relaxation of ground entrance / ordinary endpoint anchoring.
            found = routes(route_network, a, targets, MAX_DISPLAY_METERS)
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
        else:
            # No second search or altered snap. A zero-length mapped segment is
            # explicitly distinct from a successful nonzero walking polyline.
            shared = self._same_ground_node(starts, ends, start_facility_id, end_facility_id)
            if shared is not None:
                a, b, start_access, end_access = shared
                result.update(status='same_ground_node', points=[a.foot],
                              endpoint_offsets_m=[haversine_m(*start, *a.foot),
                                                  haversine_m(*end, *b.foot)],
                              endpoint_access=[start_access, end_access])
        return json.dumps(result)

    def has_ground_access(self, point):
        """Use the existing strict projection/review policy for display resolution."""
        return bool(self._access(point)[0])

    def _access(self, point, facility_id=None, *, ground_only=False):
        if ground_only:
            if facility_id is not None:
                raise ValueError('Ground-only arrival cannot select a facility')
            anchor = snap(self.network, point)
            return ([(anchor, {'kind': 'ground_projection'})], None) if anchor is not None else ([], None)
        if facility_id is not None:
            row = self.facilities.explicit_group(facility_id)
            # Radius is an abuse/mistake guard after explicit identity selection,
            # never a way to infer group membership or relax the ordinary snap.
            if min(haversine_m(*point, *e['point']) for e in row['entrances']) > row['request_radius_m']:
                return [], None
            return self.facilities.anchors(row), row['id']
        matches = self.facilities.matching(point)
        # Only an explicit, reviewed representative point may supersede a
        # successful 15m snap. This avoids snapping a station symbol to an
        # isolated outdoor fragment inside its building. Ambiguous membership
        # fails closed; do not silently fall back to a nearby road.
        if any(self.facilities.prioritizes(row, point) for row in matches):
            if len(matches) != 1:
                return [], None
            row = matches[0]
            return self.facilities.anchors(row), row['id']
        # Artifacts without an explicit override retain the original policy.
        anchor = snap(self.network, point)
        if anchor is not None:
            return [(anchor, {'kind': 'ground_projection'})], None
        if len(matches) != 1:
            return [], None
        row = matches[0]
        return self.facilities.anchors(row), row['id']


# Two explicit protocol versions may coexist; never load an alternate on error.
@lru_cache(maxsize=2)
def configured_service(path, sha256):
    return DisplayWalkGeometry(load_network(path, sha256))
