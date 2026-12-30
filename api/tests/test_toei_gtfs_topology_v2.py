import copy
import datetime as dt
import os
import pathlib
import pickle
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

import networkx as nx

from gtfs_loader import GtfsRepository
from toei_engine import TimetableManager
from toei_gtfs_topology_v2 import (
    build_direct_toei_bus_topology, extract_rail_base,
    pattern_key, route_key, stop_key, validate_direct_toei_bus_topology,
)
from tokyo_static_compatibility import (
    TokyoStaticCompatibilityError, validate_toei_bus_graph_gtfs,
)
from tokyo_timetable_choices import TimetableChoices
from tests.test_toei_gtfs_input_v3 import feed


def legacy_fixture():
    graph = nx.DiGraph()
    station_a = ("phys", "odpt.Station:Toei.Oedo.A")
    station_b = ("phys", "odpt.Station:TokyoMetro.Yurakucho.B")
    station_c = ("phys", "odpt.Station:TokyoMetro.Yurakucho.C")
    for node, lat, lon, service in (
        (station_a, 35.645069, 139.782138, "toei_subway"),
        (station_b, 35.648836, 139.790092, "tokyo_metro"),
        (station_c, 35.65, 139.8, "tokyo_metro"),
    ):
        graph.add_node(node, kind="phys", name=node[1], name_en=node[1],
                       lat=lat, lon=lon, transport_services=frozenset((service,)),
                       station_detail={"source": "fixture", "names": ["ja", "en"]})
        line = ("line", node[1], "rail:" + node[1])
        graph.add_node(line, kind="line", mode="rail", transport_service=service,
                       lat=lat, lon=lon, name=node[1], line=line[2])
        graph.add_edge(node, line, etype="board", w=5)
        graph.add_edge(line, node, etype="alight", w=0)
    # Preserve directional, reviewed rail connections exactly, even if they
    # would not be made by the coordinate-distance walking generator.
    graph.add_edge(station_a, station_b, etype="walk", w=9, meters=700,
                   walking_connection_verified=True, reviewed_walk_minutes=6,
                   evidence_url="https://example.test/rail", source={"reviewed": True})
    graph.add_edge(station_b, station_a, etype="walk", w=12, meters=750,
                   walking_connection_verified=True, reviewed_walk_minutes=8)
    old = ("phys", "odpt.BusstopPole:Toei.Legacy.2598.1")
    old_line = ("line", old[1], "buspat:legacy")
    graph.add_node(old, kind="phys", name="旧標柱", name_en="Old",
                   lat=35.645, lon=139.782, transport_services=frozenset(("toei_bus",)))
    graph.add_node(old_line, kind="line", mode="bus", transport_service="toei_bus")
    graph.add_edge(old, old_line, etype="board", w=5)
    graph.add_edge(old_line, old, etype="alight", w=0)
    graph.add_edge(old, station_a, etype="walk", w=1.5, meters=10)
    manager = TimetableManager()
    manager.train_patterns_weekday = {station_a[1]: [{"dep": 10, "arr": 11, "next_sta": station_b[1]}]}
    manager.tokyo_metro_run_metadata = {"rail": {"id": "test"}}
    manager.bus_departures_weekday = {old[1]: {"old": [{"dep": 1}]}}
    manager.pole_base_index_weekday[old[1]].append(old[1])
    manager.name_to_pids["旧標柱"].append(old[1])
    return graph, manager, station_a, station_b, station_c


def load_feed(files):
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        for filename, content in files.items():
            (root / filename).write_text(content, encoding="utf-8")
        return GtfsRepository("toei_bus", schema_version=3).load_data(str(root))


def day(repo, value):
    date = dt.date.fromisoformat(value)
    return SimpleNamespace(service_date=date, has_gtfs_calendar=True,
                           active_service_ids=repo.get_active_service_ids(date))


class ToeiGtfsNativeGraphTest(unittest.TestCase):
    def test_rail_pickle_is_stable_across_hash_seeds(self):
        script = """
import hashlib
import pickle
from toei_gtfs_topology_v2 import _rail_manager
from toei_engine import TimetableManager

source = TimetableManager()
source.tokyo_metro_run_metadata = {"run": "weekday"}
source.tokyo_metro_service_calendar = {"weekday": [True, False]}
source.tokyo_metro_feed_version = "20261230"
manager = _rail_manager(source)
print(hashlib.sha256(pickle.dumps(manager, protocol=5)).hexdigest())
"""

        def fingerprint(seed):
            output = subprocess.check_output(
                [sys.executable, "-c", script],
                cwd=pathlib.Path(__file__).resolve().parents[1],
                env={**os.environ, "PYTHONHASHSEED": str(seed)},
            )
            return output.splitlines()[-1]

        self.assertEqual(fingerprint(1), fingerprint(42))

    def setUp(self):
        self.legacy, self.manager, self.a, self.b, self.c = legacy_fixture()
        self.base = extract_rail_base(self.legacy)
        self.repo = load_feed(feed())

    def build(self, repo=None):
        return build_direct_toei_bus_topology(self.base, self.manager, repo or self.repo)

    def validate(self, result):
        return validate_direct_toei_bus_topology(
            self.base, result.graph, result.manager, self.repo,
            spatial_index=result.spatial_index,
        )

    def test_fresh_layer_preserves_rail_and_original_manager(self):
        before = pickle.dumps(self.legacy)
        manager_before = pickle.dumps(vars(self.manager))
        # NetworkX memoizes node/edge view objects on read; compare graph
        # records rather than the implementation's incidental view caches.
        rail_before = pickle.dumps((list(self.base.nodes(data=True)), list(self.base.edges(data=True))))
        result = self.build()
        self.assertEqual(pickle.dumps(self.legacy), before)
        self.assertEqual(pickle.dumps(vars(self.manager)), manager_before)
        self.assertEqual(pickle.dumps((list(self.base.nodes(data=True)), list(self.base.edges(data=True)))), rail_before)
        self.assertEqual(result.counts["poles"], 3)
        self.assertEqual(result.counts["patterns"], 2)
        self.assertEqual(result.counts["line_occurrences"], 6)
        self.assertEqual(result.counts["trips"], 2)
        self.assertEqual(result.graph.edges[self.a, self.b], self.base.edges[self.a, self.b])
        self.assertEqual(result.graph.edges[self.b, self.a], self.base.edges[self.b, self.a])
        self.assertFalse(result.graph.has_edge(self.a, self.c))
        self.assertIs(result.manager.train_patterns_weekday, self.manager.train_patterns_weekday)
        self.assertIs(result.manager.tokyo_metro_run_metadata, self.manager.tokyo_metro_run_metadata)
        self.assertEqual(result.manager.bus_departures_weekday, {})
        self.assertFalse(hasattr(result.manager, "gtfs_bus_route_ids"))
        node = ("phys", stop_key("2598-04"))
        self.assertEqual(result.graph.nodes[node]["gtfs_stop_id"], "2598-04")
        self.assertEqual(result.graph.nodes[node]["gtfs_parent_station"], "2598")
        self.assertTrue(result.graph.has_edge(node, self.a))
        self.assertTrue(result.graph.has_edge(self.a, node))
        self.assertNotIn(("phys", stop_key("2598")), result.graph)
        self.assertNotIn(("phys", stop_key("2589-e1")), result.graph)
        self.assertIn(node[1], result.manager.name_to_pids["水産仲卸棟"])
        self.assertNotIn("旧標柱", result.manager.name_to_pids)
        self.assertTrue(validate_toei_bus_graph_gtfs(result.graph, result.manager, self.repo).compatible)

    def test_legacy_static_cache_generation_is_not_copied(self):
        from tokyo_time_bounds import invalidate_static_time_index, prepare_static_time_index

        invalidate_static_time_index(manager=self.manager)
        invalidate_static_time_index(manager=self.manager)
        self.assertEqual(self.manager._tokyo_time_bounds_generation, 2)
        result = self.build()
        self.assertFalse(hasattr(result.manager, "_tokyo_time_bounds_generation"))
        self.assertFalse(hasattr(result.manager, "_tokyo_time_rail_interval_index"))
        report = prepare_static_time_index(result.manager, self.repo)
        self.assertFalse(report["rail_index_reused"])
        self.assertEqual(report["rail_records_scanned"], 1)
        self.assertEqual(self.manager._tokyo_time_bounds_generation, 2)
        self.assertFalse(hasattr(self.manager, "_tokyo_time_rail_interval_index"))

    def test_unknown_or_invalid_manager_metadata_still_fails(self):
        self.manager._tokyo_time_bounds_generation = "2"
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "Invalid legacy static time"):
            self.build()
        del self.manager._tokyo_time_bounds_generation
        self.manager.unreviewed_state = {}
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "Unclassified legacy manager"):
            self.build()

    def test_exact_loop_separate_routes_pickup_and_service_dates(self):
        result = self.build()
        graph, manager = result.graph, result.manager
        line = manager.gtfs_bus_trip_patterns["T1"]
        raw_stops = manager.gtfs_bus_patterns[line]
        n = [("line", stop_key(stop), line, pos) for pos, stop in enumerate(raw_stops)]
        self.assertNotEqual(n[0], n[2])
        self.assertEqual(n[0][1], n[2][1])
        self.assertFalse(graph.has_edge(n[0], n[-1]))
        self.assertNotEqual(manager.gtfs_bus_trip_patterns["T1"], manager.gtfs_bus_trip_patterns["T2"])
        self.assertEqual(graph.nodes[n[0]]["route_id"], route_key("191"))
        origin = ("phys", stop_key("2598-04"))
        for date in ("2026-12-28", "2026-12-30"):
            choices = TimetableChoices(graph, manager, day_type=day(self.repo, date),
                                       use_realtime=False, bus_repository=self.repo)
            self.assertEqual(choices.board_options(origin, n[0], 0), ())
        choices = TimetableChoices(graph, manager, day_type=day(self.repo, "2026-12-29"),
                                   use_realtime=False, bus_repository=self.repo)
        [(minute, state)] = choices.board_options(origin, n[0], 0)
        self.assertEqual((minute, state.trip_id, state.sequence), (1461, "T1", 2))
        self.assertFalse(choices.board_options(("phys", stop_key("2589-03")), n[1], 0))
        [(later, repeated)] = choices.board_options(origin, n[2], 0)
        self.assertEqual((later, repeated.sequence), (1471, 7))
        for a, b in zip(n, n[1:]):
            [(minute, state)] = choices.ride_options(a, b, minute, state)
        self.assertEqual((minute, state.sequence), (1490, 9))
        self.assertEqual(choices.metadata(state)["destination_stop_id"], "0001-01")
        self.assertEqual(choices.metadata(state)["origin_stop_id"], "2598-04")
        self.assertFalse(choices.board_options(("phys", stop_key("0001-01")), n[-1], 0))

    def test_weekly_rebuild_removes_relocated_and_renamed_old_poles(self):
        previous = self.build()
        files = feed()
        # New route with exactly the same display name, no ODPT mapping.
        files["routes.txt"] += "999,陽１２－２,3\n"
        files["stops.txt"] = files["stops.txt"].replace(
            "2589-03,新豊洲駅前,35.648836,139.790092,0,2589",
            "2589-03,改名後,35.65,139.8,0,0001",
        )
        files["translations.txt"] = files["translations.txt"].replace("新豊洲駅前", "改名後").replace(
            "Shin-toyosu", "Renamed",
        )
        files["stops.txt"] = "\n".join(
            line for line in files["stops.txt"].splitlines() if not line.startswith("2598-04,")
        ) + "\n"
        files["translations.txt"] = "\n".join(
            line for line in files["translations.txt"].splitlines() if ",2598-04," not in line
        ) + "\n"
        files["stops.txt"] += "9999,新設親,35.65,139.8,1,\n9999-01,新標柱,35.65,139.8,0,9999\n"
        files["translations.txt"] += "stops,stop_name,en,New Pole,9999-01,,\n"
        files["trips.txt"] += "999,regular,T3,新設\n"
        files["stop_times.txt"] = files["stop_times.txt"].replace("2598-04", "9999-01")
        files["stop_times.txt"] += (
            "T3,11:00:00,11:00:00,9999-01,1,,\n"
            "T3,11:10:00,11:10:00,2589-03,9,,\n"
        )
        candidate = self.build(load_feed(files))
        old_stop = ("phys", stop_key("2598-04"))
        moved = ("phys", stop_key("2589-03"))
        new = ("phys", stop_key("9999-01"))
        self.assertIn(old_stop, previous.graph)
        self.assertNotIn(old_stop, candidate.graph)
        self.assertIn(new, candidate.graph)
        self.assertTrue(previous.graph.has_edge(moved, self.b))
        self.assertFalse(candidate.graph.has_edge(moved, self.b))
        self.assertTrue(candidate.graph.has_edge(moved, self.c))
        self.assertEqual(candidate.graph.nodes[moved]["name"], "改名後")
        self.assertEqual(candidate.graph.nodes[moved]["gtfs_parent_station"], "0001")
        self.assertNotIn("新豊洲駅前", candidate.manager.name_to_pids)
        self.assertIn(route_key("999"), candidate.manager.route_patterns_map)
        self.assertEqual(candidate.counts["routes"], 3)

    def test_refuses_previous_completed_graph_and_legacy_v2(self):
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "rail-only"):
            build_direct_toei_bus_topology(self.legacy, self.manager, self.repo)
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "metadata"):
            build_direct_toei_bus_topology(self.build().graph, self.manager, self.repo)
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "compiled v3"):
            self.build(GtfsRepository("toei_bus"))

    def test_refuses_verified_bus_walk_and_unknown_edge(self):
        legacy = copy.deepcopy(self.legacy)
        old = ("phys", "odpt.BusstopPole:Toei.Legacy.2598.1")
        legacy.edges[old, self.a]["reviewed_walk_minutes"] = 2
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "explicit migration"):
            extract_rail_base(legacy)
        legacy = self.legacy.copy()
        legacy.add_edge(old, self.a, etype="transfer")
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "Unexpected bus connection"):
            extract_rail_base(legacy)

    def test_refuses_shared_nodes_and_osm_graphs(self):
        legacy = self.legacy.copy()
        old = ("phys", "odpt.BusstopPole:Toei.Legacy.2598.1")
        legacy.nodes[old]["transport_services"] = frozenset(("toei_bus", "toei_subway"))
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "Shared/ambiguous"):
            extract_rail_base(legacy)
        legacy = self.legacy.copy()
        legacy.graph["tokyo_osm_walk"] = {}
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "OSM"):
            extract_rail_base(legacy)

    def test_validation_rejects_missing_both_walk_directions(self):
        result = self.build()
        node = ("phys", stop_key("2598-04"))
        result.graph.remove_edge(node, self.a)
        result.graph.remove_edge(self.a, node)
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "pedestrian connections"):
            self.validate(result)

    def test_validation_rejects_wrong_pattern_occurrence(self):
        result = self.build()
        line = result.manager.gtfs_bus_trip_patterns["T1"]
        node = ("line", stop_key("2598-04"), line, 2)
        result.graph.nodes[node]["gtfs_stop_position"] = 0
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "occurrence metadata"):
            self.validate(result)

    def test_validation_rejects_stale_name_index_and_rail_mutation(self):
        result = self.build()
        result.manager.name_to_pids["旧標柱"].append("old")
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "name index"):
            self.validate(result)
        result = self.build()
        result.graph.edges[self.a, self.b]["w"] += 1
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "Rail edge attributes"):
            self.validate(result)

    def test_direct_choices_require_explicit_graph_date_and_static_mode(self):
        result = self.build()
        with self.assertRaisesRegex(RuntimeError, "native graph contract"):
            TimetableChoices(self.legacy, self.manager, use_realtime=False, bus_repository=self.repo)
        # Native bus clocks stay static; the realtime switch can enable
        # train realtime independently but cannot consume legacy bus delays.
        realtime = TimetableChoices(result.graph, result.manager, use_realtime=True,
                                    day_type=day(self.repo, "2026-12-29"), bus_repository=self.repo)
        line = result.manager.gtfs_bus_trip_patterns["T1"]
        options = realtime.board_options(("phys", stop_key("2598-04")),
                                         ("line", stop_key("2598-04"), line, 0), 1440)
        self.assertEqual(options[0][0], 1461)
        result.manager.bus_realtime_delays["legacy"] = 5
        with self.assertRaisesRegex(RuntimeError, "legacy route-average"):
            TimetableChoices(result.graph, result.manager, use_realtime=True, bus_repository=self.repo)
        result.manager.bus_realtime_delays.clear()
        choices = TimetableChoices(result.graph, result.manager, use_realtime=False, bus_repository=self.repo)
        line = result.manager.gtfs_bus_trip_patterns["T1"]
        with self.assertRaisesRegex(RuntimeError, "exact service date"):
            choices.board_options(("phys", stop_key("2598-04")),
                                  ("line", stop_key("2598-04"), line, 0), 0)
        with self.assertRaisesRegex(RuntimeError, "active service IDs disagree"):
            TimetableChoices(result.graph, result.manager, bus_repository=self.repo, use_realtime=False,
                             day_type=SimpleNamespace(service_date=dt.date(2026, 12, 29),
                                                      has_gtfs_calendar=True, active_service_ids=[]))


if __name__ == "__main__":
    unittest.main()
