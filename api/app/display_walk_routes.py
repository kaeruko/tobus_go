"""Independent, lazy geometry endpoint. No route/search imports or state writes."""
import logging
import os
import struct
import zlib

from fastapi import Header, Query
from fastapi.responses import JSONResponse

from display_walk_geometry import configured_service
from tokyo_osm_walk import CREDIT, CREDIT_URL


def _network_configuration(capability):
    legacy_path = os.getenv('OSM_DISPLAY_LEGACY_NETWORK_PATH')
    legacy_digest = os.getenv('OSM_DISPLAY_LEGACY_NETWORK_SHA256')
    if (legacy_path is None) != (legacy_digest is None) or (
            legacy_path is not None and (not legacy_path or not legacy_digest)):
        raise ValueError('Incomplete legacy display network configuration')
    if legacy_path is not None and capability != 'nonblocking-v1':
        return legacy_path, legacy_digest
    return os.getenv('OSM_DISPLAY_NETWORK_PATH'), os.getenv('OSM_DISPLAY_NETWORK_SHA256')


def register_display_walk_routes(app):
    @app.get('/display/walk-facilities')
    def display_walk_facilities(
        capability: str | None = Header(default=None, alias='X-ToeiGo-Walk-Display'),
    ):
        path, digest = _network_configuration(capability)
        if not path or not digest:
            return JSONResponse(status_code=503, content={'status': 'unavailable'})
        try:
            service = configured_service(path, digest)
            return dict(schema='display_walk_facilities_catalog/v1', source='openstreetmap',
                        attribution=CREDIT, license_url=CREDIT_URL,
                        groups=service.facilities.group_catalog())
        except (OSError, ValueError, KeyError, TypeError, struct.error, zlib.error):
            logging.getLogger(__name__).exception('Display walking facilities unavailable')
            return JSONResponse(status_code=503, content={'status': 'unavailable'})

    @app.get('/display/walk-geometry')
    def display_walk_geometry(
        start_lat: float = Query(ge=-90, le=90),
        start_lon: float = Query(ge=-180, le=180),
        end_lat: float = Query(ge=-90, le=90),
        end_lon: float = Query(ge=-180, le=180),
        start_facility_id: str | None = Query(default=None, max_length=100),
        end_facility_id: str | None = Query(default=None, max_length=100),
        capability: str | None = Header(default=None, alias='X-ToeiGo-Walk-Display'),
    ):
        path, digest = _network_configuration(capability)
        if not path or not digest:
            return JSONResponse(status_code=503, content={'status': 'unavailable'})
        try:
            service = configured_service(path, digest)
            if start_facility_id is not None or end_facility_id is not None:
                if any(group_id is not None and group_id not in service.facilities.groups
                       for group_id in (start_facility_id, end_facility_id)):
                    return JSONResponse(status_code=422, content={'status': 'unreviewed_facility'})
                return service.geometry((start_lat, start_lon), (end_lat, end_lon),
                    start_facility_id=start_facility_id, end_facility_id=end_facility_id)
            return service.geometry((start_lat, start_lon), (end_lat, end_lon))
        except (OSError, ValueError, KeyError, TypeError, struct.error, zlib.error):
            logging.getLogger(__name__).exception('Display walking geometry unavailable')
            return JSONResponse(status_code=503, content={'status': 'unavailable'})
