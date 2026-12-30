import datetime as dt
import logging
from pathlib import Path
import tempfile
import unittest
from zoneinfo import ZoneInfo
import zipfile

from google.transit import gtfs_realtime_pb2 as pb
from gtfs_state import CompiledGtfsStateError, build_compiled_state_from_zip, sha256_file
from toei_gtfs_realtime import (
    CALENDAR_WINDOW_5_30, STRICT_EXPLICIT_DATE, calendar_window_service_date,
    parse_native_vehicle_positions,
)
from tests.test_toei_gtfs_input_v3 import feed, v3
from tests.test_toei_gtfs_topology_v2 import load_feed


JST = ZoneInfo("Asia/Tokyo")


def epoch(day, hour, minute, second=0):
    return int(dt.datetime(2026, 12, day, hour, minute, second, tzinfo=JST).timestamp())


class CalendarWindowTest(unittest.TestCase):
    def setUp(self):
        self.repo = load_feed(feed())

    def message(self, timestamp=None, *, sequence=4, stop="2589-03", trip_id="T1",
                route_id="191", status=None, date=None):
        stamp = timestamp if timestamp is not None else epoch(30, 0, 25)
        message = pb.FeedMessage()
        message.header.gtfs_realtime_version = "2.0"
        message.header.timestamp = stamp + 1
        entity = message.entity.add()
        entity.id = "entity"
        vehicle = entity.vehicle
        vehicle.trip.trip_id = trip_id
        vehicle.trip.route_id = route_id
        vehicle.vehicle.id = "vehicle"
        vehicle.timestamp = stamp
        vehicle.current_stop_sequence = sequence
        vehicle.stop_id = stop
        vehicle.position.latitude = 35.65
        vehicle.position.longitude = 139.78
        if status is not None:
            vehicle.current_status = status
        if date is not None:
            vehicle.trip.start_date = date
        return message

    def run_policy(self, message, policy=CALENDAR_WINDOW_5_30):
        return parse_native_vehicle_positions(message.SerializeToString(), self.repo,
                                              observation_policy=policy)

    def reject(self, message, reason, policy=CALENDAR_WINDOW_5_30):
        with self.assertLogs("toei_gtfs_realtime", logging.WARNING) as logs:
            self.assertEqual(self.run_policy(message, policy), [])
        self.assertEqual(len(logs.output), 1)
        self.assertIn("reason=" + reason + " ", logs.output[0])

    def test_explicit_opt_in_and_midnight(self):
        message = self.message()
        self.reject(message, "missing_service_date", STRICT_EXPLICIT_DATE)
        row, = self.run_policy(message)
        self.assertEqual(row["service_date"], "2026-12-29")
        self.assertEqual(row["service_date_source"], CALENDAR_WINDOW_5_30)
        self.assertEqual(row["current_status_source"], "gtfs_rt_spec_default")
        self.assertEqual(row["current_status"], "IN_TRANSIT_TO")
        self.assertEqual(row["from_stop_sequence"], 2)
        self.assertEqual(row["next_stop_id"], "2589-03")
        with self.assertRaisesRegex(ValueError, "Unknown native observation policy"):
            self.run_policy(message, "auto")

    def test_window_boundaries(self):
        for timestamp in (epoch(30, 0, 16), epoch(30, 0, 56)):
            self.assertEqual(len(self.run_policy(self.message(timestamp))), 1)
        for timestamp in (epoch(30, 0, 15, 59), epoch(30, 0, 56, 1)):
            self.reject(self.message(timestamp), "no_calendar_window_match")

    def test_explicit_bad_date_never_replaced(self):
        self.reject(self.message(date="20261230"), "inactive_service_date")
        self.reject(self.message(date="20261299"), "invalid_service_date")
        self.reject(self.message(date=""), "invalid_service_date")
        row, = self.run_policy(self.message(date="20261229", status=1))
        self.assertEqual(row["service_date_source"], "feed_start_date")
        self.assertEqual(row["current_status_source"], "feed")
        self.assertEqual(row["from_stop_sequence"], 4)
        self.assertEqual(row["next_stop_id"], "2598-04")

    def test_no_service_day_unknown_relationship_or_stop(self):
        self.reject(self.message(epoch(29, 0, 25)), "no_calendar_window_match")
        self.reject(self.message(trip_id="unknown"), "unknown_static_trip")
        self.reject(self.message(stop="2598-04"), "static_stop_mismatch")
        self.reject(self.message(sequence=3), "unknown_static_sequence")
        self.reject(self.message(route_id="0191"), "static_route_mismatch")
        message = self.message()
        message.entity[0].vehicle.trip.schedule_relationship = pb.TripDescriptor.ADDED
        self.reject(message, "unsupported_schedule_relationship")
        message = self.message()
        message.entity[0].vehicle.trip.direction_id = 1
        self.reject(message, "static_direction_mismatch")
        message = self.message()
        message.entity[0].vehicle.trip.start_time = "24:22:00"
        self.reject(message, "static_start_time_mismatch")

    def test_first_stop_and_zero_sequence(self):
        row, = self.run_policy(self.message(epoch(29, 9, 58), sequence=0, stop="2589-03",
                                            trip_id="T2", route_id="0191"))
        self.assertEqual(row["service_date"], "2026-12-29")
        self.assertIsNone(row["from_stop_sequence"])
        self.assertTrue(row["before_first_stop"])

    def test_long_trip_and_overlapping_windows_rejected(self):
        rows = self.repo.stop_times["T1"]
        rows[9] = ("0001-01", 3000, 3000)
        date, reason = calendar_window_service_date(self.repo, "T1", 4, "IN_TRANSIT_TO", epoch(30,0,25))
        self.assertIsNone(date)
        self.assertEqual(reason, "long_trip_requires_service_date")
        # A concrete trip shorter than 24h can still have its observation
        # windows overlap adjacent dates if a very long segment is allowed.
        rows[2] = ("2598-04", 0, 0)
        rows[4] = ("2589-03", 1430, 1430)
        rows[7] = ("2598-04", 1435, 1435)
        rows[9] = ("0001-01", 1439, 1439)
        date, reason = calendar_window_service_date(self.repo, "T1", 4, "IN_TRANSIT_TO", epoch(29,23,50))
        self.assertIsNone(date)
        self.assertEqual(reason, "overlapping_service_date_windows")

    def test_feed_integrity_and_timestamp(self):
        message = self.message()
        message.header.incrementality = pb.FeedHeader.DIFFERENTIAL
        with self.assertRaisesRegex(ValueError, "full dataset"):
            self.run_policy(message)
        message = self.message()
        message.entity.add().CopyFrom(message.entity[0])
        with self.assertRaisesRegex(ValueError, "duplicate feed entity"):
            self.run_policy(message)
        message.entity[1].id = "other"
        with self.assertRaisesRegex(ValueError, "duplicate vehicle"):
            self.run_policy(message)
        message = self.message()
        message.entity[0].vehicle.timestamp = message.header.timestamp + 1
        self.reject(message, "invalid_observation_timestamp")

    def test_frequency_input_rejected_both_before_extraction_and_direct(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {**feed(), "frequencies.txt": "trip_id,start_time,end_time,headway_secs\nT1,10:00:00,11:00:00,600\n"}
            for name, contents in files.items():
                (root / name).write_text(contents, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "frequency-based"):
                v3().load_data(str(root))
            archive = root / "feed.zip"
            with zipfile.ZipFile(archive, "w") as z:
                for name in files:
                    z.write(root / name, name)
            with self.assertRaisesRegex(CompiledGtfsStateError, "frequencies.txt"):
                build_compiled_state_from_zip(str(archive), source_sha256=sha256_file(str(archive)),
                    output_path=str(root / "state.pkl.gz"), schema_version=3)
