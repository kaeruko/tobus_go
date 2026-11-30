"""Boundary audit explains source exclusions without changing the graph."""
import unittest

from benchmarks.osm_facility_batch_2026_11_30.audit_component_sources import explain_pair
from tests.test_display_walk_geometry import fixture


class ComponentSourceAuditTest(unittest.TestCase):
    def test_existing_way_and_restricted_way(self):
        net = fixture()
        link = dict(a=1, b=2, way=100)
        nodes = {1: dict(id=1, point=[35, 139], tags={}),
                 2: dict(id=2, point=[35, 139.001], tags={})}
        ways = {100: dict(id=100, tags={'highway': 'footway', 'oneway:foot': 'yes'})}
        row = explain_pair(net, link, ways, nodes, set(), set())
        self.assertEqual(row['verdict'], 'included_source_link')
        ways[100]['tags']['access'] = 'private'
        row = explain_pair(net, link, ways, nodes, set(), set())
        self.assertEqual(row['verdict'], 'excluded_source_link')
        self.assertIn('way_profile_excluded', row['reasons'])

    def test_missing_eligible_link_is_not_repaired(self):
        net = fixture()
        nodes = {1: dict(id=1, point=[35, 139], tags={}),
                 3: dict(id=3, point=[35.001, 139.001], tags={})}
        ways = {100: dict(id=100, tags={'highway': 'footway'})}
        row = explain_pair(net, dict(a=1, b=3, way=100), ways, nodes, set(), set())
        self.assertEqual(row['verdict'], 'eligible_source_link_missing_or_direction_mismatch')
        self.assertEqual(row['graph_profiles'], [])


if __name__ == '__main__':
    unittest.main()
