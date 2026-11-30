"""Small regression tests for the offline policy comparison helpers."""
import unittest

from benchmarks.osm_facility_batch_2026_11_30.review_batch import (
    ExistingPedestrianGraphTrial, GroundOnlyFacilityTrial, compare,
)
from display_walk_geometry import DisplayWalkGeometry
from tests.test_display_walk_geometry import fixture


class BatchReviewTest(unittest.TestCase):
    def test_alternative_is_independent_of_ground_policy(self):
        network = fixture()
        ground = GroundOnlyFacilityTrial(network)
        trial = ExistingPedestrianGraphTrial(network)
        product = DisplayWalkGeometry(network)
        kwargs = dict(facility_route=True, explicit_facility=True)
        self.assertIs(ground._routing_network(**kwargs), ground.ground_network)
        self.assertIs(trial._routing_network(**kwargs), network)
        self.assertIs(product._routing_network(**kwargs), network)
        self.assertIsNot(product.ground_network, network)

    def test_exact_replay_failure_stops_before_path_audit(self):
        class Service:
            def geometry(self, *args, **kwargs):
                return {'status': 'no_ground_match'}
        with self.assertRaisesRegex(ValueError, 'saved ground-only response mismatch'):
            compare(Service(), Service(), dict(
                group='test', name='test', start=[35, 139], end=[35, 139.001],
                end_facility_id='test', after={'status': 'available'},
            ), replay_saved=True)

    def test_missing_facility_identity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            compare(None, None, dict(start=[35, 139], end=[35, 139.001]),
                    replay_saved=False)


if __name__ == '__main__':
    unittest.main()
