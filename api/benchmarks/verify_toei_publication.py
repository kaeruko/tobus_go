"""Offline v2 → v3 → v3 rehearsal. Run from repo root, no AWS credentials required."""
import argparse
import asyncio
import datetime as dt
from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import routes, tokyo_runtime_fast
from app.explore_content_routes import register_explore_content_routes
from app.fare_routes import register_fare_routes
from app.readiness import readiness_response
import production_health_probe as health_probe
from gtfs_observability import inspect_feed, trip_counts
from benchmarks.verify_toei_gtfs_native_stage import LocalDownload, require
from tests.test_toei_gtfs_publication import Store, baseline, offline_review
from toei_gtfs_native_stage import MODE, PREFIX, load_stage_manifest
from toei_gtfs_release_manifest import canonical_bytes, artifact_key
from toei_gtfs_stage_refresh import builder_code_sha256, refresh_stage, REFERENCE_ENV
import toei_gtfs_publication as pub


def build(out, store, inputs, current):
    args = json.loads(inputs.read_bytes())

    def arg(key):
        return args[args.index("--" + key.replace("_", "-")) + 1]

    env = dict(TOEI_GTFS_NATIVE_MODE=MODE, S3_GTFS_NATIVE_STAGING_BUCKET="source",
               S3_BUCKET_NAME="dest", ODPT_API_TOKEN="offline",
               TOEI_STAGE_BUILDER_REVISION=arg("revision"),
               TOEI_STAGE_BUILDER_CODE_SHA256=builder_code_sha256())
    for name, key in REFERENCE_ENV.items():
        sha = env[key] = arg(name + "_sha256")
        dest = store.path("source", artifact_key(name, sha, sha))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(arg(name), dest)

    for label, path, sha in [("incident", Path(arg("source")), arg("source_sha256")),
                             ("current", current / "source.zip",
                              json.loads((current / "state.json").read_bytes())["sha256"])]:
        require(pub.digest(path.read_bytes()) == sha, "Input changed")
        result = refresh_stage(s3=store, downloader=LocalDownload(path), environ=env,
                               directory=out / label)
        require(result["source_sha256"] == sha, "Source mismatch")
        (out / (label + ".json")).write_bytes(canonical_bytes(result))
        print(label, result["counts"], flush=True)


async def no_background(manager, *, bus_refresh):
    return None


def rehearse(out, store, current, label):
    initial = (current / "state.json").read_bytes()
    if label in ("incident", "same-source"):
        api = baseline(store, initial)
    else:
        previous = json.loads((out / "incident-result.json").read_bytes())
        from tests.test_toei_gtfs_publication import Api
        api = Api(previous["config"])
        initial = store.path("dest", pub.STATE).read_bytes()
        require(pub.digest(initial) == previous["release"], "Previous publication mismatch")
    source_label = "current" if label == "same-source" else label
    result = json.loads((out / (source_label + ".json")).read_bytes())
    if label == "same-source":
        require(json.loads(initial)["sha256"] == result["source_sha256"], "Expected unchanged ZIP")
    sha = result["manifest_sha256"]
    stage = load_stage_manifest(store.path("source", PREFIX + sha + ".json").read_bytes(), sha)
    require(stage.draft.data["builder_code_sha256"] == builder_code_sha256(), "Builder changed")
    review = offline_review(store, stage, initial)
    report = {"simulation": True, "source": result["source_sha256"], "previous": pub.digest(initial)}
    now = dt.datetime(2026, 12, 30, 6, 0, tzinfo=health_probe.JST)

    def probe(pins):
        app = FastAPI()
        app.state.city_key = "tokyo"
        app.state.runtime_mode = "lambda"
        app.state.loading_status = "starting-unset"
        with patch.dict(os.environ, {**api.env, "DATA_DIR": str(out / "runtime")}, clear=True), \
                patch("boto3.client", return_value=store), \
                patch.object(tokyo_runtime_fast, "fetch_realtime_data_loop", no_background):
            asyncio.run(tokyo_runtime_fast.setup_on_startup(app, "lambda"))
        routes.register_routes(app)
        register_explore_content_routes(app)
        register_fare_routes(app)
        app.state.route_engine.dependencies = replace(app.state.route_engine.dependencies, now=lambda: now)

        @app.get("/warmup")
        async def warmup():
            return readiness_response(app.state, warmup=True)

        with TestClient(app) as client:
            def local_http(base_url, path, timeout, payload=None):
                response = client.get(path) if payload is None else client.post(path, json=payload)
                response.raise_for_status()
                return response.json(), response.headers, response.elapsed.total_seconds()

            with patch.object(health_probe, "fetch_json", local_http):
                report["probe"] = health_probe.verify_published_routes(
                    "https://offline.invalid", report["source"], now=now)
            health = client.get("/healthz").raise_for_status().json()
            report["health"] = health
            report["stops"] = len(app.state.native_explore.stops)
            for pole in ("2598-04", "2589-03"):
                require((pole in app.state.native_explore.stops) == (label == "incident"), "Stale index")
                response = client.get("/bus/next", params=dict(route_id="191", pole_id=pole,
                    date="2026-12-29" if label == "incident" else "2026-12-30",
                    time="00:00", include_all=True))
                if label == "incident":
                    times = [t for row in response.raise_for_status().json()["destinations"]
                             for t in row["all_times"]]
                    require(len(times) == 6, "Missing incident trips")
                    report[pole] = times
                else:
                    require(response.status_code == 400, "Deleted pole still available")
                    report[pole] = response.status_code
            for ns in ["gtfs", "odpt"]:
                data = client.get("/explore/content", params={"id_namespace": ns}).raise_for_status().json()
                report[ns] = len(data["spots"])
                require(report[ns] == 27, "Explore count")
            return health

    report["status"] = pub.publish(s3=store, client=api, bucket="dest", stage_bucket="source",
        function="offline-test", approval_sha256=review, probe=probe, first_day=now.date(), adult_fare=210)
    report["config"] = api.env
    report["writes"] = store.writes
    report["release"] = pub.digest(store.path("dest", pub.STATE).read_bytes())
    report["coverage"] = inspect_feed(store, "dest", json.loads(store.path("dest", pub.STATE).read_bytes()),
                                      lambda archive: trip_counts(archive, now.date(), 8))
    require(all(report["coverage"].values()), "Published coverage gap")
    require(report["release"] == report["health"]["gtfs_release_sha256"], "Release mismatch")
    require(store.writes[-1] == ("dest", pub.STATE), "Activation order")
    (out / (label + "-result.json")).write_bytes(canonical_bytes(report))
    print(report["status"], report["release"], report["stops"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["build", "incident", "current", "same-source"])
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--current", required=True, type=Path)
    parser.add_argument("--inputs", required=True, type=Path)
    opts = parser.parse_args()
    fs = Store(opts.output / "s3")
    if opts.step == "same-source":
        fs = Store(opts.output / "same-source-s3")
        shutil.copytree(opts.output / "s3" / "source", fs.root / "source")
    if opts.step == "build":
        opts.output.mkdir(parents=True, exist_ok=False)
        build(opts.output, fs, opts.inputs, opts.current)
    else:
        rehearse(opts.output, fs, opts.current, opts.step)
