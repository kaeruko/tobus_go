import datetime as dt
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

import app.routes as routes
import toei_engine as engine
from route_engine import RouteContractError
from toei_gtfs_legacy_aliases import capture_reference_aliases, activate_legacy_aliases
from toei_gtfs_topology_v2 import build_direct_toei_bus_topology, extract_rail_base, stop_key
from tests.test_toei_gtfs_input_v3 import feed
from tests.test_toei_gtfs_topology_v2 import legacy_fixture, load_feed, day


class ToeiNativeApiTest(unittest.TestCase):
    def setUp(self):
        data = feed()
        data["routes.txt"] = data["routes.txt"].replace("0191,陽１２－２", "0191,別路線")
        # The current trip's origin is known to ODPT; the new terminus is not.
        self.repo = load_feed(data)
        legacy, manager, station_a, station_b, _ = legacy_fixture()
        # The topology-only fixture uses intentionally different directional
        # evidence values. Routing fixtures must satisfy distance/time bounds.
        legacy.edges[station_a, station_b]["reviewed_walk_minutes"] = 12
        legacy.edges[station_b, station_a]["reviewed_walk_minutes"] = 13
        self.old_pole = "odpt.BusstopPole:Toei.Fish.2598.4"
        self.old_route = "odpt.Busroute:Toei.Yo12"
        legacy.add_node(("phys", self.old_pole), kind="phys", lat=35.645069, lon=139.782138,
                        name="水産仲卸棟", name_en="Fish")
        legacy.add_node(("line", self.old_pole, "buspat:legacy2"), kind="line", mode="bus",
                        route_id=self.old_route, disp="陽１２－２ 東陽町駅前行")
        self.reference = capture_reference_aliases(legacy, self.repo)
        self.base = extract_rail_base(legacy)
        self.manager = manager
        self.result = build_direct_toei_bus_topology(self.base, manager, self.repo)
        self.aliases = activate_legacy_aliases(self.reference, self.repo, self.result.manager)
        self.addCleanup(patch.stopall)
        patch.object(routes, "gtfs_repo", self.repo).start()
        patch.object(engine, "gtfs_repo", self.repo).start()
        self.app = FastAPI()
        self.app.state.G = self.result.graph
        self.app.state.TM = self.result.manager
        self.app.state.loading_status = "ready"
        routes.register_routes(self.app)
        self.client = TestClient(self.app)

    def request(self, pole="2598-04", route="191", date="2026-12-29", **kwargs):
        return self.client.get("/bus/next", params={
            "pole_id": pole, "route_id": route, "time": "24:00", "date": date,
            "include_all": True, **kwargs,
        })

    def test_dates_native_ids_flags_and_new_terminal(self):
        for date, count in (("2026-12-28", 0), ("2026-12-29", 2), ("2026-12-30", 0)):
            response = self.request(date=date)
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(sum(len(x["all_times"]) for x in response.json()["destinations"]), count)
        data = self.request().json()
        dest, = data["destinations"]
        self.assertEqual(dest["destination_pole_id"], "0001-01")
        self.assertEqual(dest["source_pole_ids"], ["2598-04"])
        self.assertEqual(dest["destination_name_en"], "Terminal")
        self.assertEqual(dest["all_times"], ["24:21", "24:31"])
        self.assertEqual(self.request(pole="2589-03").json()["destinations"], [])  # pickup prohibited
        self.assertEqual(self.request(pole="0001-01").json()["destinations"], [])  # terminal only
        dest, = self.request(target_pole_id="2589-03").json()["destinations"]
        self.assertEqual(dest["all_times"], ["24:21"])
        self.assertEqual(self.request(target_pole_id="2598-04").json()["destinations"], [])

    def test_parent_and_entrance_rejected_and_cluster_uses_parent(self):
        for pole in ("2589", "2589-e1"):
            response = self.request(pole=pole)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["detail"]["code"], "bus_timetable_invalid_boarding_pole")
        self.assertEqual(self.request(target_pole_id="2589-e1").status_code, 400)
        self.assertEqual(routes._gtfs_bus_stop_cluster_ids("2589-03"), ["2589-03"])

    def test_ambiguous_pattern_inputs_are_explicit_client_errors(self):
        response = self.request(pattern_trip_id="T1")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "bus_timetable_pattern_origin_ambiguous")
        self.assertEqual(response.json()["detail"]["stop_sequences"], [2, 7])
        response = self.request(preferred_pattern_trip_id="T2")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "bus_timetable_pattern_trip_invalid")
        self.assertEqual(self.request(include_stop_cluster=True).status_code, 400)

    def test_legacy_unmapped_terminal_fails_without_partial_response(self):
        self.assertEqual(self.aliases.routes[self.old_route], "191")
        self.assertEqual(self.aliases.poles[self.old_pole], "2598-04")
        self.assertNotIn("0001-01", self.aliases.destination_poles)
        response = self.request(pole=self.old_pole, route=self.old_route)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "bus_timetable_odpt_destination_unmapped")
        self.assertEqual(response.json()["detail"]["stop_ids"], ["0001-01"])
        self.assertEqual(self.request(pole=self.old_pole).status_code, 400)
        self.assertEqual(self.request(pole=self.old_pole, route=self.old_route,
                                     date="2026-12-28").json()["destinations"], [])

    def test_legacy_known_terminal_preserves_wire_namespace(self):
        from toei_gtfs_legacy_aliases import LegacyAliasReference
        old_terminal = "odpt.BusstopPole:Toei.Terminal.1.1"
        ref = LegacyAliasReference({**self.reference.poles, old_terminal: ("0001-01", "0001")},
                                   self.reference.routes)
        activate_legacy_aliases(ref, self.repo, self.result.manager)
        response = self.request(pole=self.old_pole, route=self.old_route)
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["pole_id"], self.old_pole)
        self.assertEqual(data["route_id"], self.old_route)
        self.assertEqual(data["destinations"][0]["destination_pole_id"], old_terminal)
        self.assertEqual(data["destinations"][0]["source_pole_ids"], ["2598-04"])

    def test_rebased_reference_never_creates_new_alias_by_label(self):
        data = feed()
        data["routes.txt"] = data["routes.txt"].replace("191,陽１２－２,3", "191,新路線,3")
        candidate = load_feed(data)
        fresh = build_direct_toei_bus_topology(self.base, self.manager, candidate)
        active = activate_legacy_aliases(self.reference, candidate, fresh.manager)
        self.assertNotIn(self.old_route, active.routes)
        self.assertIn(self.old_route, active.inactive_routes)
        self.assertNotIn("0001-01", active.destination_poles)

    def test_selected_native_route_serializes_exact_id_and_occurrence(self):
        graph, manager = self.result.graph, self.result.manager
        start = ("phys", stop_key("2598-04"))
        target = ("phys", stop_key("2589-03"))
        arrival, selected = engine.find_fastest_path(graph, manager, start, target,
            start_time_str="24:20", day_type=day(self.repo, "2026-12-29"), use_realtime=False, bus_only=True)
        self.assertEqual(arrival, 1466)
        segments = engine.segments_detailed(graph, selected, manager, start_time_str="24:20",
            day_type=day(self.repo, "2026-12-29"), use_realtime=False)
        bus, = [x for x in segments if x["kind"] == "bus"]
        self.assertEqual((bus["route_id"], bus["trip_id"]), ("191", "T1"))
        self.assertEqual((bus["departureStopId"], bus["arrivalPoleId"]), ("2598-04", "2589-03"))
        self.assertEqual([x["id"] for x in bus["stops"]], ["2598-04", "2589-03"])
        self.assertEqual([x["is_in_ride_range"] for x in bus["trip_stops"]], [True, True, False, False])
        with self.assertRaisesRegex(RouteContractError, "selected path"):
            engine.segments_detailed(graph, list(selected), manager, use_realtime=False)

    def test_dropoff_prohibition_blocks_arrival_not_continuation(self):
        data = feed()
        data["routes.txt"] = data["routes.txt"].replace("0191,陽１２－２", "0191,別路線")
        data["stop_times.txt"] = data["stop_times.txt"].replace("2589-03,4,1,0", "2589-03,4,1,1")
        repo = load_feed(data)
        result = build_direct_toei_bus_topology(self.base, self.manager, repo)
        graph, manager = result.graph, result.manager
        with patch.object(engine, "gtfs_repo", repo):
            origin = ("phys", stop_key("2598-04"))
            intermediate = ("phys", stop_key("2589-03"))
            terminal = ("phys", stop_key("0001-01"))
            arrival, path = engine.find_fastest_path(graph, manager, origin, intermediate,
                start_time_str="24:20", day_type=day(repo, "2026-12-29"), use_realtime=False, bus_only=True)
            self.assertIsNone(arrival)
            arrival, path = engine.find_fastest_path(graph, manager, origin, terminal,
                start_time_str="24:20", day_type=day(repo, "2026-12-29"), use_realtime=False, bus_only=True)
            self.assertEqual(arrival, 1490)
            self.assertIsNotNone(path)

    def test_native_realtime_sparse_sequences_and_service_date(self):
        from google.transit import gtfs_realtime_pb2
        from app.services.tokyo_realtime_provider import _normalize_tokyo_vehicle
        from toei_gtfs_realtime import parse_native_vehicle_positions

        feed = gtfs_realtime_pb2.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        feed.header.timestamp = 1798500000
        def add(identity, sequence, stop, status, service_date="20261229", route_id="191", trip_id="T1"):
            entity = feed.entity.add()
            entity.id = identity
            v = entity.vehicle
            v.trip.trip_id = trip_id
            v.trip.route_id = route_id
            if service_date is not None:
                v.trip.start_date = service_date
            v.vehicle.id = identity
            v.timestamp = feed.header.timestamp
            v.position.latitude = 35.645
            v.position.longitude = 139.782
            v.current_stop_sequence = sequence
            v.stop_id = stop
            v.current_status = status
        add("first", 2, "2598-04", 2)
        add("gap", 4, "2589-03", 2)
        add("stopped", 4, "2589-03", 1)
        add("zero", 0, "2589-03", 2, route_id="0191", trip_id="T2")
        add("wrong-route", 4, "2589-03", 2, route_id="0191")
        add("wrong-stop", 4, "2598-04", 2)
        add("wrong-sequence", 3, "2589-03", 2)
        add("wrong-date", 4, "2589-03", 2, service_date="20261228")
        add("no-date", 4, "2589-03", 2, service_date=None)
        add("wrong-trip", 4, "2589-03", 2, trip_id="deleted")
        with self.assertLogs("toei_gtfs_realtime", level="WARNING") as logs:
            rows = parse_native_vehicle_positions(feed.SerializeToString(), self.repo)
        self.assertEqual(len(logs.output), 6)
        by_id = {row["vehicle_id"]: _normalize_tokyo_vehicle(row) for row in rows}
        self.assertEqual(set(by_id), {"first", "gap", "stopped", "zero"})
        self.assertIsNone(by_id["first"]["from_stop_sequence"])
        self.assertEqual(by_id["gap"]["from_stop_sequence"], 2)
        self.assertEqual(by_id["gap"]["odpt:fromBusstopPole"], "2598-04")
        self.assertEqual(by_id["stopped"]["from_stop_sequence"], 4)
        self.assertEqual(by_id["stopped"]["next_stop_id"], "2598-04")
        self.assertTrue(by_id["zero"]["before_first_stop"])
        self.assertEqual(by_id["gap"]["service_date"], "2026-12-29")
        with self.assertRaises(Exception):
            parse_native_vehicle_positions(b"\x80", self.repo)

        class Provider:
            async def vehicle_positions(self, *, force_refresh=False):
                return (by_id["gap"],)
        self.app.state.realtime_provider = Provider()
        resp = self.client.get("/bus/location", params={"route_id": "191", "trip_id": "T1"})
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(resp.json()["odpt:fromBusstopPole"], "2598-04")
        self.assertEqual(self.client.post("/realtime/update").status_code, 409)

    def test_explore_does_not_emit_internal_ids_before_editorial_migration(self):
        response = self.client.get("/explore/reachable", params={"lat": 35.645069, "lon": 139.782138})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "native_explore_not_migrated")

    def test_explore_pinned_snapshot_dual_namespace_and_frozen_editorial(self):
        from app.explore_content_routes import register_explore_content_routes
        from toei_gtfs_explore import capture_editorial_reference, build_native_explore_snapshot, render_editorial
        import copy
        group = {"stop_name": "水産仲卸棟", "route_id": self.old_route,
                 "comment": "Reviewed photograph", "comment_en": "",
                 "images": [{"file": "fish.jpg", "caption": "", "caption_en": ""}]}
        bindings = capture_editorial_reference([group],
            {(group["stop_name"], self.old_route): {self.old_pole}}, self.reference, self.repo)
        sha = "a" * 64
        snapshot = build_native_explore_snapshot(self.repo, self.result.manager, bindings, sha)
        self.app.state.native_explore = snapshot
        self.app.state.validated_gtfs_sha256 = sha
        register_explore_content_routes(self.app)
        lat, lon = self.repo.stops["2598-04"]["lat"], self.repo.stops["2598-04"]["lon"]
        params = {"lat": lat, "lon": lon}
        native = self.client.get("/explore/reachable", params={**params, "id_namespace": "gtfs"}).json()
        legacy = self.client.get("/explore/reachable", params=params).json()
        self.assertEqual(native["nearest_stop"]["id"], "2598-04")
        self.assertEqual(native["nearest_stop"]["parent_station"], "2598")
        self.assertEqual({r["id"] for r in native["reachable_stops"]}, {"2589-03", "0001-01"})
        self.assertEqual(legacy["nearest_stop"]["id"], self.old_pole)
        self.assertEqual(legacy["reachable_stops"], [])
        self.assertEqual(legacy["native_only_destination_count"], 2)
        self.assertEqual(snapshot.reachable["2598-04"]["2589-03"], {"191"})
        self.assertEqual(snapshot.reachable["2589-03"]["0001-01"], {"0191"})
        self.assertNotIn("2598-04", snapshot.reachable["2589-03"])
        self.assertEqual(self.client.get("/explore/content").json()["spots"][0]["stop_id"], self.old_pole)
        self.assertEqual(self.client.get("/explore/content", params={"id_namespace": "gtfs"}).json()["spots"][0]["stop_id"], "2598-04")
        self.assertEqual(self.client.get("/explore/reachable", params={**params, "id_namespace": "unknown"}).status_code, 422)
        # No physical ID changes are discovered by a weekly name match.
        altered = copy.deepcopy(self.repo)
        altered.stops["2598-04"]["name"] = "改名"
        native_content, old_content, review = render_editorial(bindings, altered, self.aliases)
        self.assertEqual(native_content, snapshot.native_content)
        self.assertEqual(old_content, snapshot.legacy_content)
        self.assertEqual(review, [])
        altered.stops["2598-04"]["lat"] += 0.0001
        native_content, old_content, review = render_editorial(bindings, altered, self.aliases)
        self.assertEqual(native_content["spots"], [])
        self.assertEqual(old_content["spots"], [])
        self.assertEqual(review[0]["reasons"], ["coordinates_changed"])
        self.app.state.validated_gtfs_sha256 = "b" * 64
        self.assertEqual(self.client.get("/explore/content").status_code, 503)
        self.assertEqual(self.client.get("/explore/reachable", params=params).status_code, 503)

    def test_realtime_schedule_window_uses_extended_service_day(self):
        valid = routes._bus_realtime_schedule_window(route_id="191", trip_id="T1",
            boarding_stop_id="2598-04", scheduled_departure_at="2026-12-30T00:21:00+09:00")
        self.assertEqual(valid["service_date"], "2026-12-29")
        from fastapi import HTTPException
        with self.assertRaises(HTTPException) as context:
            routes._bus_realtime_schedule_window(route_id="191", trip_id="T1",
                boarding_stop_id="2598-04", scheduled_departure_at="2026-12-29T00:21:00+09:00")
        self.assertEqual(context.exception.status_code, 409)
