"""Validate the monitoring route against the saved production Lambda image and GTFS."""

import argparse
import hashlib
import io
import json
import os
import shutil
import tempfile
import time
from datetime import date, datetime, time as clock_time
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from gtfs_observability import inspect_feed, reviewed_adult_fare, trip_counts
from production_health_probe import JST, verify_published_routes
import server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="Initial incident evidence inputs")
    parser.add_argument("--service-date", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cfg = json.loads((args.inputs.parent / "api-config.json").read_text(encoding="utf-8-sig"))["Configuration"]
    manifest_bytes = (args.inputs / "state.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    source = manifest["sha256"]
    pin = f"gtfs/toei/manifests/{hashlib.sha256(manifest_bytes).hexdigest()}.json"

    def observed_get(Bucket, Key):
        assert Bucket == cfg["Bucket"]
        if Key == pin:
            return {"Body": io.BytesIO(manifest_bytes)}
        assert Key == manifest["object_key"]
        return {"Body": (args.inputs / f"{source}.zip").open("rb")}

    def download(bucket, key, destination):
        assert bucket == cfg["Bucket"]
        assert key in (cfg["Graph"], manifest["compiled_state_key"])
        name = "app_data.pkl" if key == cfg["Graph"] else f"{source}.pkl.gz"
        shutil.copyfile(args.inputs / name, destination)

    def call(_url, path, timeout, payload=None):
        method = "GET" if payload is None else "POST"
        start = time.monotonic()
        response = server.handler({
            "version": "2.0", "rawPath": path, "rawQueryString": "",
            "requestContext": {"http": {"path": path, "method": method, "sourceIp": "127.0.0.1"}},
            "headers": {"host": "localhost", "content-type": "application/json", "x-app-city": "tokyo"},
            "body": json.dumps(payload) if payload is not None else "",
            "isBase64Encoded": False,
        }, {})
        elapsed = time.monotonic() - start
        assert response["statusCode"] == 200 and elapsed <= timeout, (path, response, elapsed)
        headers = Message()
        for name, value in response["headers"].items():
            headers[name] = value
        return json.loads(response["body"]), headers, elapsed

    s3 = SimpleNamespace(download_file=download, get_object=observed_get)
    with tempfile.TemporaryDirectory() as work, patch("boto3.client", return_value=s3), patch(
        "production_health_probe.fetch_json", side_effect=call
    ), patch.dict(os.environ, {
        "S3_BUCKET_NAME": cfg["Bucket"], "S3_PREBUILT_KEY": cfg["Graph"],
        "S3_GTFS_STATE_KEY": pin, "GTFS_DATA_VERSION": source, "DATA_DIR": work,
    }):
        release = verify_published_routes(
            "http://localhost", source, now=datetime.combine(args.service_date, clock_time(4), JST),
        )
    release["adult_fare_yen"] = inspect_feed(s3, cfg["Bucket"], manifest, reviewed_adult_fare)
    release["daily_trips"] = inspect_feed(
        s3, cfg["Bucket"], manifest, lambda archive: trip_counts(archive, args.service_date, 8)
    )
    assert release["adult_fare_yen"] == 210 and all(release["daily_trips"].values())
    args.output.write_text(json.dumps(release, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
