"""Offline real-input HTTP contract verification; no network or production deployment."""
from __future__ import annotations

import argparse
import datetime as dt
import csv
import io
import zipfile
import gc
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI
from fastapi.testclient import TestClient

import app.routes as routes
import toei_engine as engine
from gtfs_loader import GtfsRepository
from gtfs_state import sha256_file, load_compiled_state
from tokyo_static_compatibility import load_tokyo_prebuilt
from toei_gtfs_topology_v2 import extract_rail_base, build_direct_toei_bus_topology
from toei_gtfs_legacy_aliases import capture_reference_aliases, activate_legacy_aliases
from tokyo_route_engine import TokyoRouteEngine, TokyoRouteDependencies


def require(condition, msg):
    if not condition:
        raise RuntimeError(msg)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "candidate", "legacy"):
        p.add_argument("--" + name, required=True, type=Path)
        p.add_argument("--" + name + "-sha256", required=True)
    p.add_argument("--reference-source-sha256", required=True)
    p.add_argument("--candidate-source-sha256", required=True)
    p.add_argument("--candidate-zip", required=True, type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    a = p.parse_args()
    for name in ("reference", "candidate", "legacy"):
        require(sha256_file(str(getattr(a, name))) == getattr(a, name + "_sha256"), f"{name} checksum mismatch")
    require(sha256_file(str(a.candidate_zip)) == a.candidate_source_sha256, "candidate ZIP checksum mismatch")
    a.output_dir.mkdir(parents=True, exist_ok=False)

    legacy = load_tokyo_prebuilt(str(a.legacy))
    reference = GtfsRepository("toei_bus", schema_version=3)
    load_compiled_state(reference, str(a.reference), expected_source_sha256=a.reference_source_sha256)
    aliases = capture_reference_aliases(legacy["G"], reference)
    base = extract_rail_base(legacy["G"])
    manager = legacy["TM"]
    del reference, legacy
    gc.collect()
    repo = GtfsRepository("toei_bus", schema_version=3)
    load_compiled_state(repo, str(a.candidate), expected_source_sha256=a.candidate_source_sha256)
    result = build_direct_toei_bus_topology(base, manager, repo)
    del manager
    gc.collect()
    active = activate_legacy_aliases(aliases, repo, result.manager)
    require("2598-04" not in active.destination_poles and "2589-03" not in active.destination_poles,
            "new stop acquired a legacy identity")
    print(f"Aliases: {len(active.poles)} poles, {len(active.routes)} routes", flush=True)
    (a.output_dir / "reference-aliases.json").write_text(json.dumps({
        "reference_source_sha256": a.reference_source_sha256, "graph_sha256": a.legacy_sha256,
        "poles": aliases.poles, "routes": aliases.routes,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {"active_poles": len(active.poles), "active_routes": len(active.routes),
              "inactive_poles": active.inactive_poles, "inactive_routes": active.inactive_routes,
              "incident": {}, "route": {}}

    with patch.object(routes, "gtfs_repo", repo), patch.object(engine, "gtfs_repo", repo):
        app = FastAPI()
        app.state.G = result.graph
        app.state.TM = result.manager
        app.state.SI = result.spatial_index
        app.state.WALK_RAD = 300
        app.state.city_key = "tokyo"
        app.state.loading_status = "ready"
        app.state.validated_gtfs_sha256 = a.candidate_source_sha256
        app.state.route_engine = TokyoRouteEngine(app, dependencies=TokyoRouteDependencies(
            now=lambda: dt.datetime(2026, 12, 29, 7, 15, tzinfo=ZoneInfo("Asia/Tokyo"))))
        routes.register_routes(app)
        with TestClient(app) as client:
            def timetable(pole, route, date, **kwargs):
                response = client.get("/bus/next", params={"pole_id": pole, "route_id": route, "date": date,
                    "time": "00:00", "include_all": True, **kwargs})
                require(response.status_code == 200, response.text)
                return response.json()
            for date, expected in (("2026-12-28", 0), ("2026-12-29", 6), ("2026-12-30", 0)):
                report["incident"][date] = {}
                for pole in ("2598-04", "2589-03"):
                    data = timetable(pole, "191", date)
                    times = sorted(t for d in data["destinations"] for t in d["all_times"])
                    require(len(times) == expected, f"{pole}/{date}: {times}")
                    report["incident"][date][pole] = times
            old_pole = active.destination_poles["1350-02"]
            old_route, = [old for old, raw in active.routes.items() if raw == "070"]
            new = timetable("1350-02", "070", "2026-12-29", target_pole_id="0665-01")
            old = timetable(old_pole, old_route, "2026-12-29",
                            target_pole_id=active.destination_poles["0665-01"])
            for d in new["destinations"]:
                d["destination_pole_id"] = active.destination_poles[d["destination_pole_id"]]
            require(new["destinations"] == old["destinations"], "legacy timetable destination mismatch")
            report["legacy_timetable"] = {"route": "070", "pole": "1350-02",
                "departures": sum(len(d["all_times"]) for d in old["destinations"])}
            # Real HTTP route search, with the near-now policy active. No
            # TripUpdates are applied to bus schedules in the native contract.
            start, end = repo.stops["2598-04"], repo.stops["2589-03"]
            for policy in ("normal", "tokyo_toei_transport_pass"):
                response = client.post("/route", json={
                    "alat": start["lat"], "alon": start["lon"], "blat": end["lat"], "blon": end["lon"],
                    "target_date_str": "2026-12-29", "start_time": "07:20", "pref": "time",
                    "transport_scope": ["toei_bus"], "bus_only": True, "limit": 1, "fare_policy_id": policy,
                })
                (a.output_dir / f"route-{policy}.json").write_text(response.text, encoding="utf-8")
                if policy == "tokyo_toei_transport_pass":
                    # The pinned Tokyo adapter has no for_fare_policy hook.
                    # Existing clients calculate/display their own fare.
                    require(response.status_code == 422 and response.json()["detail"]["code"] == "invalid_route_input", response.text)
                    report["route"][policy] = {"status": response.status_code, "response": response.json()}
                    continue
                require(response.status_code == 200, response.text)
                require(response.headers["X-ToeiGo-GTFS-SHA256"] == a.candidate_source_sha256, "route version mismatch")
                body = response.json()
                found = []
                for candidate in body["candidates"]:
                    for step in candidate["steps"]:
                        if step["kind"] == "bus":
                            found.append((candidate, step))
                require(bool(found), f"no bus route: {body}")
                candidate, step = found[0]
                require(step["route_id"] == "191" and step["departureStopId"] == "2598-04"
                        and step["arrivalPoleId"] == "2589-03", f"wrong selected ride: {step}")
                require("fare" not in candidate and candidate["rides"] == 1, "normal legacy fare shape changed")
                require(body["meta"]["bus_realtime_applied"] is False, "bus schedule policy")
                report["route"][policy] = {"trip_id": step["trip_id"], "route_id": step["route_id"],
                    "origin": step["departureStopId"], "destination": step["arrivalPoleId"],
                    "rides": candidate["rides"], "normal_fare_field_present": "fare" in candidate}
            # Verify the actual fare data independently; do not invent a server quote.
            with zipfile.ZipFile(a.candidate_zip) as z:
                def rows(name):
                    with z.open(name) as raw:
                        with io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
                            return list(csv.DictReader(stream))
                ids = {row["fare_id"] for row in rows("fare_rules.txt") if row["route_id"] == "191"}
                attrs = [row for row in rows("fare_attributes.txt") if row["fare_id"] in ids]
                require(bool(attrs), "no source fares for route 191")
                report["route"]["source_fares"] = [{"fare_id": row["fare_id"], "price": row["price"],
                    "currency_type": row["currency_type"]} for row in attrs]
            # Capture a *synthetic* VehiclePosition against the actual trip.
            # Sequence 8 does not exist in the source; prior key is 7.
            from google.transit import gtfs_realtime_pb2
            from toei_gtfs_realtime import parse_native_vehicle_positions
            from app.services.tokyo_realtime_provider import _normalize_tokyo_vehicle
            trip_id = report["route"]["normal"]["trip_id"]
            message = gtfs_realtime_pb2.FeedMessage()
            message.header.gtfs_realtime_version = "2.0"
            message.header.timestamp = 1798500000
            entity = message.entity.add()
            entity.id = "synthetic-actual-trip"
            v = entity.vehicle
            v.trip.trip_id = trip_id
            v.trip.route_id = "191"
            v.trip.start_date = "20261229"
            v.vehicle.id = "offline-test"
            v.timestamp = message.header.timestamp
            v.current_stop_sequence = 9
            v.stop_id = repo.stop_times[trip_id][9][0]
            v.current_status = 2
            v.position.latitude = 35.65
            v.position.longitude = 139.79
            row, = parse_native_vehicle_positions(message.SerializeToString(), repo)
            normalized = _normalize_tokyo_vehicle(row)
            require(normalized["from_stop_sequence"] == 7, "sparse sequence not preserved")
            report["synthetic_rt_actual_trip"] = {"trip_id": trip_id, "from_sequence": 7,
                                                  "observed_sequence": 9}
    (a.output_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
