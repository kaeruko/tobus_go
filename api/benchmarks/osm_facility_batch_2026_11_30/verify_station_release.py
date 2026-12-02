"""Compare the exact built release image with the emergency production base.

Local Docker only. Sequential baseline/candidate containers, no rebuild,
no AWS mutation, no changes to existing trial containers. Stop only the new
baseline after its successful measurements; retain candidate and evidence.
"""
import copy
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import socket
import subprocess
import time
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, ProxyHandler

from prepare_station_release import (
    BASE, IMAGE, OUT, ROOT, FOLDER, OVERLAY, PRODUCT, cmd, sha, git_blob, require,
    NETWORK, MAPPING, NETWORK_SHA, MAPPING_SHA, LEGACY_SHA,
)
from check_frozen_station_trial import OUTPUT
from run_frozen_station_trial_http import TRAFFIC_SHA, TRAFFIC_FOLDER
from display_walk_geometry import DisplayWalkGeometry, load_network
from tokyo_osm_walk import CREDIT, CREDIT_URL
from benchmarks.osm_existing_lambda_2026_11_30 import probe
from benchmarks.osm_facility_batch_2026_11_30.http_compare import compare_geometry
from benchmarks.tokyo_few_transfers_arrival_2026_12_01.compare import record

BUILT = "sha256:424708d3fa4f2e61b811981a7950f55f796637b98c0d8ef5b39e5f288c63724a"
REPORT = OUT / "release-http-verification.jsonl"
PORT = 18083
URL = f"http://127.0.0.1:{PORT}"
OPENER = build_opener(ProxyHandler({}))
HEADER = {"X-ToeiGo-Walk-Display": "nonblocking-v1"}
NAMES = ("toeigo-osm-release-baseline-20261202", "toeigo-osm-release-426-20261202")
MEMORY = 3008 * 1024**2


def inspect(name):
    row, = json.loads(cmd("docker", "inspect", name))
    return row


def request(path, body=None, *, new=False):
    headers = {"Content-Type": "application/json"}
    if new:
        headers.update(HEADER)
    req = Request(URL + path, data=None if body is None else json.dumps(body).encode(),
                  headers=headers)
    started = time.perf_counter()
    try:
        with OPENER.open(req, timeout=120) as response:
            value = json.load(response)
    except HTTPError as error:
        error.add_note(error.read().decode("utf-8"))
        raise
    return value, (time.perf_counter() - started) * 1000


def health(name):
    deadline = time.monotonic() + 120
    for attempt in range(240):
        require(inspect(name)["State"]["Running"], f"container exited: {name}")
        require(time.monotonic() < deadline, f"readiness timeout: {name}")
        try:
            value, _ = request("/profile/health")
        except (http.client.RemoteDisconnected, URLError) as error:
            if isinstance(error, URLError) and not isinstance(error.reason, ConnectionRefusedError):
                raise
            # Only transient startup transport failures, same URL and settings.
            if attempt == 239:
                raise
        else:
            if value["ready"] == "ready":
                return value
        time.sleep(0.5)
    raise RuntimeError(f"readiness not reached: {name}")


def start(name, image, expected, inputs):
    require(cmd("docker", "image", "inspect", image, "--format", "{{.Id}}") == expected,
            "image identity changed")
    args = ["docker", "run", "-d", "--pull=never", "--name", name,
            "--memory", "3008m", "--memory-swap", "3008m", "--cpus", "1.7",
            "--read-only", "--tmpfs", "/tmp:rw,nosuid,size=512m",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "-p", f"127.0.0.1:{PORT}:8080",
            "--mount", f"type=bind,source={inputs},target=/inputs,readonly",
            "--mount", f"type=bind,source={ROOT / 'api/benchmarks/osm_existing_lambda_2026_11_30/serve.py'},target=/benchmark.py,readonly",
            "--entrypoint", "/var/lang/bin/python", image, "/benchmark.py"]
    cid = cmd(*args)
    require(inspect(name)["Id"] == cid and inspect(name)["Image"] == expected,
            "started image mismatch")
    return cid


def project(payload):
    result = copy.deepcopy(payload)
    for candidate in result["candidates"]:
        if "route_geometry" not in candidate:
            continue
        geometry = candidate["route_geometry"]
        if any(s["kind"] in ("bus", "rail") for s in geometry):
            candidate["route_geometry"] = [s for s in geometry if s["kind"] != "walk"]
        for seg in candidate["route_geometry"]:
            for side in ("start", "end"):
                for key in ("station_id", "facility_id"):
                    seg.pop(f"{side}_{key}", None)
    return probe.normalized(result)


def main():
    require(not REPORT.exists(), f"report already exists: {REPORT}")
    require(cmd("git", "branch", "--show-current") == "main", "main required")
    for path in OVERLAY:
        require(git_blob("HEAD", "api/" + path) == git_blob(PRODUCT, "api/" + path),
                f"release code changed: {path}")
    prep = json.loads((OUT / "prepare-result.json").read_bytes())
    require(prep["status"] == "PASS" and prep["image_id"] == BUILT
            and prep["network_sha256"] == NETWORK_SHA and prep["mapping_sha256"] == MAPPING_SHA
            and prep["legacy_sha256"] == LEGACY_SHA and prep["production_changed"] is False,
            "prepare evidence mismatch")
    require(sha(NETWORK) == NETWORK_SHA and sha(MAPPING) == MAPPING_SHA, "trial files changed")
    inputs = TRAFFIC_FOLDER / "traffic-inputs"
    for name, digest in TRAFFIC_SHA.items():
        require(sha(inputs / name) == digest, f"traffic input mismatch: {name}")
    require(not set(NAMES) & set(cmd("docker", "ps", "-a", "--format", "{{.Names}}").splitlines()),
            "verification container already exists")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", PORT))
    limits = [inspect(name)["HostConfig"]["Memory"] for name in
              cmd("docker", "ps", "--format", "{{.Names}}").splitlines()]
    require(all(x > 0 for x in limits), "unbounded running container")
    require(int(cmd("docker", "info", "--format", "{{.MemTotal}}")) >= sum(limits) + MEMORY,
            "insufficient Docker memory reservation; no containers stopped")
    previous = [json.loads(line) for line in
                (FOLDER / "few-transfers-arrival-comparison-2026-12-01.jsonl").read_text(encoding="utf-8").splitlines()]
    require(previous[-1]["kind"] == "summary" and previous[-1]["status"] == "pass", "incomplete saved route corpus")
    requests = {(r["case"], r["request"]["pref"]): r["request"] for r in previous
                if r["kind"] == "request" and r["server"] == "before"}
    responses = {(r["case"], r["pref"]): r["payload"] for r in previous
                 if r["kind"] == "response" and r["server"] == "before"}
    require(len(requests) == 20 and requests.keys() == responses.keys(), "route corpus mismatch")
    history = [json.loads(line) for line in (OUTPUT / "http-integration-resume.jsonl").read_text(encoding="utf-8").splitlines()]
    require(history[-1]["kind"] == "summary" and history[-1]["status"] == "PASS", "missing successful HTTP trial")
    geometry = [r for r in history if r["kind"] == "geometry"]
    require(len(geometry) == 78, "expected 78 geometry cases")
    ordinary = [r for r in geometry if r["label"].startswith("existing-")
                and not any(k.endswith("_facility_id") for k in r["query"])]
    require(len(ordinary) == 12, "expected 12 ordinary legacy cases")
    mapping = json.loads(MAPPING.read_bytes())["mapping"]
    network = load_network(NETWORK, NETWORK_SHA)
    service = DisplayWalkGeometry(network)
    catalog_expected = dict(schema="display_walk_facilities_catalog/v1", source="openstreetmap",
                            attribution=CREDIT, license_url=CREDIT_URL,
                            groups=service.facilities.group_catalog())
    del service, network
    def geo(row, new):
        return request("/display/walk-geometry?" + urlencode(row["query"]), new=new)
    with REPORT.open("x", encoding="utf-8") as log:
        record(log, kind="manifest", image_id=BUILT, base_id=prep["base_id"], port=PORT,
               network_sha256=NETWORK_SHA, mapping_sha256=MAPPING_SHA)
        cid = start(NAMES[0], BASE, prep["base_id"], inputs)
        record(log, kind="container", role="baseline", id=cid)
        record(log, kind="health", role="baseline", payload=health(NAMES[0]))
        old_routes, old_geometry = {}, {}
        for key, query in requests.items():
            payload, ms = request("/route", query)
            record(log, kind="baseline_route", case=key, ms=ms, payload=payload)
            old_routes[key] = probe.normalized(payload)
        for row in ordinary:
            payload, ms = geo(row, False)
            record(log, kind="baseline_geometry", label=row["label"], ms=ms, payload=payload)
            old_geometry[row["label"]] = payload
        record(log, kind="baseline_health_after", payload=health(NAMES[0]))
        require(inspect(NAMES[0])["Id"] == cid, "baseline identity changed")
        cmd("docker", "stop", cid)
        record(log, kind="baseline_stopped", id=cid)
        print("Production baseline captured (20 route, 12 geometry).", flush=True)
        cid = start(NAMES[1], IMAGE, BUILT, inputs)
        record(log, kind="container", role="candidate", id=cid)
        record(log, kind="health", role="candidate", payload=health(NAMES[1]))
        old_catalog, ms = request("/display/walk-facilities")
        record(log, kind="legacy_catalog", ms=ms, payload=old_catalog)
        require(all(not g["id"].startswith("osm-station-partition-") for g in old_catalog["groups"]),
                "legacy catalog contains new partition IDs")
        new_catalog, ms = request("/display/walk-facilities", new=True)
        record(log, kind="new_catalog", ms=ms, payload=new_catalog)
        require(new_catalog == catalog_expected and len(new_catalog["groups"]) == 426, "new catalog mismatch")
        repeat, _ = request("/display/walk-facilities")
        require(repeat == old_catalog, "legacy catalog changed after new load")
        ulps = []
        for row in geometry:
            if row["label"] in old_geometry:
                payload, ms = geo(row, False)
                record(log, kind="legacy_geometry", label=row["label"], ms=ms, payload=payload)
                ulps.extend(dict(protocol="legacy", label=row["label"], **d)
                            for d in compare_geometry(old_geometry[row["label"]], payload))
            payload, ms = geo(row, True)
            record(log, kind="new_geometry", label=row["label"], ms=ms, payload=payload)
            ulps.extend(dict(protocol="new", label=row["label"], **d)
                        for d in compare_geometry(row["payload"], payload))
        print("Both geometry protocols: PASS", flush=True)
        mapped = 0
        for key, query in requests.items():
            old, ms = request("/route", query)
            record(log, kind="legacy_route", case=key, ms=ms, payload=old)
            require(probe.normalized(old) == old_routes[key], f"legacy route mismatch: {key}")
            new, ms = request("/route", query, new=True)
            record(log, kind="new_route", case=key, ms=ms, payload=new)
            require(project(new) == old_routes[key], f"new route projection mismatch: {key}")
            expected = copy.deepcopy(responses[key])
            for c in expected["candidates"]:
                for seg in c["route_geometry"]:
                    for side in ("start", "end"):
                        sid = seg.get(side + "_station_id")
                        if sid in mapping:
                            seg[side + "_facility_id"] = mapping[sid]
            require(probe.normalized(new) == probe.normalized(expected), f"new full route mismatch: {key}")
            for c in new["candidates"]:
                for seg in c["route_geometry"]:
                    mapped += sum(side + "_facility_id" in seg for side in ("start", "end"))
            print(f"{key}: both protocols PASS", flush=True)
        require(mapped > 0, "no automatic station endpoints exercised")
        # Exercise both loaded databases under bounded mixed traffic.
        tasks = [(ordinary[i % len(ordinary)], False) if i % 2 == 0
                 else (geometry[i % len(geometry)], True) for i in range(32)]
        def concurrent(item):
            row, new = item
            payload, ms = geo(row, new)
            want = row["payload"] if new else old_geometry[row["label"]]
            differences = compare_geometry(want, payload)
            return dict(label=row["label"], new=new, ms=ms, differences=differences)
        with ThreadPoolExecutor(max_workers=8) as pool:
            parallel = list(pool.map(concurrent, tasks))
        record(log, kind="parallel", rows=parallel)
        final = health(NAMES[1])
        peak = int(final["memory"]["memory.peak"])
        require(peak < MEMORY, "candidate reached memory limit")
        result = dict(status="PASS", image_id=BUILT, container=NAMES[1], port=PORT,
                      legacy_route_cases=20, new_route_cases=20, legacy_geometry_cases=12,
                      new_geometry_cases=78, concurrent_geometry_cases=32,
                      legacy_catalog_groups=len(old_catalog["groups"]), new_catalog_groups=426,
                      mapped_station_endpoints=mapped, accepted_offset_differences=ulps,
                      health=final, production_changed=False)
        record(log, kind="summary", **result)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
