"""Run the full weekly stage handler and boot against local fake S3, not AWS."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import replace
import datetime as dt
from zoneinfo import ZoneInfo
import base64
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from app import routes, tokyo_runtime_fast
from app.explore_content_routes import register_explore_content_routes
from app.services.toei_native_stage_realtime import NativeStageRealtimeRefresh
from gtfs_refresh import DownloadResult
from gtfs_state import sha256_file
from toei_gtfs_native_stage import MODE, FAST_MODE, PREFIX, load_stage_manifest
from toei_gtfs_release_manifest import artifact_key, canonical_bytes
from toei_gtfs_stage_refresh import REFERENCE_ENV, builder_code_sha256, refresh_stage


def peak_rss_kib():
    if sys.platform == "win32":
        import psutil

        return psutil.Process().memory_info().peak_wset // 1024

    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak // 1024 if sys.platform == "darwin" else peak


class LocalS3:
    def __init__(self, root):
        self.root = Path(root)
        self.writes = []
        self.reads = []

    def path(self, bucket, key):
        return self.root / bucket / key

    def download_file(self, bucket, key, filename):
        source = self.path(bucket, key)
        shutil.copyfile(source, filename)
        self.reads.append((bucket, key, source.stat().st_size))

    def list_objects_v2(self, *, Bucket, Prefix, MaxKeys):
        p = self.path(Bucket, Prefix)
        return {"Contents": [{"Key": Prefix}]} if p.is_file() else {"Contents": []}

    def put_object(self, *, Bucket, Key, Body, IfNoneMatch, ChecksumSHA256):
        assert IfNoneMatch == "*"
        p = self.path(Bucket, Key)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as f:
            shutil.copyfileobj(Body, f)
        assert base64.b64encode(bytes.fromhex(sha256_file(str(p)))).decode() == ChecksumSHA256
        self.writes.append((Bucket, Key))


class LocalDownload:
    def __init__(self, source):
        self.source = Path(source)

    def download(self, url, headers, destination):
        assert headers == {}
        shutil.copyfile(self.source, destination)
        return DownloadResult(200, sha256=sha256_file(destination), size=self.source.stat().st_size)


def require(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "rail-reference-graph", "legacy-alias-reference", "editorial-bindings", "rt"):
        p.add_argument("--" + name, required=True, type=Path)
        p.add_argument("--" + name + "-sha256", required=True)
    p.add_argument("--revision", required=True)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument("--stage-mode", choices=(MODE, FAST_MODE), default=MODE)
    p.add_argument("--check-route", action="store_true", help="Also replay the incident route with fixed JST clock")
    p.add_argument("--resume-weekly", type=Path)
    p.add_argument("--resume-manifest-sha256")
    a = p.parse_args()
    require(bool(a.resume_weekly) == bool(a.resume_manifest_sha256),
            "Both explicit resume inputs are required")
    out = a.output_dir
    out.mkdir(parents=True, exist_ok=False)
    for name in ("source", "rail_reference_graph", "legacy_alias_reference", "editorial_bindings", "rt"):
        require(sha256_file(str(getattr(a, name))) == getattr(a, name + "_sha256"),
                f"Input SHA mismatch: {name}")
    bucket = "isolated-stage"
    env = {"TOEI_GTFS_NATIVE_MODE": a.stage_mode, "S3_GTFS_NATIVE_STAGING_BUCKET": bucket,
           "S3_BUCKET_NAME": "production-not-present", "ODPT_API_TOKEN": "offline-test-token",
           "TOEI_STAGE_BUILDER_REVISION": a.revision,
           "TOEI_STAGE_BUILDER_CODE_SHA256": builder_code_sha256()}
    if a.resume_weekly is not None:
        s3 = LocalS3(a.resume_weekly / "s3")
        path = s3.path(bucket, PREFIX + a.resume_manifest_sha256 + ".json")
        stage = load_stage_manifest(path.read_bytes(), a.resume_manifest_sha256, expected_mode=a.stage_mode)
        require(stage.draft.data["sha256"] == a.source_sha256
                and stage.draft.data["builder_code_sha256"] == env["TOEI_STAGE_BUILDER_CODE_SHA256"],
                "Resume source or builder code mismatch")
        result = {"status": "staged_only", "manifest_sha256": stage.sha256,
                  "source_sha256": a.source_sha256, "api_pins_not_applied": stage.pins(),
                  "production_publication": False, "resumed": True}
        elapsed = None
        object_keys = sorted(str(p.relative_to(s3.root / bucket)) for p in
                             (s3.root / bucket).rglob("*") if p.is_file())
    else:
        s3 = LocalS3(out / "s3")
        for name, key in REFERENCE_ENV.items():
            sha = getattr(a, name + "_sha256")
            env[key] = sha
            path = s3.path(bucket, artifact_key(name, sha, sha))
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(getattr(a, name), path)
        started = time.perf_counter()
        result = refresh_stage(s3=s3, downloader=LocalDownload(a.source), environ=env, directory=out / "weekly")
        elapsed = time.perf_counter() - started
        require(s3.writes[-1][1].startswith(PREFIX)
                and all(b == bucket and not k.endswith("state.json") for b, k in s3.writes),
                "Stage wrote an active pointer or outside staging")
        object_keys = sorted(str(p.relative_to(s3.root / bucket)) for p in
                             (s3.root / bucket).rglob("*") if p.is_file())
        (out / "weekly-report.json").write_bytes(canonical_bytes(
            {"result": result, "seconds": elapsed, "writes": s3.writes}))
    pins = result["api_pins_not_applied"]
    async def recorded_feed():
        return a.rt.read_bytes()

    async def no_maintenance(manager, *, bus_refresh):
        # No real network access in this replay.
        return None

    s3.reads.clear()
    app = FastAPI()
    app.state.city_key = "tokyo"
    app.state.runtime_mode = "lambda"
    app.state.loading_status = "starting-unset"
    started = time.perf_counter()
    with patch.dict("os.environ", {**env, **pins, "DATA_DIR": str(out / "runtime-data")}), \
            patch("boto3.client", return_value=s3), \
            patch("app.services.toei_native_stage_realtime.NativeStageRealtimeRefresh",
                  side_effect=lambda assets: NativeStageRealtimeRefresh(assets, fetch_bytes=recorded_feed)), \
            patch.object(tokyo_runtime_fast, "fetch_realtime_data_loop", no_maintenance):
        asyncio.run(tokyo_runtime_fast.setup_on_startup(app, "lambda"))
    boot_s = time.perf_counter() - started
    routes.register_routes(app)
    register_explore_content_routes(app)
    report = {"weekly_seconds": elapsed, "runtime_startup_seconds": boot_s,
              "runtime_download_bytes": sum(row[2] for row in s3.reads),
              "runtime_downloads": s3.reads,
              "process_peak_rss_kib_at_ready": peak_rss_kib(),
              "stage": result, "writes_this_process": s3.writes,
              "stage_object_keys": object_keys, "incident": {}, "explore_spots": {}}
    with TestClient(app) as client:
        r = client.get("/healthz")
        require(r.status_code == 200 and r.json()["gtfs_stage_manifest_sha256"] == result["manifest_sha256"],
                r.text)
        report["healthz"] = r.json()
        for date, count in (("2026-12-28", 0), ("2026-12-29", 6), ("2026-12-30", 0)):
            report["incident"][date] = {}
            for pole in ("2598-04", "2589-03"):
                r = client.get("/bus/next", params={"pole_id": pole, "route_id": "191",
                              "date": date, "time": "00:00", "include_all": True})
                require(r.status_code == 200, r.text)
                times = sorted(t for d in r.json()["destinations"] for t in d["all_times"])
                require(len(times) == count, f"{pole} {date}: {times}")
                report["incident"][date][pole] = times
        for namespace in ("gtfs", "odpt"):
            r = client.get("/explore/content", params={"id_namespace": namespace})
            require(r.status_code == 200, r.text)
            report["explore_spots"][namespace] = len(r.json()["spots"])
        if a.check_route:
            # Match the original real-data route regression's controlled clock.
            # Only its time dependency changes; startup used the actual adapter.
            app.state.route_engine.dependencies = replace(app.state.route_engine.dependencies,
                now=lambda: dt.datetime(2026, 12, 29, 7, 15, tzinfo=ZoneInfo("Asia/Tokyo")))
            origin = app.state.native_explore.stops["2598-04"]
            destination = app.state.native_explore.stops["2589-03"]
            response = client.post("/route", json={
                "alat": origin["lat"], "alon": origin["lon"],
                "blat": destination["lat"], "blon": destination["lon"],
                "target_date_str": "2026-12-29", "start_time": "07:20", "pref": "time",
                "transport_scope": ["toei_bus"], "bus_only": True, "limit": 1,
                "fare_policy_id": "normal"})
            (out / "route-normal.json").write_text(response.text, encoding="utf-8")
            require(response.status_code == 200, response.text)
            require(response.headers["X-ToeiGo-GTFS-SHA256"] == a.source_sha256, "Route version mismatch")
            rides = [(candidate, step) for candidate in response.json()["candidates"]
                     for step in candidate["steps"] if step["kind"] == "bus"]
            require(bool(rides), "Incident route returned no bus ride")
            candidate, step = rides[0]
            require((step["route_id"], step["departureStopId"], step["arrivalPoleId"], candidate["rides"])
                    == ("191", "2598-04", "2589-03", 1), f"Wrong incident route: {step}")
            report["route"] = {"http_status": response.status_code, "route_id": step["route_id"],
                               "origin": step["departureStopId"], "destination": step["arrivalPoleId"],
                               "rides": candidate["rides"], "trip_id": step["trip_id"]}
        rows = asyncio.run(app.state.realtime_provider.vehicle_positions(force_refresh=True))
        require(rows and all(row["static_manifest_sha256"] == result["manifest_sha256"] for row in rows),
                "Wrong RT generation")
        report["rt_accepted"] = len(rows)
        row = rows[0]
        r = client.get("/bus/location", params={"route_id": row["route_id"],
                           "trip_id": row["trip_id"], "vehicle_id": row["vehicle_id"]})
        require(r.status_code == 200, r.text)
        report["rt_http_status"] = r.status_code
    (out / "report.json").write_bytes(canonical_bytes(report))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
