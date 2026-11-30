"""Display geometry cannot change transit search or masquerade a missing path."""
import copy
from dataclasses import asdict
from datetime import date
import hashlib
import os
from pathlib import Path
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.display_walk_routes import register_display_walk_routes
from app.route_endpoint import register_route_endpoint
from display_walk_geometry import DisplayWalkGeometry, load_network, write_network
from tests.test_tokyo_osm_walk import network
from tests.test_route_endpoint import _RecordingEngine, _payload
from tests.test_route_search_golden import load_golden_fixture
from transit_dataset import namespace_id
from transit_network_core import NetworkSearchCore
from transit_search_dto import BatchSearchRequest, SearchEndpoint


def fixture():
    net = network({1: (35.0, 139.0), 2: (35.0, 139.001),
                   3: (35.001, 139.001), 4: (35.003, 139.003),
                   5: (35.003, 139.004)},
                  [(1, 2, 1, True), (2, 3, 1, True), (4, 5, 3, True)])
    net['source']['sha256'] = 'fixture-v1'
    net['bounds'] = [138.99, 34.99, 139.01, 35.01]
    return net


class DisplayGeometryTest(unittest.TestCase):
    def test_tokyo_all_preferences_payload_unchanged(self):
        from tests import test_tokyo_waiting_contract as rail
        from toei_engine import SpatialIndex
        from tokyo_route_engine import TokyoRouteEngine
        from transport_scope import TOEI_SUBWAY
        graph = rail._identity_graph(('A', 'B'))
        for node, attributes in graph.nodes(data=True):
            attributes['lat'] = 35.65 if node[1] == rail._station('A') else 35.66
            attributes['lon'] = 139.70
        manager = rail._manager(rail._run('fixture-run', (('A', 604), ('B', 608))))
        engine = TokyoRouteEngine(SimpleNamespace(state=SimpleNamespace(
            G=graph, TM=manager, SI=SpatialIndex(graph), WALK_RAD=300)))
        def search(pref):
            # IDs are intentionally random on each search. Fix only their source,
            # never the search, timetable, candidates, costs or geometry.
            with patch('app.services.route_step_ids.uuid.uuid4',
                       side_effect=(uuid.UUID(int=i) for i in range(1, 100))):
                return engine.search_legacy(alat=35.65, alon=139.70, blat=35.66, blon=139.70,
                                            start_time='10:00', date_str='2026-09-24',
                                            pref=pref, transport_scope=frozenset({TOEI_SUBWAY}), limit=2)
        before = {pref: search(pref) for pref in ('time', 'cost', 'fewTransfers')}
        for result in before.values():
            self.assertTrue(result['candidates'])
        service = DisplayWalkGeometry(fixture())
        service.geometry((35, 139), (35.001, 139.001))
        service.geometry((0, 0), (35.001, 139.001))
        after = {pref: search(pref) for pref in before}
        self.assertEqual(after, before)

    def test_directed_cache_and_response_isolation(self):
        service = DisplayWalkGeometry(fixture())
        with patch('display_walk_geometry.routes', wraps=__import__('display_walk_geometry').routes) as run:
            a = service.geometry((35.0, 139.0), (35.001, 139.001))
            self.assertEqual(a['status'], 'available')
            original = copy.deepcopy(a)
            a['points'].clear()
            self.assertEqual(service.geometry((35.0, 139.0), (35.001, 139.001)), original)
            self.assertEqual(run.call_count, 1)
            reverse = service.geometry((35.001, 139.001), (35.0, 139.0))
            self.assertEqual(reverse['status'], 'no_walkable_connection')
            self.assertNotIn('points', reverse)
            self.assertEqual(run.call_count, 2)

    def test_projection_spurs_are_not_drawn_or_returned_as_metrics(self):
        result = DisplayWalkGeometry(fixture()).geometry((35.00001, 139.0001), (35.0005, 139.00101))
        self.assertEqual(result['status'], 'available')
        self.assertNotEqual(result['points'][0], [35.00001, 139.0001])
        self.assertNotEqual(result['points'][-1], [35.0005, 139.00101])
        self.assertGreater(result['endpoint_offsets_m'][0], 0)
        self.assertFalse({'meters', 'minutes', 'total_time', 'walking_distance_meters'} & result.keys())

    def test_missing_outside_and_disconnected_do_not_infer_an_exit(self):
        service = DisplayWalkGeometry(fixture())
        for start, expected in [((0, 0), 'outside_coverage'),
                                ((35.002, 139.0), 'no_ground_match'),
                                ((35.003, 139.003), 'no_walkable_connection')]:
            result = service.geometry(start, (35.001, 139.001))
            self.assertEqual(result['status'], expected)
            self.assertNotIn('points', result)

    def test_reviewed_facility_entrance_and_existing_ground_snap(self):
        net = fixture()
        # Facility center is >15m from the walk network. A real OSM ground node
        # is on the boundary. The other entrance is disconnected.
        manifest = {
            'schema': 'display_walk_facilities/v1',
            'osm_source_sha256': 'fixture-v1',
            'facilities': [{
                'id': 'fixture-station',
                'polygon': [[35.0, 139.0], [35.0, 139.001],
                            [35.003, 139.004], [35.003, 139.0], [35.0, 139.0]],
                'evidence_url': 'https://example.org/fixture',
                'entrances': [
                    {'node': 1, 'point': [35.0, 139.0],
                     'evidence_url': 'https://example.org/entrance-1'},
                    {'node': 4, 'point': [35.003, 139.003],
                     'evidence_url': 'https://example.org/entrance-4'},
                ],
            }],
        }
        center = (35.002, 139.0005)
        target = (35.001, 139.001)
        self.assertEqual(DisplayWalkGeometry(net).geometry(center, target)['status'],
                         'no_ground_match')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'facility.json.gz'
            digest = write_network(net, path, facilities=manifest)
            loaded = load_network(path, digest)
            service = DisplayWalkGeometry(loaded)
            result = service.geometry(center, target)
            self.assertEqual(result['status'], 'available')
            self.assertEqual(result['points'], [[35.0, 139.0],
                                                [35.0, 139.001],
                                                [35.001, 139.001]])
            self.assertEqual(result['endpoint_access'][0]['osm_node_id'], 1)
            self.assertGreater(result['endpoint_offsets_m'][0], 15)
            self.assertNotIn(list(center), result['points'])
            self.assertEqual(service.geometry(target, center)['status'],
                             'no_walkable_connection')
            self.assertEqual(service.geometry(center, (35.0025, 139.0005))['status'],
                             'no_walkable_connection')
            self.assertEqual(service.geometry((35.0, 139.0), target),
                             DisplayWalkGeometry(net).geometry((35.0, 139.0), target))
            self.assertEqual(service.geometry((35.004, 139.0), target)['status'],
                             'no_ground_match')
        ambiguous = copy.deepcopy(manifest)
        second = copy.deepcopy(ambiguous['facilities'][0])
        second['id'] = 'overlap'
        ambiguous['facilities'].append(second)
        self.assertEqual(DisplayWalkGeometry(dict(net, facilities=ambiguous))
                         .geometry(center, target)['status'], 'no_ground_match')
        for bad in ('source', 'node'):
            invalid = copy.deepcopy(manifest)
            if bad == 'source':
                invalid['osm_source_sha256'] = 'different'
            else:
                invalid['facilities'][0]['entrances'][0]['node'] = 999
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(ValueError):
                    write_network(net, Path(tmp) / 'invalid.json.gz', facilities=invalid)

    def test_artifact_requires_exact_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'network.json.gz'
            digest = write_network(fixture(), path)
            self.assertEqual(digest, hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(load_network(path, digest)['source']['sha256'], 'fixture-v1')
            with self.assertRaises(ValueError):
                load_network(path, '0' * 64)

    def test_api_failures_and_nonfinite_input(self):
        app = FastAPI(); register_display_walk_routes(app)
        client = TestClient(app)
        params = dict(start_lat=35, start_lon=139, end_lat=35.001, end_lon=139.001)
        with patch.dict(os.environ, {'OSM_DISPLAY_NETWORK_PATH': '', 'OSM_DISPLAY_NETWORK_SHA256': ''}):
            response = client.get('/display/walk-geometry', params=params)
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {'status': 'unavailable'})
        self.assertEqual(client.get('/display/walk-geometry', params=dict(params, start_lat='nan')).status_code, 422)

    def test_loading_verified_artifact_does_not_expand_unrequested_tiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'network.json.gz'
            digest = write_network(fixture(), path)
            with patch('tokyo_osm_walk.unpack_tile', side_effect=AssertionError('eager tile decoding')):
                loaded = load_network(path, digest)
            self.assertEqual(loaded['tiles'], fixture()['tiles'])

    def test_corrupt_requested_tile_is_unavailable_not_a_straight_line(self):
        net = fixture()
        net['tiles'] = {key: b'corrupt compressed tile' for key in net['tiles']}
        app = FastAPI(); register_display_walk_routes(app)
        with patch.dict(os.environ, {'OSM_DISPLAY_NETWORK_PATH': 'fixture', 'OSM_DISPLAY_NETWORK_SHA256': 'fixture'}), \
                patch('app.display_walk_routes.configured_service', return_value=DisplayWalkGeometry(net)):
            response = TestClient(app).get('/display/walk-geometry', params=dict(
                start_lat=35, start_lon=139, end_lat=35.001, end_lon=139.001))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'unavailable'})

    def test_geometry_does_not_lock_route_search_or_change_api_payload(self):
        app = FastAPI(); app.state.loading_status = 'ready'; app.state.route_engine = _RecordingEngine()
        register_route_endpoint(app, warmup_message='starting')
        client = TestClient(app)
        before = client.post('/route', json=_payload()).json()
        register_display_walk_routes(app)
        entered, release = threading.Event(), threading.Event()
        class Slow:
            def geometry(self, *args):
                entered.set()
                if not release.wait(5):
                    raise RuntimeError('test did not release geometry')
                return {'status': 'no_ground_match'}
        with patch.dict(os.environ, {'OSM_DISPLAY_NETWORK_PATH': 'fixture', 'OSM_DISPLAY_NETWORK_SHA256': 'fixture'}), \
                patch('app.display_walk_routes.configured_service', return_value=Slow()), ThreadPoolExecutor() as pool:
            pending = pool.submit(client.get, '/display/walk-geometry', params=dict(
                start_lat=35, start_lon=139, end_lat=35.001, end_lon=139.001))
            try:
                self.assertTrue(entered.wait(2))
                # Separate /route lock/executor is not waiting for the slow geometry.
                search = pool.submit(client.post, '/route', json=_payload())
                self.assertEqual(search.result(timeout=2).json(), before)
            finally:
                release.set()
            self.assertEqual(pending.result().status_code, 200)
        self.assertEqual(client.post('/route', json=_payload()).json(), before)

    def test_real_search_all_fields_unchanged_after_success_and_failure(self):
        dataset, raw = load_golden_fixture()
        core = NetworkSearchCore(dataset)
        requests = []
        for case in raw['cases']:
            if case['preference'] != 'fastest':
                continue
            endpoints = lambda rows: tuple(SearchEndpoint(namespace_id(raw['feed_id'], row[0]), row[1], row[2], i)
                                           for i, row in enumerate(rows))
            requests.append(BatchSearchRequest(date.fromisoformat(raw['service_date']), case['departure_minute'],
                                               endpoints(case['origins']), endpoints(case['destinations']), 'fastest', case['max_rides']))
        def snapshot(q):
            result = asdict(core.search(q))
            # Wall-clock execution telemetry is not journey duration. Preserve
            # every candidate, ordering, transfer, distance and trip-time field.
            result['diagnostics'].pop('elapsed_seconds')
            return result
        before = [snapshot(q) for q in requests]
        service = DisplayWalkGeometry(fixture())
        service.geometry((35.0, 139.0), (35.001, 139.001))
        service.geometry((0, 0), (35.001, 139.001))
        after = [snapshot(q) for q in requests]
        self.assertEqual(after, before)  # Full candidates/order/metrics, not only arrivals.


if __name__ == '__main__':
    unittest.main(failfast=True)
