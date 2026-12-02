"""Explicit versioned display network selection, never a fallback."""
import os
import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.display_walk_routes import register_display_walk_routes


class DisplayProtocolTest(unittest.TestCase):
    def test_both_endpoints_select_the_declared_protocol(self):
        app = FastAPI()
        register_display_walk_routes(app)
        client = TestClient(app)
        env = {
            'OSM_DISPLAY_NETWORK_PATH': 'new',
            'OSM_DISPLAY_NETWORK_SHA256': 'new-sha',
            'OSM_DISPLAY_LEGACY_NETWORK_PATH': 'old',
            'OSM_DISPLAY_LEGACY_NETWORK_SHA256': 'old-sha',
        }
        service = Mock()
        service.facilities.group_catalog.return_value = []
        service.geometry.return_value = {'status': 'no_walkable_connection'}
        for capability, expected in ((None, 'old'), ('unknown', 'old'),
                                     ('nonblocking-v1', 'new')):
            headers = {} if capability is None else {'X-ToeiGo-Walk-Display': capability}
            for endpoint, params in (
                ('/display/walk-facilities', {}),
                ('/display/walk-geometry', dict(start_lat=35, start_lon=139,
                                               end_lat=35.01, end_lon=139.01)),
            ):
                with self.subTest(capability=capability, endpoint=endpoint), \
                        patch.dict(os.environ, env), \
                        patch('app.display_walk_routes.configured_service',
                              return_value=service) as load:
                    response = client.get(endpoint, params=params, headers=headers)
                    self.assertEqual(response.status_code, 200, response.text)
                    load.assert_called_once_with(expected, expected + '-sha')

    def test_no_alternate_network_after_load_failure(self):
        app = FastAPI()
        register_display_walk_routes(app)
        with patch.dict(os.environ, {
            'OSM_DISPLAY_NETWORK_PATH': 'new',
            'OSM_DISPLAY_NETWORK_SHA256': 'new-sha',
            'OSM_DISPLAY_LEGACY_NETWORK_PATH': 'old',
            'OSM_DISPLAY_LEGACY_NETWORK_SHA256': 'old-sha',
        }), patch('app.display_walk_routes.configured_service',
                   side_effect=ValueError('fixture failure')) as load:
            response = TestClient(app).get('/display/walk-facilities',
                headers={'X-ToeiGo-Walk-Display': 'nonblocking-v1'})
            self.assertEqual(response.status_code, 503)
            load.assert_called_once_with('new', 'new-sha')


if __name__ == '__main__':
    unittest.main()
