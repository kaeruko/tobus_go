"""Copy to probe.py in disposable staging images only. No public trigger."""
import asyncio
import datetime as dt
import json
import logging
import os
import shutil
import threading
import time
import uuid
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import boto3

instance = uuid.uuid4().hex
calls = 0
client = boto3.client
io = []


def measured(service, *args, **kwargs):
    c = client(service, *args, **kwargs)
    if service != "s3":
        return c
    download, upload = c.download_file, c.put_object

    def read(bucket, key, path):
        download(bucket, key, path)
        io.append(["get", key, os.stat(path).st_size])

    def write(**params):
        result = upload(**params)
        io.append(["put", params["Key"], params["Body"].tell()])
        return result

    c.download_file, c.put_object = read, write
    return c


def request(ctx, path, query=None, body=None, expected=200):
    import server
    method = "GET" if body is None else "POST"
    event = dict(version="2.0", rawPath=path, rawQueryString=urlencode(query or {}),
                 headers={"host": "stage.local", "content-type": "application/json"},
                 requestContext={"http": dict(method=method, path=path, sourceIp="127.0.0.1")},
                 body=json.dumps(body) if body else "", isBase64Encoded=False)
    response = server.handler(event, ctx)
    if response["statusCode"] != expected:
        raise ValueError((path, response["statusCode"], response["body"][:180]))
    return json.loads(response["body"])


def api(event, ctx):
    import server
    if event.get("fault"):
        return request(ctx, "/healthz", expected=503)
    ready = request(ctx, "/healthz")
    elapsed = time.perf_counter()
    state = server.app.state
    result = dict(manifest=ready["gtfs_stage_manifest_sha256"])
    if event.get("current"):
        return current_feed(ctx, state, result, event)
    state.route_engine.dependencies = replace(state.route_engine.dependencies,
        now=lambda: dt.datetime(2026, 12, 29, 7, 15, tzinfo=ZoneInfo("Asia/Tokyo")))
    a, b = [state.native_explore.stops[k] for k in ("2598-04", "2589-03")]
    payload = dict(alat=a["lat"], alon=a["lon"], blat=b["lat"], blon=b["lon"],
                   target_date_str="2026-12-29", start_time="07:20", pref="time",
                   transport_scope=["toei_bus"], bus_only=True, limit=1, fare_policy_id="normal")
    start = time.perf_counter()
    route = request(ctx, "/route", body=event.get("route", payload))
    result["route_ms"] = (time.perf_counter()-start)*1000
    result["ready_ms"] = (elapsed-begin)*1000
    result["route"] = route["candidates"][0]
    if event.get("detail"):
        for day in [28, 29, 30]:
            for pole in ["2598-04", "2589-03"]:
                r = request(ctx, "/bus/next", dict(pole_id=pole, route_id="191",
                    date=f"2026-12-{day}", time="00:00", include_all="true"))
                result[pole+str(day)] = [t for d in r["destinations"] for t in d["all_times"]]
        for ns in ["gtfs", "odpt"]:
            result[ns] = request(ctx, "/explore/content", dict(id_namespace=ns))
        rows = asyncio.get_event_loop().run_until_complete(
            state.realtime_provider.vehicle_positions(force_refresh=True))
        result["rt"] = len(rows)
        if rows:
            if any(r["static_manifest_sha256"] != result["manifest"] for r in rows):
                raise ValueError("RT generation")
            request(ctx, "/bus/location", {k: rows[0][k] for k in ("route_id","trip_id","vehicle_id")})
    return result


def current_feed(ctx, state, result, event):
    from toei_gtfs_topology_v2 import stop_key
    from app.tokyo_runtime_fast import gtfs_repo
    for pole in ("2598-04", "2589-03"):
        if (pole in state.native_explore.stops or pole in gtfs_repo.stops or
                ("phys", stop_key(pole)) in state.G):
            raise ValueError("stale pole " + pole)
        result[pole] = request(ctx, "/bus/next", dict(pole_id=pole, route_id="191",
                               date="2026-12-30", time="00:00"), expected=400)
    for pole, route in [("0307-04", "081"), ("odpt.BusstopPole:Toei.KasaiStation.307.4",
                                             "odpt.Busroute:Toei.Aki26")]:
        result[pole] = request(ctx, "/bus/next", dict(pole_id=pole, route_id=route,
                              date="2026-12-30", time="00:00", include_all="true"))
    if event.get("route"):
        result["route"] = request(ctx, "/route", body=event["route"])
    if event.get("rt"):
        rows = asyncio.get_event_loop().run_until_complete(
            state.realtime_provider.vehicle_positions(force_refresh=True))
        if any(r["static_manifest_sha256"] != result["manifest"] for r in rows):
            raise ValueError("RT generation")
        result["rt"] = len(rows)
    return result


def handler(event, context):
    global calls, begin
    if not os.environ["S3_GTFS_NATIVE_STAGING_BUCKET"].startswith("toeigo-v3check-"):
        raise ValueError("stage only")
    begin = time.perf_counter()
    logging.getLogger("httpx").setLevel(logging.WARNING)
    calls += 1
    io.clear()
    boto3.client = measured
    stop = threading.Event()
    disk = [shutil.disk_usage("/tmp").used]

    def sample():
        while not stop.wait(.02):
            disk[0] = max(disk[0], shutil.disk_usage("/tmp").used)

    worker = threading.Thread(target=sample)
    worker.start()
    try:
        if os.environ["KIND"] == "weekly":
            import toei_gtfs_stage_refresh as weekly
            if os.environ["REPLAY"] == "yes":
                from gtfs_refresh import DownloadResult
                def replay(self, url, headers, destination):
                    shutil.copyfile("/opt/candidate.zip", destination)
                    return DownloadResult(200, sha256=weekly.sha256_file(destination),
                                          size=os.stat(destination).st_size)
                weekly.UrllibDownloader.download = replay
            result = weekly.lambda_handler({}, context)
        else:
            if os.environ["REPLAY"] == "yes":
                import app.services.toei_native_stage_realtime as rt
                async def recorded():
                    return Path("/opt/toei-rt.pb").read_bytes()
                orig = rt.NativeStageRealtimeRefresh
                if calls == 1:
                    rt.NativeStageRealtimeRefresh = lambda assets: orig(assets, fetch_bytes=recorded)
            result = api(event, context)
    finally:
        stop.set()
        worker.join()
        boto3.client = client
    return dict(result=result, disk=disk[0], io=io, instance=instance, calls=calls)
