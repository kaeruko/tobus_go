import datetime as dt
import unittest

from google.transit import gtfs_realtime_pb2
from benchmarks.audit_toei_gtfs_realtime import audit_vehicle_positions
from tests.test_toei_gtfs_input_v3 import feed
from tests.test_toei_gtfs_topology_v2 import load_feed


class ToeiGtfsRealtimeAuditTest(unittest.TestCase):
    def setUp(self):
        self.repo = load_feed(feed())
        self.message = gtfs_realtime_pb2.FeedMessage()
        self.message.header.gtfs_realtime_version = "2.0"
        self.message.header.timestamp = int(dt.datetime(
            2026, 12, 29, 15, 31, tzinfo=dt.timezone.utc).timestamp())

    def add(self, entity_id, *, trip="T1", route="191", date="20261229",
            sequence=4, stop="2589-03", status=2):
        entity = self.message.entity.add()
        entity.id = entity_id
        v = entity.vehicle
        v.trip.trip_id = trip
        if route is not None:
            v.trip.route_id = route
        if date is not None:
            v.trip.start_date = date
        v.vehicle.id = entity_id
        v.timestamp = self.message.header.timestamp - 12
        v.position.latitude = 35.645
        v.position.longitude = 139.782
        if sequence is not None:
            v.current_stop_sequence = sequence
        if stop is not None:
            v.stop_id = stop
        if status is not None:
            v.current_status = status
        return entity

    def audit(self):
        return audit_vehicle_positions(self.message.SerializeToString(), self.repo)

    def test_independent_conflicts_and_strict_parser_count(self):
        self.add("actual")
        self.add("sequence-zero", trip="T2", route="0191", sequence=0, stop="2589-03")
        self.add("missing-date", date=None)
        self.add("multiple-issues", route=None, date="20261228", sequence=8, status=None)
        self.add("bad-trip", trip="unknown")
        self.add("no-sequence", sequence=None, stop=None)
        self.message.entity.add().id = "non-vehicle"
        result = self.audit()
        self.assertEqual(result["vehicle_entities"], 6)
        self.assertEqual(result["non_vehicle_entities"], 1)
        self.assertEqual(result["field_present"]["trip.start_date"], 5)
        self.assertEqual(result["field_present"]["vehicle.current_stop_sequence"], 5)
        self.assertEqual(result["strict_accepted"], 2)
        self.assertEqual(result["strict_rejected"], 4)
        self.assertEqual(result["strict_reasons"], {
            "missing_service_date": 1, "static_route_mismatch": 1,
            "unknown_static_sequence": 1, "unknown_static_trip": 1})
        self.assertEqual(result["known_trip_independent_conflicts"]["inactive_service_date"], 1)
        self.assertEqual(result["known_trip_independent_conflicts"]["unknown_static_sequence"], 2)
        self.assertEqual(result["header_minus_vehicle_timestamp_seconds"], {"min": 12, "max": 12})
        self.assertEqual(result["missing_date_nearby_calendar_active_day_counts_diagnostic_only"], {"1": 1})
        self.assertTrue(result["no_inferred_dates"])
        self.assertNotIn("actual", repr(result))
        self.assertNotIn("multiple-issues", repr(result))

    def test_empty_feed_is_not_positive_validation(self):
        result = self.audit()
        self.assertEqual(result["vehicle_entities"], 0)
        self.assertEqual(result["strict_accepted"], 0)
        self.assertEqual(result["strict_reasons"], {})
        self.assertIsNone(result["vehicle_timestamp_range"])

    def test_duplicate_id_observation_is_reported(self):
        self.add("same")
        self.add("same")
        result = self.audit()
        self.assertEqual(result["duplicate_entity_ids"], 1)
        self.assertEqual(result["duplicate_vehicle_ids"], 1)
        self.assertEqual(result["duplicate_trip_date_instances"], 1)

    def test_corrupt_and_missing_header_fail_fast(self):
        with self.assertRaises(Exception):
            audit_vehicle_positions(b"\x80", self.repo)
        self.message.Clear()
        with self.assertRaisesRegex(ValueError, "Uninitialized"):
            audit_vehicle_positions(self.message.SerializePartialToString(), self.repo)
        self.message.header.gtfs_realtime_version = "2.0"
        with self.assertRaisesRegex(ValueError, "required header/timestamp"):
            self.audit()
