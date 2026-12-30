import asyncio
import hashlib
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI

from app import tokyo_runtime_fast
from app.services.toei_native_stage_realtime import NativeStageRealtimeRefresh
from benchmarks.verify_toei_gtfs_native_stage import LocalS3
from toei_gtfs_native_stage import (
    MODE, PREFIX, create_stage_manifest, load_native_stage, load_stage_manifest,
    staging_bucket, store_native_stage,
)
from toei_gtfs_release_manifest import ARTIFACTS, NativeReleaseError, canonical_bytes, create_release_draft


class NativeStageTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paths = {}
        for name in ARTIFACTS:
            path = self.root / name
            path.write_bytes(name.encode())
            self.paths[name] = path
        self.draft = create_release_draft(self.paths, record_counts={"trips": 1},
                        builder_revision="a" * 40, builder_code_sha256="b" * 64,
                        blockers=["not_approved"])
        self.stage = create_stage_manifest(self.draft)
        self.manifest = self.root / "manifest.json"
        self.manifest.write_bytes(self.stage.payload())
        self.s3 = LocalS3(self.root / "s3")
        self.bucket = "staging"

    def put(self):
        return store_native_stage(self.s3, self.bucket, self.stage, self.paths, self.manifest)

    def test_stage_explicit_and_distinct_buckets(self):
        for env in ({}, {"TOEI_GTFS_NATIVE_MODE": "native"}, {"TOEI_GTFS_NATIVE_MODE": MODE},
                    {"TOEI_GTFS_NATIVE_MODE": MODE, "S3_BUCKET_NAME": "same",
                     "S3_GTFS_NATIVE_STAGING_BUCKET": "same"}):
            with self.subTest(env=env), self.assertRaises(NativeReleaseError):
                staging_bucket(env)
        self.assertEqual(staging_bucket({"TOEI_GTFS_NATIVE_MODE": MODE, "S3_BUCKET_NAME": "prod",
                         "S3_GTFS_NATIVE_STAGING_BUCKET": "stage"}), "stage")

    def test_explicit_policy_pinned_and_old_draft_not_accepted(self):
        raw = self.stage.payload()
        self.assertEqual(load_stage_manifest(raw, self.stage.sha256), self.stage)
        data = json.loads(raw)
        data["observation_policy"] = "explicit-date-v1"
        bad = canonical_bytes(data)
        with self.assertRaisesRegex(NativeReleaseError, "policy mismatch"):
            load_stage_manifest(bad, hashlib.sha256(bad).hexdigest())
        old = canonical_bytes(self.draft.data)
        with self.assertRaises(NativeReleaseError):
            load_stage_manifest(old, self.draft.manifest_sha256)

    def test_immutable_manifest_last_and_exact_reuse(self):
        pins = self.put()
        self.assertEqual(len(self.s3.writes), 8)
        self.assertTrue(self.s3.writes[-1][1].startswith(PREFIX))
        self.assertEqual(pins, self.stage.pins())
        self.assertEqual(self.put(), pins)
        self.assertEqual(len(self.s3.writes), 8)

    def test_corrupt_existing_bytes_abort_without_manifest(self):
        ref = self.draft.data["artifacts"]["compiled_state"]
        path = self.s3.path(self.bucket, ref["key"])
        path.parent.mkdir(parents=True)
        path.write_bytes(b"x" * ref["bytes"])
        with self.assertRaisesRegex(NativeReleaseError, "checksum mismatch"):
            self.put()
        self.assertFalse(self.s3.path(self.bucket, self.stage.pins()["S3_GTFS_STATE_KEY"]).exists())
        self.assertEqual(path.read_bytes(), b"x" * ref["bytes"])

    def test_bad_pins_fail_before_deserialization(self):
        pins = self.put()
        with patch("toei_gtfs_native_stage.load_compiled_state") as load:
            for name in ("S3_PREBUILT_KEY", "GTFS_DATA_VERSION"):
                with self.subTest(name=name), self.assertRaisesRegex(NativeReleaseError, "pins mismatch"):
                    load_native_stage(self.s3, self.bucket, {**pins, name: "wrong"}, self.root / name)
            load.assert_not_called()

    def test_tamper_or_missing_file_stops_before_pickle(self):
        pins = self.put()
        ref = self.draft.data["artifacts"]["editorial_bindings"]
        path = self.s3.path(self.bucket, ref["key"])
        path.write_bytes(b"x" * ref["bytes"])
        with patch("toei_gtfs_native_stage.load_compiled_state") as load:
            with self.assertRaisesRegex(NativeReleaseError, "checksum mismatch"):
                load_native_stage(self.s3, self.bucket, pins, self.root / "tamper")
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                load_native_stage(self.s3, self.bucket, pins, self.root / "missing")
            load.assert_not_called()

    def test_runtime_rejects_unknown_mode_and_never_runs_legacy_downloader(self):
        app = FastAPI()
        app.state.loading_status = "starting-unset"
        with patch.dict(os.environ, {"TOEI_GTFS_NATIVE_MODE": "invalid"}), patch.object(
                tokyo_runtime_fast, "download_compiled_lambda_assets") as legacy:
            with self.assertRaises(NativeReleaseError) as caught:
                asyncio.run(tokyo_runtime_fast.setup_on_startup(app, "lambda"))
            self.assertEqual(app.state.loading_status, "failed")
            self.assertIs(app.state.startup_failure[0], caught.exception)
            with self.assertRaises(NativeReleaseError) as again:
                asyncio.run(tokyo_runtime_fast.setup_on_startup(app, "lambda"))
            self.assertIs(caught.exception, again.exception)
            legacy.assert_not_called()

    def test_native_realtime_never_reuses_stale_rows_after_failure(self):
        manager = SimpleNamespace()
        assets = SimpleNamespace(data={"TM": manager}, repository=object(), stage=self.stage)
        original = ValueError("malformed feed")
        fetch = AsyncMock(side_effect=[b"good", original])
        refresh = NativeStageRealtimeRefresh(assets, fetch_bytes=fetch)
        with patch("app.services.toei_native_stage_realtime.parse_native_vehicle_positions",
                   return_value=[{"trip_id": "trip"}]) as parser:
            async def scenario():
                self.assertTrue(await refresh(manager, 0))
                self.assertEqual(manager.latest_bus_positions[0]["static_manifest_sha256"], self.stage.sha256)
                self.assertFalse(await refresh(manager, 0))
                self.assertEqual(manager.latest_bus_positions, [])
                self.assertEqual(manager.latest_bus_positions_fetched_at, 0)
                self.assertIs(refresh.last_error, original)
            asyncio.run(scenario())
            self.assertEqual(parser.call_count, 1)


if __name__ == "__main__":
    unittest.main()
