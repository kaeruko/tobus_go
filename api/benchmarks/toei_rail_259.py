"""Issue #259. From api/, pass the official Toei train ZIP and an output directory."""
import argparse
import copy
import hashlib
import json
import pickle
import sys
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI
from fastapi.testclient import TestClient

import toei_engine as te
from app.route_endpoint import register_route_endpoint
from app.services import train_realtime, train_service_calendar
from app.train_routes import register_train_routes
from tokyo_route_engine import TokyoRouteEngine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--prebuilt", type=Path, default=Path("data/app_data.pkl"))
    parser.add_argument("--bus", type=Path, default=Path("data/ToeiBus-GTFS"))
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    inputs = [args.archive, args.prebuilt, *args.bus.glob("*.txt")]
    hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    (args.output / "inputs.json").write_text(json.dumps(hashes, indent=2))
    content = args.archive.read_bytes()
    calendar = train_service_calendar.parse_train_service_calendar(content)
    te.gtfs_repo.load_data(str(args.bus))
    with args.prebuilt.open("rb") as source:
        data = pickle.load(source)
    app = FastAPI()
    app.state.city_key = "tokyo"
    app.state.loading_status = "ready"
    for key, value in data.items():
        setattr(app.state, key, value)
    app.state.route_engine = TokyoRouteEngine(app)
    register_route_endpoint(app, warmup_message="warming up")
    register_train_routes(app)
    fetch = AsyncMock(return_value=content)
    with patch.object(train_realtime, "_fetch_bytes", fetch), TestClient(app) as client:
        for target, profile, count, first_id in (
            ("2026-12-31", "holiday", 2439, "430931A0"),
            ("2027-01-05", "weekday", 2817, "410930A0"),
        ):
            service_date = date.fromisoformat(target)
            active = calendar.active_trip_ids(service_date)
            print(target, sorted(calendar.active_service_ids(service_date)), len(active), flush=True)
            assert len(active) == count
            for scope in (["toei_subway"], ["toei_bus", "toei_subway"]):
                query = dict(alat=35.688433, alon=139.698418, blat=35.708920, blon=139.796542,
                             pref="fewTransfers", bus_only=False, transport_scope=scope,
                             start_time="10:04", target_date_str=target)
                response = client.post("/route", json=query)
                response.raise_for_status()
                candidates = response.json()["candidates"]
                result = client.post("/train/resolve-route-identities", json={
                    "candidates": candidates, "target_date_str": target,
                })
                result.raise_for_status()
                resolved = result.json()
                ids = [[step["trip_id"] for step in c["steps"] if step["kind"] == "rail"]
                       for c in resolved["candidates"]]
                print(target, scope, len(candidates), len(ids), ids, resolved["rejections"][:1], flush=True)
                assert len(candidates) == len(ids) == 5 and not resolved["rejections"]
                assert all(ids) and all(trip in active for row in ids for trip in row)
                assert ids[0] == [first_id]
                if "toei_bus" in scope:
                    assert any(any(s["kind"] == "bus" for s in c["steps"])
                               for c in resolved["candidates"])
                step = next(s for s in resolved["candidates"][0]["steps"] if s["kind"] == "rail")
                selected = next(s["selected_run"] for s in candidates[0]["steps"] if s["kind"] == "rail")
                timetable = client.get("/train/timetable", params=dict(
                    station_id=step["stops"][0]["odpt_id"], destination_id=step["stops"][-1]["odpt_id"],
                    route_id=step["route_id"], operator_id="toei_subway", date=target))
                timetable.raise_for_status()
                board = timetable.json()
                print(board["day_type"], step["departure_time"], step["arrival_time"], flush=True)
                assert board["day_type"] == profile
                assert step["departure_time"] in board["times"]
                assert any(item["run_key"] == selected["run_key"]
                           for item in board["departures"] if item["time"] == step["departure_time"])
                path = args.output / f"{target}-{'-'.join(scope)}.json"
                path.write_text(json.dumps(dict(query=query, before=candidates, after=resolved,
                                                timetable=board), ensure_ascii=False, indent=2),
                                encoding="utf-8")
                if scope == ["toei_subway"] and profile == "holiday":
                    invalid = copy.deepcopy(candidates[0])
                    run = next(s["selected_run"] for s in invalid["steps"] if s["kind"] == "rail")
                    run["segment_records"][0]["stop_sequence"] += 1
                    rejected = client.post("/train/resolve-route-identities", json={
                        "candidates": [invalid], "target_date_str": target,
                    })
                    rejected.raise_for_status()
                    assert not rejected.json()["candidates"]
                    assert rejected.json()["rejections"][0]["code"] == "rail_selected_run_invalid"
                    print("Altered stop sequence rejected", flush=True)
        assert fetch.await_count == 1


if __name__ == "__main__":
    main()
