"""OSM evidence assembly must retain identity and explicit membership."""
import unittest

from benchmarks.osm_display_facilities_2026_11_30.inventory import related_relations
from benchmarks.osm_display_ground_2026_11_30.areas import rings


class FacilityInventoryTest(unittest.TestCase):
    def test_relation_only_ancestors_are_retained_without_unrelated_cycles(self):
        member = lambda kind, ref: dict(type=kind, ref=ref, role='')
        data = {10: dict(members=[member('n', 1)]),
                20: dict(members=[member('r', 10)]),
                30: dict(members=[member('r', 20)]),
                40: dict(members=[member('r', 50)]),
                50: dict(members=[member('r', 40)])}
        self.assertEqual(set(related_relations(data, {1: {}}, {})), {10, 20, 30})

    def test_outer_ring_joins_reversed_ways_by_osm_node_identity(self):
        coordinates = {1: [35, 139], 2: [35, 139.001],
                       3: [35.001, 139.001], 4: [35.001, 139]}
        ways = {11: dict(refs=[1, 2]), 12: dict(refs=[3, 2]),
                13: dict(refs=[3, 4]), 14: dict(refs=[1, 4])}
        assembled = rings([dict(ref=i) for i in (14, 12, 11, 13)], ways, coordinates)
        self.assertEqual(assembled, [([1, 2, 3, 4, 1],
            [coordinates[n] for n in (1, 2, 3, 4, 1)])])
        # Coincident coordinates with different node IDs do not authorize a join.
        coordinates[5] = coordinates[2]
        ways[12] = dict(refs=[3, 5])
        with self.assertRaises(ValueError):
            rings([dict(ref=i) for i in ways], ways, coordinates)

    def test_ambiguous_or_duplicate_member_is_not_repaired_by_geometry(self):
        coordinates = {1: [35, 139], 2: [35, 139.001], 3: [35.001, 139.001]}
        ways = {11: dict(refs=[1, 2]), 12: dict(refs=[2, 3]), 13: dict(refs=[2, 1])}
        with self.assertRaises(ValueError):
            rings([dict(ref=i) for i in ways], ways, coordinates)
        with self.assertRaises(ValueError):
            rings([dict(ref=11), dict(ref=11)], ways, coordinates)


if __name__ == '__main__':
    unittest.main(failfast=True)
