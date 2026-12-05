"""Resolve a selected Place to a roadside WALK point, never to a doorway."""
import math
from urllib.parse import quote

import httpx

from app.services.google_places import _api_key, _upstream_json, PLACES_DETAILS_URL
from walking_access import haversine_m


def _point(raw):
    if not isinstance(raw, dict):
        raise ValueError('Missing Places coordinate')
    lat, lon = raw.get('latitude'), raw.get('longitude')
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           for v in (lat, lon)) or abs(lat) > 90 or abs(lon) > 180:
        raise ValueError('Invalid Places coordinate')
    return float(lat), float(lon)


def resolve_walk_arrival(place_id, representative):
    # Separate, shorter upstream budget; the Flutter product deadline stays 10s.
    # No retries, alternate POIs, nearest-door inference or persistent Google data.
    with httpx.Client(timeout=3.0) as client:
        response = client.get(f'{PLACES_DETAILS_URL}/{quote(place_id, safe="")}',
            headers={'X-Goog-Api-Key': _api_key(),
                     'X-Goog-FieldMask': 'id,location,navigationPoints'},
            params={'languageCode': 'ja'})
    payload = _upstream_json(response, 'walk-arrival')
    if payload.get('id') != place_id:
        raise ValueError('Places identity mismatch')
    location = _point(payload.get('location'))
    # Coordinate rounding is allowed; a stale/mismatched selected POI is not.
    if haversine_m(*location, *representative) > 5:
        raise ValueError('Places representative mismatch')
    raw = payload.get('navigationPoints', [])
    if not isinstance(raw, list):
        raise ValueError('Invalid Places navigation points')
    points = set()
    for row in raw:
        if not isinstance(row, dict) or not isinstance(row.get('travelModes'), list):
            raise ValueError('Invalid Places travel modes')
        if 'WALK' in row['travelModes']:
            point = _point(row.get('location'))
            if haversine_m(*location, *point) > 1500:
                raise ValueError('Places arrival outside display radius')
            points.add(point)
    # Multiple different WALK points need a selection policy; fail closed.
    if len(points) != 1:
        return None
    point = points.pop()
    return dict(kind='provider_walk_arrival', source='google_places', place_id=place_id,
                point=list(point), representative=list(representative),
                unverified_connection=True)
