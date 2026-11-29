"""Independent, lazy geometry endpoint. No route/search imports or state writes."""
import logging
import os
import struct
import zlib

from fastapi import Query
from fastapi.responses import JSONResponse

from display_walk_geometry import configured_service


def register_display_walk_routes(app):
    @app.get('/display/walk-geometry')
    def display_walk_geometry(
        start_lat: float = Query(ge=-90, le=90),
        start_lon: float = Query(ge=-180, le=180),
        end_lat: float = Query(ge=-90, le=90),
        end_lon: float = Query(ge=-180, le=180),
    ):
        path = os.getenv('OSM_DISPLAY_NETWORK_PATH')
        digest = os.getenv('OSM_DISPLAY_NETWORK_SHA256')
        if not path or not digest:
            return JSONResponse(status_code=503, content={'status': 'unavailable'})
        try:
            service = configured_service(path, digest)
            return service.geometry((start_lat, start_lon), (end_lat, end_lon))
        except (OSError, ValueError, KeyError, TypeError, struct.error, zlib.error):
            logging.getLogger(__name__).exception('Display walking geometry unavailable')
            return JSONResponse(status_code=503, content={'status': 'unavailable'})
