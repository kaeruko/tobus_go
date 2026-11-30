"""Catalog partitions must respect parent membership and exclusive entrance proof."""
import unittest

from benchmarks.osm_facility_batch_2026_11_30.review_catalog import inspect, leaf_areas, prepare_candidates


class CatalogPartitionTest(unittest.TestCase):
    def test_distinct_names_split_and_shared_entrances_held(self):
        def member(kind, ref):
            return dict(type=kind, ref=ref)
        def area(rid, station, entry):
            return dict(id=rid, tags=dict(public_transport='stop_area'),
                        members=[member('n', station), member('n', entry), member('n', 99)])
        relations = [
            dict(id=10, tags=dict(public_transport='stop_area_group'),
                 members=[member('r', 20), member('r', 30), member('r', 40)]),
            area(20, 1, 11), area(30, 2, 12), area(40, 3, 13),
        ]
        nodes = [dict(id=i, tags=dict(railway='station', name=n))
                 for i, n in ((1, 'A'), (2, 'A'), (3, 'B'))]
        manifest = dict(groups=[dict(id='group', name='A',
            station_points=[dict(node=i) for i in (1, 2, 3)],
            entrances=[dict(node=i) for i in (11, 12, 13, 99)])])
        audit = [dict(catalog_id='group', status='adopted', category='station_group',
                      osm_id=10, selected=[11, 12, 13, 99])]
        row, = inspect(manifest, dict(relations=relations, nodes=nodes, ways=[]),
                       dict(relations=[]), audit)
        self.assertEqual(row['action'], 'split')
        self.assertEqual(row['partitions'], [
            dict(name='A', area_ids=[20, 30], station_nodes=[1, 2], entrance_nodes=[11, 12]),
            dict(name='B', area_ids=[40], station_nodes=[3], entrance_nodes=[13]),
        ])

    def test_alias_subtitle_requires_same_explicit_wikidata(self):
        parts = [
            dict(name='A', area_ids=[1], station_nodes=[10], entrance_nodes=[11]),
            dict(name='A〈subtitle〉', area_ids=[2], station_nodes=[20], entrance_nodes=[21]),
        ]
        rows = [dict(id='g', action='split', partitions=parts)]
        original = dict(id='g', station_points=[dict(node=n) for n in (10, 20)],
                        entrances=[dict(node=n) for n in (11, 21)], request_radius_m=500)
        inventory = dict(nodes=[dict(id=10, tags={'wikidata': 'Q1'}),
                                dict(id=20, tags={'wikidata': 'Q1'})])
        result, aliases = prepare_candidates(rows, inventory, dict(groups=[original]))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['area_ids'], [1, 2])
        self.assertEqual(result[0]['entrance_nodes'], [11, 21])
        self.assertEqual(aliases[0]['wikidata'], 'Q1')
        inventory['nodes'][1]['tags']['wikidata'] = 'Q2'
        result, aliases = prepare_candidates(rows, inventory, dict(groups=[original]))
        self.assertEqual(len(result), 2)
        self.assertEqual(aliases, [])

    def test_duplicate_name_uses_operator_without_merging(self):
        rows = [dict(id=f'g{i}', action='retain', partitions=[
            dict(name='A', area_ids=[], station_nodes=[i], entrance_nodes=[i+10])
        ]) for i in (1, 2)]
        manifest = dict(groups=[dict(id=f'g{i}', station_points=[dict(node=i)],
                                    entrances=[dict(node=i+10)], request_radius_m=500)
                                for i in (1, 2)])
        inventory = dict(nodes=[dict(id=i, tags={'operator': f'Operator {i}'}) for i in (1, 2)])
        result, _ = prepare_candidates(rows, inventory, manifest)
        self.assertEqual([p['label'] for p in result], ['A（Operator 1）', 'A（Operator 2）'])
        self.assertEqual([p['source_id'] for p in result], ['g1', 'g2'])

    def test_missing_relation_is_not_silently_ignored(self):
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            leaf_areas({}, 99)


if __name__ == '__main__':
    unittest.main()
