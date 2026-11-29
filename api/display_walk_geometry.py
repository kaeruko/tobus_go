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

SCHEMA = 'display_walk_geometry/v1'
MAX_DISPLAY_METERS = 1500


def write_network(network, output):
    """Safe JSON artifact; raw OSM input is independently pinned by its config."""
    payload = dict(schema=SCHEMA, bounds=network['bounds'], source=network['source'],
                   tiles=[[y, x, base64.b64encode(v).decode('ascii')]
                          for (y, x), v in sorted(network['tiles'].items())])
    data = gzip.compress(json.dumps(payload, sort_keys=True).encode(), mtime=0)
    Path(output).write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def load_network(path, expected_sha256):
    raw = Path(path).read_bytes()
    if not expected_sha256 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError('Display geometry artifact checksum mismatch')
    data = json.loads(gzip.decompress(raw))
    if data['schema'] != SCHEMA or len(data['bounds']) != 4:
        raise ValueError('Invalid display geometry artifact')
    tiles = {(y, x): base64.b64decode(v, validate=True) for y, x, v in data['tiles']}
    # The exact artifact SHA is checked above. Decode pedestrian records lazily
    # through the existing bounded tile cache; expanding every service-area tile
    # here delays the first display request without helping that request.
    return dict(bounds=data['bounds'], source=data['source'], tiles=tiles)


class DisplayWalkGeometry:
    def __init__(self, network):
        self.network = network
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
        a, b = snap(self.network, start), snap(self.network, end)
        if a is None or b is None:
            result['status'] = 'no_ground_match'
            return json.dumps(result)
        found = routes(self.network, a, {'end': b}, MAX_DISPLAY_METERS)
        if 'end' in found:
            _, points = found['end']
            # Projection connectors are not OSM paths. Do not draw them as such.
            if a.foot in points and b.foot in points:
                first = points.index(a.foot)
                last = len(points) - 1 - points[::-1].index(b.foot)
                line = points[first:last + 1]
                if len(line) >= 2:
                    result.update(status='available', points=line,
                                  endpoint_offsets_m=[a.offset, b.offset])
        return json.dumps(result)


@lru_cache(maxsize=1)
def configured_service(path, sha256):
    return DisplayWalkGeometry(load_network(path, sha256))
