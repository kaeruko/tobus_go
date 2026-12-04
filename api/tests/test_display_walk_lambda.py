"""The display request must bypass transit lifespan before Mangum startup."""
import json
import os
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

with patch.dict(os.environ, {'APP_CITY': 'tokyo'}):
    import server


def event(path='/display/walk-geometry', version='2.0', method='GET', capability='nonblocking-v1'):
    value = dict(headers={'host': 'localhost', 'x-app-city': 'tokyo',
        'x-toeigo-walk-display': capability}, isBase64Encoded=False,
        requestContext=dict(requestId='test', http=dict(method=method, path=path,
            sourceIp='127.0.0.1', protocol='HTTP/1.1')))
    query = 'start_lat=35&start_lon=139&end_lat=35.001&end_lon=139.001'
    if version == '2.0':
        value.update(version=version, rawPath=path, rawQueryString=query)
    else:
        value.update(httpMethod=method, path=path, resource=path,
            queryStringParameters=dict(start_lat='35', start_lon='139',
                                       end_lat='35.001', end_lon='139.001'))
    return value


class DisplayLambdaTest(unittest.TestCase):
    def test_real_mangum_display_never_calls_transit_lifespan(self):
        service = Mock()
        service.geometry.return_value = dict(status='available', source='openstreetmap',
                                             points=[[35, 139], [35.001, 139.001]])
        service.facilities.group_catalog.return_value = []
        with patch.dict(os.environ, dict(OSM_DISPLAY_NETWORK_PATH='new',
                OSM_DISPLAY_NETWORK_SHA256='new-sha', OSM_DISPLAY_LEGACY_NETWORK_PATH='old',
                OSM_DISPLAY_LEGACY_NETWORK_SHA256='old-sha')), \
                patch.object(server, '_transit_handler', side_effect=AssertionError('transit started')) as transit, \
                patch('app.display_walk_routes.configured_service', return_value=service) as load:
            for version in ('2.0', '1.0'):
                for endpoint in ('/display/walk-geometry', '/display/walk-facilities'):
                    for capability, expected in (('nonblocking-v1', 'new'), ('unknown', 'old')):
                        with self.subTest(version=version, endpoint=endpoint, capability=capability):
                            response = server.handler(event(endpoint, version, capability=capability),
                                SimpleNamespace(aws_request_id='test'))
                            self.assertEqual(response['statusCode'], 200, response)
                            load.assert_called_with(expected, expected + '-sha')
            transit.assert_not_called()

    def test_non_display_events_keep_the_existing_handler(self):
        for endpoint, method in (('/route', 'POST'), ('/warmup', 'GET'),
                ('/display/walk-geometry', 'POST'), ('/display/walk-geometry/extra', 'GET')):
            for version in ('1.0', '2.0'):
                value, context = event(endpoint, version, method), object()
                with self.subTest(endpoint=endpoint, method=method, version=version), \
                        patch.object(server, '_transit_handler', return_value={'original': True}) as transit, \
                        patch.object(server, '_display_handler', side_effect=AssertionError('unexpected display')):
                    self.assertEqual(server.handler(value, context), {'original': True})
                    transit.assert_called_once_with(value, context)

    def test_display_preserves_city_and_validation_errors(self):
        value = event()
        value['headers']['x-app-city'] = 'sendai'
        response = server.handler(value, SimpleNamespace(aws_request_id='test'))
        self.assertEqual(response['statusCode'], 409)
        self.assertEqual(json.loads(response['body'])['detail']['code'], 'city_mismatch')
        value = event()
        value['rawQueryString'] = 'start_lat=100'
        with patch('app.display_walk_routes.configured_service', side_effect=AssertionError('invalid loaded')):
            response = server.handler(value, SimpleNamespace(aws_request_id='test'))
        self.assertEqual(response['statusCode'], 422)

    def test_display_factory_has_no_transit_imports_or_state(self):
        subprocess.run([sys.executable, '-c',
            "from app.app_factory import create_display_app; import sys; "
            "app=create_display_app(); "
            "assert 'app.tokyo_runtime_fast' not in sys.modules; "
            "assert 'toei_engine' not in sys.modules; "
            "assert not hasattr(app.state, 'G'); "
            "assert not app.router.on_startup"], check=True,
            env=dict(os.environ, APP_CITY='tokyo'))


if __name__ == '__main__':
    unittest.main()
