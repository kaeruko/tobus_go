import hashlib
import io
import json
import os
import pickle
import tempfile
import unittest
import zipfile
from datetime import datetime, timezone
from unittest.mock import patch

from gtfs_refresh import DownloadResult, GtfsRefreshError, S3GtfsStore
from gtfs_refresh_compiled import refresh_gtfs_with_compiled_state
from gtfs_state import CompiledGtfsStateError
from tests.test_tokyo_static_compatibility import _graph, _manager
from tokyo_static_compatibility import TokyoStaticCompatibilityError


SOURCE_URL = "https://example.test/ToeiBus-GTFS.zip"
STATE_KEY = "gtfs/toei/state.json"
VERSION_PREFIX = "gtfs/toei/versions"


class _NotFound(Exception):
    def __init__(self):
        self.response = {"Error": {"Code": "404"}}
        super().__init__("not found")


class _PreconditionFailed(Exception):
    response = {"Error": {"Code": "PreconditionFailed"}}


class _FakeS3:
    def __init__(self):
        self.objects = {}
        self.metadata = {}
        self.put_order = []

    @staticmethod
    def _bytes(body):
        if isinstance(body, bytes):
            return body
        return body.read()

    def get_object(self, Bucket, Key):
        if Key not in self.objects:
            raise _NotFound()
        return {**self.head_object(Bucket, Key), "Body": io.BytesIO(self.objects[Key])}

    def head_object(self, Bucket, Key, IfMatch=None):
        if Key not in self.objects:
            raise _NotFound()
        etag = hashlib.md5(self.objects[Key], usedforsecurity=False).hexdigest()
        if IfMatch is not None and IfMatch != etag:
            raise _PreconditionFailed()
        return {"Metadata": dict(self.metadata.get(Key, {})), "ETag": etag}

    def list_objects_v2(self, Bucket, Prefix, MaxKeys):
        keys = sorted(key for key in self.objects if key.startswith(Prefix))[:MaxKeys]
        return {"Contents": [{"Key": key} for key in keys]}

    def put_object(self, Bucket, Key, Body, **kwargs):
        if kwargs.get("IfNoneMatch") == "*" and Key in self.objects:
            raise _PreconditionFailed()
        if kwargs.get("IfMatch") is not None:
            self.head_object(Bucket, Key, IfMatch=kwargs["IfMatch"])
        self.objects[Key] = self._bytes(Body)
        self.metadata[Key] = dict(kwargs.get("Metadata", {}))
        self.put_order.append(Key)
        return {}

    def download_file(self, bucket, key, destination):
        if key not in self.objects:
            raise _NotFound()
        with open(destination, "wb") as file:
            file.write(self.objects[key])


class _FakeDownloader:
    def __init__(self, payload=b"", status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.calls = 0
        self.headers = None

    def download(self, url, headers, destination):
        self.calls += 1
        self.headers = dict(headers)
        if self.status_code == 304:
            return DownloadResult(status_code=304)
        with open(destination, "wb") as file:
            file.write(self.payload)
        return DownloadResult(
            status_code=self.status_code,
            etag='"etag"',
            last_modified="Tue, 01 Sep 2026 00:00:00 GMT",
            sha256=hashlib.sha256(self.payload).hexdigest(),
            size=len(self.payload),
        )


def _gtfs_zip(*, arrival="10:20:00", destination="0002-01"):
    files = {
        "agency.txt": (
            "agency_id,agency_name,agency_url,agency_timezone\n"
            "toei,Toei,https://example.test,Asia/Tokyo\n"
        ),
        "routes.txt": (
            "route_id,route_short_name,route_type\n"
            "R1,RouteA,3\n"
        ),
        "trips.txt": (
            "route_id,service_id,trip_id\n"
            "R1,S1,T1\n"
        ),
        "stop_times.txt": (
            "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
            "T1,10:00:00,10:00:00,0001-01,1\n"
            f"T1,{arrival},{arrival},{destination},2\n"
        ),
        "stops.txt": (
            "stop_id,stop_name,stop_lat,stop_lon\n"
            "0001-01,平井七丁目,35.7000,139.8500\n"
            "0002-01,浅草雷門,35.7100,139.8600\n"
            "0003-01,浅草寿町,35.7110,139.8610\n"
        ),
        "calendar.txt": (
            "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
            "S1,1,1,1,1,1,0,0,20260101,20261231\n"
        ),
        "calendar_dates.txt": (
            "service_id,date,exception_type\n"
            "S1,20260921,1\n"
        ),
    }
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return output.getvalue()


def _store(fake_s3):
    return S3GtfsStore(
        bucket_name="bucket",
        state_key=STATE_KEY,
        version_prefix=VERSION_PREFIX,
        s3_client=fake_s3,
    )


def _raw_state(payload, object_key):
    return {
        "etag": '"old"',
        "last_modified": "Mon, 31 Aug 2026 00:00:00 GMT",
        "sha256": hashlib.sha256(payload).hexdigest(),
        "updated_at": "2026-08-31T00:00:00Z",
        "object_key": object_key,
        "source_url": SOURCE_URL,
    }


class _FakeLambda:
    def __init__(self, variables):
        self.variables = variables
        self.revision = "initial"
        self.writes = []

    def get_function_configuration(self, FunctionName):
        return {
            "State": "Active", "LastUpdateStatus": "Successful", "RevisionId": self.revision,
            "Environment": {"Variables": dict(self.variables)},
        }

    def update_function_configuration(self, **request):
        if request["RevisionId"] != self.revision:
            raise ValueError("revision changed")
        self.writes.append(request)
        self.variables = request["Environment"]["Variables"]
        self.revision = "updated"

    def get_waiter(self, name):
        return self

    def wait(self, **kwargs):
        pass


class CompiledRefreshTest(unittest.TestCase):
    def setUp(self):
        self.s3 = _FakeS3()
        self.old_zip = _gtfs_zip()
        self.old_sha = hashlib.sha256(self.old_zip).hexdigest()
        archive_key = f"{VERSION_PREFIX}/{self.old_sha}.zip"
        self.s3.objects[archive_key] = self.old_zip
        self.state = _raw_state(self.old_zip, archive_key)
        self.state.update(compiled_state_key="old.pkl.gz", compiled_state_schema_version=2,
                          compiled_state_sha256="a" * 64, compiled_state_record_counts={})
        graph = pickle.dumps({"G": _graph(), "TM": _manager()})
        self.graph_key = f"deployments/prebuilt/{hashlib.sha256(graph).hexdigest()}/app_data.pkl"
        self.s3.objects[self.graph_key] = graph
        self.client = _FakeLambda({
            "GTFS_DATA_VERSION": self.old_sha, "S3_BUCKET_NAME": "bucket",
            "S3_PREBUILT_KEY": self.graph_key, "UNRELATED": "preserved",
        })
        self.pin()

    def pin(self):
        self.previous = json.dumps(self.state).encode()
        self.snapshot_key = f"gtfs/toei/manifests/{hashlib.sha256(self.previous).hexdigest()}.json"
        self.s3.objects[STATE_KEY] = self.s3.objects[self.snapshot_key] = self.previous
        self.client.variables["S3_GTFS_STATE_KEY"] = self.snapshot_key

    def refresh(self, downloader):
        return refresh_gtfs_with_compiled_state(
            downloader=downloader, store=_store(self.s3),
            request_url=SOURCE_URL, source_url=SOURCE_URL,
            lambda_client=self.client, api_function_name="api",
            now=datetime(2026, 9, 1, tzinfo=timezone.utc),
        )

    def test_timetable_only_update_passes_real_graph_check_and_switches_both_pins(self):
        payload = _gtfs_zip(arrival="10:25:00")
        result = self.refresh(_FakeDownloader(payload))
        self.assertEqual(result.status, "updated")
        active = json.loads(self.s3.objects[STATE_KEY])
        self.assertEqual(active["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(active["compiled_state_schema_version"], 2)
        self.assertTrue(active["compiled_state_key"].endswith(
            f"/{active['sha256']}/{active['compiled_state_sha256']}.pkl.gz"))
        self.assertEqual(self.client.variables["GTFS_DATA_VERSION"], active["sha256"])
        self.assertEqual(self.client.variables["UNRELATED"], "preserved")
        self.assertEqual(self.s3.objects[self.snapshot_key], self.previous)
        self.assertEqual(self.s3.objects[self.client.variables["S3_GTFS_STATE_KEY"]],
                         self.s3.objects[STATE_KEY])
        self.assertLess(self.s3.put_order.index(active["compiled_state_key"]),
                        self.s3.put_order.index(STATE_KEY))

    def test_graph_mismatch_retains_candidate_and_leaves_both_pins_unchanged(self):
        payload = _gtfs_zip(destination="0003-01")
        candidate_sha = hashlib.sha256(payload).hexdigest()
        with self.assertRaisesRegex(TokyoStaticCompatibilityError, "graph_only=1.*gtfs_only=1"):
            self.refresh(_FakeDownloader(payload))
        self.assertEqual(self.s3.objects[STATE_KEY], self.previous)
        self.assertEqual(self.client.writes, [])
        self.assertIn(f"{VERSION_PREFIX}/{candidate_sha}.zip", self.s3.objects)
        rejected, = [key for key in self.s3.objects if key.startswith("gtfs/toei/rejected/")]
        diagnostic = json.loads(self.s3.objects[rejected])
        self.assertIn(diagnostic["candidate"]["compiled_state_key"], self.s3.objects)
        self.assertEqual(diagnostic["topology"]["gtfs_only"],
                         [["R1", "0001-01", "0003-01"]])

    def test_compilation_failure_does_not_activate(self):
        with patch("gtfs_refresh_compiled.build_compiled_state_from_zip",
                   side_effect=CompiledGtfsStateError("compile failed")):
            with self.assertRaisesRegex(CompiledGtfsStateError, "compile failed"):
                self.refresh(_FakeDownloader(_gtfs_zip(arrival="10:25:00")))
        self.assertEqual(self.s3.objects[STATE_KEY], self.previous)
        self.assertEqual(self.client.writes, [])

    def test_backfill_rechecks_graph_and_retains_schema_one_artifact(self):
        self.state["compiled_state_schema_version"] = 1
        self.s3.objects["old.pkl.gz"] = b"schema-one"
        self.pin()
        result = self.refresh(_FakeDownloader(status_code=500))
        self.assertEqual(result.reason, "compiled_state_backfill")
        self.assertEqual(self.s3.objects["old.pkl.gz"], b"schema-one")
        self.assertEqual(json.loads(self.s3.objects[STATE_KEY])["compiled_state_schema_version"], 2)

    def test_304_leaves_both_pins_unchanged(self):
        self.assertEqual(self.refresh(_FakeDownloader(status_code=304)).reason, "http_304")
        self.assertEqual(self.s3.objects[STATE_KEY], self.previous)
        self.assertEqual(self.client.writes, [])

    def test_configuration_revision_change_aborts_publication(self):
        def changed(*args):
            self.client.revision = "changed"
        with patch("gtfs_refresh_compiled.validate_toei_bus_graph_gtfs", side_effect=changed):
            with self.assertRaisesRegex(GtfsRefreshError, "configuration changed"):
                self.refresh(_FakeDownloader(_gtfs_zip(arrival="10:25:00")))
        self.assertEqual(self.s3.objects[STATE_KEY], self.previous)
        self.assertEqual(self.client.writes, [])

    def test_graph_replacement_aborts_publication(self):
        def changed(*args):
            self.s3.objects[self.graph_key] = b"changed"
        with patch("gtfs_refresh_compiled.validate_toei_bus_graph_gtfs", side_effect=changed):
            with self.assertRaises(_PreconditionFailed):
                self.refresh(_FakeDownloader(_gtfs_zip(arrival="10:25:00")))
        self.assertEqual(self.s3.objects[STATE_KEY], self.previous)
        self.assertEqual(self.client.writes, [])

    def test_mirror_failure_keeps_validated_api_pin_and_blocks_blind_retry(self):
        put = self.s3.put_object

        def fail_mirror(**kwargs):
            if kwargs["Key"] == STATE_KEY:
                raise OSError("mock S3 write failure")
            return put(**kwargs)

        with patch.object(self.s3, "put_object", side_effect=fail_mirror):
            with self.assertRaisesRegex(GtfsRefreshError, "activation incomplete"):
                self.refresh(_FakeDownloader(_gtfs_zip(arrival="10:25:00")))
        self.assertEqual(self.s3.objects[STATE_KEY], self.previous)
        live = json.loads(self.s3.objects[self.client.variables["S3_GTFS_STATE_KEY"]])
        self.assertEqual(live["sha256"], self.client.variables["GTFS_DATA_VERSION"])
        with self.assertRaisesRegex(GtfsRefreshError, "reconcile"):
            self.refresh(_FakeDownloader(status_code=304))
        self.assertEqual(len(self.client.writes), 1)


if __name__ == "__main__":
    unittest.main()
