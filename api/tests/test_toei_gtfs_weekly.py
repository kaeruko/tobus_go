import datetime
import io
import json
import os
import unittest
from unittest.mock import Mock, patch

from tests import test_toei_gtfs_publication as fixture
import toei_gtfs_weekly as weekly
import toei_gtfs_publication as pub
from toei_gtfs_release_manifest import NativeReleaseError, canonical_bytes, create_release_draft


class WeeklyTest(unittest.TestCase):
    def setUp(self):
        f = fixture.PublicationTest()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.f = f
        self.store = f.store
        self.api = f.api
        self.state = self.store.path("dest", pub.STATE)
        f.publish()
        self.old = self.state.read_bytes()
        self.anchor = pub.digest(self.old)
        self.old_env = self.api.env.copy()
        env = dict(S3_BUCKET_NAME="dest", S3_GTFS_NATIVE_STAGING_BUCKET="source",
                   TOEI_WEEKLY_ANCHOR=self.anchor, MONITORING_EXPECTED_BUS_FARE_YEN="210",
                   TOEI_WEEKLY_BUILDER="build", TOEI_WEEKLY_REVIEWER="review",
                   TOEI_WEEKLY_PUBLISHER="publish", TOEI_WEEKLY_ALERT_TOPIC="local")
        self.enterContext(patch.dict(os.environ, env))
        self.sns = Mock()
        self.enterContext(patch("boto3.client", side_effect=lambda name, **kw:
                                {"s3": self.store, "lambda": self, "sns": self.sns}[name]))
        self.validate = self.enterContext(patch.object(weekly, "validate_candidate"))
        self.candidate()
        self.store.writes.clear()

    def candidate(self, revision="a"):
        paths = {key: self.store.root.parent / key for key in fixture.ARTIFACTS}
        paths["source_zip"].write_bytes(b"weekly")
        draft = create_release_draft(paths, record_counts={"trips": 2}, builder_revision=revision * 40,
                                     builder_code_sha256="b" * 64, blockers=fixture.BLOCKERS)
        self.stage = fixture.create_stage_manifest(draft)
        self.store.write("source", fixture.PREFIX + self.stage.sha256 + ".json", self.stage.payload())

    def review(self):
        return weekly.review_handler(dict(previous_sha256=self.anchor, stage_sha256=self.stage.sha256),
                                     None)["weekly_sha256"]

    def publish(self, sha, probe=fixture.healthy):
        def materialize(s3, bucket, stage, directory):
            for name in fixture.ARTIFACTS:
                (directory / name).write_bytes(b"weekly" if name == "source_zip" else name.encode())
        with patch.object(pub, "_load_verified_assets", side_effect=materialize):
            return pub.publish(s3=self.store, client=self.api, bucket="dest", stage_bucket="source",
                               function="offline-test", approval_sha256=sha, weekly_anchor=self.anchor,
                               probe=probe, first_day=datetime.date(2026, 12, 30), adult_fare=210)

    def invoke(self, FunctionName, InvocationType, Payload):
        self.assertEqual(InvocationType, "RequestResponse")
        event = json.loads(Payload)
        if FunctionName == "build":
            result = dict(status="staged_only", production_publication=False, manifest_sha256=self.stage.sha256)
        elif FunctionName == "review":
            result = weekly.review_handler(event, None)
        else:
            self.assertEqual(FunctionName, "publish")
            result = dict(status=self.publish(event["weekly_sha256"]), approval_sha256=event["weekly_sha256"])
        return dict(StatusCode=200, Payload=io.BytesIO(canonical_bytes(result)))

    def run_schedule(self):
        return weekly.lambda_handler({"source": "eventbridge-scheduler"}, None)

    def test_scheduler_and_duplicate(self):
        self.assertEqual(self.run_schedule()["status"], "published")
        version = self.api.revision
        self.assertEqual(self.run_schedule()["status"], "unchanged")
        self.assertEqual(version, self.api.revision)
        self.assertEqual(self.store.writes.count(("dest", pub.STATE)), 1)
        self.sns.publish.assert_not_called()

    def test_machine_receipt_cannot_migrate(self):
        sha = self.review()
        self.api = fixture.baseline(self.store, self.f.previous)
        with self.assertRaisesRegex(NativeReleaseError, "Manual migration"):
            self.publish(sha)
        with self.assertRaisesRegex(NativeReleaseError, "Manual migration"):
            self.run_schedule()
        self.sns.publish.assert_called_once()
        self.assertEqual(self.state.read_bytes(), self.f.previous)

    def test_validation_failure_alerts_and_stops_before_write(self):
        self.validate.side_effect = NativeReleaseError("bad candidate")
        with self.assertRaisesRegex(NativeReleaseError, "bad candidate"):
            self.run_schedule()
        self.assertEqual(json.loads(self.sns.publish.call_args.kwargs["Message"])["phase"], "review")
        self.assertFalse(self.store.writes)
        self.assertEqual(self.api.env, self.old_env)
        self.assertEqual(self.state.read_bytes(), self.old)

    def test_changed_builder_rejected(self):
        self.candidate("e")
        with self.assertRaisesRegex(NativeReleaseError, "policy"):
            self.run_schedule()
        self.validate.assert_not_called()
        self.assertFalse(self.store.writes)

    def test_snapshot_race(self):
        self.state.write_bytes(b"other writer")
        with self.assertRaisesRegex(NativeReleaseError, "Concurrent"):
            self.review()
        self.assertFalse(self.store.writes)

    def test_anchor_evidence_still_required(self):
        sha = self.review()
        proof = next(self.store.path("dest", "gtfs/toei/production/evidence").glob("*.json"))
        proof.write_bytes(b"{}")
        with self.assertRaisesRegex(NativeReleaseError, "evidence"):
            self.publish(sha)
        self.assertEqual(self.api.env, self.old_env)

    def test_probe_failure_restores_only_our_revision(self):
        with self.assertRaisesRegex(NativeReleaseError, "Reconcile"):
            self.publish(self.review(), lambda pins: {})
        self.assertEqual(self.api.env, self.old_env)
        self.assertEqual(self.state.read_bytes(), self.old)

    def test_failed_probe_does_not_overwrite_concurrent_change(self):
        def interfere(pins):
            self.api.revision = "other"
            return {}
        with self.assertRaisesRegex(NativeReleaseError, "Reconcile"):
            self.publish(self.review(), interfere)
        self.assertEqual(self.api.revision, "other")
        self.assertEqual(self.state.read_bytes(), self.old)

    def test_lambda_failure_alert(self):
        with patch.object(self, "invoke", return_value=dict(StatusCode=200, FunctionError="Unhandled",
                                                           Payload=io.BytesIO(b"{}"))):
            with self.assertRaisesRegex(NativeReleaseError, "BUILDER"):
                self.run_schedule()
        self.sns.publish.assert_called_once()
        self.assertFalse(self.store.writes)

    def test_no_payload_override(self):
        with self.assertRaises(NativeReleaseError):
            weekly.lambda_handler(dict(source="eventbridge-scheduler", approval_sha256=self.f.sha), None)
        self.sns.publish.assert_called_once()
        self.assertFalse(self.store.writes)
