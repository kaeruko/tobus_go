"""Exact, date-scoped Tokyo rail timetables must never invent a usable ride."""
from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import unittest
from fastapi import HTTPException

from app.services.train_timetable import build_train_timetable


class Day(str):
    def __new__(cls, name, service_date):
        value = str.__new__(cls, name)
        value.service_date = service_date
        return value


A = "odpt.Station:Toei.Asakusa.HonjoAzumabashi"
B = "odpt.Station:Toei.Asakusa.Asakusa"
C = "odpt.Station:Toei.Asakusa.Shinbashi"
M_A = "odpt.Station:TokyoMetro.Ginza.Shibuya"
M_B = "odpt.Station:TokyoMetro.Ginza.Omotesando"
M_C = "odpt.Station:TokyoMetro.Ginza.Asakusa"


def toe_row(run, sequence, next_stop, departure, arrival, calendar):
    return {
        "run_key": run,
        "stop_sequence": sequence,
        "next_sta": next_stop,
        "dep": departure,
        "arr": arrival,
        "calendar": calendar,
    }


def metro_row(run, service, route, sequence, origin, dest, dep, arr):
    return {
        "run_key": run, "train_num": run,
        "stop_sequence": sequence, "origin_id": origin, "next_sta": dest,
        "dep": dep, "arr": arr, "calendar": "",
        "operator_id": "tokyo_metro", "service_id": service,
        "route_id": route,
    }



def _metro_manager():
    return SimpleNamespace(
        tokyo_metro_feed_start_date="2026-09-19",
        tokyo_metro_feed_end_date="2027-03-12",
        tokyo_metro_patterns_by_service={
            "week": (
                metro_row("direct", "week", "tokyo_metro:1", 0, M_A, M_B, 1430, 1433),
                metro_row("direct", "week", "tokyo_metro:1", 1, M_B, M_C, 1434, 1450),
                metro_row("other_route", "week", "tokyo_metro:2", 0, M_A, M_B, 1400, 1402),
                metro_row("other_route", "week", "tokyo_metro:2", 1, M_B, M_C, 1403, 1409),
            ),
            "weekend": (
                metro_row("weekend", "weekend", "tokyo_metro:1", 0, M_A, M_B, 720, 722),
                metro_row("weekend", "weekend", "tokyo_metro:1", 1, M_B, M_C, 723, 729),
            ),
        },
        tokyo_metro_service_calendar={
            "week": {
                "weekdays": (True, True, True, True, True, False, False),
                "start_date": "20260919", "end_date": "20270312",
            },
            "weekend": {
                "weekdays": (False, False, False, False, False, True, True),
                "start_date": "20260919", "end_date": "20270312",
            },
        },
        tokyo_metro_service_exceptions={
            "20261130": {"week": 2, "weekend": 1},
        },
    )



class TrainTimetableTest(unittest.TestCase):
    def test_toei_only_continuous_run_serves_destination(self):
        weekday = "odpt.Calendar:Toei.Weekday"
        holiday = "odpt.Calendar:Toei.SaturdayHoliday"
        manager = SimpleNamespace(
            train_patterns_weekday={
                A: [
                    toe_row("through", 0, B, 600, 602, weekday),
                    toe_row("terminates", 0, B, 610, 612, weekday),
                    toe_row("gap", 0, B, 615, 617, weekday),
                ],
                B: [
                    toe_row("through", 1, C, 603, 608, weekday),
                    toe_row("gap", 3, C, 619, 622, weekday),
                    toe_row("unrelated", 1, C, 613, 617, weekday),
                ],
                C: [
                    toe_row("reverse", 0, B, 650, 652, weekday),
                ],
            },
            train_patterns_weekend={
                A: [toe_row("weekend", 0, B, 660, 662, holiday)],
                B: [toe_row("weekend", 1, C, 663, 668, holiday)],
            },
        )
        result = build_train_timetable(
            manager,
            station_id=A,
            destination_id=C,
            route_id="050",
            operator_id="toei_subway",
            service_date=date(2026, 11, 30),
            day_type=Day("weekday", date(2026, 11, 30)),
        )
        assert result["times"] == ["10:00"]
        holiday_result = build_train_timetable(
            manager,
            station_id=A,
            destination_id=C,
            route_id="050",
            operator_id="toei_subway",
            service_date=date(2026, 11, 29),
            day_type=Day("holiday", date(2026, 11, 29)),
        )
        assert holiday_result["times"] == ["11:00"]
    
    

    def test_metro_exact_service_date_and_through_run_after_midnight(self):
        manager = _metro_manager()
        monday = date(2026, 11, 30)
        result = build_train_timetable(
            manager, station_id=M_A, destination_id=M_C,
            route_id="tokyo_metro:1", operator_id="tokyo_metro",
            service_date=monday, day_type=Day("weekday", monday),
        )
        assert result["times"] == ["12:00"]
        tuesday = date(2026, 12, 1)
        result = build_train_timetable(
            manager, station_id=M_A, destination_id=M_C,
            route_id="tokyo_metro:1", operator_id="tokyo_metro",
            service_date=tuesday, day_type=Day("weekday", tuesday),
        )
        assert result["times"] == ["23:50"]
        # Reversing endpoints cannot infer a ride from the same concrete run.
        reverse = build_train_timetable(
            manager, station_id=M_C, destination_id=M_A,
            route_id="tokyo_metro:1", operator_id="tokyo_metro",
            service_date=tuesday, day_type=Day("weekday", tuesday),
        )
        assert reverse["times"] == []
    
    

    def test_metro_expired_feed_does_not_return_a_different_day(self):
        service_date = date(2027, 3, 13)
        with self.assertRaises(HTTPException) as error:
            build_train_timetable(
                _metro_manager(), station_id=M_A, destination_id=M_C,
                route_id="tokyo_metro:1", operator_id="tokyo_metro",
                service_date=service_date, day_type=Day("saturday", service_date),
            )
        assert error.exception.status_code == 400
        assert error.exception.detail["code"] == "train_timetable_date_out_of_range"
    
    

    def test_same_minute_trains_preserve_independent_run_identities(self):
        weekday = "odpt.Calendar:Toei.Weekday"
        source = {
            A: [
                toe_row("one", 0, B, 600, 603, weekday),
                toe_row("two", 0, B, 600, 604, weekday),
            ],
            B: [
                toe_row("one", 1, C, 605, 611, weekday),
                toe_row("two", 1, C, 606, 612, weekday),
            ],
        }
        manager = SimpleNamespace(
            train_patterns_weekday=source,
            train_patterns_weekend={A: [], B: []},
        )
        day = date(2026, 11, 30)
        result = build_train_timetable(
            manager, station_id=A, destination_id=C, route_id="050",
            operator_id="toei_subway", service_date=day,
            day_type=Day("weekday", day),
        )
        assert result["times"] == ["10:00", "10:00"]
        assert result["departures"] == [
            {"time": "10:00", "run_key": "one", "stop_sequence": 0},
            {"time": "10:00", "run_key": "two", "stop_sequence": 0},
        ]

    def test_wrong_metro_route_id_is_not_an_empty_timetable(self):
        day = date(2026, 12, 1)
        manager = _metro_manager()
        # Route 2 belongs to a different official railway in this fixture.
        for record in manager.tokyo_metro_patterns_by_service["week"]:
            if record["route_id"] == "tokyo_metro:2":
                record["origin_id"] = (
                    "odpt.Station:TokyoMetro.Hanzomon."
                    + record["origin_id"].rsplit(".", 1)[-1]
                )
                record["next_sta"] = (
                    "odpt.Station:TokyoMetro.Hanzomon."
                    + record["next_sta"].rsplit(".", 1)[-1]
                )
        for route_id, expected_code in (
            ("tokyo_metro:missing", "train_timetable_route_unknown"),
            ("tokyo_metro:2", "train_timetable_route_line_mismatch"),
        ):
            with self.subTest(route_id=route_id):
                with self.assertRaises(HTTPException) as error:
                    build_train_timetable(
                        manager,
                        station_id=M_A,
                        destination_id=M_C,
                        route_id=route_id,
                        operator_id="tokyo_metro",
                        service_date=day,
                        day_type=Day("weekday", day),
                    )
                assert error.exception.status_code == 400
                assert error.exception.detail["code"] == expected_code

    def test_ambiguous_train_occurrence_fails_instead_of_merging(self):
        weekday = "odpt.Calendar:Toei.Weekday"
        manager = SimpleNamespace(
            train_patterns_weekday={
                A: [toe_row("collision", 0, B, 610, 612, weekday),
                    toe_row("collision", 0, B, 611, 613, weekday)],
                B: [toe_row("collision", 1, C, 615, 620, weekday)],
            },
            train_patterns_weekend={},
        )
        day = date(2026, 11, 30)
        with self.assertRaisesRegex(ValueError, "Duplicate rail occurrence"):
            build_train_timetable(
                manager,
                station_id=A,
                destination_id=C,
                route_id="050",
                operator_id="toei_subway",
                service_date=day,
                day_type=Day("weekday", day),
            )

    def test_operator_and_station_line_mismatches_fail(self):
        service_date = date(2026, 11, 30)
        for operator, destination in (("toei_subway", M_C), ("tokyo_metro", C)):
            with self.assertRaises(HTTPException) as error:
                build_train_timetable(
                    _metro_manager(), station_id=M_A,
                    destination_id=destination, route_id="tokyo_metro:1",
                    operator_id=operator, service_date=service_date,
                    day_type=Day("weekday", service_date),
                )
            assert error.exception.status_code == 400
    
