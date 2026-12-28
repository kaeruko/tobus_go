"""Offline only. Run python -B api/benchmarks/toei_gtfs_design_20261228.py CASE TAG.

Inputs: ../gtfs-investigation-20261228/{current,candidate}[.zip] and base below.
Measurements: out/TAG.json. Use one fresh process per case. See the design report
for build order and prerequisites. Only open the trusted local experiment pickles.
"""
import collections
import csv
import datetime
import gc
import hashlib
import inspect
import json
import os
from pathlib import Path
import pickle
import sys
import time
import zipfile

import psutil

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "api"))
out = root / ".automation/gtfs-design-2026-12-28"
base = root / ".automation/toei-gtfs-production-2026-12-14/graph-before.pkl"
feeds = root.parent / "gtfs-investigation-20261228"
os.environ["TMP"] = os.environ["TEMP"] = str(out)
import toei_gtfs_topology as topology
from gtfs_loader import GtfsRepository
from gtfs_state import build_compiled_state_from_zip, load_compiled_state, sha256_file
from toei_engine import SpatialIndex, haversine, WALK_COST, WALK_SPEED_M_PER_MIN
from tokyo_static_compatibility import load_tokyo_prebuilt, validate_toei_bus_graph_gtfs
import tokyo_time_bounds as bounds
from tokyo_time_bounds import prepare_static_time_index
from tokyo_timetable_choices import TimetableChoices

case, tag = sys.argv[1:]
if not tag or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in tag):
    raise ValueError("Invalid experiment tag")
out.mkdir(exist_ok=True)
if (out / (tag + ".json")).exists():
    raise FileExistsError("Choose an unused result tag")
if not __debug__:
    raise RuntimeError("Assertions are required")
result = {"case": case, "python": sys.version}
start = time.perf_counter()
process = psutil.Process()
poles = {"2598-04", "2589-03"}
compiled = out / "candidate.pkl.gz"
finished = out / "complete.pkl"


def mark(name):
    global start
    now = time.perf_counter()
    mem = process.memory_info()
    result[name] = [round(now - start, 5), mem.peak_wset, mem.peak_pagefile]
    start = now


def rows(feed, table):
    with (feeds / feed / (table + ".txt")).open(encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def check(feed):
    folder = feeds / feed
    with zipfile.ZipFile(folder.with_suffix(".zip")) as archive:
        files = {p.name: sha256_file(p) for p in folder.iterdir()}
        assert files == {n: hashlib.sha256(archive.read(n)).hexdigest() for n in archive.namelist()}
        result["files"] = files
    stops = {}
    for table, key in [("stops", "stop_id"), ("routes", "route_id"), ("trips", "trip_id")]:
        keys = set()
        for row in rows(feed, table):
            assert row[key] and row[key] not in keys
            keys.add(row[key])
            if table == "stops":
                stops[row[key]] = row
    repo = GtfsRepository("toei_bus").load_data(str(folder))
    used = {r[0] for seq in repo.stop_times.values() for r in seq.values()}
    assert all(stops[s]["location_type"] in ("", "0") for s in used)
    for s, row in stops.items():
        assert -90 <= float(row["stop_lat"]) <= 90 and -180 <= float(row["stop_lon"]) <= 180
        if row["location_type"] in ("0", "2", ""):
            assert stops[row["parent_station"]]["location_type"] == "1"
    result.update(types=collections.Counter(s["location_type"] for s in stops.values()),
                  used=len(used), routes=len(repo.routes), trips=len(repo.trips),
                  missing_en=sum(not repo.stops[k]["name_en"] for k in used),
                  missing_short=sum(not v["route_short_name"] for v in repo.routes.values()),
                  all_missing_en=sum(not v["name_en"] for v in repo.stops.values()))
    if feed == "candidate":
        old = {s["stop_id"]: s for s in rows("current", "stops")}
        result["added"] = sorted(stops.keys() - old.keys())
        result["removed"] = sorted(old.keys() - stops.keys())
        result["changes"] = {k: sum(stops[s][k] != old[s][k] for s in stops.keys() & old.keys())
                             for k in ("stop_name", "stop_lat", "stop_lon", "parent_station")}
        impacted = [k for k, v in repo.stop_times.items() if any(x[0] in poles for x in v.values())]
        result["affected"] = [(k, repo.trips[k]["route_id"], repo.trips[k]["service_id"],
                               [x[0] for _, x in sorted(repo.stop_times[k].items())]) for k in impacted]
        dates = list(repo.service_exceptions)
        dates.extend(day for cal in repo.service_calendar.values() for day in (cal["start_date"], cal["end_date"]))
        first, last = [datetime.datetime.strptime(d, "%Y%m%d").date() for d in (min(dates), max(dates))]
        result["days"] = {}
        for i in range((last - first).days + 1):
            day = first + datetime.timedelta(days=i)
            active = repo.get_active_service_ids(day)
            count = sum(repo.trips[k]["service_id"] in active for k in impacted)
            if count:
                result["days"][str(day)] = count
    return repo


def identity_graph(data, repo):
    g, tm = data["G"], data["TM"]
    assert not g.graph and data["WALK_RAD"] == 300
    old = {n for n, a in g.nodes(data=True) if a.get("mode") == "bus"
           or "toei_bus" in a.get("transport_services", ())}
    assert all(e["etype"] in {"board", "alight", "ride", "walk"} and
               not (e.get("walking_connection_verified") or "reviewed_walk_minutes" in e)
               for u, v, e in g.edges(data=True) if u in old or v in old)
    g.remove_nodes_from(old)
    def rail():
        return ([(n, a) for n, a in g.nodes(data=True) if n in rail_ids],
                [(u, v, e) for u, v, e in g.edges(data=True) if u in rail_ids and v in rail_ids])
    rail_ids = set(g)
    before = pickle.dumps(rail())
    result["rail"] = [len(rail_ids), len(rail()[1]), hashlib.sha256(before).hexdigest()]
    parents = {s["stop_id"]: s["parent_station"] for s in rows("candidate", "stops")}
    used = {r[0] for seq in repo.stop_times.values() for r in seq.values()}
    for s in sorted(used):
        stop = repo.stops[s]
        assert stop["name_en"] and parents[s]
        g.add_node(("phys", s), **stop, kind="phys", parent_station=parents[s],
                   transport_services=frozenset(["toei_bus"]))
    mark("physical")
    # Isolate the two ID joins in main's pattern generator. All other checks remain active.
    src = inspect.getsource(topology.rebuild_toei_bus_topology)
    src = src.replace('odpt_route = _unique(routes, _normalize_route_name(code), "route ID")',
                      'odpt_route = route')
    src = src.replace('tuple(_unique(poles, stop, "physical pole") for stop in stops)', 'stops')
    assert "_unique(" not in src
    src = src.replace("    route_codes =", "    physical = {s: graph.nodes['phys', s] for s in repository.stops if ('phys', s) in graph}\n    route_codes =")
    scope = vars(topology).copy()
    exec(src, scope)
    result["patterns"] = scope["rebuild_toei_bus_topology"](g, tm, repo)
    for n, a in g.nodes(data=True):
        if a.get("mode") == "bus":
            a["transport_service"] = "toei_bus"
    mark("topology")
    si = SpatialIndex(g)
    for s in sorted(used):
        u = ("phys", s)
        a = g.nodes[u]
        for v, lat, lon in si.nearby_candidates(a["lat"], a["lon"], data["WALK_RAD"]):
            if v == u or g.has_edge(u, v):
                continue
            dist = haversine(a["lat"], a["lon"], lat, lon)
            if dist <= data["WALK_RAD"]:
                speed = 80 if "tokyo_metro" in g.nodes[v]["transport_services"] else WALK_SPEED_M_PER_MIN
                w = WALK_COST * max(1, dist / speed)
                g.add_edge(u, v, w=w, etype="walk", meters=dist)
                g.add_edge(v, u, w=w, etype="walk", meters=dist)
    tm.name_to_pids.clear()
    tm.build_name_index(g)
    data["SI"] = si
    assert before == pickle.dumps(rail())
    result["walks"] = sum(e["etype"] == "walk" and (u not in rail_ids or v not in rail_ids)
                          for u, v, e in g.edges(data=True))
    result["walk_out"] = {s: sum(e["etype"] == "walk" for e in g["phys", s].values()) for s in poles if s in used}
    result["isolated"] = sum(not any(e["etype"] == "walk" for e in g["phys", s].values()) for s in used)
    mark("walk_indexes")
    # This stripped manager is for size estimation only. No legacy timetable APIs.
    for name in ("bus_departures_weekday", "bus_departures_saturday", "bus_departures_holiday",
                 "bus_departures_by_service", "pole_base_index_weekday", "pole_base_index_saturday",
                 "pole_base_index_holiday", "_service_departures_cache", "_resolved_pole_cache"):
        getattr(tm, name).clear()
    result["base_fields"] = sorted(data)
    data.pop("TOEI_BUS_RELEASE_INPUTS", None)
    data.pop("TOEI_BUS_GTFS_COMPATIBILITY")
    mark("strip")


def probe(data, repo):
    g, tm = data["G"], data["TM"]
    choices = TimetableChoices(g, tm, use_realtime=False, bus_repository=repo)
    result["departures"] = {}
    result["dates"] = {}
    for day in ("2026-12-28", "2026-12-29", "2026-12-30"):
        class Calendar:
            service_date = datetime.date.fromisoformat(day)
            has_gtfs_calendar = True
            active_service_ids = repo.get_active_service_ids(service_date)
        dated = TimetableChoices(g, tm, day_type=Calendar(), use_realtime=False, bus_repository=repo)
        u = ("phys", "2598-04")
        found = set()
        for first_line in g[u]:
            if g.nodes[first_line].get("mode") != "bus":
                continue
            for minute, state in dated.board_options(u, first_line, 0):
                v = first_line
                while v[1] != "2589-03":
                    nxt, = [node for node in g[v] if node[0] == "line"]
                    (minute, state), = dated.ride_options(v, nxt, minute, state)
                    v = nxt
                found.add(state.trip_id)
        result["dates"][day] = len(found)
    assert list(result["dates"].values()) == [0, 6, 0]
    for s in sorted(poles):
        u = ("phys", s)
        a = g.nodes[u]
        assert s in tm.name_to_pids[a["name"]]
        assert any(v == u for v, *_ in data["SI"].nearby_candidates(a["lat"], a["lon"], 1))
        trips = set()
        for v in g[u]:
            if g.nodes[v].get("mode") == "bus":
                for _, state in choices.board_options(u, v, 0):
                    assert state.route_id == "191"
                    assert repo.trips[state.trip_id]["service_id"] in repo.get_active_service_ids("2026-12-29")
                    trips.add(state.trip_id)
        result["departures"][s] = sorted(trips)
    mark("query")


def audit(data, repo):
    from gtfs_loader import _normalize_route_name
    import re
    import statistics
    g = data["G"]
    aliases = collections.defaultdict(set)
    for n, a in g.nodes(data=True):
        if a.get("mode") == "bus":
            aliases[_normalize_route_name(a["disp"].split()[0])].add(a["route_id"])
    route_map = {r: sorted(aliases[_normalize_route_name(a["route_short_name"])])
                 for r, a in repo.routes.items()}
    result["alias_counts"] = collections.Counter(len(x) for x in route_map.values())
    result["route_name_counts"] = collections.Counter(collections.Counter(
        _normalize_route_name(a["route_short_name"]) for a in repo.routes.values()).values())
    old = {n[1]: a for n, a in g.nodes(data=True) if n[0] == "phys" and "toei_bus" in a["transport_services"]}
    diffs, names, english = [], 0, 0
    for pid, attr in old.items():
        stop_id = odpt_stop(pid)
        row = repo.stops[stop_id]
        diffs.append(haversine(attr["lat"], attr["lon"], row["lat"], row["lon"]))
        names += attr["name"] != row["name"]
        english += attr["name_en"] != row["name_en"]
    result["base_delta"] = dict(count=len(diffs), name=names, en=english, max_m=max(diffs),
                                moved=sum(x > 0 for x in diffs), over10=sum(x > 10 for x in diffs))
    def pairs(graph, legacy):
        def sid(n):
            if n[1] in old:
                return odpt_stop(n[1])
            return n[1]
        return {(sid(u), sid(v)): a["meters"] for u, v, a in graph.edges(data=True)
                if a["etype"] == "walk" and (u[1] in legacy or v[1] in legacy)}
    original = pairs(g, old)
    rebuilt = load_tokyo_prebuilt(finished)["G"]
    used = {s for n, s in (k for k in rebuilt if k[0] == "phys") if s in repo.stops}
    new = pairs(rebuilt, used)
    result["walk_delta"] = dict(added=len(new.keys() - original.keys()),
                                removed=len(original.keys() - new.keys()),
                                shifted_over_cm=sum(abs(original[k] - new[k]) > 0.01
                                                    for k in original.keys() & new.keys()))
    result["previous_isolated"] = sum(not any(e["etype"] == "walk" for e in g["phys", s].values()) for s in old)
    result["reviewed"] = sum("reviewed_walk_minutes" in e or bool(e.get("walking_connection_verified"))
                             for _, _, e in g.edges(data=True))
    result["terminals"] = {s: sum(seq[max(seq)][0] == s for seq in repo.stop_times.values()) for s in poles}
    result["unique_departure_stops"] = len({s for seq in repo.stop_times.values()
                                              for s, _, _ in list(seq.values())[:-1]})
    content = root / "content/explore/tokyo/spots.csv"
    master = root / "api/data"
    inputs = [content, master / "odpt_BusstopPole.json", master / "odpt_BusroutePattern.json"]
    result["editorial_inputs"] = {str(p.relative_to(root)): sha256_file(p) for p in inputs}
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))
    titles = {s["owl:sameAs"]: s["dc:title"] for s in read(inputs[1])}
    catalog = collections.defaultdict(set)
    for pattern in read(inputs[2]):
        for order in pattern["odpt:busstopPoleOrder"]:
            pid = order["odpt:busstopPole"]
            catalog[titles[pid], pattern["odpt:busroute"]].add(pid)
    with content.open(encoding="utf-8-sig") as f:
        groups = collections.Counter((r["stop_name"], r["route_id"]) for r in csv.DictReader(f))
    served = {(repo.trips[t]["route_id"], row[0]) for t, seq in repo.stop_times.items() for row in seq.values()}
    result["explore"] = []
    for (name, alias), count in groups.items():
        matches = [r for r, ids in route_map.items() if alias in ids]
        ids = sorted(odpt_stop(pid) for pid in catalog[name, alias])
        result["explore"].append(dict(name=name, rows=count, routes=matches, poles=ids,
                                      valid=len(matches) == 1 and bool(ids) and
                                      all((matches[0], s) in served and repo.stops[s]["name"] == name for s in ids)))
    for variant in ("dynamic", "saved"):
        tests = [read(out / f"{variant}-{i}.json") for i in (1, 2, 3)]
        times = []
        for t in tests:
            assert t["compat"] == tests[0]["compat"] and t["source"] == result["source"]
            times.append(round(sum(v[0] for k, v in t.items() if isinstance(v, list)
                                    and k in ("load_gtfs", "load_graph", "physical", "topology",
                                              "walk_indexes", "strip", "validate", "time_index")), 5))
        result[variant] = {"times": times, "median": statistics.median(times),
                           "peak_MiB": max(t["time_index"][1] for t in tests) / 2**20,
                           "warm_ms": [t["warm"][0] * 1000 for t in tests],
                           "index_ms": [t["index"]["index_build_ms"] for t in tests]}
    mark("audit")


def odpt_stop(pid):
    group, pole = pid.split(".")[-2:]
    return f"{int(group):04d}-{int(pole):02d}"


def osm():
    from display_walk_geometry import DisplayWalkGeometry, load_network
    from tokyo_osm_walk import snap, routes
    path = root / ".automation/station-identity-245-local-2026-12-01/network.json.gz"
    result["network"] = sha256_file(path)
    network = load_network(path, result["network"])
    display = DisplayWalkGeometry(network)
    g = load_tokyo_prebuilt(finished)["G"]
    def point(n):
        return g.nodes[n]["lat"], g.nodes[n]["lon"]
    for s in sorted(poles):
        u = "phys", s
        candidates = {v for v in g[u] if g[u][v]["etype"] == "walk"}
        anchors = {v: snap(network, point(v)) for v in candidates | {u}}
        start = anchors.pop(u)
        targets = {v: a for v, a in anchors.items() if a}
        result[s] = dict(snapped=bool(start), neighbors=len(anchors), matched=len(targets),
                         forward=len(routes(network, start, targets, 300)) if start else 0,
                         backward=len(routes(network, start, targets, 300, reverse=True)) if start else 0,
                         display=collections.Counter(display.geometry(point(a), point(b))["status"]
                                                     for v in candidates for a, b in ((u, v), (v, u))))
    mark("osm")


def startup(sha):
    import asyncio
    import io
    import shutil
    import tempfile
    from types import SimpleNamespace
    from unittest.mock import patch
    import boto3
    from app import tokyo_runtime_fast as runtime

    dynamic = case == "rebuild"
    graph = base if dynamic else finished
    graph_sha = sha256_file(graph)
    key = f"deployments/prebuilt/{graph_sha}/app_data.pkl"
    manifest = dict(sha256=sha, compiled_state_schema_version=2,
                    compiled_state_key="fixture.pkl.gz", compiled_state_sha256=sha256_file(compiled))
    if dynamic:
        manifest["bus_topology"] = {"schema": topology.GTFS_TOPOLOGY_SCHEMA, "base_graph_sha256": graph_sha}
    payload = json.dumps(manifest).encode()
    manifest_key = f"gtfs/toei/manifests/{hashlib.sha256(payload).hexdigest()}.json"

    class Files:
        def get_object(self, **kwargs):
            assert kwargs["Key"] == manifest_key
            return {"Body": io.BytesIO(payload)}

        def download_file(self, bucket, target_key, path):
            assert bucket == "offline"
            shutil.copyfile({key: graph, "fixture.pkl.gz": compiled}[target_key], path)

    def regenerate(g, tm, repo):
        holder = {"G": g, "TM": tm, "WALK_RAD": 300, "TOEI_BUS_GTFS_COMPATIBILITY": {}}
        identity_graph(holder, repo)
        generated["SI"] = holder["SI"]
        return result["patterns"]

    async def no_feed(manager):
        return None

    async def init():
        with tempfile.TemporaryDirectory(dir=out) as folder:
            os.environ.update(DATA_DIR=folder, S3_BUCKET_NAME="offline", S3_GTFS_STATE_KEY=manifest_key,
                              S3_PREBUILT_KEY=key, GTFS_DATA_VERSION=sha, REQUIRE_TOKYO_OSM_WALK="0")
            app = SimpleNamespace(state=SimpleNamespace())
            with patch.object(boto3, "client", return_value=Files()), patch.object(
                runtime, "fetch_realtime_data_loop", no_feed
            ):
                if dynamic:
                    runtime.rebuild_toei_bus_topology = regenerate
                mark("setup")
                await runtime.setup_on_startup(app, "lambda")
                if dynamic:
                    app.state.SI = generated["SI"]
                mark("cold")
                assert app.state.loading_status == "ready" and app.state.validated_gtfs_sha256 == sha
                result["temporary_bytes"] = sum(p.stat().st_size for p in Path(folder).iterdir())
                for _ in range(1000):
                    await runtime.setup_on_startup(app, "lambda")
                mark("warm1000")
                probe({"G": app.state.G, "TM": app.state.TM, "SI": app.state.SI}, runtime.gtfs_repo)
    generated = {}
    asyncio.run(init())


def mutations(data, repo):
    # Transform the candidate's CSVs in the experiment directory, then reload
    # through the real parser to avoid stale timetable references.
    import shutil
    folder = out / "mutations"
    folder.mkdir(exist_ok=False)
    for name in ("calendar", "calendar_dates", "translations"):
        shutil.copyfile(feeds / "candidate" / (name + ".txt"), folder / (name + ".txt"))
    retired, moved = "2598-04", "2589-03"
    previous = data["G"]
    old_near = set(previous["phys", moved])
    changed = collections.Counter()
    for name in ("stops", "routes", "trips", "stop_times"):
        stream = rows("candidate", name)
        first = next(stream)
        from itertools import chain
        with (folder / (name + ".txt")).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(first))
            writer.writeheader()
            for row in chain([first], stream):
                if row.get("stop_id") == retired:
                    changed[name] += 1
                    continue
                if name == "stops" and row["stop_id"] == moved:
                    row.update(stop_lat="35.70", stop_name="TEST-MOVED")
                if row.get("route_id") == "191":
                    row["route_id"] = "TEST-新規"
                    if name == "routes":
                        row["route_short_name"] = "TEST-NEW"
                    changed[name] += 1
                writer.writerow(row)
    result["mutated"] = changed
    modified = GtfsRepository("toei_bus").load_data(str(folder))
    del repo
    data = load_tokyo_prebuilt(base)
    identity_graph(data, modified)
    g = data["G"]
    assert not any(n[1] == retired for n in g)
    assert not old_near.intersection(g["phys", moved])
    assert moved in data["TM"].name_to_pids["TEST-MOVED"]
    assert any(a.get("gtfs_route_id") == "TEST-新規" for _, a in g.nodes(data=True))
    assert not any(a.get("gtfs_route_id") == "191" for _, a in g.nodes(data=True))
    result["compat"] = validate_toei_bus_graph_gtfs(g, data["TM"], modified).to_dict()
    assert result["rail"] == json.loads((out / "build.json").read_text(encoding="utf8"))["rail"]
    result["old_edges_remaining"] = len(old_near.intersection(g["phys", moved]))
    mark("synthetic")


def bus_next(repo):
    import asyncio
    from fastapi import FastAPI
    from app import routes as handlers
    from gtfs_loader import gtfs_repo
    from gtfs_state import publish_compiled_repository
    from toei_engine import determine_day_type
    data = load_tokyo_prebuilt(finished)
    publish_compiled_repository(gtfs_repo, repo)
    app = FastAPI()
    app.state.G = data["G"]
    app.state.TM = data["TM"]
    app.state.loading_status = "ready"
    handlers.register_routes(app)
    next_bus, = [route.endpoint for route in app.routes if route.path == "/bus/next"]
    result["counts"] = {}
    result["sample"] = []
    for s in sorted(poles):
        found = []
        for day in ("2026-12-28", "2026-12-29", "2026-12-30"):
            answer = asyncio.run(next_bus(s, "191", "05:00", day, None, None, None,
                                          None, False, 30, True, False))
            assert answer["pole_id"] == s and answer["route_id"] == "191"
            found.append(sum(len(d["times"]) for d in answer["destinations"]))
            if found[-1]:
                result["sample"].append(answer)
        result["counts"][s] = found
        assert found == [0, 6, 0]
    for terminal in {seq[max(seq)][0] for seq in repo.stop_times.values()}:
        assert terminal in data["TM"].gtfs_bus_poles_by_id
    mark("api")


def malformed():
    import tempfile
    fixture = {
        "routes": "route_id,route_short_name\nr,R\n",
        "stops": "stop_id,stop_name,stop_lat,stop_lon\na,A,35,139\nb,B,35,139\n",
        "trips": "route_id,service_id,trip_id\nr,day,t\n",
        "stop_times": "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
                      "t,10:00:00,10:00:00,a,1\nt,10:15:00,10:15:00,b,2\n",
    }
    for field, extra in [("stops", "a,RENAMED,35,139"), ("routes", "r,OTHER"),
                         ("trips", "r,day,t"), ("stop_times", "t,10:15:00,10:15:00,b,2"),
                         ("stop_times", "t,10:20:00,10:20:00,missing,3"),
                         ("stops", "c,C,nan,139")]:
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            for table, payload in fixture.items():
                (Path(tmp) / (table + ".txt")).write_text(
                    payload + (extra + "\n" if table == field else ""), encoding="utf8")
            try:
                GtfsRepository("toei_bus").load_data(tmp)
                outcome = "accepted"
            except ValueError as exc:
                outcome = str(exc)
            result[field + ":" + extra] = outcome


def summarize():
    import statistics
    def read(name):
        return json.loads((out / (name + ".json")).read_text(encoding="utf-8"))
    build = read("build")
    aws = read("aws-sanitized")
    assert aws["head"] == aws["remote"]
    assert aws["api"]["version"] == read("current")["source"]
    assert build["base"] in aws["api"]["base"]
    assert build["source"] == read("candidate")["source"]
    assert build["graph_sha"] == sha256_file(finished)
    assert build["compiled"] == sha256_file(compiled)
    assert read("mutation1")["rail"] == build["rail"]
    assert read("audit")["previous_isolated"] == build["isolated"]
    assert all(x["valid"] for x in read("audit")["explore"])
    result["groups"] = len(read("audit")["explore"])
    result["images_csv_rows"] = sum(x["rows"] for x in read("audit")["explore"])
    result["poles"] = sum(len(x["poles"]) for x in read("audit")["explore"])
    result["inputs_matched"] = True
    for kind in ("rebuild", "pinned"):
        reports = [read(f"{kind}-{i}") for i in range(1, 4)]
        for record in reports:
            assert record["dates"] == read("index")["dates"]
            assert record["departures"] == read("build")["departures"]
        cold = [round(sum(r[k][0] for k in ("physical", "topology", "walk_indexes", "strip", "cold")
                          if k in r), 5) for r in reports]
        result[kind] = dict(cold_s=cold, median_s=statistics.median(cold),
                            warm1000_ms=[round(r["warm1000"][0]*1000, 3) for r in reports],
                            max_rss_mib=max(r["warm1000"][1] for r in reports)/2**20,
                            tmp_bytes=reports[0]["temporary_bytes"])
    steps = ("compile", "load_gtfs", "load_graph", "physical", "topology", "walk_indexes",
             "strip", "validate", "write", "checksum")
    result["build_seconds"] = round(sum(build[k][0] for k in steps), 5)
    result["build_peak_mib"] = max(build[k][1] for k in steps) / 2**20
    result["build_graph_seconds"] = round(sum(build[k][0] for k in steps[3:]), 5)
    result["generation_scope"] = steps
    result["calculation"] = dict(peak="Windows peak working set; MiB = bytes / 2**20",
                                cold="startup hook incl. local S3 stub, imports excluded",
                                warm="1000 ready checks, no HTTP")
    result["benchmark_sha256"] = sha256_file(__file__)
    result["other_files"] = {p.relative_to(out).as_posix(): sha256_file(p)
                             for p in out.rglob("*") if p.is_file()}


def run():
    feed = "current" if case.endswith("current") else "candidate"
    source = feeds / (feed + ".zip")
    sha = sha256_file(source)
    result.update(source=sha, base=sha256_file(base))
    mark("hash")
    if case == "summary":
        return summarize()
    if case == "malformed":
        return malformed()
    if case in ("rebuild", "pinned"):
        return startup(sha)
    if case == "osm":
        return osm()
    if case.startswith("check"):
        check(feed)
        return
    if case == "build":
        artifact = build_compiled_state_from_zip(str(source), source_sha256=sha, output_path=str(compiled))
        result["compiled"] = artifact.sha256
        mark("compile")
        gc.collect()
    repo = GtfsRepository("toei_bus")
    if feed == "current":
        repo.load_data(str(feeds / feed))
    else:
        load_compiled_state(repo, str(compiled), expected_source_sha256=sha)
    mark("load_gtfs")
    data = load_tokyo_prebuilt(finished if case in ("saved", "index") else base)
    g, tm = data["G"], data["TM"]
    mark("load_graph")
    if case == "next":
        return bus_next(repo)
    if case == "mutate":
        return mutations(load_tokyo_prebuilt(finished), repo)
    if case == "audit":
        return audit(data, repo)
    if case.startswith("legacy"):
        try:
            result["patterns"] = topology.rebuild_toei_bus_topology(g, tm, repo)
        except topology.TokyoStaticCompatibilityError as error:
            result["rejected"] = str(error)
            if feed == "current":
                raise
            return
        mark("topology")
    elif case not in ("saved", "index"):
        identity_graph(data, repo)
    result["compat"] = validate_toei_bus_graph_gtfs(g, tm, repo).to_dict()
    mark("validate")
    if case == "build":
        with finished.open("xb") as f:
            pickle.dump(data, f, pickle.HIGHEST_PROTOCOL)
        mark("write")
        result["graph_sha"] = sha256_file(finished)
        mark("checksum")
    for p in (base, compiled, finished, source):
        if p.exists():
            result[p.name] = p.stat().st_size
    result["index"] = prepare_static_time_index(tm, repo)
    mark("time_index")
    result["reuse"] = prepare_static_time_index(tm, repo)
    mark("warm")
    if not case.startswith("legacy"):
        probe(data, repo)
        index_file = out / "minima.pkl"
        minima = (getattr(tm, bounds._RAIL_INDEX_ATTRIBUTE).minima,
                  getattr(repo, bounds._BUS_INDEX_ATTRIBUTE).minima)
        if case == "index":
            with index_file.open("xb") as f:
                pickle.dump((sha, bounds._INDEX_VERSION, minima), f)
        if index_file.exists():
            with index_file.open("rb") as f:
                source_hash, version, restored = pickle.load(f)
            mark("read_minima")
            assert source_hash == sha and version == bounds._INDEX_VERSION and minima == restored
            result["minima"] = [index_file.stat().st_size, *map(len, minima)]


run()
(out / (tag + ".json")).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf8")
