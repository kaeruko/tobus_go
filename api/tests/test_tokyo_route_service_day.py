"""HTTP regressions for a non-OSM access walk across calendar midnight."""

import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import networkx as nx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.route_endpoint import register_route_endpoint
from app.services.train_realtime import StaticTrainGtfs
from app.services.train_route_identity import enrich_route_result_train_trip_ids
from tests.test_tokyo_metro_gtfs import _fixture
from toei_engine import SpatialIndex, TimetableManager, determine_day_type
from tokyo_metro_gtfs import add_tokyo_metro_to_graph
from tokyo_route_engine import TokyoRouteDependencies, TokyoRouteEngine


class TokyoServiceDayRouteTest(unittest.TestCase):
    def search(self, *, last_departure, date="2026-09-24", clock="23:59", origin=35.6825):
        with TemporaryDirectory() as directory:
            gtfs, stations_file, railway_file = _fixture(Path(directory))
            calendar = gtfs / "calendar.txt"
            calendar.write_text(calendar.read_text(encoding="utf-8") +
                                "2,0,0,0,0,0,0,0,20260919,20270312\n", encoding="utf-8")
            dates = gtfs / "calendar_dates.txt"
            dates.write_text(dates.read_text(encoding="utf-8") +
                             "0,20260925,2\n2,20260925,1\n", encoding="utf-8")
            trips = gtfs / "trips.txt"
            trips.write_text(trips.read_text(encoding="utf-8") +
                             "2,2,z-next-service-day,D,0\n", encoding="utf-8")
            stops = gtfs / "stop_times.txt"
            stop_times = stops.read_text(encoding="utf-8").replace("24:10:00", last_departure)
            if last_departure == "24:01:00":
                stop_times = stop_times.replace("24:12:00", "24:01:00")
            stops.write_text(stop_times +
                             "z-next-service-day,00:05:00,00:05:00,201,1,0,0\n"
                             "z-next-service-day,00:09:00,00:09:00,202,2,0,0\n",
                             encoding="utf-8")
            stations = json.loads(stations_file.read_text(encoding="utf-8"))
            for station, lat, lon in zip(stations, (35.65, 35.66, 35.683, 35.697),
                                         (139.75, 139.75, 139.763, 139.764), strict=True):
                station["geo:lat"], station["geo:long"] = lat, lon
            stations_file.write_text(json.dumps(stations), encoding="utf-8")
            graph = nx.DiGraph()
            manager = TimetableManager()
            add_tokyo_metro_to_graph(
                graph, manager, gtfs_dir=str(gtfs), stations_path=str(stations_file),
                railways_path=str(railway_file),
            )
            app = FastAPI()
            app.state.city_key = "tokyo"
            app.state.loading_status = "ready"
            app.state.G = graph
            app.state.SI = SpatialIndex(graph)
            app.state.TM = manager
            app.state.WALK_RAD = 300
            app.state.route_engine = TokyoRouteEngine(
                app, dependencies=TokyoRouteDependencies(
                    now=lambda: datetime(2026, 9, 1, tzinfo=timezone.utc),
                ),
            )
            register_route_endpoint(app, warmup_message="warming up")
            with TestClient(app, raise_server_exceptions=False) as client:
                result = client.post("/route", json={
                    "alat": origin, "alon": 139.763, "blat": 35.697, "blon": 139.764,
                    "pref": "time", "target_date_str": date, "start_time": clock,
                    "transport_scope": ["tokyo_metro"], "accept_experimental_transfer_model": False,
                })
            self.assertEqual(result.status_code, 200, result.text)
            payload = result.json()
            return payload, manager

    def test_access_walk_keeps_service_day_and_civil_departure_anchor(self):
        payload, manager = self.search(last_departure="24:10:00")
        candidate, = payload["candidates"]
        self.assertEqual(candidate["departure_date"], "2026-09-24T23:59:00")
        self.assertEqual(candidate["arrival_time"], "24:15")
        self.assertEqual(candidate["total_time"], 16)
        approach = candidate["steps"][0]
        self.assertEqual((approach["departure_time"], approach["arrival_time"]), ("23:59", "24:00"))
        rail, = [step for step in candidate["steps"] if step["kind"] == "rail"]
        self.assertEqual(rail["selected_run"]["service_key"], "2026-09-24")
        self.assertEqual(rail["trip_id"], "tokyo_metro:z-too-early")
        enriched = enrich_route_result_train_trip_ids(
            payload, timetable_manager=manager, day_type=determine_day_type("2026-09-24"),
            static_gtfs=StaticTrainGtfs(trips={}),
        )
        self.assertEqual(len(enriched["candidates"]), 1)

    def test_missed_last_train_does_not_pick_next_service_day(self):
        payload, _ = self.search(last_departure="24:01:00")
        self.assertEqual(payload["candidates"], [])

    def test_explicit_next_day_uses_its_own_calendar_exception(self):
        payload, _ = self.search(last_departure="24:10:00", date="2026-09-25",
                                 clock="00:00", origin=35.683)
        candidate, = payload["candidates"]
        rail, = [step for step in candidate["steps"] if step["kind"] == "rail"]
        self.assertEqual(rail["selected_run"]["service_key"], "2026-09-25")
        self.assertEqual(rail["trip_id"], "tokyo_metro:z-next-service-day")
