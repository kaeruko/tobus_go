import copy
import os
import unittest
from unittest.mock import Mock, patch

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.display_walk_routes import register_display_walk_routes
from app.services.walk_place_arrival import resolve_walk_arrival


class WalkPlaceArrivalTest(unittest.TestCase):
    def setUp(self):
        self.representative = (35.674949, 139.752703)
        self.arrival = (35.6752869, 139.7521026)
        self.payload = dict(id='court', location=dict(latitude=35.6749492, longitude=139.7527028),
            navigationPoints=[dict(location=dict(latitude=self.arrival[0], longitude=self.arrival[1]),
                                   travelModes=['DRIVE', 'WALK'])])

    def resolve(self, payload):
        with patch.dict(os.environ, GOOGLE_MAPS_API_KEY='fixture'), \
                patch('app.services.walk_place_arrival.httpx.Client') as client:
            client.return_value.__enter__.return_value.get.return_value = httpx.Response(200, json=payload)
            result = resolve_walk_arrival('court', self.representative)
            request = client.return_value.__enter__.return_value.get.call_args
            self.assertEqual(request.kwargs['headers']['X-Goog-FieldMask'], 'id,location,navigationPoints')
            return result

    def test_selected_walk_point_has_explicit_unverified_residual(self):
        result = self.resolve(self.payload)
        self.assertEqual(result['point'], list(self.arrival))
        self.assertEqual(result['representative'], list(self.representative))
        self.assertTrue(result['unverified_connection'])
        self.assertEqual(result['source'], 'google_places')
        self.assertNotIn('navigationPointToken', result)

    def test_drive_only_missing_and_ambiguous_points_fail_closed(self):
        for raw in ([], [dict(location=self.payload['location'], travelModes=['DRIVE'])],
                self.payload['navigationPoints'] + [dict(location=self.payload['location'], travelModes=['WALK'])]):
            with self.subTest(raw=raw):
                self.assertIsNone(self.resolve(dict(self.payload, navigationPoints=raw)))

    def test_identity_location_and_malformed_coordinates_rejected(self):
        for payload in (dict(self.payload, id='other'),
                dict(self.payload, location=dict(latitude=35.7, longitude=139.8)),
                dict(self.payload, navigationPoints=[dict(location=dict(latitude=True, longitude=139), travelModes=['WALK'])])):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                self.resolve(payload)

    def test_endpoint_uses_arrival_only_when_original_access_is_unresolved(self):
        app = FastAPI()
        register_display_walk_routes(app)
        service = Mock()
        service.geometry.side_effect = lambda *a, **kw: dict(status='available', source='openstreetmap', points=[[35.677192,139.751773],list(self.arrival)])
        arrival = dict(kind='provider_walk_arrival', source='google_places', place_id='court',
            point=list(self.arrival), representative=list(self.representative), unverified_connection=True)
        params = dict(start_lat=35.677192,start_lon=139.751773,end_lat=self.representative[0],end_lon=self.representative[1],end_place_id='court')
        original = copy.deepcopy(params)
        with patch.dict(os.environ, OSM_DISPLAY_NETWORK_PATH='fixture', OSM_DISPLAY_NETWORK_SHA256='sha'), \
                patch('app.display_walk_routes.configured_service', return_value=service), \
                patch('app.display_walk_routes.resolve_walk_arrival', return_value=arrival) as resolve:
            service.has_ground_access.return_value = False
            response = TestClient(app).get('/display/walk-geometry', params=params)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['place_arrivals'], [None, dict(arrival, ground_projection_offset_m=0.0)])
            service.geometry.assert_called_with((35.677192,139.751773),self.arrival,
                                               start_ground_only=False, end_ground_only=True)
            self.assertEqual(params, original)
            self.assertNotIn(list(self.representative), response.json()['points'])
            resolve.reset_mock()
            service.has_ground_access.return_value = True
            TestClient(app).get('/display/walk-geometry', params=params)
            resolve.assert_not_called()
            service.geometry.assert_called_with((35.677192,139.751773), self.representative)

    def test_upstream_timeout_returns_503_without_any_geometry(self):
        app = FastAPI()
        register_display_walk_routes(app)
        service = Mock()
        service.has_ground_access.return_value = False
        with patch.dict(os.environ, OSM_DISPLAY_NETWORK_PATH='fixture', OSM_DISPLAY_NETWORK_SHA256='sha'), \
                patch('app.display_walk_routes.configured_service', return_value=service), \
                patch('app.display_walk_routes.resolve_walk_arrival', side_effect=httpx.ReadTimeout('fixture')):
            response = TestClient(app).get('/display/walk-geometry', params=dict(start_lat=35,start_lon=139,end_lat=35.1,end_lon=139.1,end_place_id='court'))
            self.assertEqual(response.status_code, 503)
            self.assertNotIn('points', response.json())
            service.geometry.assert_not_called()
