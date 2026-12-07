import hashlib
import io
import json
import threading
import unittest
import zipfile
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import Mock, patch
from urllib.parse import parse_qs

import boto3
from botocore.config import Config

from gtfs_observability import (
    LATEST_RESULT, record_outcome, reviewed_adult_fare, trip_counts, verify_current_release,
)
from production_health_probe import JST, ProbeFailure, check_readiness, fetch_json, verify_published_routes
from production_monitor import notify_gtfs_alarm, probe_api
from tests.test_gtfs_refresh_compiled import STATE_KEY, _FakeS3, _store


SOURCE = "a" * 64
CANDIDATE = "b" * 64
NOW = datetime(2026, 12, 14, 4, 0, tzinfo=JST)


class _HttpScenario(BaseHTTPRequestHandler):
    def do_GET(self):
        mode = self.server.case
        if mode == "timeout":
            self.server.release.wait(0.4)
            return
        if mode in (500, 502, 503):
            self.send_response(mode)
        elif mode == "redirect":
            self.send_response(302)
            self.send_header("Location", "/target")
        else:
            self.send_response(200)
        self.end_headers()
        body = {"ok": True, "status": "ready", "gtfs_sha256": SOURCE}
        if mode == 503:
            body = {"ok": False, "status": "failed"}
        if mode == "bad_state":
            body["status"] = "starting"
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass

    def do_POST(self):
        payload = self.rfile.read(int(self.headers["content-length"])).decode()
        self.server.inbox.append(parse_qs(payload))
        self.send_response(200)
        self.send_header("Content-Type", "text/xml")
        self.end_headers()
        self.wfile.write(b"<PublishResponse xmlns='http://sns.amazonaws.com/doc/2010-03-31/'>"
                         b"<PublishResult><MessageId>local-delivery</MessageId></PublishResult>"
                         b"</PublishResponse>")


class PublicProbeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _HttpScenario)
        cls.server.release = threading.Event()
        cls.server.inbox = []
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.release.set()
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def test_probe_reports_http_failures_without_following_redirects(self):
        cloudwatch = Mock()
        for case, status in ((500, 500), (502, 502), (503, 503), ("redirect", 302), ("bad_state", 200), ("ok", 200)):
            with self.subTest(case=case):
                self.server.case = case
                result = probe_api(cloudwatch, self.url, None)
                self.assertEqual(result["http_status"], status)
                self.assertEqual(result["ok"], case == "ok")
                if case == 503:
                    self.assertEqual(result["loading_status"], "failed")
        values = [call.kwargs["MetricData"][0]["Value"] for call in cloudwatch.put_metric_data.call_args_list]
        self.assertEqual(values, [1, 1, 1, 1, 1, 0])

    def test_timeout_and_wrong_release_hash_are_explicit_failures(self):
        self.server.case = "timeout"
        with self.assertRaises(ProbeFailure) as caught:
            fetch_json(self.url, "/healthz", 0.05)
        self.assertEqual(caught.exception.details["reason"], "timeout")
        self.server.case = "ok"
        with self.assertRaisesRegex(ProbeFailure, "readiness_contract_or_version"):
            check_readiness(self.url, expected_sha256=CANDIDATE)

    def test_metric_publish_failure_surfaces_and_has_no_success_result(self):
        self.server.case = "ok"
        client = Mock()
        client.put_metric_data.side_effect = OSError("metric unavailable")
        with self.assertRaisesRegex(OSError, "metric unavailable"):
            probe_api(client, self.url, None)

    def test_gtfs_alarm_and_recovery_deliver_via_sns_client_to_a_local_receiver(self):
        sns = boto3.client(
            "sns", region_name="us-west-2", endpoint_url=self.url,
            aws_access_key_id="local-test", aws_secret_access_key="local-test",
            config=Config(proxies={}, retries={"total_max_attempts": 1}),
        )
        s3 = _FakeS3()
        s3.objects[STATE_KEY] = json.dumps({"sha256": SOURCE}).encode()
        alarm = "test-gtfs-update-failure"
        for state, previous, status in (("ALARM", "OK", "rejected"), ("OK", "ALARM", "success")):
            record_outcome(_store(s3), status, active_sha256=SOURCE, candidate_sha256=CANDIDATE,
                           reason="topology", now=NOW)
            result = notify_gtfs_alarm(
                sns, s3, {"detail": {"alarmName": alarm, "previousState": {"value": previous},
                                     "state": {"value": state, "timestamp": NOW.isoformat()}}},
                bucket="bucket", state_key=STATE_KEY, topic="arn:aws:sns:us-west-2:000000000000:test",
                functions={alarm: "refresh"}, runbook="https://example.test", region="us-west-2",
            )
            self.assertEqual(result["sns_message_id"], "local-delivery")
        alert, recovery = self.server.inbox[-2:]
        self.assertEqual(alert["Action"], ["Publish"])
        self.assertIn(CANDIDATE, alert["Message"][0])
        self.assertIn("障害", alert["Subject"][0])
        self.assertIn("復旧", recovery["Subject"][0])


class GtfsObservationTest(unittest.TestCase):
    def setUp(self):
        self.s3 = _FakeS3()
        self.store = _store(self.s3)
        self.s3.objects[STATE_KEY] = json.dumps({"sha256": SOURCE}).encode()

    def test_expected_route_header_duration_and_fare_are_validated(self):
        def replies(_url, path, _timeout, payload=None):
            if path == "/healthz":
                body = {"ok": True, "status": "ready", "gtfs_sha256": SOURCE}
            elif path == "/warmup":
                body = {"city": "tokyo", "status": "ready", "gtfs_sha256": SOURCE}
            elif path == "/route":
                self.assertEqual(payload["target_date_str"], "2026-12-14")
                body = {"candidates": [{"total_time": 35, "steps": [
                    {"kind": "bus", "route_id": "070", "trip_id": "t"}
                ]}]}
                return body, {"X-ToeiGo-GTFS-SHA256": version}, 1.0
            else:
                self.assertEqual(path, "/fare/apply")
                body = {"candidates": [{"fare": {"policyId": "tokyo_toei_transport_pass",
                                                 "status": "available", "effectiveFareYen": fare}}]}
            return body, {}, 0.3

        version, fare = SOURCE, 0
        with patch("production_health_probe.fetch_json", side_effect=replies):
            self.assertEqual(verify_published_routes("http://test", SOURCE, now=NOW)["duration_minutes"], 35)
            version = CANDIDATE
            with self.assertRaisesRegex(ProbeFailure, "route_version_mismatch"):
                verify_published_routes("http://test", SOURCE, now=NOW)
            version, fare = SOURCE, 100
            with self.assertRaisesRegex(ProbeFailure, "unexpected_pass_fare"):
                verify_published_routes("http://test", SOURCE, now=NOW)

    def test_service_uses_trip_counts_and_removal_overrides(self):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as archive:
            archive.writestr("trips.txt", "trip_id,service_id\n1,A\n2,B\n3,A\n")
            archive.writestr(
                "calendar.txt", "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
                "A,1,1,1,1,1,1,1,20261214,20261215\n",
            )
            archive.writestr("calendar_dates.txt", "service_id,date,exception_type\nA,20261215,2\nB,20261216,1\n")
            archive.writestr("fare_rules.txt", "fare_id,route_id,origin_id,destination_id,contains_id\nfee,070,,,\n")
            archive.writestr("fare_attributes.txt", "fare_id,price,currency_type\nfee,210,JPY\n")
        with zipfile.ZipFile(payload) as archive:
            counts = trip_counts(archive, date(2026, 12, 14), 4)
            self.assertEqual(list(counts.values()), [2, 0, 1, 0])
            self.assertEqual(reviewed_adult_fare(archive), 210)

    def test_rejected_retries_share_one_week_and_recovery_notification_is_explicit(self):
        def record(status, day):
            record_outcome(self.store, status, active_sha256=SOURCE, candidate_sha256=CANDIDATE,
                           reason="topology", now=datetime(2026, 12, day, 4, 0, tzinfo=JST))
            return json.loads(self.s3.objects[LATEST_RESULT])

        self.assertEqual(record("rejected", 7)["consecutive_rejections"], 1)
        self.assertEqual(record("rejected", 7)["consecutive_rejections"], 1)
        self.assertEqual(record("rejected", 14)["consecutive_rejections"], 2)
        sns = Mock()
        sns.publish.return_value = {"MessageId": "local-inbox"}
        alarm = "test-gtfs-update-failure"

        def notify(state, previous, stamp):
            return notify_gtfs_alarm(
                sns, self.s3, {"detail": {"alarmName": alarm, "previousState": {"value": previous},
                                           "state": {"value": state, "timestamp": stamp}}},
                bucket="bucket", state_key=STATE_KEY, topic="local-topic",
                functions={alarm: "refresh"}, runbook="https://example.test/runbook", region="us-west-2",
            )

        self.assertTrue(notify("ALARM", "OK", NOW.isoformat())["notified"])
        self.assertIn(SOURCE, sns.publish.call_args.kwargs["Message"])
        self.assertIn(CANDIDATE, sns.publish.call_args.kwargs["Message"])
        self.assertIn("2026-12-14T04:00:00+09:00", sns.publish.call_args.kwargs["Message"])
        self.assertEqual(record("success", 21)["consecutive_rejections"], 0)
        stamp = datetime(2026, 12, 21, 4, 0, tzinfo=JST).isoformat()
        self.assertTrue(notify("OK", "ALARM", stamp)["notified"])
        self.assertIn("復旧", sns.publish.call_args.kwargs["Subject"])
        self.assertFalse(notify("OK", "INSUFFICIENT_DATA", stamp)["notified"])
        self.assertEqual(sns.publish.call_count, 2)

    def test_failed_post_publication_check_does_not_create_receipt_or_change_pin(self):
        published = json.dumps({"sha256": CANDIDATE}).encode()
        self.s3.objects[STATE_KEY] = published
        receipt = f"gtfs/toei/monitoring/verified/{hashlib.sha256(published).hexdigest()}-210.json"

        def verify():
            return verify_current_release(
                self.store, "http://test", expected_sha256=CANDIDATE, expected_adult_fare=210, now=NOW,
            )

        with patch("gtfs_observability.verify_published_routes",
                   side_effect=[ProbeFailure("/healthz", "timeout"), {"route_id": "070"}]) as probe, patch(
            "gtfs_observability.inspect_feed", return_value=210,
        ):
            with self.assertRaisesRegex(ProbeFailure, "timeout"):
                verify()
            self.assertEqual(self.s3.objects[STATE_KEY], published)
            self.assertNotIn(receipt, self.s3.objects)
            self.assertEqual(verify()["gtfs_sha256"], CANDIDATE)
            self.assertEqual(verify()["gtfs_sha256"], CANDIDATE)
        self.assertEqual(probe.call_count, 2)
