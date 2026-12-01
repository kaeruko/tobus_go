"""Start and verify a separate local 245-station trial container.

No build, pull, cloud calls, stop/remove of existing containers, or data writes
outside a new exclusive local evidence report. On failure retain diagnostics.
"""
import argparse
import copy
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.parse import urlencode

from check_frozen_station_trial import OUTPUT, MAPPING, NETWORK, MAPPING_SHA, NETWORK_SHA
from check_remaining_station_anchors import ROOT, FOLDER, require
from trial_remaining_station_geometry import ENTRANCES
sys.path.insert(0, str(ROOT / "api"))
from benchmarks.tokyo_few_transfers_arrival_2026_12_01.compare import (
    IMAGE, get_json, normalized, record, inspect_response,
)
from benchmarks.osm_facility_batch_2026_11_30.http_compare import compare_geometry
from benchmarks.osm_existing_lambda_2026_11_30.probe import FOLDER as TRAFFIC_FOLDER
from display_walk_geometry import DisplayWalkGeometry, load_network
from tokyo_osm_walk import CREDIT, CREDIT_URL, cell, unpack_tile

NAME = "toeigo-osm-ui-test-245"
PORT = 18082
BASE = f"http://127.0.0.1:{PORT}"
REPORT = OUTPUT / "http-integration.jsonl"
RESUME_REPORT = OUTPUT / "http-integration-resume.jsonl"
OLD = "toeigo-osm-ui-test-arrival"
INHERITED_ENV = ("GOOGLE_MAPS_API_KEY", "ODPT_API_TOKEN")
TRAFFIC_SHA = {
    "app_data.pkl": "ca84a9727f181c9cf0df481515d3bf533ff9126a04329584d0d4d918774132e2",
    "compiled.pkl.gz": "bcfc2b446ab2ad2a8bfafa153cd7a68cc555c6b08cfac83b1a59dfc438e32100",
}
CODE = ("api/tokyo_route_geometry.py", "api/tokyo_route_engine.py", "api/toei_engine.py",
        "api/benchmarks/osm_existing_lambda_2026_11_30/serve.py")


def cmd(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True, encoding="utf-8").strip()


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def state(name):
    row, = json.loads(cmd("docker", "inspect", name))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", action="store_true",
                        help="verify the exact already-created container after startup interruption")
    args = parser.parse_args()
    output_report = RESUME_REPORT if args.resume else REPORT
    require(not output_report.exists(), f"report already exists: {output_report}")
    prior_id = None
    if args.resume:
        prior = [json.loads(line) for line in REPORT.read_text(encoding="utf-8").splitlines()]
        require([r["kind"] for r in prior] == ["manifest", "container", "environment_verified"],
                "previous report is not the expected startup-only interruption")
        require(prior[0]["image"] == IMAGE and prior[0]["network_sha256"] == NETWORK_SHA
                and prior[0]["mapping_sha256"] == MAPPING_SHA and prior[0]["port"] == PORT
                and prior[1]["name"] == NAME, "previous report identity mismatch")
        prior_id = prior[1]["id"]
    require(cmd("git", "branch", "--show-current") == "main", "main required")
    subprocess.run(["git", "diff", "--exit-code", "HEAD", "--", *CODE], cwd=ROOT, check=True)
    subprocess.run(["git", "diff", "--exit-code", "35a6104a521087bc3b9ad74227303e9ecfeb1e01",
                    "--", *CODE[1:]], cwd=ROOT, check=True)
    require(sha(MAPPING) == MAPPING_SHA and sha(NETWORK) == NETWORK_SHA, "trial SHA mismatch")
    mapping = json.loads(MAPPING.read_bytes())["mapping"]
    require(len(mapping) == 245, "unexpected mapping size")
    inputs = TRAFFIC_FOLDER / "traffic-inputs"
    for name, digest in TRAFFIC_SHA.items():
        require(sha(inputs / name) == digest, f"traffic SHA mismatch: {name}")
    old = state(OLD)
    require(old["State"]["Running"] and old["Image"] == IMAGE, "existing trial container mismatch")
    oldenv = dict(x.split("=", 1) for x in old["Config"]["Env"])
    require(oldenv.get("TOKYO_FEW_TRANSFERS_ARRIVAL_SLACK_MIN") == "30"
            and oldenv.get("OSM_STATION_IDENTITY_CANDIDATE") == "/station-identity.json",
            "existing arrival trial configuration mismatch")
    require(old["HostConfig"]["Memory"] == 3008 * 1024**2
            and old["HostConfig"]["NanoCpus"] == 1700000000
            and old["HostConfig"]["ReadonlyRootfs"], "existing trial resource mismatch")
    image, = json.loads(cmd("docker", "image", "inspect", IMAGE))
    require(image["Id"] == IMAGE and image["Architecture"] == "amd64"
            and image["Os"] == "linux", "local image mismatch")
    defaults = dict(x.split("=", 1) for x in image["Config"]["Env"])
    explicit = {
        "OSM_STATION_IDENTITY_CANDIDATE": "/station-identity.json",
        "OSM_DISPLAY_NETWORK_PATH": "/trial-network.json.gz",
        "OSM_DISPLAY_NETWORK_SHA256": NETWORK_SHA,
        "TOKYO_FEW_TRANSFERS_ARRIVAL_SLACK_MIN": "30",
    }
    allowed_overrides = set(explicit) | set(INHERITED_ENV)
    changed = {k for k in oldenv.keys() | defaults.keys() if oldenv.get(k) != defaults.get(k)}
    require(changed <= allowed_overrides,
            f"unexpected reference environment overrides: {sorted(changed - allowed_overrides)}")
    require(all(key in oldenv for key in INHERITED_ENV),
            "missing required reference credential environment variable")
    # Copy only the two explicitly named settings from the local reference.
    # Docker receives values from its process environment, not argv or a file.
    # Never include these values in diagnostics or the saved evidence.
    child_env = os.environ.copy()
    for key in INHERITED_ENV:
        child_env[key] = oldenv[key]
    if not args.resume:
        require(NAME not in cmd("docker", "ps", "-a", "--format", "{{.Names}}").splitlines(),
                f"container already exists: {NAME}")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", PORT))
        running = cmd("docker", "ps", "--format", "{{.Names}}").splitlines()
        required_memory = 3008 * 1024**2
        for name in running:
            limit = state(name)["HostConfig"]["Memory"]
            require(limit > 0, f"running container has no memory limit: {name}")
            required_memory += limit
        total_memory = int(cmd("docker", "info", "--format", "{{.MemTotal}}"))
        require(total_memory >= required_memory, f"Docker memory limit too small for simultaneous trials: {total_memory} < {required_memory}")
    mounts = [(inputs, "/inputs"), (ROOT / CODE[3], "/benchmark.py"),
              (MAPPING, "/station-identity.json"), (NETWORK, "/trial-network.json.gz")]
    mounts += [(ROOT / p, "/var/task/" + p.rsplit("/", 1)[1]) for p in CODE[:3]]
    for path, _ in mounts:
        require(path.exists(), f"missing bind source: {path}")
    command = ["docker", "run", "-d", "--pull=never", "--name", NAME,
               "--memory", "3008m", "--memory-swap", "3008m", "--cpus", "1.7",
               "--read-only", "--tmpfs", "/tmp:rw,nosuid,size=512m",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
               "-p", f"127.0.0.1:{PORT}:8080"]
    for key, value in explicit.items():
        command += ["--env", f"{key}={value}"]
    for key in INHERITED_ENV:
        command += ["--env", key]
    for source, target in mounts:
        command += ["--mount", f"type=bind,source={source},target={target},readonly"]
    command += ["--entrypoint", "/var/lang/bin/python", IMAGE, "/benchmark.py"]
    previous = [json.loads(line) for line in
                (FOLDER / "few-transfers-arrival-comparison-2026-12-01.jsonl").read_text(encoding="utf-8").splitlines()]
    require(previous[-1]["kind"] == "summary" and previous[-1]["status"] == "pass", "incomplete previous report")
    requests = {(r["case"], r["request"]["pref"]): r["request"] for r in previous
                if r["kind"] == "request" and r["server"] == "after"}
    responses = {(r["case"], r["pref"]): r["payload"] for r in previous
                 if r["kind"] == "response" and r["server"] == "after"}
    require(len(requests) == 20 and requests.keys() == responses.keys(), "unexpected saved HTTP cases")
    saved = json.loads((FOLDER / "osm-facility-batch-2026-11-30/docker-validation-1/http-expectations.json").read_text(encoding="utf-8"))
    require(len(saved["cases"]) == 66, "unexpected geometry corpus")
    # No automatic stop, removal, rebuild or alternative server on failure.
    with output_report.open("x", encoding="utf-8") as report:
        record(report, kind="manifest", git_head=cmd("git", "rev-parse", "HEAD"),
               image=IMAGE, network_sha256=NETWORK_SHA, mapping_sha256=MAPPING_SHA, port=PORT,
               resumed=args.resume)
        if args.resume:
            row = state(NAME)
            require(row["Id"] == prior_id and row["Image"] == IMAGE and row["State"]["Running"],
                    "existing container identity mismatch")
            require(row["RestartCount"] == 0, "container restarted since initial creation")
            require(row["Config"]["Entrypoint"] == ["/var/lang/bin/python"]
                    and row["Config"]["Cmd"] == ["/benchmark.py"], "container command mismatch")
            host = row["HostConfig"]
            require(host["Memory"] == 3008 * 1024**2 and host["MemorySwap"] == 3008 * 1024**2
                    and host["NanoCpus"] == 1700000000 and host["ReadonlyRootfs"],
                    "container resource mismatch")
            require(row["NetworkSettings"]["Ports"]["8080/tcp"] ==
                    [{"HostIp": "127.0.0.1", "HostPort": str(PORT)}], "container port mismatch")
            actual_mounts = {m["Destination"]: m for m in row["Mounts"]}
            require(set(actual_mounts) == {target for _, target in mounts},
                    "container bind mount set mismatch")
            require(all(m["Type"] == "bind" and not m["RW"] for m in actual_mounts.values()),
                    "container bind mounts not read-only")
            # Check exact bytes inside the existing container, avoiding host vs
            # Docker Desktop path-format differences. No secret values read.
            expected_files = {target: sha(source) for source, target in mounts if source.is_file()}
            expected_files.update({"/inputs/" + name: digest for name, digest in TRAFFIC_SHA.items()})
            expected_files["/inputs/verification.json"] = sha(inputs / "verification.json")
            probe = ("import hashlib,json,sys; "
                     "print(json.dumps({p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() "
                     "for p in sys.argv[1:]}))")
            actual_files = json.loads(cmd("docker", "exec", NAME, "/var/lang/bin/python",
                                          "-c", probe, *expected_files))
            require(actual_files == expected_files, "existing container mounted file SHA mismatch")
            cid = prior_id
        else:
            cid = subprocess.check_output(command, cwd=ROOT, env=child_env,
                                          text=True, encoding="utf-8").strip()
        record(report, kind="container", id=cid, name=NAME)
        actual_env = dict(x.split("=", 1) for x in state(NAME)["Config"]["Env"])
        expected_env = dict(defaults, **explicit)
        for key in INHERITED_ENV:
            expected_env[key] = oldenv[key]
        require(actual_env == expected_env, "new trial environment mismatch")
        record(report, kind="environment_verified", inherited_names=list(INHERITED_ENV))
        if args.resume:
            health, _ = get_json(BASE, "/profile/health")
            require(health["ready"] == "ready", "existing container is not ready")
            print(f"Resumed verified {NAME} on {BASE}", flush=True)
        else:
            print(f"Started {NAME} on {BASE}", flush=True)
            deadline = time.monotonic() + 120
            while True:
                current = state(NAME)["State"]
                require(current["Running"], f"container exited: {current}")
                require(time.monotonic() < deadline, "container readiness deadline exceeded")
                try:
                    health, _ = get_json(BASE, "/profile/health")
                except URLError as error:
                    if not isinstance(error.reason, ConnectionRefusedError):
                        raise
                else:
                    if health["ready"] == "ready":
                        break
                time.sleep(0.5)
        record(report, kind="health_before", payload=health)
        catalog, ms = get_json(BASE, "/display/walk-facilities")
        record(report, kind="catalog", elapsed_ms=ms, payload=catalog)
        network = load_network(NETWORK, NETWORK_SHA)
        service = DisplayWalkGeometry(network)
        expected_catalog = dict(schema="display_walk_facilities_catalog/v1", source="openstreetmap",
                                attribution=CREDIT, license_url=CREDIT_URL,
                                groups=service.facilities.group_catalog())
        require(catalog == expected_catalog and len(catalog["groups"]) == 426, "catalog mismatch")
        del service
        def geometry(start, end, args, label):
            query = dict(start_lat=start[0], start_lon=start[1], end_lat=end[0], end_lon=end[1], **args)
            payload, ms = get_json(BASE, "/display/walk-geometry?" + urlencode(query))
            record(report, kind="geometry", label=label, query=query, elapsed_ms=ms, payload=payload)
            return payload
        ulps = []
        for i, row in enumerate(saved["cases"]):
            args = {k: row[k] for k in ("start_facility_id", "end_facility_id") if k in row}
            actual = geometry(row["start"], row["end"], args, f"existing-{i}")
            ulps.extend(dict(case=i, **d) for d in compare_geometry(row["response"], actual))
        print("Existing 66 geometry HTTP cases: PASS", flush=True)
        mapped = 0
        for (case, pref), request in requests.items():
            expected = copy.deepcopy(responses[case, pref])
            for cand in expected["candidates"]:
                for seg in cand["route_geometry"]:
                    if seg["kind"] != "walk":
                        continue
                    for side in ("start", "end"):
                        sid = seg.get(side + "_station_id")
                        if sid in mapping:
                            seg[side + "_facility_id"] = mapping[sid]
                        if pref == "fewTransfers":
                            mapped += sid in mapping
            actual, ms = get_json(BASE, "/route", request)
            record(report, kind="route", case=case, pref=pref, elapsed_ms=ms, payload=actual)
            inspect_response(actual, request, mapping)
            require(normalized(actual) == normalized(expected), f"route response mismatch: {case}/{pref}")
            print(f"{case}/{pref}: PASS", flush=True)
        require(mapped == 79, f"unexpected mapped station endpoints: {mapped}")
        groups = {g["id"]: g for g in network["facilities"]["groups"]}
        count = 0
        for gid, allowed in ENTRANCES.items():
            group = groups[gid]
            station = group["station_points"][0]["point"]
            for entry in group["entrances"]:
                nid, point = entry["node"], tuple(entry["point"])
                neighbors = set()
                for seg in unpack_tile(network["tiles"][cell(point)])[0]:
                    if seg.ground and seg.u == nid and seg.a == point and seg.b != point:
                        neighbors.add(seg.b)
                    if seg.ground and seg.v == nid and seg.b == point and seg.a != point:
                        neighbors.add(seg.a)
                require(len(neighbors) == 1, f"ground neighbor mismatch: {nid}")
                neighbor, = neighbors
                for reverse in (False, True):
                    start, end = (station, neighbor) if reverse else (neighbor, station)
                    args = {"start_facility_id" if reverse else "end_facility_id": gid}
                    result = geometry(start, end, args, f"new-{nid}-{reverse}")
                    require(result["status"] == "available", f"new entrance geometry failed: {nid}")
                    access = result["endpoint_access"][0 if reverse else 1]
                    require(access["facility_id"] == gid and access["osm_node_id"] == nid,
                            f"new entrance mismatch: {nid}")
                    count += 1
        require(count == 12, "unexpected entrance probe count")
        health, _ = get_json(BASE, "/profile/health")
        require(health["ready"] == "ready", "container no longer ready")
        summary = dict(status="PASS", container=NAME, port=PORT, facility_groups=426,
                       existing_geometry_cases=66, accepted_offset_differences=ulps,
                       route_cases=20, mapped_few_transfers_station_endpoints=mapped,
                       new_entrance_geometry_cases=count, health=health,
                       production_mapping_approved=False)
        record(report, kind="summary", **summary)
        print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
