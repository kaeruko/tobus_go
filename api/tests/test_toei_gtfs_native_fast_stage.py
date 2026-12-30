"""Fast stage must retain full v3 validation and explicit generation separation."""
import copy
import gzip
import hashlib
import json
import pickle
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmarks.verify_toei_gtfs_native_stage import LocalS3
from gtfs_state import (
    CompiledGtfsStateError, load_compiled_state, load_native_compiled_state_buffered,
    repository_state_payload, write_compiled_state,
)
from tests.test_toei_gtfs_input_v3 import SOURCE_SHA, feed, v3
from toei_gtfs_native_stage import (
    FAST_MODE, MODE, FAST_RUNTIME_ARTIFACTS, create_stage_manifest,
    load_native_stage, load_stage_manifest, staging_bucket, store_native_stage,
)
from toei_gtfs_release_manifest import ARTIFACTS, NativeReleaseError, canonical_bytes, create_release_draft


class NativeBufferedStateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for name, content in feed().items():
            (root / name).write_text(content, encoding="utf-8")
        self.repo = v3().load_data(str(root))
        self.path = root / "native.pkl.gz"
        self.artifact = write_compiled_state(self.repo, source_sha256=SOURCE_SHA, output_path=str(self.path))
        self.counts = self.artifact.record_counts

    def load(self, target):
        load_native_compiled_state_buffered(target, str(self.path), expected_source_sha256=SOURCE_SHA,
                                             expected_record_counts=self.counts)

    def test_exact_same_state_and_service_dates(self):
        fast, standard = v3(), v3()
        load_compiled_state(standard, str(self.path), expected_source_sha256=SOURCE_SHA,
                            expected_record_counts=self.counts)
        self.load(fast)
        self.assertEqual(repository_state_payload(fast, SOURCE_SHA),
                         repository_state_payload(standard, SOURCE_SHA))
        for day in ("2026-12-28", "2026-12-29", "2026-12-30"):
            self.assertEqual(fast.get_active_service_ids(day), standard.get_active_service_ids(day))
        self.assertEqual(type(fast.stop_time_boarding), type(standard.stop_time_boarding))

    def test_full_semantic_validation_remains(self):
        original = repository_state_payload(self.repo, SOURCE_SHA)
        for mutate in (
                lambda s: s["payload"]["stop_time_boarding"]["T1"].__setitem__(2, (True, 0)),
                lambda s: s["payload"]["stop_times"]["T1"].__setitem__(2, ("unknown", 1, 1)),
                lambda s: s["input_validation"].__setitem__("used_pole_count", 99)):
            with self.subTest(mutate=mutate):
                state = copy.deepcopy(original)
                mutate(state)
                self.path.write_bytes(gzip.compress(pickle.dumps(state)))
                target = v3()
                with self.assertRaises(CompiledGtfsStateError):
                    self.load(target)
                self.assertFalse(target.is_loaded)
                self.assertEqual(target.trips, {})

    def test_gzip_crc_checked_and_bounded_without_stream_fallback(self):
        original = self.path.read_bytes()
        bad = bytearray(original)
        bad[-8] ^= 1
        self.path.write_bytes(bad)
        with patch("gtfs_state.load_compiled_state") as legacy:
            target = v3()
            with self.assertRaises(CompiledGtfsStateError) as caught:
                self.load(target)
            self.assertIsNotNone(caught.exception.__cause__)
            self.assertFalse(target.is_loaded)
            self.path.write_bytes(original)
            with patch("gtfs_state.NATIVE_BUFFERED_STATE_MAX_BYTES", 10):
                with self.assertRaisesRegex(CompiledGtfsStateError, "exceeds 10"):
                    self.load(target)
            self.assertFalse(target.is_loaded)
            legacy.assert_not_called()

    def test_wrong_manifest_counts_or_source_reject(self):
        for counts, source in (({**self.counts, "trips": 2.0}, SOURCE_SHA),
                               (self.counts, "0" * 64)):
            target = v3()
            with self.assertRaises(CompiledGtfsStateError):
                load_native_compiled_state_buffered(target, str(self.path),
                    expected_source_sha256=source, expected_record_counts=counts)
            self.assertFalse(target.is_loaded)


class NativeFastStageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paths = {}
        for name in ARTIFACTS:
            path = self.root / name
            path.write_bytes(name.encode())
            self.paths[name] = path
        self.draft = create_release_draft(self.paths, record_counts={"trips": 1},
                    builder_revision="a" * 40, builder_code_sha256="b" * 64,
                    blockers=["not_approved"])
        self.stage = create_stage_manifest(self.draft, mode=FAST_MODE)
        self.manifest_path = self.root / "manifest.json"
        self.manifest_path.write_bytes(self.stage.payload())
        self.s3 = LocalS3(self.root / "s3")
        self.bucket = "stage"

    def store(self):
        return store_native_stage(self.s3, self.bucket, self.stage, self.paths, self.manifest_path)

    def test_explicit_schema_and_contract(self):
        payload = self.stage.payload()
        self.assertEqual(load_stage_manifest(payload, self.stage.sha256, expected_mode=FAST_MODE), self.stage)
        with self.assertRaises(NativeReleaseError):
            load_stage_manifest(payload, self.stage.sha256, expected_mode=MODE)
        old = create_stage_manifest(self.draft)
        with self.assertRaises(NativeReleaseError):
            load_stage_manifest(old.payload(), old.sha256, expected_mode=FAST_MODE)
        edited = json.loads(payload)
        edited["runtime_contract"]["semantic_validation"] = "omit"
        bad = canonical_bytes(edited)
        with self.assertRaisesRegex(NativeReleaseError, "runtime contract mismatch"):
            load_stage_manifest(bad, hashlib.sha256(bad).hexdigest(), expected_mode=FAST_MODE)
        self.assertEqual(staging_bucket({"TOEI_GTFS_NATIVE_MODE": FAST_MODE, "S3_BUCKET_NAME": "prod",
                                         "S3_GTFS_NATIVE_STAGING_BUCKET": "stage"}), "stage")

    def test_weekly_stores_all_before_marker_even_in_fast_mode(self):
        self.paths["source_zip"].unlink()
        with self.assertRaises(FileNotFoundError):
            self.store()
        self.assertEqual(self.s3.writes, [])
        self.paths["source_zip"].write_bytes(b"source_zip")
        self.store()
        self.assertEqual(len(self.s3.writes), 8)
        self.assertEqual(self.s3.writes[-1][1], self.stage.pins()["S3_GTFS_STATE_KEY"])

    def test_boot_reads_only_runtime_files_after_weekly_validation(self):
        pins = self.store()
        # Simulates read-role restriction. Archive references are not boot inputs.
        for name in ARTIFACTS - FAST_RUNTIME_ARTIFACTS:
            self.s3.path(self.bucket, self.draft.data["artifacts"][name]["key"]).unlink()
        self.s3.reads.clear()
        with patch("toei_gtfs_native_stage.load_native_compiled_state_buffered",
                   side_effect=RuntimeError("verified-byte sentinel")) as reader, \
                patch("toei_gtfs_native_stage.load_compiled_state") as old_reader:
            with self.assertRaisesRegex(RuntimeError, "verified-byte sentinel"):
                load_native_stage(self.s3, self.bucket, pins, self.root / "boot", mode=FAST_MODE)
            reader.assert_called_once()
            old_reader.assert_not_called()
        self.assertEqual({key for _, key, _ in self.s3.reads},
                         {pins["S3_GTFS_STATE_KEY"]} |
                         {self.draft.data["artifacts"][name]["key"] for name in FAST_RUNTIME_ARTIFACTS})

    def test_each_runtime_artifact_tamper_fails_before_unpickle(self):
        pins = self.store()
        for name in sorted(FAST_RUNTIME_ARTIFACTS):
            ref = self.draft.data["artifacts"][name]
            path = self.s3.path(self.bucket, ref["key"])
            original = path.read_bytes()
            path.write_bytes(b"x" * len(original))
            with self.subTest(name=name), patch("toei_gtfs_native_stage.load_native_compiled_state_buffered") as r:
                with self.assertRaisesRegex(NativeReleaseError, "checksum mismatch"):
                    load_native_stage(self.s3, self.bucket, pins, self.root / ("boot-" + name), mode=FAST_MODE)
                r.assert_not_called()
            path.write_bytes(original)
        path.unlink()
        with patch("toei_gtfs_native_stage.load_native_compiled_state_buffered") as r:
            with self.assertRaises(FileNotFoundError):
                load_native_stage(self.s3, self.bucket, pins, self.root / "missing", mode=FAST_MODE)
            r.assert_not_called()


if __name__ == "__main__":
    unittest.main()
