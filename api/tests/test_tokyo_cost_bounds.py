"""Reverse-cost priority preserves exact costs and rejects invalid inputs."""
import math
import unittest

import networkx as nx

from tokyo_cost_bounds import build


class TokyoCostBoundsTest(unittest.TestCase):
    def test_directed_virtual_scope_and_query_lifetime(self):
        graph = nx.DiGraph()
        graph.add_edge('start', 'stop', w=0.8, etype='ride')
        graph.add_edge('island', 'start', w=1.0, etype='walk')
        h, _ = build(graph, 'target', {'stop': (1.5, 80)}, lambda u, v: False, 100000, lambda: None)
        self.assertLessEqual(0.0 + h('start'), 0.8 + 1.5)
        self.assertEqual(2.3 + h('target'), 2.3)
        excluded, _ = build(graph, 'target', {'stop': (1.5, 80)},
                            lambda u, v: v == 'stop', 100000, lambda: None)
        self.assertTrue(math.isinf(0.0 + excluded('start')))
        graph['start']['stop']['w'] = 5.0
        changed, _ = build(graph, 'target', {'stop': (1.5, 80)}, lambda u, v: False, 100000, lambda: None)
        self.assertGreater(0.0 + changed('start'), 0.0 + h('start'))

    def test_invalid_weights_and_deadline_propagate(self):
        for cost in (-1.0, math.inf, math.nan):
            graph = nx.DiGraph()
            graph.add_edge('s', 't', w=cost)
            with self.assertRaises(ValueError):
                build(graph, 't', {}, lambda u, v: False, 100000, lambda: None)
        def expired():
            raise TimeoutError('original deadline')
        with self.assertRaisesRegex(TimeoutError, 'original deadline'):
            build(nx.DiGraph(), 't', {}, lambda u, v: False, 100000, expired)
