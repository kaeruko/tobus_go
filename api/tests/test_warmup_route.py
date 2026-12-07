import json
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from mangum.exceptions import LifespanFailure

from app.app_factory import create_app
from tests.test_display_walk_lambda import event
import server


class WarmupRouteTest(unittest.TestCase):
    def test_public_readiness_reports_status_and_only_validated_source(self):
        with patch.dict(os.environ, {"APP_CITY": "tokyo"}, clear=False):
            app = create_app("lambda")

        client = TestClient(app)
        app.state.gtfs_source_sha256 = "e" * 64
        for status in ("starting", "failed", "ready"):
            app.state.loading_status = status
            expected = "starting" if status == "ready" else status
            health = client.get("/healthz")
            warmup = client.get("/warmup")
            self.assertEqual(health.status_code, 503)
            self.assertEqual(health.json(), {"ok": False, "status": expected})
            self.assertEqual(warmup.status_code, 503)
            self.assertEqual(warmup.json(), {"status": expected, "city": "tokyo"})
        app.state.validated_gtfs_sha256 = "a" * 64
        health = client.get("/healthz")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.headers["cache-control"], "no-store")
        self.assertEqual(health.json(), {"ok": True, "status": "ready", "gtfs_sha256": "a" * 64})
        self.assertEqual(client.get("/warmup").json(),
                         {"status": "ready", "city": "tokyo", "gtfs_sha256": "a" * 64})

    def test_lambda_lifespan_failure_returns_safe_readiness_only(self):
        original = LifespanFailure("sensitive stack trace and private path")
        with patch.object(server, "_transit_handler", side_effect=original):
            for version in ("1.0", "2.0"):
                for path in ("/healthz", "/warmup"):
                    response = server.handler(event(path, version), object())
                    self.assertEqual(response["statusCode"], 503)
                    self.assertEqual(json.loads(response["body"])["status"], "failed")
                    self.assertNotIn("sensitive", response["body"])
            with self.assertRaises(LifespanFailure) as raised:
                server.handler(event("/autocomplete"), object())
            self.assertIs(raised.exception, original)


if __name__ == "__main__":
    unittest.main()
