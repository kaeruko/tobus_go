"""Independent, lazy geometry endpoint. No route/search imports or state writes."""
import logging
import os
import struct
import zlib

from fastapi import Query
from fastapi.responses import JSONResponse

from display_walk_geometry import configured_service
from tokyo_osm_walk import CREDIT, CREDIT_URL


def register_display_walk_routes(app):
    @app.get('/display/walk-facilities')
    def display_walk_facilities():
        path = os.getenv('OSM_DISPLAY_NETWORK_PATH')
        digest = os.getenv('OSM_DISPLAY_NETWORK_SHA256')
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
    ):
        path = os.getenv('OSM_DISPLAY_NETWORK_PATH')
        digest = os.getenv('OSM_DISPLAY_NETWORK_SHA256')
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
