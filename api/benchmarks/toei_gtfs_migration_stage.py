"""Run isolated AWS acceptance tests for the GTFS-derived bus topology.

Use a dedicated stack, bucket, roles and ECR image. This harness cannot target
the production stack. No URL or scheduler is created. Invoke the test Lambda
directly with the AWS CLI, and keep its responses and logs in --output.
"""

import argparse
import base64
import csv
import hashlib
import io
import json
import os
import subprocess
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch


STATE = "gtfs/toei/state.json"
SCHEMA = "toei-gtfs-topology/v1"


def handler(event, context):
    """Stage-only transport for the real weekly Lambda entry point."""
    import boto3
    from gtfs_refresh import DownloadResult
    from gtfs_refresh_compiled import lambda_handler
    from gtfs_state import sha256_file

    fixture = event["fixture"]
    if fixture not in ("dec07", "dec14", "missing-metadata"):
        raise ValueError("Unknown stage fixture")
    bucket = os.environ["S3_BUCKET_NAME"]
    if not bucket.startswith("toeigo-gtfs-topology-"):
        raise ValueError("Dedicated stage bucket required")
    s3 = boto3.client("s3")

    class FixtureDownloader:
        def download(self, url, headers, destination):
            s3.download_file(bucket, f"fixtures/{fixture}.zip", destination)
            return DownloadResult(200, sha256=sha256_file(destination))

    with patch("gtfs_refresh_compiled.UrllibDownloader", FixtureDownloader), patch(
        "gtfs_refresh_compiled.build_authenticated_source_url", return_value="https://example.invalid/stage"
    ):
        return lambda_handler(event, context)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def with_unmapped_stop(source, target):
    def replace(raw, file):
        text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        rows = csv.DictReader(text)
        out = io.StringIO(newline="")
        writer = csv.DictWriter(out, fieldnames=rows.fieldnames)
        writer.writeheader()
        first = next(rows)
        if file == "stops.txt":
            writer.writerow(first)
        first["stop_id"] = "9999-99"
        writer.writerow(first)
        return (out.getvalue() + text.read()).encode()

    with zipfile.ZipFile(source) as input_zip, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as output_zip:
        for name in input_zip.namelist():
            with input_zip.open(name) as raw:
                basename = Path(name).name
                data = replace(raw, basename) if basename in {"stops.txt", "stop_times.txt"} else raw.read()
                output_zip.writestr(name, data)


class Stage:
    def __init__(self, args):
        self.args = args
        self.output = args.output
        if not args.stack.startswith("toeigo-gtfs-topology-"):
            raise ValueError("Dedicated stage stack required")
        self.api = f"{args.stack}-api"
        self.refresh = f"{args.stack}-refresh"
        self.resources = {row["OutputKey"]: row["OutputValue"] for row in read(self.output / "stage-resources.json")}
        self.bucket = self.resources["Bucket"]
        if not self.bucket.startswith(args.stack + "-data-"):
            raise ValueError("Stage bucket does not belong to this stack")
        verified = read(args.incident / "input-verification.json")
        self.base_sha = verified["production_graph"]["sha256"]
        self.graph_key = f"deployments/prebuilt/{self.base_sha}/app_data.pkl"
        self.active = read(args.incident / "state.json")
        self.fresh = verified["feeds"]["current_odpt"]["sha256"]

    def aws(self, *arguments, allow_failure=False):
        result = subprocess.run(["aws", *arguments, "--region", self.args.region, "--no-cli-pager", "--output", "json"],
                                capture_output=True, encoding="utf-8", check=False,
                                env=dict(os.environ, PYTHONUTF8="1", AWS_PAGER="", AWS_CLI_FILE_ENCODING="UTF-8"))
        if result.returncode and not allow_failure:
            raise RuntimeError(result.stderr.strip())
        return json.loads(result.stdout) if result.stdout.strip() else None

    def put(self, path, key, *conditions):
        checksum = base64.b64encode(bytes.fromhex(digest(path))).decode("ascii")
        return self.aws("s3api", "put-object", "--bucket", self.bucket, "--key", key, "--body", str(path),
                        "--checksum-sha256", checksum, *conditions)

    def prepare_fixtures(self):
        old = self.active["sha256"]
        dec07 = "6b5f67970adfb9361e73b0df4acbf24eed748be58ae035478aee641d85b28cb3"
        fresh_zip = self.args.incident / "odpt-current-gtfs.zip"
        failing = self.output / "stage-missing-metadata.zip"
        with_unmapped_stop(fresh_zip, failing)
        inputs = {self.active["object_key"]: self.args.base / f"{old}.zip",
                  self.active["compiled_state_key"]: self.args.base / f"{old}.pkl.gz",
                  "fixtures/dec07.zip": self.args.base / f"{dec07}.zip", "fixtures/dec14.zip": fresh_zip,
                  "fixtures/missing-metadata.zip": failing}
        for key, expected in ((self.active["object_key"], old),
                              (self.active["compiled_state_key"], self.active["compiled_state_sha256"]),
                              ("fixtures/dec07.zip", dec07), ("fixtures/dec14.zip", self.fresh)):
            assert digest(inputs[key]) == expected
        with ThreadPoolExecutor(max_workers=3) as pool:
            receipts = dict(zip(inputs, pool.map(lambda key: self.put(inputs[key], key, "--if-none-match", "*"), inputs)))
        write(self.output / "stage-fixtures.json", receipts)

    def prepare_manifest(self):
        manifest = self.output / "stage-old-topology-manifest.json"
        write(manifest, dict(self.active, bus_topology={"schema": SCHEMA, "base_graph_sha256": self.base_sha}))
        pin = f"gtfs/toei/manifests/{digest(manifest)}.json"
        self.put(manifest, pin, "--if-none-match", "*")
        self.put(manifest, STATE, "--if-none-match", "*")
        write(self.output / "stage-seed.json", {"pin": pin, "version": self.active["sha256"], "graph": self.graph_key})
        return pin

    def environment(self, filename, values):
        path = self.output / filename
        write(path, {"Variables": values})
        return "file://" + str(path)

    def resources_ready(self):
        seed = read(self.output / "stage-seed.json")
        image = (self.output / "stage-image.txt").read_text(encoding="utf-8-sig").strip()
        if not image.startswith(self.resources["RepositoryUri"] + "@sha256:"):
            raise ValueError("Image must come from the dedicated stage repository")
        environment = self.environment("stage-api-environment.json", {
            "S3_BUCKET_NAME": self.bucket, "S3_PREBUILT_KEY": self.graph_key, "S3_GTFS_STATE_KEY": seed["pin"],
            "GTFS_DATA_VERSION": seed["version"], "WALK_RADIUS": "300",
        })
        refresh_zip = self.output / "refresh-stage.zip"
        self.put(refresh_zip, "fixtures/refresh-stage.zip", "--if-none-match", "*")
        self.aws("lambda", "create-function", "--function-name", self.api, "--package-type", "Image", "--code",
                 f"ImageUri={image}", "--role", self.resources["ApiRole"], "--architectures", "x86_64",
                 "--memory-size", "3008", "--timeout", "120", "--environment", environment)
        refresh_env = self.environment("stage-refresh-environment.json", {
            "S3_BUCKET_NAME": self.bucket, "API_FUNCTION_NAME": self.api,
        })
        self.aws("lambda", "create-function", "--function-name", self.refresh, "--runtime", "python3.14", "--code",
                 f"S3Bucket={self.bucket},S3Key=fixtures/refresh-stage.zip", "--handler", "stage_fixture.handler",
                 "--role", self.resources["RefreshRole"], "--architectures", "x86_64", "--memory-size", "2048",
                 "--timeout", "180", "--environment", refresh_env)
        for function in (self.api, self.refresh):
            self.aws("lambda", "wait", "function-active-v2", "--function-name", function)

    def configuration(self):
        return self.aws("lambda", "get-function-configuration", "--function-name", self.api)

    def info(self, name, migrated=True):
        config = self.configuration()
        variables = config["Environment"]["Variables"]
        target = self.output / f"state-{name}.json"
        receipt = self.aws("s3api", "get-object", "--bucket", self.bucket, "--key", STATE, str(target))
        pointer = f"gtfs/toei/manifests/{digest(target)}.json"
        manifest = read(target)
        check_pin = self.output / f"pin-{name}.json"
        self.aws("s3api", "get-object", "--bucket", self.bucket, "--key", pointer, str(check_pin))
        assert target.read_bytes() == check_pin.read_bytes()
        assert variables["S3_GTFS_STATE_KEY"] == pointer and variables["GTFS_DATA_VERSION"] == manifest["sha256"]
        if migrated:
            assert manifest["bus_topology"] == {"schema": SCHEMA, "base_graph_sha256": self.base_sha}
        else:
            assert "bus_topology" not in manifest
        assert variables["S3_PREBUILT_KEY"] == self.graph_key
        values = {"etag": receipt["ETag"], "revision": config["RevisionId"], "variables": variables, "manifest": manifest}
        write(self.output / f"stage-pin-{name}.json", values)
        return values

    def invoke(self, function, name, payload):
        work = self.output / f"invoke-{name}.json"
        response = self.output / f"response-{name}.json"
        write(work, payload)
        started = time.monotonic()
        result = self.aws("lambda", "invoke", "--function-name", function, "--payload", f"fileb://{work}",
                          "--log-type", "Tail", "--cli-read-timeout", "210", str(response))
        tail = base64.b64decode(result.pop("LogResult", "")).decode("utf-8", errors="replace")
        (self.output / f"tail-{name}.log").write_text(tail, encoding="utf-8")
        body = read(response)
        result["elapsed_seconds"] = time.monotonic() - started
        write(self.output / f"invoke-meta-{name}.json", result)
        print(name, result, flush=True)
        return result, body

    def call(self, name, path, version, payload=None, query=""):
        result, response = self.invoke(self.api, name, {"version": "2.0", "rawPath": path, "rawQueryString": query,
            "requestContext": {"http": {"path": path, "method": "GET" if payload is None else "POST", "sourceIp": "127.0.0.1"}},
            "headers": {"host": "stage.invalid", "content-type": "application/json", "x-app-city": "tokyo",
                        "x-toeigo-walk-display": "nonblocking-v1"},
            "body": "" if payload is None else json.dumps(payload), "isBase64Encoded": False})
        assert "FunctionError" not in result and response["statusCode"] == 200, response
        body = json.loads(response["body"])
        if path in ("/healthz", "/warmup"):
            assert body["gtfs_sha256"] == version and body["status"] == "ready", body
        if path == "/route":
            assert response["headers"].get("x-toeigo-gtfs-sha256") == version
        return body

    def run(self, fixtures=("dec07", "dec14"), affected_limit=None):
        from verify_toei_gtfs_topology_update import matching_runs, route_payload

        before = self.info("before")
        old = before["manifest"]["sha256"]
        self.call("before-health", "/healthz", old)
        self.call("before-warmup", "/warmup", old)
        for fixture in fixtures:
            result, body = self.invoke(self.refresh, fixture, {"fixture": fixture})
            assert "FunctionError" not in result and body["status"] == "updated", body
            active = self.info(fixture)
            assert active["manifest"]["sha256"] == body["new_sha256"]
            self.call(f"{fixture}-health", "/healthz", body["new_sha256"])
            self.call(f"{fixture}-warmup", "/warmup", body["new_sha256"])
        assert active["manifest"]["sha256"] == self.fresh
        cases = read(self.args.affected_cases)["affected_cases"]
        for index, item in enumerate(cases[:affected_limit]):
            body = self.call(f"dec14-case-{index}", "/route", self.fresh, item["payload"])
            assert any(row["trip_id"] == item["trip_id"] for row in matching_runs({"body": body}, *item["edge"])), item
        route = route_payload((35.710941, 139.795197), (35.714891, 139.842325), "2026-12-14", "10:00", ["toei_bus"])
        body = self.call("dec14-regular-route", "/route", self.fresh, route)
        direct = next(row for row in body["candidates"] if [step.get("route_id") for step in row["steps"]
                      if step["kind"] in ("bus", "rail")] == ["070"])
        fare = self.call("dec14-fare", "/fare/apply", self.fresh,
                         {"policy_id": "tokyo_toei_transport_pass", "candidates": [direct]})
        assert fare["candidates"][0]["fare"]["effectiveFareYen"] == 0
        query = "date=2026-12-30&time=06:00&include_all=true&"
        gtfs = self.call("dec14-timetable-gtfs", "/bus/next", self.fresh,
                         query=query + "route_id=003&pole_id=2597-01")
        odpt = self.call("dec14-timetable-odpt", "/bus/next", self.fresh, query=query +
                         "route_id=odpt.Busroute:Toei.Ichi01&pole_id=odpt.BusstopPole:Toei.ToyosuShijo.2597.1")
        assert gtfs["destinations"] and odpt["destinations"]
        assert [item["all_times"] for item in gtfs["destinations"]] == [item["all_times"] for item in odpt["destinations"]]
        result, body = self.invoke(self.refresh, "missing-metadata", {"fixture": "missing-metadata"})
        assert "FunctionError" in result and "ODPT physical pole" in body["errorMessage"], body
        assert self.info("after-rejection") == active
        result, body = self.invoke(self.refresh, "unchanged", {"fixture": "dec14"})
        assert "FunctionError" not in result and body["status"] == "unchanged" and self.info("after-unchanged") == active
        self.rollback()

    def verify_final_code(self):
        previous = read(self.output / "stage-result.json")
        assert self.info("v2-complete")["manifest"]["sha256"] == previous["restored"]
        archive = self.output / "stage-first-pass"
        archive.mkdir(exist_ok=True)
        for pattern in ("response-*.json", "invoke-meta-*.json", "tail-*.log", "state-*.json", "pin-*.json",
                        "stage-pin-*.json", "stage-result.json"):
            for path in self.output.glob(pattern):
                (archive / path.name).write_bytes(path.read_bytes())
        image = (self.output / "stage-image-final.txt").read_text(encoding="utf-8-sig").strip()
        if not image.startswith(self.resources["RepositoryUri"] + "@sha256:"):
            raise ValueError("Final image must come from the dedicated stage repository")
        self.aws("lambda", "update-function-code", "--function-name", self.api, "--image-uri", image,
                 "--revision-id", self.configuration()["RevisionId"])
        package = self.output / "refresh-stage-final.zip"
        key = f"fixtures/refresh-stage-{digest(package)}.zip"
        self.put(package, key, "--if-none-match", "*")
        self.aws("lambda", "update-function-code", "--function-name", self.refresh, "--s3-bucket", self.bucket, "--s3-key", key)
        for function in (self.api, self.refresh):
            self.aws("lambda", "wait", "function-updated-v2", "--function-name", function)
        self.run(fixtures=("dec14",), affected_limit=2)

    def rollback(self):
        before = read(self.output / "stage-pin-before.json")
        active = self.info("before-rollback")
        old = before["manifest"]["sha256"]
        if old != active["manifest"]["sha256"]:
            environment = self.environment("stage-rollback-environment.json", before["variables"])
            self.aws("lambda", "update-function-configuration", "--function-name", self.api,
                     "--revision-id", active["revision"], "--environment", environment)
            self.aws("lambda", "wait", "function-updated-v2", "--function-name", self.api)
            self.call("rollback-health", "/healthz", old)
            self.call("rollback-warmup", "/warmup", old)
            assert self.configuration()["Environment"]["Variables"] == before["variables"]
            self.put(self.output / "state-before.json", STATE, "--if-match", active["etag"])
        restored = self.info("restored")
        assert restored["manifest"] == before["manifest"]
        write(self.output / "stage-result.json", {"restored": old, "tested": self.fresh})

    def rollback_legacy(self):
        from verify_toei_gtfs_topology_update import route_payload

        current = self.info("before-legacy-rollback")
        legacy = self.args.incident / "state.json"
        state = read(legacy)
        assert "bus_topology" not in state and state["sha256"] == current["manifest"]["sha256"]
        pin = f"gtfs/toei/manifests/{digest(legacy)}.json"
        self.put(legacy, pin, "--if-none-match", "*")
        variables = dict(current["variables"], S3_GTFS_STATE_KEY=pin)
        environment = self.environment("stage-legacy-rollback-environment.json", variables)
        self.aws("lambda", "update-function-configuration", "--function-name", self.api,
                 "--revision-id", current["revision"], "--environment", environment)
        self.aws("lambda", "wait", "function-updated-v2", "--function-name", self.api)
        self.call("legacy-rollback-health", "/healthz", state["sha256"])
        self.call("legacy-rollback-warmup", "/warmup", state["sha256"])
        route = route_payload((35.710941, 139.795197), (35.714891, 139.842325), "2026-12-14", "10:00", ["toei_bus"])
        body = self.call("legacy-rollback-route", "/route", state["sha256"], route)
        assert body["candidates"]
        assert self.configuration()["Environment"]["Variables"] == variables
        self.put(legacy, STATE, "--if-match", current["etag"])
        assert self.info("legacy-restored", migrated=False)["manifest"] == state
        result = read(self.output / "stage-result.json")
        write(self.output / "stage-result.json", dict(result, legacy_pin_restored=pin))

    def collect(self):
        assert read(self.output / "stage-result.json")["legacy_pin_restored"]
        inventory = self.aws("s3api", "list-objects-v2", "--bucket", self.bucket)
        write(self.output / "stage-s3-inventory.json", inventory)
        objects = self.output / "stage-saved-objects"
        objects.mkdir(exist_ok=True)
        prefixes = ("gtfs/toei/compiled/", "gtfs/toei/rejected/", "gtfs/toei/manifests/")

        def save_object(key):
            local = objects / key.replace("/", "_")
            receipt = self.aws("s3api", "get-object", "--bucket", self.bucket, "--key", key,
                               "--checksum-mode", "ENABLED", str(local))
            checksum = digest(local)
            if receipt.get("ChecksumSHA256"):
                assert base64.b64encode(bytes.fromhex(checksum)).decode() == receipt["ChecksumSHA256"]
            return {"key": key, "file": local.name, "sha256": checksum}

        keys = [obj["Key"] for obj in inventory["Contents"] if obj["Key"].startswith(prefixes)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            write(self.output / "stage-saved-object-checksums.json", list(pool.map(save_object, keys)))
        for function in (self.refresh, self.api):
            logs = self.aws("logs", "filter-log-events", "--log-group-name", f"/aws/lambda/{function}")
            write(self.output / f"cloudwatch-{function}.json", logs)

    def cleanup(self):
        assert read(self.output / "stage-result.json")["legacy_pin_restored"]
        assert (self.output / f"cloudwatch-{self.refresh}.json").is_file()
        assert (self.output / f"cloudwatch-{self.api}.json").is_file()
        resources = self.aws("cloudformation", "describe-stack-resources", "--stack-name", self.args.stack)
        assert any(row["LogicalResourceId"] == "Data" and row["PhysicalResourceId"] == self.bucket
                   for row in resources["StackResources"])
        inventory = self.aws("s3api", "list-objects-v2", "--bucket", self.bucket)
        permitted = ("fixtures/", "gtfs/toei/", "deployments/prebuilt/")
        keys = [row["Key"] for row in inventory.get("Contents", [])]
        assert all(key.startswith(permitted) for key in keys)
        for function in (self.refresh, self.api):
            self.aws("lambda", "delete-function", "--function-name", function)
        if keys:
            delete = self.output / "stage-cleanup-objects.json"
            write(delete, {"Objects": [{"Key": key} for key in keys], "Quiet": False})
            result = self.aws("s3api", "delete-objects", "--bucket", self.bucket, "--delete", f"file://{delete}")
            assert not result.get("Errors"), result
        self.aws("cloudformation", "delete-stack", "--stack-name", self.args.stack)
        self.aws("cloudformation", "wait", "stack-delete-complete", "--stack-name", self.args.stack)
        write(self.output / "stage-cleanup-result.json", {"deleted": True, "stage_objects": len(keys)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("fixtures", "seed", "deploy", "run", "rollback", "verify-final", "rollback-legacy",
                                           "collect", "cleanup"))
    parser.add_argument("--stack", required=True)
    parser.add_argument("--region", default="us-west-2")
    for name in ("incident", "base", "output", "affected-cases"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    stage = Stage(args)
    {"fixtures": stage.prepare_fixtures, "seed": stage.prepare_manifest, "deploy": stage.resources_ready,
     "run": stage.run, "rollback": stage.rollback, "verify-final": stage.verify_final_code,
     "rollback-legacy": stage.rollback_legacy, "collect": stage.collect, "cleanup": stage.cleanup}[args.action]()


if __name__ == "__main__":
    main()
