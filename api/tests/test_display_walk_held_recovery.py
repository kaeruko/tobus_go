"""Recovery must not treat nearby stations or names alone as identity."""
import unittest

from benchmarks.osm_facility_batch_2026_11_30.recover_held import (
    ring, strict_contains, unique_identity, entrance_names_station,
)
from benchmarks.osm_facility_batch_2026_11_30.restore_candidates import restore_candidates


class HeldRecoveryTest(unittest.TestCase):
    def test_strict_footprint_and_invalid_ring(self):
        polygon = ring([[35, 139], [35, 139.001], [35.001, 139.001],
                        [35.001, 139], [35, 139]])
        self.assertTrue(strict_contains(polygon, [35.0005, 139.0005]))
        self.assertFalse(strict_contains(polygon, [35, 139.0005]))
        self.assertFalse(strict_contains(polygon, [35.002, 139.0005]))
        self.assertIsNone(ring([[35, 139], [35.001, 139.001], [35, 139.001],
                                [35.001, 139], [35, 139]]))

    def test_same_name_alone_does_not_establish_identity(self):
        self.assertIsNone(unique_identity([
            {'tags': {'name': 'A', 'wikidata': 'Q1'}},
            {'tags': {'name': 'A', 'wikidata': 'Q2'}},
        ]))
        self.assertTrue(entrance_names_station('池ノ上駅 正面口', '池ノ上'))
        self.assertFalse(entrance_names_station('池ノ上駅前ビル', '池ノ上'))

    def test_recovery_extends_only_exact_station_node(self):
        p = dict(name='A', label='A', key='old', source_id='old',
                 station_nodes=[1], entrance_nodes=[2], station_points=[{'node': 1}],
                 entrances=[{'node': 2}], request_radius_m=500)
        manifest = dict(groups=[dict(id='building', station_points=[{'node': 3}],
                                    entrances=[{'node': 3}], request_radius_m=500)])
        row = dict(id='building', status='corroborated_candidate', name='A',
                   contained_station_nodes=[1], entrances=[3])
        result, additions = restore_candidates([p], [row], manifest)
        self.assertEqual(result[0]['entrance_nodes'], [2, 3])
        self.assertEqual(p['entrance_nodes'], [2])
        self.assertEqual(additions[0]['mode'], 'extend')
        row['contained_station_nodes'] = [9]
        with self.assertRaisesRegex(ValueError, 'duplicate destination label'):
            restore_candidates([p], [row], manifest)
        row['status'] = 'footprint_only'
        self.assertEqual(restore_candidates([p], [row], manifest), ([p], []))


if __name__ == '__main__':
    unittest.main()
