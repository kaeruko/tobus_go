import copy
import gzip
import pathlib
import tempfile
import unittest
import zipfile

from gtfs_loader import GtfsRepository, TOEI_GTFS_SCHEMA_VERSION
from gtfs_state import (
    CompiledGtfsStateError, build_compiled_state_from_zip,
    hydrate_repository_state, load_compiled_state, publish_compiled_repository,
    repository_state_payload, sha256_file, write_compiled_state,
)
from toei_gtfs_input import ToeiGtfsInputError


SOURCE_SHA = "1" * 64


def v3():
    return GtfsRepository("toei_bus", schema_version=TOEI_GTFS_SCHEMA_VERSION)


def feed():
    return {
        "stops.txt": (
            "stop_id,stop_name,stop_lat,stop_lon,location_type,parent_station\n"
            "2598,水産仲卸棟,35.645227,139.781963,1,\n"
            "2598-04,水産仲卸棟,35.645069,139.782138,0,2598\n"
            "2589,新豊洲駅前,35.6488,139.7901,1,\n"
            "2589-03,新豊洲駅前,35.648836,139.790092,0,2589\n"
            "2589-e1,入口,35.6488,139.7901,2,2589\n"
            "0001,終点,35.7,139.8,1,\n"
            "0001-01,終点,35.7,139.8,0,0001\n"
        ),
        "routes.txt": (
            "route_id,route_short_name,route_type\n"
            "191,陽１２－２,3\n"
            "0191,陽１２－２,3\n"
        ),
        "trips.txt": (
            "route_id,service_id,trip_id,trip_headsign\n"
            "191,81-301,T1,東陽町駅前\n"
            "0191,regular,T2,終点\n"
        ),
        "stop_times.txt": (
            "trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\n"
            "T1,24:26:00,24:26:00,2589-03,4,1,0\n"
            "T1,24:21:00,24:21:00,2598-04,2,,\n"
            "T1,24:31:00,24:31:00,2598-04,7,0,1\n"
            "T1,24:50:00,24:50:00,0001-01,9,,\n"
            "T2,10:00:00,10:00:00,2589-03,0,,\n"
            "T2,10:10:00,10:10:00,0001-01,1,,\n"
        ),
        "translations.txt": (
            "table_name,field_name,language,translation,record_id,record_sub_id,field_value\n"
            "stops,stop_name,en,Fish Market,2598-04,,\n"
            "stops,stop_name,en,Shin-toyosu,,,新豊洲駅前\n"
            "stops,stop_name,en,Terminal,0001-01,,\n"
        ),
        "calendar.txt": (
            "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
            "regular,1,1,1,1,1,1,1,20261228,20261230\n"
        ),
        "calendar_dates.txt": (
            "service_id,date,exception_type\n"
            "81-301,20261229,1\n"
            "regular,20261228,2\n"
        ),
    }


class ToeiGtfsV3Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.files = feed()

    def write(self):
        for name, content in self.files.items():
            (self.root / name).write_text(content, encoding="utf-8")

    def load(self):
        self.write()
        return v3().load_data(str(self.root))

    def state(self):
        return repository_state_payload(self.load(), SOURCE_SHA)

    def rejected(self, filename, old, new, error):
        self.files[filename] = self.files[filename].replace(old, new, 1)
        self.write()
        repo = v3()
        with self.assertRaisesRegex(ToeiGtfsInputError, error):
            repo.load_data(str(self.root))
        self.assertFalse(repo.is_loaded)
        self.assertEqual(repo.stops, {})
        self.assertEqual(repo.trips, {})
        self.assertIsNone(repo.input_validation)

    def test_full_source_round_trip_and_explicit_version(self):
        source = self.load()
        zpath = self.root / "feed.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
            for path, content in self.files.items():
                zf.writestr(path, content)
        sha = sha256_file(str(zpath))
        compiled = self.root / "v3.pkl.gz"
        artifact = build_compiled_state_from_zip(
            str(zpath), source_sha256=sha, output_path=str(compiled), schema_version=3,
        )
        self.assertEqual(artifact.schema_version, 3)
        new = v3()
        load_compiled_state(new, str(compiled), expected_source_sha256=sha)
        for key in ("stops", "routes", "trips", "stop_times", "stop_time_boarding",
                    "service_calendar", "service_exceptions", "timetable_index",
                    "route_name_to_id", "input_validation"):
            self.assertEqual(getattr(new, key), getattr(source, key), key)
        self.assertEqual(new.stops["2598-04"]["name_en_source"], "record_id")
        self.assertEqual(new.stops["2589-03"]["name_en_source"], "field_value")
        self.assertIsNone(new.stops["2589-e1"]["name_en"])
        self.assertEqual(new.input_validation["location_counts"], {"0": 3, "1": 3, "2": 1})
        self.assertEqual(new.input_validation["parent_to_poles"]["2589"], ("2589-03",))
        self.assertEqual(new.input_validation["used_pole_count"], 3)
        self.assertEqual(new.input_validation["first_service_date"], "20261229")
        self.assertEqual(new.input_validation["last_service_date"], "20261230")
        self.assertEqual(new.get_active_service_ids("2026-12-28"), frozenset())
        self.assertEqual(new.get_active_service_ids("2026-12-29"), {"81-301", "regular"})
        self.assertEqual(new.get_active_service_ids("2026-12-30"), {"regular"})
        self.assertEqual(new.get_trip_stop_ids("T1"), ["2598-04", "2589-03", "2598-04", "0001-01"])
        self.assertEqual(new.get_trip_stop_schedule("T1")[0]["departure_time"], "24:21")
        self.assertEqual(new.get_stop_time_boarding("T1", 4), (1, 0))
        self.assertEqual(new.find_trip_id("191", "2598-04", "24:21"), "T1")
        leg = new.find_next_trip_leg("191", "2598-04", "0001-01", 24*60, {"81-301"})
        self.assertEqual((leg.origin_sequence, leg.destination_sequence), (2, 9))
        self.assertEqual(new.route_name_to_id, {})  # same display code, different routes
        self.assertIn(("0191", "0001-01"), new.timetable_index)
        self.assertIn(("191", "0001-01"), new.timetable_index)
        legacy = GtfsRepository("toei_bus")
        with self.assertRaisesRegex(CompiledGtfsStateError, "schema mismatch"):
            load_compiled_state(legacy, str(compiled), expected_source_sha256=sha)
        self.assertFalse(legacy.is_loaded)

    def test_six_one_day_trips_do_not_need_odpt_poles(self):
        self.files["trips.txt"] = "route_id,service_id,trip_id,trip_headsign\n"
        self.files["stop_times.txt"] = (
            "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
        )
        for number in range(6):
            trip = f"special-{number}"
            self.files["trips.txt"] += f"191,81-301,{trip},終点\n"
            for sequence, (stop, minute) in enumerate(
                    (("2598-04", 21), ("2589-03", 26), ("0001-01", 50)), 1):
                time = f"{7+number:02d}:{minute:02d}:00"
                self.files["stop_times.txt"] += f"{trip},{time},{time},{stop},{sequence}\n"
        repo = self.load()
        for stop in ("2598-04", "2589-03"):
            counts = []
            for day in ("2026-12-28", "2026-12-29", "2026-12-30"):
                active = repo.get_active_service_ids(day)
                counts.append(sum(repo.trips[trip]["service_id"] in active
                                  for _, _, trip in repo.timetable_index[("191", stop)]))
            self.assertEqual(counts, [0, 6, 0])

    def test_v2_is_not_upgraded_implicitly(self):
        self.write()
        old = GtfsRepository("toei_bus").load_data(str(self.root))
        state = repository_state_payload(old, SOURCE_SHA)
        self.assertEqual(state["schema_version"], 2)
        self.assertNotIn("input_validation", state)
        self.assertNotIn("location_type", old.stops["2598-04"])
        self.assertIn("191|2598-04", old.timetable_index)
        new = v3()
        with self.assertRaisesRegex(CompiledGtfsStateError, "schema mismatch"):
            hydrate_repository_state(new, state, expected_source_sha256=SOURCE_SHA)
        with self.assertRaisesRegex(CompiledGtfsStateError, "different GTFS feed/schema"):
            publish_compiled_repository(new, old)
        self.assertFalse(new.is_loaded)
        with self.assertRaisesRegex(ValueError, "only for toei_bus"):
            GtfsRepository("sendai", schema_version=3)

    def test_tuple_index_is_collision_free(self):
        self.files["stops.txt"] += (
            "a|b,甲,35.6,139.8,1,\nb|c,乙,35.6,139.8,0,a|b\n"
            "c,丙,35.6,139.8,0,a|b\n"
        )
        self.files["translations.txt"] += (
            "stops,stop_name,en,B-C,b|c,,\nstops,stop_name,en,C,c,,\n"
        )
        self.files["routes.txt"] += "a,A,3\na|b,AB,3\n"
        self.files["trips.txt"] += "a,regular,T3,X\na|b,regular,T4,Y\n"
        self.files["stop_times.txt"] += (
            "T3,10:00:00,10:00:00,b|c,1,,\nT3,10:10:00,10:10:00,0001-01,2,,\n"
            "T4,10:00:00,10:00:00,c,1,,\nT4,10:10:00,10:10:00,0001-01,2,,\n"
        )
        repo = self.load()
        self.assertEqual(repo.find_trip_id("a", "b|c", "10:00"), "T3")
        self.assertEqual(repo.find_trip_id("a|b", "c", "10:00"), "T4")

    def test_duplicate_stop(self):
        self.rejected("stops.txt", "2589-e1,入口", "2589-03,入口", "duplicate primary key")

    def test_duplicate_route(self):
        self.rejected("routes.txt", "0191,", "191,", "duplicate primary key")

    def test_duplicate_trip(self):
        self.rejected("trips.txt", "regular,T2,", "regular,T1,", "duplicate primary key")

    def test_duplicate_service(self):
        self.files["calendar.txt"] += self.files["calendar.txt"].splitlines()[1] + "\n"
        self.rejected("calendar.txt", "never", "never", "duplicate primary key")

    def test_duplicate_exception(self):
        self.files["calendar_dates.txt"] += "81-301,20261229,2\n"
        self.rejected("calendar_dates.txt", "never", "never", "duplicate primary key")

    def test_duplicate_sequence(self):
        self.rejected("stop_times.txt", "2589-03,4", "2589-03,2", "duplicate primary key")

    def test_empty_id(self):
        self.rejected("routes.txt", "191,陽", ",陽", "invalid ID")

    def test_nan(self):
        self.rejected("stops.txt", "35.645069", "NaN", "invalid coordinate")

    def test_infinite_coordinate(self):
        self.rejected("stops.txt", "139.782138", "inf", "invalid coordinate")

    def test_coordinate_outside_range(self):
        self.rejected("stops.txt", "35.645069", "90.01", "invalid coordinate")

    def test_bad_parent(self):
        self.rejected("stops.txt", "0,2598\n", "0,2589-03\n", "invalid parent_station")

    def test_parent_station_required(self):
        self.rejected("stops.txt", "0,2598\n", "0,\n", "invalid ID")

    def test_invalid_location_type(self):
        self.rejected("stops.txt", "0,2598\n", "4,2598\n", "unsupported location_type")

    def test_invalid_route_type(self):
        self.rejected("routes.txt", "－２,3", "－２,2", "unsupported route_type")

    def test_missing_translation(self):
        self.rejected("translations.txt", "stops,stop_name,en,Fish Market,2598-04,,\n",
                      "", "missing official English translation")

    def test_conflicting_translations(self):
        self.files["translations.txt"] += "stops,stop_name,en,Not the same,,,水産仲卸棟\n"
        self.rejected("translations.txt", "never", "never", "English translations disagree")

    def test_unknown_translation_target(self):
        self.rejected("translations.txt", ",2598-04,,", ",UNKNOWN,,", "unknown English stop translation target")

    def test_unknown_route(self):
        self.rejected("trips.txt", "191,81-301", "999,81-301", "unknown route_id")

    def test_unknown_trip(self):
        self.rejected("stop_times.txt", "T1,", "T999,", "unknown trip_id")

    def test_unknown_stop(self):
        self.rejected("stop_times.txt", "2589-03,4", "UNKNOWN,4", "unknown stop_id")

    def test_non_boarding_location(self):
        self.rejected("stop_times.txt", "2589-03,4", "2589-e1,4", "non-pole stop")

    def test_unknown_service(self):
        self.rejected("trips.txt", "191,81-301", "191,UNKNOWN", "has no active service date")

    def test_invalid_date(self):
        self.rejected("calendar_dates.txt", "20261229", "20260230", "invalid date")

    def test_invalid_weekday(self):
        self.rejected("calendar.txt", "regular,1,1", "regular,2,1", "invalid calendar weekday")

    def test_invalid_exception(self):
        self.rejected("calendar_dates.txt", "20261229,1", "20261229,3", "invalid exception_type")

    def test_remove_unknown_base_service(self):
        self.rejected("calendar_dates.txt", "regular,20261228,2", "unknown,20261228,2",
                      "removal references unknown base service")

    def test_unordered_seconds_are_not_hidden_by_rounding(self):
        self.rejected("stop_times.txt", "24:26:00,24:26:00,2589-03,4",
                      "24:20:59,24:20:59,2589-03,4", "time reverses")

    def test_arrival_after_departure(self):
        self.rejected("stop_times.txt", "24:26:00,24:26:00,2589-03",
                      "24:26:01,24:26:00,2589-03", "arrival after departure")

    def test_invalid_time(self):
        self.rejected("stop_times.txt", "24:26:00", "24:60:00", "invalid service-day time")

    def test_negative_sequence(self):
        self.rejected("stop_times.txt", "2589-03,4", "2589-03,-4", "invalid stop_sequence")

    def test_bad_pickup(self):
        self.rejected("stop_times.txt", "2589-03,4,1,0", "2589-03,4,9,0", "invalid pickup_type")

    def test_trip_without_occurrences(self):
        self.files["trips.txt"] += "191,81-301,T3,終点\n"
        self.rejected("trips.txt", "never", "never", "scope mismatch")

    def test_duplicate_header(self):
        self.rejected("stops.txt", "stop_lat,stop_lon", "stop_lat,stop_lat", "duplicate CSV header")

    def test_truncated_row(self):
        self.rejected("routes.txt", "0191,陽１２－２,3", "0191,陽１２－２", "incorrect column count")

    def test_no_active_dates(self):
        self.files["calendar_dates.txt"] += "regular,20261229,2\nregular,20261230,2\n"
        self.rejected("calendar_dates.txt", "never", "never", "has no active service date")

    def test_tampered_compiled_data_is_rejected_without_mutating_target(self):
        state = self.state()
        mutations = {
            "unknown parent": lambda p: p["stops"]["2598-04"].update(parent_station="UNKNOWN"),
            "missing provenance": lambda p: p["stops"]["2598-04"].pop("name_en_source"),
            "invalid coordinate": lambda p: p["stops"]["2598-04"].update(lat=float("nan")),
            "boarding scope": lambda p: p["stop_time_boarding"]["T1"].pop(4),
            "invalid flags": lambda p: p["stop_time_boarding"]["T1"].update({4: (True, 0)}),
            "wrong departure": lambda p: p["timetable_index"][("191", "2589-03")].__setitem__(0, (0, 4, "T1")),
            "missing index": lambda p: p["timetable_index"].pop(("191", "2589-03")),
            "duplicate entry": lambda p: p["timetable_index"][("191", "2589-03")].append((1466, 4, "T1")),
            "legacy key": lambda p: p["timetable_index"].update({"191|2589-03": [(1466, 4, "T1")]}),
            "unknown service": lambda p: p["trips"]["T1"].update(service_id="UNKNOWN"),
        }
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                damaged = copy.deepcopy(state)
                mutate(damaged["payload"])
                target = v3()
                with self.assertRaisesRegex(CompiledGtfsStateError, "Invalid GTFS v3 payload"):
                    hydrate_repository_state(target, damaged, expected_source_sha256=SOURCE_SHA)
                self.assertFalse(target.is_loaded)
                self.assertEqual(target.stops, {})

    def test_v3_metadata_mismatch(self):
        state = self.state()
        state["input_validation"]["used_pole_count"] = 99
        with self.assertRaisesRegex(CompiledGtfsStateError, "validation metadata mismatch"):
            hydrate_repository_state(v3(), state, expected_source_sha256=SOURCE_SHA)

    def test_diagnostic_metadata_types_are_not_coerced(self):
        state = self.state()
        state["input_validation"]["location_counts"]["2"] = True
        with self.assertRaisesRegex(CompiledGtfsStateError, "validation metadata mismatch"):
            hydrate_repository_state(v3(), state, expected_source_sha256=SOURCE_SHA)
        state = self.state()
        state["record_counts"]["trips"] = 2.0
        with self.assertRaisesRegex(CompiledGtfsStateError, "record count mismatch"):
            hydrate_repository_state(v3(), state, expected_source_sha256=SOURCE_SHA)

    def test_no_stale_service_cache_after_load(self):
        self.write()
        repo = v3()
        self.assertEqual(repo.get_active_service_ids("2026-12-29"), frozenset())
        repo.load_data(str(self.root))
        self.assertEqual(repo.get_active_service_ids("2026-12-29"), {"81-301", "regular"})

    def test_corrupt_bytes(self):
        path = self.root / "corrupt.pkl.gz"
        path.write_bytes(b"not gzip")
        target = v3()
        with self.assertRaisesRegex(CompiledGtfsStateError, "Could not read compiled"):
            load_compiled_state(target, str(path), expected_source_sha256=SOURCE_SHA)
        self.assertFalse(target.is_loaded)

    def test_reproducible_v3_compilation(self):
        repo = self.load()
        a = write_compiled_state(repo, source_sha256=SOURCE_SHA, output_path=str(self.root / "a.gz"))
        b = write_compiled_state(repo, source_sha256=SOURCE_SHA, output_path=str(self.root / "b.gz"))
        self.assertEqual(a.sha256, b.sha256)
        # Verify gzip embeds no changing timestamp or original output filename.
        self.assertEqual(gzip.decompress((self.root / "a.gz").read_bytes()),
                         gzip.decompress((self.root / "b.gz").read_bytes()))


if __name__ == "__main__":
    unittest.main()
