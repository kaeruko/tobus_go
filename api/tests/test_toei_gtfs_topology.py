import unittest

import networkx as nx

from gtfs_loader import GtfsRepository
from toei_engine import TimetableManager
from toei_gtfs_topology import GTFS_TOPOLOGY_SCHEMA, rebuild_toei_bus_topology, topology_from_manifest
from tokyo_static_compatibility import TokyoStaticCompatibilityError, validate_toei_bus_graph_gtfs
from tokyo_timetable_choices import TimetableChoices


def fixture():
    graph = nx.DiGraph()
    poles = [f"odpt.BusstopPole:Toei.Pole.{number}.1" for number in range(1, 4)]
    for index, pole in enumerate(poles):
        graph.add_node(("phys", pole), name=f"停留所{index}", name_en=f"Stop {index}", lat=35.0, lon=139.0)
    for pole in poles[:2]:
        graph.add_node(("line", pole, "buspat:legacy"), mode="bus", disp="都０１ 旧終点行",
                       route_id="odpt.Busroute:Toei.T01")
    graph.add_edge(("line", poles[0], "buspat:legacy"), ("line", poles[1], "buspat:legacy"), etype="ride", mode="bus")
    graph.add_edge(("phys", poles[0]), ("phys", poles[-1]), etype="walk", w=7)
    repository = GtfsRepository("toei_bus")
    repository.is_loaded = True
    stop_ids = tuple(f"{i:04d}-01" for i in range(1, 4))
    repository.routes = {"001": {"route_short_name": "都０１"}}
    repository.stops = {stop: {} for stop in stop_ids}
    repository.trips = {"loop": {"route_id": "001", "service_id": "s"}, "short": {"route_id": "001", "service_id": "s"}}
    repository.stop_times = {
        "loop": {i: (stop, 60 + i * 5, 60 + i * 5) for i, stop in enumerate((*stop_ids[:2], stop_ids[0], stop_ids[2]), 1)},
        "short": {i: (stop, 65 + i * 5, 65 + i * 5) for i, stop in enumerate(stop_ids[::2], 1)},
    }
    repository.stop_time_boarding = {"loop": {1: (0, 0), 2: (0, 1), 3: (1, 0), 4: (0, 0)}, "short": {1: (0, 0), 2: (0, 0)}}
    repository.timetable_index = {"001|0001-01": [(65, 1, "loop"), (70, 1, "short"), (75, 3, "loop")]}
    return graph, TimetableManager(), repository, poles


class ToeiGtfsTopologyTest(unittest.TestCase):
    def test_repeated_pole_is_an_occurrence_and_boarding_stays_on_its_pattern(self):
        graph, manager, repo, poles = fixture()
        result = rebuild_toei_bus_topology(graph, manager, repo)
        self.assertEqual(result, {"routes": 1, "patterns": 2, "trips": 2})
        self.assertTrue(validate_toei_bus_graph_gtfs(graph, manager, repo).compatible)
        self.assertEqual(graph[("phys", poles[0])][("phys", poles[-1])], {"etype": "walk", "w": 7})
        choices = TimetableChoices(graph, manager, bus_repository=repo, use_realtime=False)
        line = manager.gtfs_bus_trip_patterns["loop"]
        origin = ("phys", poles[0])
        first, second, third, terminal = (("line", poles[index], line, position)
                                          for position, index in enumerate((0, 1, 0, 2)))
        depart, state = choices.board_options(origin, first, 60)[0]
        self.assertEqual((depart, state.trip_id), (65, "loop"))
        self.assertFalse(choices.board_options(origin, third, 60))
        self.assertFalse(graph.has_edge(first, terminal))
        arrival, state = choices.ride_options(first, second, depart, state)[0]
        arrival, state = choices.ride_options(second, third, arrival, state)[0]
        arrival, state = choices.ride_options(third, terminal, arrival, state)[0]
        self.assertEqual((arrival, state.sequence), (80, 4))

    def test_missing_metadata_fails_before_modifying_the_graph(self):
        graph, manager, repo, poles = fixture()
        graph.remove_node(("phys", poles[2]))
        original = list(graph.edges)
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "physical pole"):
            rebuild_toei_bus_topology(graph, manager, repo)
        self.assertEqual(list(graph.edges), original)

    def test_manifest_checks_the_explicit_mode_and_base_hash(self):
        sha = "a" * 64
        self.assertFalse(topology_from_manifest({}, sha))
        manifest = {"bus_topology": {"schema": GTFS_TOPOLOGY_SCHEMA, "base_graph_sha256": sha}}
        self.assertTrue(topology_from_manifest(manifest, sha))
        for invalid in (None, "b" * 64):
            with self.assertRaises(TokyoStaticCompatibilityError):
                topology_from_manifest(manifest, invalid)
        with self.assertRaises(TokyoStaticCompatibilityError):
            topology_from_manifest({"bus_topology": None}, sha)
