import io
import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmarks.verify_toei_gtfs_native_stage import LocalS3
from toei_gtfs_native_stage import BLOCKERS, PREFIX, create_stage_manifest
from toei_gtfs_release_manifest import ARTIFACTS, NativeReleaseError, canonical_bytes, create_release_draft
import toei_gtfs_publication as pub


class Store(LocalS3):
    def write(self, bucket, key, raw):
        path = self.path(bucket, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def get_object(self, Bucket, Key):
        raw = self.path(Bucket, Key).read_bytes()
        return {"Body": io.BytesIO(raw), "ETag": pub.digest(raw)}

    def head_object(self, Bucket, Key, IfMatch):
        if self.get_object(Bucket, Key)["ETag"] != IfMatch:
            raise RuntimeError("precondition failed")

    def put_object(self, **kw):
        if kw["Key"] != pub.STATE:
            return super().put_object(**kw)
        self.head_object(kw["Bucket"], kw["Key"], kw["IfMatch"])
        self.write(kw["Bucket"], kw["Key"], kw["Body"])
        self.writes.append((kw["Bucket"], kw["Key"]))


class Api:
    revision = "before"
    modified = "previous"
    code = "b" * 64
    arn = "arn:aws:lambda:us-west-2:000000000000:function:offline-test"

    def __init__(self, env):
        self.env = env

    def get_function_configuration(self, FunctionName):
        return dict(State="Active", LastUpdateStatus="Successful", PackageType="Image",
                    FunctionArn=self.arn, CodeSha256=self.code, RevisionId=self.revision,
                    LastModified=self.modified,
                    Environment={"Variables": self.env})

    def update_function_configuration(self, FunctionName, RevisionId, Environment):
        if RevisionId != self.revision:
            raise RuntimeError("stale revision")
        self.env = Environment["Variables"]
        self.revision += "-updating"
        self.modified = "accepted"
        return dict(self.get_function_configuration(FunctionName), LastUpdateStatus="InProgress")

    def get_waiter(self, name):
        import botocore.session
        from botocore import xform_name
        model = botocore.session.get_session().get_waiter_model("lambda")
        selected, = [key for key in model.waiter_names if xform_name(key) == name]
        if model.get_waiter(selected).operation != "GetFunctionConfiguration":
            raise AssertionError("The publisher cannot read Lambda deployment packages")
        return self

    def wait(self, FunctionName):
        self.revision += "-complete"


def offline_review(store, stage, previous, passed=True):
    # Synthetic records exist only inside the local fake.
    if not isinstance(store, Store):
        raise TypeError("local fixture only")
    evidence = {}
    for label in BLOCKERS:
        raw = canonical_bytes(dict(stage_sha256=stage.sha256, check=label, passed=passed))
        evidence[label] = pub.digest(raw)
        store.write("dest", "gtfs/toei/production/evidence/" + pub.digest(raw) + ".json", raw)
    receipt = canonical_bytes(dict(stage_sha256=stage.sha256, decision="approved", bucket="dest",
                                   function_arn=Api.arn, previous_sha256=pub.digest(previous),
                                   api_code_sha256=Api.code, evidence=evidence))
    store.write("dest", pub.APPROVALS + pub.digest(receipt) + ".json", receipt)
    return pub.digest(receipt)


def baseline(store, previous):
    state = json.loads(previous)
    snapshot = "gtfs/toei/manifests/" + pub.digest(previous) + ".json"
    store.write("dest", snapshot, previous)
    store.write("dest", pub.STATE, previous)
    return Api(dict(S3_BUCKET_NAME="dest", GTFS_DATA_VERSION=state["sha256"], S3_GTFS_STATE_KEY=snapshot,
                    S3_PREBUILT_KEY="deployments/prebuilt/" + state["bus_topology"]["base_graph_sha256"]
                    + "/app_data.pkl", unrelated="unchanged"))


def healthy(pins):
    return dict(status="ready", ok=True, gtfs_sha256=pins["GTFS_DATA_VERSION"],
                gtfs_release_sha256=Path(pins["S3_GTFS_STATE_KEY"]).stem)


class PublicationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.store = Store(root / "s3")
        self.previous = canonical_bytes(dict(compiled_state_schema_version=2, sha256="c" * 64,
            bus_topology=dict(schema="toei-gtfs-topology/v1", base_graph_sha256="d" * 64)))
        self.api = baseline(self.store, self.previous)
        paths = {}
        for name in ARTIFACTS:
            paths[name] = root / name
            paths[name].write_bytes(name.encode())
        self.stage = create_stage_manifest(create_release_draft(paths, record_counts={"trips": 1},
            builder_revision="a" * 40, builder_code_sha256="b" * 64, blockers=BLOCKERS))
        self.store.write("source", PREFIX + self.stage.sha256 + ".json", self.stage.payload())
        self.sha = offline_review(self.store, self.stage, self.previous)

        def materialize(s3, bucket, stage, directory):
            for name in ARTIFACTS:
                (directory / name).write_bytes(name.encode())

        fake = patch.object(pub, "_load_verified_assets", side_effect=materialize)
        fake.start()
        self.addCleanup(fake.stop)
        service = patch.object(pub, "verify_service")
        self.service = service.start()
        self.addCleanup(service.stop)

    def publish(self, probe=healthy):
        return pub.publish(s3=self.store, client=self.api, bucket="dest", stage_bucket="source",
                           function="offline-test", approval_sha256=self.sha, probe=probe,
                           first_day=datetime.date(2026, 12, 30), adult_fare=210)

    def test_service_check_failure_is_before_put(self):
        self.service.side_effect = NativeReleaseError("GTFS service gap")
        with self.assertRaisesRegex(NativeReleaseError, "service gap"):
            self.publish()
        self.assertFalse(self.store.writes)

    def test_corrupt_evidence_stops_boot(self):
        self.publish()
        evidence = next(self.store.path("dest", "gtfs/toei/production/evidence").glob("*.json"))
        evidence.write_bytes(b"{}")
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(NativeReleaseError, "evidence"):
            pub.load_production(self.store, self.api.env, tmp)

    def test_handler_rejects_unscoped_request(self):
        with patch("boto3.client") as client, self.assertRaises(NativeReleaseError):
            pub.lambda_handler({}, None)
        client.assert_not_called()

    def test_order_and_idempotence(self):
        self.assertEqual(self.publish(), "published")
        self.assertEqual(self.api.revision, "before-updating-complete")
        self.assertEqual(len(self.store.writes), 9)
        self.assertEqual(self.store.writes[-1][1], pub.STATE)
        self.assertEqual(self.store.writes[-2][1], self.api.env["S3_GTFS_STATE_KEY"])
        self.assertEqual(self.api.env["unrelated"], "unchanged")
        self.assertEqual(self.publish(), "unchanged")
        self.assertEqual(len(self.store.writes), 9)

    def test_missing_approval(self):
        self.sha = "0" * 64
        with self.assertRaises(FileNotFoundError):
            self.publish()
        self.assertFalse(self.store.writes)

    def test_other_update_during_wait_aborts_before_state(self):
        def other_write(FunctionName):
            self.api.revision = "competing"
            self.api.modified = "other"
        self.api.wait = other_write
        with self.assertRaisesRegex(NativeReleaseError, "Reconcile"):
            self.publish()
        self.assertEqual(self.store.path("dest", pub.STATE).read_bytes(), self.previous)

    def test_negative_review(self):
        self.sha = offline_review(self.store, self.stage, self.previous, False)
        with self.assertRaisesRegex(NativeReleaseError, "positive review"):
            self.publish()
        self.assertFalse(self.store.writes)

    def test_stale_approval(self):
        self.sha = offline_review(self.store, self.stage, b"other")
        with self.assertRaisesRegex(NativeReleaseError, "Stale"):
            self.publish()
        self.assertFalse(self.store.writes)

    def test_api_changed(self):
        self.api.code = "c" * 64
        with self.assertRaisesRegex(NativeReleaseError, "deployment"):
            self.publish()
        self.assertFalse(self.store.writes)

    def test_wrong_active_pin(self):
        self.api.env["GTFS_DATA_VERSION"] = "d" * 64
        with self.assertRaisesRegex(NativeReleaseError, "diverged"):
            self.publish()
        self.assertFalse(self.store.writes)

    def test_interrupted_probe_never_retries(self):
        with self.assertRaisesRegex(NativeReleaseError, "Reconcile"):
            self.publish(lambda pins: dict(healthy(pins), gtfs_release_sha256="0" * 64))
        self.assertEqual(self.store.path("dest", pub.STATE).read_bytes(), self.previous)
        with self.assertRaises(NativeReleaseError):
            self.publish()

    def test_revision_changes_before_activation(self):
        original = self.store.head_object
        def concurrent(*args, **kwargs):
            self.api.revision = "concurrent"
            return original(*args, **kwargs)
        self.store.head_object = concurrent
        with self.assertRaisesRegex(NativeReleaseError, "Reconcile"):
            self.publish()
        self.assertEqual(self.api.revision, "concurrent")
        self.assertEqual(self.store.path("dest", pub.STATE).read_bytes(), self.previous)

    def test_etag_conflict_after_probe(self):
        def concurrent(pins):
            self.store.write("dest", pub.STATE, b"other writer")
            return healthy(pins)
        with self.assertRaisesRegex(NativeReleaseError, "Reconcile"):
            self.publish(concurrent)
        self.assertEqual(self.store.path("dest", pub.STATE).read_bytes(), b"other writer")

    def test_runtime_rejects_stage(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(NativeReleaseError, "production manifest"):
            pub.load_production(self.store, dict(self.stage.pins(), S3_BUCKET_NAME="source",
                                                 TOEI_GTFS_NATIVE_MODE=pub.PRODUCTION_MODE), tmp)
