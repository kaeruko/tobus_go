"""Read-only local HTTP comparison. Run from repository root; no cloud calls."""
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / ".automation/few-transfers-arrival-comparison-2026-12-01.jsonl"
CORPUS = ROOT / "api/benchmarks/tokyo_metro_release_2026_10_25/corpus.json"
MAPPING = ROOT / ".automation/station-facility-identity-candidate-2026-12-01.json"
IMAGE = "sha256:6b8fc0ae21c6479d6f670fa5c6e125b4d7069a4af75ca54d753e00aa71f5a1da"
MAPPING_SHA = "45daab9e8f77bed7e2ba1731dc47a00a003b98a146a387b4e9c1397882e17d14"
SERVERS = {"before": ("toeigo-osm-ui-test-auto", "http://127.0.0.1:18080"),
           "after": ("toeigo-osm-ui-test-arrival", "http://127.0.0.1:18081")}
SLACK = 30
OPENER = build_opener(ProxyHandler({}))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, encoding="utf-8")


def verify_containers():
    configs = {}
    for name, (container, _) in SERVERS.items():
        row, = json.loads(docker("inspect", container))
        require(row["State"]["Running"], f"{name}: not running")
        require(row["Image"] == IMAGE, f"{name}: wrong image {row['Image']}")
        require(row["HostConfig"]["Memory"] == 3008 * 1024 * 1024,
                f"{name}: unexpected memory limit")
        require(row["HostConfig"]["NanoCpus"] == 1700000000,
                f"{name}: unexpected CPU limit")
        require(row["HostConfig"]["ReadonlyRootfs"], f"{name}: root filesystem is writable")
        env = dict(s.split("=", 1) for s in row["Config"]["Env"])
        require(env.get("OSM_STATION_IDENTITY_CANDIDATE") == "/station-identity.json",
                f"{name}: identity trial not enabled")
        require(env.get("TOKYO_FEW_TRANSFERS_ARRIVAL_SLACK_MIN") ==
                (str(SLACK) if name == "after" else None),
                f"{name}: wrong arrival trial setting")
        mounts = {m["Destination"]: m for m in row["Mounts"]}
        for target in ("/inputs", "/benchmark.py", "/station-identity.json",
                       "/var/task/tokyo_route_geometry.py", "/var/task/tokyo_route_engine.py"):
            require(not mounts[target]["RW"], f"{name}: writable {target}")
        configs[name] = mounts
    for target in ("/inputs", "/benchmark.py", "/station-identity.json",
                   "/var/task/tokyo_route_geometry.py", "/var/task/tokyo_route_engine.py"):
        require(configs["before"][target]["Source"] == configs["after"][target]["Source"],
                f"different input mount: {target}")
    target = "/var/task/toei_engine.py"
    require(target not in configs["before"], "baseline engine unexpectedly mounted")
    require(not configs["after"][target]["RW"], "trial engine mount writable")


def get_json(base, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = Request(base + path, data=data, headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    try:
        with OPENER.open(req, timeout=45) as response:
            raw = response.read()
    except HTTPError as error:
        # Preserve status, exact HTTP response and original exception.
        error.add_note(error.read().decode("utf-8"))
        raise
    return json.loads(raw), (time.perf_counter() - start) * 1000


def record(stream, **row):
    stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
    stream.flush()


def clock(value):
    h, m = map(int, value.split(":"))
    require(0 <= h <= 47 and 0 <= m <= 59, f"invalid clock {value!r}")
    return h * 60 + m


def normalized(value):
    # Only generated step IDs are excluded from exact time-mode comparison.
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items() if k != "step_id"}
    if isinstance(value, list):
        return [normalized(v) for v in value]
    return value


def inspect_response(payload, request, mapping):
    meta = payload["meta"]
    require(meta["realtime_applied"] is False, "realtime unexpectedly applied")
    require(meta["transport_scope"] == sorted(request["transport_scope"]), "scope mismatch")
    require(meta["estimated_transfers_enabled"] is False, "unexpected estimated transfers")
    require(meta.get("truncated") is not True, f"partial search: {meta}")
    candidates = payload["candidates"]
    require(isinstance(candidates, list) and len(candidates) <= request["limit"], "candidate limit")
    rows = []
    for cand in candidates:
        duration = cand["total_time"]
        require(type(duration) is int and duration >= 0, f"invalid duration: {duration}")
        require((clock(request["start_time"]) + duration) % 1440 ==
                clock(cand["arrival_time"]) % 1440, f"duration/arrival mismatch: {cand['id']}")
        rides = [s for s in cand["steps"] if s["kind"] in ("bus", "rail")]
        require(cand["transfers"] == max(0, len(rides) - 1), "transfer count mismatch")
        bus = [s for s in rides if s["kind"] == "bus"]
        trips = [s["trip_id"] for s in bus]
        require(all(isinstance(t, str) and t for t in trips), "missing bus trip ID")
        duplicate_bus = len(trips) != len(set(trips))
        exact_signature = [(s["trip_id"], s["departureStopId"], s["arrivalPoleId"])
                           for s in bus]
        station_ids = []
        for seg in cand["route_geometry"]:
            if seg["kind"] != "walk":
                continue
            for side in ("start", "end"):
                station = seg.get(side + "_station_id")
                facility = seg.get(side + "_facility_id")
                if station is None:
                    require(facility is None, "facility without station identity")
                    continue
                require(facility == mapping.get(station), f"facility mapping mismatch: {station}")
                station_ids.append({"station_id": station, "facility_id": facility})
        rows.append({"id": cand["id"], "duration": duration,
                     "arrival": cand["arrival_time"], "transfers": cand["transfers"],
                     "walk_m": cand["walking_distance_meters"],
                     "duplicate_bus_trip": duplicate_bus, "bus_signature": exact_signature,
                     "station_ids": station_ids})
    return rows


def make_cases():
    base = json.loads(CORPUS.read_text(encoding="utf-8"))
    require(base["schema"] == "tokyo_metro_release_corpus/v1", "corpus schema changed")
    cases = [{"name": "court", "origin": [35.675124, 139.752749],
              "destination": [35.6810221, 139.76889409999998],
              "scope": ["toei_bus", "toei_subway"], "date": "2026-12-02", "time": "08:11"}]
    for item in base["matrix_cases"]:
        cases.append(dict(item, date="2026-12-02"))
    metro = next(item for item in cases if item["name"] == "tokyo_metro_only")
    cases.append(dict(metro, name="metro_saturday", date="2026-12-05"))
    cases.append(dict(metro, name="metro_late", time="23:20"))
    return cases


def main():
    require("TOKYO_FEW_TRANSFERS_ARRIVAL_SLACK_MIN" not in os.environ,
            "host test environment must not enable the trial")
    require(OUTPUT.parent.is_dir(), f"missing output folder: {OUTPUT.parent}")
    raw = MAPPING.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MAPPING_SHA, "station mapping SHA mismatch")
    mapping = json.loads(raw)["mapping"]
    require(len(mapping) == 206, "station map size mismatch")
    verify_containers()
    cases = make_cases()
    print(f"Writing {OUTPUT}", flush=True)
    # Exclusive creation preserves any previous report. Each response is recorded
    # before assertions; a failure leaves evidence and the original traceback.
    with OUTPUT.open("x", encoding="utf-8") as stream:
        record(stream, kind="manifest", slack=SLACK, cases=cases, image=IMAGE,
               mapping_sha256=MAPPING_SHA, git_head=subprocess.check_output(
                   ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
        for label, (_, base) in SERVERS.items():
            health, _ = get_json(base, "/profile/health")
            record(stream, kind="health_before", server=label, payload=health)
            require(health["ready"] == "ready", f"{label}: not ready")
        elapsed = {key: [] for key in ("before_time", "after_time",
                                      "before_fewTransfers", "after_fewTransfers")}
        mapped = unmapped = 0
        for case in cases:
            body = {"alat": case["origin"][0], "alon": case["origin"][1],
                    "blat": case["destination"][0], "blon": case["destination"][1],
                    "transport_scope": case["scope"], "bus_only": False,
                    "start_time": case["time"], "target_date_str": case["date"],
                    "limit": 5, "accept_experimental_transfer_model": False}
            responses, rows = {}, {}
            for pref in ("time", "fewTransfers"):
                for label, (_, base) in SERVERS.items():
                    key = label + "_" + pref
                    request = dict(body, pref=pref)
                    print(f"{case['name']} {key}", flush=True)
                    record(stream, kind="request", case=case["name"], server=label,
                           request=request)
                    payload, ms = get_json(base, "/route", request)
                    record(stream, kind="response", case=case["name"], server=label,
                           pref=pref, elapsed_ms=ms, payload=payload)
                    elapsed[key].append(ms)
                    responses[key] = payload
                    rows[key] = inspect_response(payload, request, mapping)
            require(normalized(responses["before_time"]) == normalized(responses["after_time"]),
                    f"{case['name']}: fastest response changed")
            fast, before, after = rows["before_time"], rows["before_fewTransfers"], rows["after_fewTransfers"]
            require(len(fast) <= 1, "time returned more than one candidate")
            if not fast:
                require(not before and not after, f"{case['name']}: inconsistent reachability")
            else:
                ceiling = fast[0]["duration"] + SLACK
                require(bool(after), f"{case['name']}: lost reachable route")
                require(all(fast[0]["duration"] <= r["duration"] <= ceiling for r in after),
                        f"{case['name']}: arrival constraint failed")
                require(all(not r["duplicate_bus_trip"] for r in after),
                        f"{case['name']}: repeated bus trip in trial candidates")
                feasible_before = [r["transfers"] for r in before
                                   if r["duration"] <= ceiling and not r["duplicate_bus_trip"]]
                if feasible_before:
                    require(after[0]["transfers"] <= min(feasible_before),
                            f"{case['name']}: worse transfer count than feasible baseline")
            for row in after:
                for identity in row["station_ids"]:
                    if identity["facility_id"] is None:
                        unmapped += 1
                    else:
                        mapped += 1
            record(stream, kind="case_summary", case=case["name"], rows=rows)
            print(f"  PASS: before={[(r['arrival'], r['transfers']) for r in before]} "
                  f"after={[(r['arrival'], r['transfers']) for r in after]}", flush=True)
        for label, (_, base) in SERVERS.items():
            health, _ = get_json(base, "/profile/health")
            record(stream, kind="health_after", server=label, payload=health)
        summary = {k: {"n": len(v), "median_ms": statistics.median(v),
                       "max_ms": max(v)} for k, v in elapsed.items()}
        record(stream, kind="summary", status="pass", cases=len(cases),
               latency=summary, mapped_station_endpoints=mapped,
               unmapped_station_endpoints=unmapped)
        print(json.dumps({"cases": len(cases), "latency": summary,
                          "mapped_station_endpoints": mapped,
                          "unmapped_station_endpoints": unmapped}, indent=2), flush=True)


if __name__ == "__main__":
    main()
