"""Regression tests for independently reading raw ODPT / Metro GTFS references."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import networkx as nx

from check_train_timetable_local import (
    _normalize_toei_objects,
    _official_departures,
    audit_sources,
    official_metro_runs,
    official_toei_runs,
)
from tests.test_tokyo_metro_gtfs import _fixture
from toei_engine import TimetableManager
from tokyo_metro_gtfs import add_tokyo_metro_to_graph


A = "odpt.Station:Toei.Asakusa.HonjoAzumabashi"
B = "odpt.Station:Toei.Asakusa.Asakusa"
C = "odpt.Station:Toei.Asakusa.Shinbashi"


def _toei_fixture(path: Path) -> None:
    def obj(station, arrival=None, departure=None):
        result = {"odpt:departureStation": station}
        if arrival is not None:
            result["odpt:arrivalTime"] = arrival
        if departure is not None:
            result["odpt:departureTime"] = departure
        return result

    path.write_text(json.dumps([
        {
            "owl:sameAs": "official-weekday-through",
            "odpt:railway": "odpt.Railway:Toei.Asakusa",
            "odpt:calendar": "odpt.Calendar:Toei.Weekday",
            "odpt:trainNumber": "123",
            "odpt:trainTimetableObject": [
                obj(A, departure="23:59"),
                obj(B, arrival="00:01", departure="00:02"),
                obj(C, arrival="00:07"),
            ],
        },
        {
            "owl:sameAs": "official-weekday-terminates",
            "odpt:railway": "odpt.Railway:Toei.Asakusa",
            "odpt:calendar": "odpt.Calendar:Toei.Weekday",
            "odpt:trainNumber": "124",
            "odpt:trainTimetableObject": [
                obj(A, departure="10:00"),
                obj(B, arrival="10:02"),
            ],
        },
        {
            "owl:sameAs": "official-holiday-through",
            "odpt:railway": "odpt.Railway:Toei.Asakusa",
            "odpt:calendar": "odpt.Calendar:Toei.SaturdayHoliday",
            "odpt:trainNumber": "125",
            "odpt:trainTimetableObject": [
                obj(A, departure="12:00"),
                obj(B, arrival="12:02", departure="12:03"),
                obj(C, arrival="12:08"),
            ],
        },
    ], ensure_ascii=False), encoding="utf-8")


class OfficialRailAuditTest(unittest.TestCase):
    def test_raw_toei_reference_keeps_boarding_and_midnight(self):
        calls = _normalize_toei_objects([
            {"odpt:departureStation": A, "odpt:departureTime": "23:59"},
            {"odpt:arrivalStation": B, "odpt:arrivalTime": "00:01",
             "odpt:departureTime": "00:02"},
            {"odpt:arrivalStation": C, "odpt:arrivalTime": "00:07"},
        ])
        self.assertEqual(calls[0], (A, None, 1439))
        self.assertEqual(calls[1], (B, 1441, 1442))
        self.assertEqual(calls[2], (C, 1447, None))
        self.assertEqual(
            _official_departures([("run", calls)], A, C, "toei_subway"),
            [("23:59", "run", 0)],
        )
        self.assertEqual(
            _official_departures([("run", calls)], C, A, "toei_subway"), [],
        )

    def test_raw_metro_pickup_and_dropoff_restrictions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            gtfs, stations, railways = _fixture(root)
            stop_times_path = gtfs / "stop_times.txt"
            initial = stop_times_path.read_text(encoding="utf-8")
            stop_times_path.write_text(initial.replace(
                "g-late,23:55:00,23:55:00,101,1,0,0",
                "g-late,23:55:00,23:55:00,101,1,1,0",
            ), encoding="utf-8")
            graph = nx.DiGraph()
            add_tokyo_metro_to_graph(
                graph, TimetableManager(), gtfs_dir=str(gtfs),
                stations_path=str(stations), railways_path=str(railways),
            )
            official = official_metro_runs(gtfs, graph, date(2026, 9, 24))
            station_a = "odpt.Station:TokyoMetro.Ginza.A"
            station_b = "odpt.Station:TokyoMetro.Ginza.B"
            self.assertEqual(
                _official_departures(
                    official[("tokyo_metro", "tokyo_metro:1")],
                    station_a, station_b, "tokyo_metro",
                ), [],
            )

    def test_full_fixture_audit_detects_fp_and_fn(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            gtfs, stations, railways = _fixture(root)
            toei_path = root / "odpt_TrainTimetable.json"
            _toei_fixture(toei_path)
            manager = TimetableManager()
            graph = nx.DiGraph()
            manager.load_train_timetables(str(toei_path))
            add_tokyo_metro_to_graph(
                graph, manager, gtfs_dir=str(gtfs),
                stations_path=str(stations), railways_path=str(railways),
            )
            days = [date(2026, 9, 24), date(2026, 9, 27),
                    date(2026, 9, 21)]
            report = audit_sources(manager, graph, toei_path, gtfs, days)
            self.assertEqual({row["result"] for row in report}, {"pass"})
            self.assertEqual({row["operator"] for row in report},
                             {"toei_subway", "tokyo_metro"})
            self.assertTrue(all(row["station_pairs"] > 0 for row in report))
            self.assertTrue(all(row["verified_departures"] > 0 for row in report))
            with self.assertRaisesRegex(
                AssertionError, "incomplete route coverage"
            ):
                audit_sources(
                    manager, graph, toei_path, gtfs, [date(2026, 9, 24)],
                    required_operator_routes={"toei_subway": 4, "tokyo_metro": 9},
                )
            original = manager.train_patterns_weekday[A][0]["dep"]
            manager.train_patterns_weekday[A][0]["dep"] = original + 1
            with self.assertRaisesRegex(
                AssertionError, "Official rail timetable comparison failed"
            ) as error:
                audit_sources(manager, graph, toei_path, gtfs,
                              [date(2026, 9, 24)])
            self.assertIn("missing=", str(error.exception))
            self.assertIn("extra=", str(error.exception))

    def test_unsupported_official_calendar_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "toei.json"
            path.write_text(json.dumps([{
                "odpt:calendar": "odpt.Calendar:Toei.Unknown",
            }]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unsupported Toei calendar"):
                official_toei_runs(path, "weekday")


if __name__ == "__main__":
    unittest.main()
