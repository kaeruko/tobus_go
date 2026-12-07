"""Exercise the production API image and Python 3.14 refresh ZIP with saved incident inputs."""

import argparse
import csv
import hashlib
import io
import json
import os
import resource
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlencode


def evidence(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def probe_api(args, config, manifests):
    from mangum.exceptions import LifespanFailure
    import server

    manifest = manifests[args.candidate]
    manifest_bytes = json.dumps(manifest).encode()
    state_key = f"gtfs/toei/manifests/{hashlib.sha256(manifest_bytes).hexdigest()}.json"
    os.environ.update(S3_BUCKET_NAME=config["Bucket"], S3_GTFS_STATE_KEY=state_key,
                      S3_PREBUILT_KEY=config["Graph"], GTFS_DATA_VERSION=manifest["sha256"],
                      DATA_DIR=tempfile.mkdtemp(prefix="incident-api-"))
    copies = []

    def download(bucket, key, destination):
        assert bucket == config["Bucket"]
        source = ("app_data.pkl" if key == config["Graph"] else f"{manifest['sha256']}.pkl.gz")
        assert key in (config["Graph"], manifest["compiled_state_key"])
        copies.append(source)
        shutil.copyfile(args.inputs / source, destination)

    def get_object(Bucket, Key):
        assert Bucket == config["Bucket"] and Key == state_key
        return {"Body": io.BytesIO(manifest_bytes)}

    def call(path, *, payload=None, query=None, headers=None):
        started = time.monotonic()
        method = "POST" if payload is not None else "GET"
        query = query or {}
        result = server.handler({
            "version": "2.0", "rawPath": path, "rawQueryString": urlencode(query),
            "requestContext": {"http": {"path": path, "method": method, "sourceIp": "127.0.0.1"}},
            "headers": {"host": "localhost", "content-type": "application/json", **(headers or {})},
            "body": json.dumps(payload) if payload is not None else "",
            "isBase64Encoded": False,
        }, {})
        assert result["statusCode"] == 200, (path, result)
        print(json.dumps({"path": path, "seconds": time.monotonic() - started, "status": 200}))
        return json.loads(result["body"])

    with patch("boto3.client", return_value=SimpleNamespace(download_file=download, get_object=get_object)):
        if args.candidate == "new":
            for index in range(2):
                try:
                    # Non-readiness requests continue to surface startup failure.
                    call("/autocomplete")
                except LifespanFailure as error:
                    expected = ("already loaded from" if args.baseline and index == 1
                                else "gtfs_only=6")
                    assert expected in str(error), str(error)
                    print(f"attempt={index + 1} expected_error={expected}")
                else:
                    raise AssertionError("Incompatible GTFS unexpectedly started")
            if not args.baseline:
                from gtfs_loader import gtfs_repo
                assert not gtfs_repo.is_loaded
                assert server.app.state.loading_status == "failed"
            return
        assert call("/warmup")["status"] == "ready"
        assert call("/healthz")["status"] == "ready"
        assert len(copies) == 2
        route = call("/route", payload={
            "alat": 35.6896, "alon": 139.7005, "blat": 35.7119, "blon": 139.7982,
            "start_time": "10:00", "target_date_str": "2026-12-07", "limit": 2,
        })
        assert route["candidates"], route
        print("ROUTE " + json.dumps(route, sort_keys=True, ensure_ascii=False))
        fare = call("/fare/policies")
        assert fare["city"] == "tokyo" and fare["policies"]
        walk = call("/display/walk-geometry", query={
            "start_lat": 35.7085984, "start_lon": 139.8045672,
            "end_lat": 35.708565, "end_lon": 139.804397,
            "end_facility_id": "osm-relation-9437649",
        }, headers={"x-toeigo-walk-display": "nonblocking-v1"})
        assert walk["status"] == "available" and walk["points"], walk
        print("WALK " + json.dumps(walk, sort_keys=True))


def timetable_candidate(source, target):
    with zipfile.ZipFile(source) as old_zip, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as new_zip:
        for member in old_zip.infolist():
            if member.is_dir():
                continue
            with old_zip.open(member) as old, new_zip.open(member.filename, "w") as new:
                if Path(member.filename).name == "stop_times.txt":
                    header = old.readline()
                    index = next(csv.reader([header.decode("utf-8-sig")])).index("arrival_time")
                    fields = next(csv.reader([old.readline().decode("utf-8")]))
                    hours, minutes, seconds = map(int, fields[index].split(":"))
                    before = hours * 3600 + minutes * 60 + seconds
                    assert before
                    hours, remaining = divmod(before - 1, 3600)
                    minutes, seconds = divmod(remaining, 60)
                    fields[index] = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                    row = io.StringIO()
                    csv.writer(row).writerow(fields)
                    new.write(header + row.getvalue().encode())
                shutil.copyfileobj(old, new)


def probe_refresh(args, config, manifests):
    from gtfs_refresh import DownloadResult, S3GtfsStore
    from gtfs_refresh_compiled import refresh_gtfs_with_compiled_state
    from gtfs_state import sha256_file
    from tokyo_static_compatibility import TokyoStaticCompatibilityError

    old = json.dumps(manifests["old"]).encode()
    pin = f"gtfs/toei/manifests/{hashlib.sha256(old).hexdigest()}.json"
    objects = {config["State"]: old, pin: old}
    metadata = {}
    variables = {
        "S3_BUCKET_NAME": config["Bucket"], "S3_PREBUILT_KEY": config["Graph"],
        "S3_GTFS_STATE_KEY": pin, "GTFS_DATA_VERSION": manifests["old"]["sha256"],
    }
    if args.candidate == "new":
        candidate_path = args.inputs / f"{manifests['new']['sha256']}.zip"
    else:
        candidate_path = Path(tempfile.mkdtemp(prefix="timetable-candidate-")) / "updated.zip"
        timetable_candidate(args.inputs / f"{manifests['old']['sha256']}.zip", candidate_path)
    candidate = sha256_file(candidate_path)
    if args.preserved_candidate:
        assert args.candidate == "new"
        key = manifests["new"]["compiled_state_key"]
        objects[key] = (args.inputs / f"{candidate}.pkl.gz").read_bytes()
        objects[f"gtfs/toei/versions/{candidate}.zip"] = candidate_path.read_bytes()
        metadata[key] = evidence(args.inputs.parent / f"compiled-{candidate}.json")["Metadata"]

    class MissingObject(Exception):
        response = {"Error": {"Code": "NoSuchKey"}}

    class PreconditionFailed(Exception):
        response = {"Error": {"Code": "PreconditionFailed"}}

    class LocalS3:
        def get_object(self, Bucket, Key):
            assert Bucket == config["Bucket"]
            if Key == config["Graph"]:
                return {"Body": (args.inputs / "app_data.pkl").open("rb"), "ETag": "graph"}
            if Key not in objects:
                raise MissingObject
            return {"Body": io.BytesIO(objects[Key]), "ETag": "old", "Metadata": metadata.get(Key, {})}

        def put_object(self, Bucket, Key, Body, **kwargs):
            assert Bucket == config["Bucket"]
            if Key == config["State"]:
                assert args.candidate == "old" and kwargs["IfMatch"] == "old"
            else:
                assert kwargs["IfNoneMatch"] == "*"
                if Key in objects:
                    raise PreconditionFailed
            objects[Key] = Body.read() if hasattr(Body, "read") else Body

        def head_object(self, Bucket, Key, IfMatch):
            assert Bucket == config["Bucket"]
            assert (Key, IfMatch) in {(config["Graph"], "graph"), (config["State"], "old")}

    def download(url, headers, destination):
        shutil.copyfile(candidate_path, destination)
        return DownloadResult(200, sha256=candidate)

    def configuration(**kwargs):
        return {"State": "Active", "LastUpdateStatus": "Successful", "RevisionId": "original",
                "Environment": {"Variables": variables}}

    def update(**kwargs):
        assert args.candidate == "old" and kwargs["RevisionId"] == "original"
        variables.update(kwargs["Environment"]["Variables"])

    try:
        result = refresh_gtfs_with_compiled_state(
            downloader=SimpleNamespace(download=download), request_url="https://example.invalid/",
            store=S3GtfsStore(config["Bucket"], config["State"], "gtfs/toei/versions", s3_client=LocalS3()),
            lambda_client=SimpleNamespace(
                get_function_configuration=configuration, update_function_configuration=update,
                get_waiter=lambda name: SimpleNamespace(wait=lambda **kwargs: None),
            ),
            api_function_name="offline-test",
        )
    except TokyoStaticCompatibilityError as error:
        assert args.candidate == "new"
        assert error.report is not None and len(error.report.gtfs_only) == 6
        assert objects[config["State"]] == old
        diagnostic, = [key for key in objects if key.startswith("gtfs/toei/rejected/")]
        compiled_key = json.loads(objects[diagnostic])["candidate"]["compiled_state_key"]
        assert compiled_key in objects
        if args.preserved_candidate:
            assert compiled_key != manifests["new"]["compiled_state_key"]
            assert hashlib.sha256(objects[manifests["new"]["compiled_state_key"]]).hexdigest() == (
                manifests["new"]["compiled_state_sha256"]
            )
        print("Refresh rejected candidate with 6 extra edges and retained its diagnostics")
    else:
        assert args.candidate == "old" and result.status == "updated"
        assert objects[config["State"]] == objects[variables["S3_GTFS_STATE_KEY"]]
        assert variables["GTFS_DATA_VERSION"] == candidate
        assert objects[pin] == old
        print(f"Refresh published timetable-only candidate {candidate}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["api", "refresh"])
    parser.add_argument("--candidate", choices=["old", "new"], default="old")
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--preserved-candidate", action="store_true",
                        help="Use the existing immutable ZIP and compiled objects on a retry")
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--package", type=Path, help="Extract and test the deployment ZIP")
    args = parser.parse_args()
    if args.package:
        shutil.unpack_archive(args.package, "/tmp/gtfs-refresh-package")
        sys.path.insert(0, "/tmp/gtfs-refresh-package")
    config = evidence(args.inputs.parent / "api-config.json")["Configuration"]
    old = evidence(args.inputs / "state.json")
    diff = evidence(args.inputs.parent / "feed-diff.json")["new"]
    sha = diff["zip_sha256"]
    new = {"sha256": sha, "compiled_state_sha256": diff["compiled_sha256"],
           "compiled_state_schema_version": 2, "compiled_state_key": f"gtfs/toei/compiled/v2/{sha}.pkl.gz"}
    start = time.monotonic()
    try:
        (probe_api if args.mode == "api" else probe_refresh)(args, config, {"old": old, "new": new})
    finally:
        print(json.dumps({"total_seconds": time.monotonic() - start,
                          "peak_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024}))


if __name__ == "__main__":
    main()
