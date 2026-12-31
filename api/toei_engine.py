#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# toei_engine.py

# バス停情報 / Bus stop information
# https://api-public.odpt.org/api/v4/odpt:BusstopPole?odpt:operator=odpt.Operator:Toei
# [
#   {
#     "@id": "urn:ucode:_00001C0000000000000100000330C4F0",
#     "@type": "odpt:BusstopPole",
#     "title": {
#       "en": "Shinjuku-Itchōme (Shinjuku 1)",
#       "ja": "新宿一丁目(しんじゅくいっちょうめ)",
#       "ja-Hrkt": "しんじゅくいっちょうめ"
#     },
#     "dc:date": "2026-01-02T03:16:30+09:00",
#     "geo:lat": 35.687947,
#     "@context": "http://vocab.odpt.org/context_odpt_BusstopPole.jsonld",
#     "dc:title": "新宿一丁目(しんじゅくいっちょうめ)",
#     "geo:long": 139.713199,
#     "odpt:kana": "しんじゅくいっちょうめ",
#     "odpt:note": "新宿一丁目",
#     "owl:sameAs": "odpt.BusstopPole:Toei.ShinjukuItchome.711.3",
#     "odpt:operator": [
#       "odpt.Operator:Toei"
#     ],
#     "odpt:busroutePattern": [
#       "odpt.BusroutePattern:Toei.Shina97.24001.1",
#       "odpt.BusroutePattern:Toei.Shina97.24002.1",
#       "odpt.BusroutePattern:Toei.Shina97.24004.1",
#       "odpt.BusroutePattern:Toei.Shina97.24005.1"
#     ],
#     "odpt:busstopPoleNumber": "3",
#     "odpt:busstopPoleTimetable": [
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.06-100",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.06-160",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.06-170",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.06-301",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.13-100",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.13-160",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.13-170",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.21-100",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.21-160",
#       "odpt.BusstopPoleTimetable:Toei.Shina97.ShinjukuItchome.711.3.ShinjukuStationNishiguchi.21-170"
#     ]
#   },

# ##################################
# バス路線情報 / Bus route information
# https://api-public.odpt.org/api/v4/odpt:BusroutePattern?odpt:operator=odpt.Operator:Toei

# [
#   {
#     "@id": "urn:ucode:_00001C0000000000000100000322BD81",
#     "@type": "odpt:BusroutePattern",
#     "dc:date": "2026-01-02T03:16:30+09:00",
#     "@context": "http://vocab.odpt.org/context_odpt_BusroutePattern.jsonld",
#     "dc:title": "秋２６ 秋葉原駅前行",
#     "odpt:note": "秋２６:旧葛西橋→秋葉原駅前:64103:1",
#     "ug:region": {
#       "type": "LineString",
#       "coordinates": [
#         [139.84005, 35.675472],
#         [139.83926, 35.67558],
# ...
#         [139.77373, 35.699]
#       ]
#     },
#     "owl:sameAs": "odpt.BusroutePattern:Toei.Aki26.64103.1",
#     "odpt:pattern": "64103",
#     "odpt:busroute": "odpt.Busroute:Toei.Aki26",
#     "odpt:operator": "odpt.Operator:Toei",
#     "odpt:direction": "1",
#     "odpt:busstopPoleOrder": [
#       {
#         "odpt:note": "旧葛西橋",
#         "odpt:index": 1,
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.KyuKasaibashi.430.4"
#       },
#       {
#         "odpt:note": "東砂四丁目",
#         "odpt:index": 2,
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.HigashisunaYonchome.1295.2"
#       },
#       {
#         "odpt:note": "亀高橋",
#         "odpt:index": 3,
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.Kametakabashi.377.4"
#       },
#       {
#         "odpt:note": "北砂四丁目",
#         "odpt:index": 4,
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.KitasunaYonchome.412.2"
#       },
#       {
#         "odpt:note": "境川",
#         "odpt:index": 5,
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.Sakaigawa.565.3"
#       },
#       {
#         "odpt:note": "南砂一丁目",
#         "odpt:index": 6,
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.MinamisunaItchome.1474.2"
#       },
#       ...
#       {
#         "odpt:note": "秋葉原駅前",
#         "odpt:index": 24,
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.AkihabaraStation.27.4"
#       }
#     ]
#   },

# ##################################
# バス関連リアルタイム情報(VehiclePosition)
# https://api-public.odpt.org/api/v4/gtfs/realtime/ToeiBus
# 2 {                       <-- FeedEntity (データ本体)
#   1: "H993"               <-- id (エンティティID)
#   4 {                     <-- vehicle (VehiclePosition: バスの位置情報) ★ここから重要
#     1 {                   <-- trip (TripDescriptor: 運行情報)
#       1: "04801-2-85-170-1133"  <-- ★ trip_id (運行ID) 【超重要】
#       5: "002"            <-- route_id (系統ID)
#       6: 0                <-- direction_id (0: 往路/1: 復路 など)
#     }
#     8 {                   <-- vehicle (車両情報)
#       1: "H993"           <-- 車両番号
#     }
#     2 {                   <-- position (座標)
#       1: 0x420e6b39       <-- 緯度 (Hexデコードすると数値になる)
#       2: 0x430bcf1b       <-- 経度
#     }
#     3: 2                  <-- ★ current_stop_sequence (現在の停まり順) 【超重要】
#     7: "2630-02"          <-- ★ stop_id (次の/現在のバス停ID) 【超重要】
#     5: 1767926114         <-- timestamp
#   }
# }

# #########################
# バス停時刻表 / Bus stop timetable

# https://api-public.odpt.org/api/v4/odpt:BusstopPoleTimetable?odpt:operator=odpt.Operator:Toei
# [
#   {
#     "@id": "urn:ucode:_00001C00000000000001000003C04DCE",
#     "@type": "odpt:BusstopPoleTimetable",
#     "dc:date": "2026-01-02T03:16:30+09:00",
#     "@context": "http://vocab.odpt.org/context_odpt_BusstopPoleTimetable.jsonld",
#     "dc:title": "都０１（Ｔ０１）:青山学院中等部前:渋谷駅前:",
#     "odpt:note": "青山学院中等部前:0007-02:都０１（Ｔ０１）:渋谷駅前::09-173",
#     "owl:sameAs": "odpt.BusstopPoleTimetable:Toei.T01.AoyamagakuinChutobu.7.2.ShibuyaStation.09-173",
#     "odpt:busroute": "odpt.Busroute:Toei.T01",
#     "odpt:calendar": "odpt.Calendar:Specific.Toei.09-173",
#     "odpt:operator": "odpt.Operator:Toei",
#     "odpt:busstopPole": "odpt.BusstopPole:Toei.AoyamagakuinChutobu.7.2",
#     "odpt:busDirection": "odpt.BusDirection:Toei.ShibuyaStation",
#     "odpt:busstopPoleTimetableObject": [
#       {
#         "odpt:isMidnight": false,
#         "odpt:isNonStepBus": true,
#         "odpt:departureTime": "06:43",
#         "odpt:busroutePattern": "odpt.BusroutePattern:Toei.T01.8505.2",
#         "odpt:destinationSign": "渋谷駅前",
#         "odpt:busroutePatternOrder": 8,
#         "odpt:destinationBusstopPole": "odpt.BusstopPole:Toei.ShibuyaStation.636.8"
#       },
#       {
#         "odpt:isMidnight": false,
#         "odpt:isNonStepBus": true,
#         "odpt:departureTime": "06:58",
#         "odpt:busroutePattern": "odpt.BusroutePattern:Toei.T01.8505.2",
#         "odpt:destinationSign": "渋谷駅前",
#         "odpt:busroutePatternOrder": 8,
#         "odpt:destinationBusstopPole": "odpt.BusstopPole:Toei.ShibuyaStation.636.8"
#       },
#       {
#         "odpt:isMidnight": false,
#         "odpt:isNonStepBus": true,
#         "odpt:departureTime": "07:08",
#         "odpt:busroutePattern": "odpt.BusroutePattern:Toei.T01.8505.2",
#         "odpt:destinationSign": "渋谷駅前",
#         "odpt:busroutePatternOrder": 8,
#         "odpt:destinationBusstopPole": "odpt.BusstopPole:Toei.ShibuyaStation.636.8"
#       },

# バス時刻表 / Bus timetable
# https://api-public.odpt.org/api/v4/odpt:BusTimetable?odpt:operator=odpt.Operator:Toei

# [
#   {
#     "@id": "urn:ucode:_00001C0000000000000100000338376B",
#     "@type": "odpt:BusTimetable",
#     "dc:date": "2026-01-02T03:16:30+09:00",
#     "@context": "http://vocab.odpt.org/context_odpt_BusTimetable.jsonld",
#     "dc:title": "都０２ 大塚駅前行",
#     "odpt:note": "都０２:錦糸町駅前→大塚駅前:都０２ 大塚駅前行:32301:2:45-100",
#     "owl:sameAs": "odpt.BusTimetable:Toei.T02.32301-2-45-100-0821",
#     "odpt:calendar": "odpt.Calendar:Specific.Toei.45-100",
#     "odpt:operator": "odpt.Operator:Toei",
#     "odpt:busroutePattern": "odpt.BusroutePattern:Toei.T02.32301.2",
#     "odpt:busTimetableObject": [
#       {
#         "odpt:note": "錦糸町駅前:442:11",
#         "odpt:index": 1,
#         "odpt:isMidnight": false,
#         "odpt:arrivalTime": "08:21",
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.KinshichoStation.442.11",
#         "odpt:isNonStepBus": true,
#         "odpt:departureTime": "08:21",
#         "odpt:destinationSign": "大塚駅前"
#       },
#       {
#         "odpt:note": "錦糸公園前:441:1",
#         "odpt:index": 2,
#         "odpt:isMidnight": false,
#         "odpt:arrivalTime": "08:22",
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.KinshiKoen.441.1",
#         "odpt:isNonStepBus": true,
#         "odpt:departureTime": "08:22",
#         "odpt:destinationSign": "大塚駅前"
#       },
#       {
#         "odpt:note": "太平二丁目:2129:2",
#         "odpt:index": 3,
#         "odpt:isMidnight": false,
#         "odpt:arrivalTime": "08:23",
#         "odpt:busstopPole": "odpt.BusstopPole:Toei.TaiheiNichome.2129.2",
#         "odpt:isNonStepBus": true,
#         "odpt:departureTime": "08:23",
#         "odpt:destinationSign": "大塚駅前"
#       },
import json, argparse, math, sys, heapq, datetime, bisect
import os
import re # Added for ID parsing
import gc
import time
import networkx as nx
from collections import defaultdict
from functools import lru_cache
from datetime import datetime as dt_class # datetime.datetimeと競合しないようにalias
from google.transit import gtfs_realtime_pb2
from gtfs_loader import gtfs_repo, TOEI_GTFS_SCHEMA_VERSION
from route_engine import RouteContractError, RouteSearchLimitError
from reviewed_walk_time import (
    ReviewedWalkingLink,
    walk_edge_elapsed_minutes,
    walk_edge_is_available,
    walk_edge_resource_meters,
)
from walking_access import (
    haversine_m as haversine, distance_candidates, nearest_candidate,
    walking_elapsed_minutes,
)
from tokyo_route_signatures import transit_path_signature
from tokyo_route_geometry import path_to_route_geometry

# -------------------- チューニング定数 --------------------
print("[INFO] toei_engine loaded: build=2025-12-29-realtime", flush=True)
BUS_RIDE_COST = 0.8
RAIL_RIDE_COST = 0.8
WALK_COST = 1.5
WALK_SPEED_M_PER_MIN = 80.0
RAIL_BOARDING_MINUTES = 2

TRANSFER_PENALTY = 5.0

MAX_WALK_SEG_M = 600.0

# 追加: 経路として許容する最大所要時間・総徒歩距離
MAX_TRAVEL_MIN = 240.0      # 例: 4 時間を上限
MAX_TOTAL_WALK_M = 3000.0   # 例: 総徒歩 3km まで

DEBUG_PHASE = os.getenv("DEBUG_PHASE", "0") == "1"


# -------------------- ユーティリティ --------------------
def _rss_mb() -> float:
    try:
        with open("/proc/self/statm", "r") as f:
            parts = f.read().strip().split()
        if not parts:
            return -1.0
        rss_pages = int(parts[1])
        page_size = os.sysconf("SC_PAGE_SIZE")
        return (rss_pages * page_size) / (1024.0 * 1024.0)
    except Exception:
        try:
            import resource
            r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            if sys.platform == "darwin":
                return r / (1024.0 * 1024.0)
            return r / 1024.0
        except:
            return -1.0

def _mem_log(tag: str, extra: str = "") -> None:
    rss = _rss_mb()
    if extra:
        print(f"[MEM] {tag} rss={rss:.1f}MB {extra}", flush=True)
    else:
        print(f"[MEM] {tag} rss={rss:.1f}MB", flush=True)

def _phase_log(tag: str, extra: str = "") -> None:
    if not DEBUG_PHASE:
        return
    if extra:
        print(f"[PHASE] {tag} {extra}", flush=True)
    else:
        print(f"[PHASE] {tag}", flush=True)

def _file_size_bytes(path: str) -> int:
    try:
        return int(os.path.getsize(path))
    except Exception:
        return -1

def _line_norm(s: str) -> str:
    tbl = str.maketrans("０１２３４５６７８９　（）", "0123456789 ()")
    return (s or "").translate(tbl).replace(" ", "")

def _norm_line(s): return _line_norm(s)


def _gtfs_stop_id(pole_id) -> str | None:
    """Convert an ODPT pole identifier to the corresponding GTFS stop_id."""
    if not isinstance(pole_id, str):
        return None
    if "BusstopPole" not in pole_id:
        return pole_id if pole_id in gtfs_repo.stops else None
    match = re.search(r"\.(\d{1,5})\.(\d{1,2})(?:\.|$)", pole_id)
    if not match:
        return None
    return f"{int(match.group(1)):04d}-{int(match.group(2)):02d}"


def _native_toei_bus_graph(G):
    native = G.graph.get("toei_bus_topology_schema") == "toei-gtfs-topology/v2"
    if native != (getattr(gtfs_repo, "schema_version", None) == TOEI_GTFS_SCHEMA_VERSION):
        raise RouteContractError("Native Toei graph and GTFS repository contract mismatch")
    return native


def _native_route_stop_id(G, phys_key):
    attrs = G.nodes[phys_key]
    stop_id = attrs.get("gtfs_stop_id")
    if (attrs.get("gtfs_feed_id") != "toei_bus" or attrs.get("location_type") != 0
            or type(stop_id) is not str or stop_id not in gtfs_repo.stops
            or phys_key != ("phys", "gtfs:toei_bus:stop:" + stop_id)
            or gtfs_repo.stops[stop_id]["location_type"] != 0):
        raise RouteContractError(f"Invalid native Toei boarding-pole identity: {phys_key!r}")
    return stop_id


def _gtfs_bus_route_id(G, line_node) -> str | None:
    raw_route_id = G.nodes[line_node].get("route_id")
    if raw_route_id in gtfs_repo.routes:
        return raw_route_id
    line_display = G.nodes[line_node].get("disp") or ""
    if line_display:
        route_id = gtfs_repo.find_route_id_by_name(
            _line_norm(line_display.split()[0])
        )
        if route_id:
            return route_id
    return None


def _gtfs_bus_trip_display_title(route_id: str, trip_id: str) -> str:
    route = gtfs_repo.routes.get(route_id)
    if route is None:
        raise RouteContractError(
            f"GTFS bus trip references unknown route: "
            f"route_id={route_id!r} trip_id={trip_id!r}"
        )
    route_short_name = route.get("route_short_name")
    if not isinstance(route_short_name, str) or not route_short_name.strip():
        raise RouteContractError(
            f"GTFS bus route has no route_short_name: route_id={route_id!r}"
        )

    trip = gtfs_repo.trips.get(trip_id)
    if trip is None:
        raise RouteContractError(
            f"GTFS bus trip is missing: trip_id={trip_id!r}"
        )
    if trip.get("route_id") != route_id:
        raise RouteContractError(
            f"GTFS bus trip route mismatch: trip_id={trip_id!r} "
            f"expected={route_id!r} actual={trip.get('route_id')!r}"
        )
    headsign = trip.get("trip_headsign")
    if not isinstance(headsign, str) or not headsign.strip():
        raise RouteContractError(
            f"GTFS bus trip has no trip_headsign: trip_id={trip_id!r}"
        )

    normalized_headsign = headsign.strip()
    destination = (
        normalized_headsign
        if normalized_headsign.endswith("行")
        else f"{normalized_headsign}行"
    )
    return f"{route_short_name.strip()} {destination}"



def _bus_pattern_terminal_gtfs_stop_id(
    G, line_node, *, timetable_choices=None,
) -> str | None:
    if not (
        isinstance(line_node, tuple)
        and len(line_node) >= 3
        and line_node[0] == "line"
    ):
        raise RouteContractError(
            f"invalid bus line node for route-pattern terminal: {line_node!r}"
        )

    line_id = str(line_node[2])
    if not line_id.startswith("buspat:"):
        return None

    if timetable_choices is not None:
        # Bare node paths also have a manager with the authoritative ordered
        # occurrences. Reuse the selected-run resolver instead of inferring a
        # terminal by following a graph whose circular occurrences are merged.
        try:
            return timetable_choices._bus_pattern_terminal_stop_id(line_node)
        except RuntimeError as exc:
            raise RouteContractError(str(exc)) from exc

    current = line_node
    visited = set()
    while True:
        if current in visited:
            raise RouteContractError(
                f"bus route pattern contains a ride cycle: line_id={line_id!r}"
            )
        visited.add(current)

        successors = []
        for neighbor in G.successors(current):
            edge = G.get_edge_data(current, neighbor) or {}
            if edge.get("etype") != "ride" or edge.get("mode") != "bus":
                continue
            if not (
                isinstance(neighbor, tuple)
                and len(neighbor) >= 3
                and neighbor[0] == "line"
                and str(neighbor[2]) == line_id
            ):
                continue
            successors.append(neighbor)

        if len(successors) > 1:
            raise RouteContractError(
                f"bus route pattern branches unexpectedly: "
                f"line_id={line_id!r} node={current!r} successors={successors!r}"
            )
        if not successors:
            terminal_stop_id = _gtfs_stop_id(str(current[1]))
            if terminal_stop_id is None or not str(terminal_stop_id).strip():
                raise RouteContractError(
                    f"bus route-pattern terminal has no GTFS stop identity: "
                    f"line_id={line_id!r} node={current!r}"
                )
            return str(terminal_stop_id).strip()

        current = successors[0]

def _resolve_gtfs_bus_leg(
    G,
    line_node,
    origin_pole_id,
    destination_pole_id,
    earliest_departure_minute,
    day_type,
    required_stop_ids=None,
    *,
    timetable_choices=None,
):
    """Resolve one bus ride to a single GTFS trip and exact stop times."""
    if _native_toei_bus_graph(G):
        raise RouteContractError("Native Toei bus leg requires the selected run, not a bare node path")
    route_id = _gtfs_bus_route_id(G, line_node)
    origin_stop_id = _gtfs_stop_id(origin_pole_id)
    destination_stop_id = _gtfs_stop_id(destination_pole_id)
    if not route_id or not origin_stop_id or not destination_stop_id:
        return None

    active_service_ids = None
    if getattr(day_type, "has_gtfs_calendar", False):
        active_service_ids = day_type.active_service_ids

    required_terminal_stop_id = _bus_pattern_terminal_gtfs_stop_id(
        G,
        line_node,
        timetable_choices=timetable_choices,
    )
    return gtfs_repo.find_next_trip_leg(
        route_id,
        origin_stop_id,
        destination_stop_id,
        int(earliest_departure_minute),
        active_service_ids=active_service_ids,
        required_stop_ids=required_stop_ids,
        required_terminal_stop_id=required_terminal_stop_id,
    )


def _find_bus_alight_pole(G, path, board_index) -> str | None:
    """Find the physical alighting pole following a bus board edge."""
    for index in range(board_index + 1, len(path) - 1):
        edge_from, edge_to = path[index], path[index + 1]
        if not G.has_edge(edge_from, edge_to):
            continue
        if G.get_edge_data(edge_from, edge_to).get("etype") == "alight":
            return edge_to[1] if edge_to[0] == "phys" else None
    return None


def _bus_path_gtfs_stop_ids(G, path, board_index) -> list[str]:
    """Return the exact ordered GTFS stops traversed by one bus path leg."""
    stops = []
    origin_stop_id = _gtfs_stop_id(path[board_index][1])
    if origin_stop_id:
        stops.append(origin_stop_id)
    for index in range(board_index + 1, len(path) - 1):
        edge_from, edge_to = path[index], path[index + 1]
        if not G.has_edge(edge_from, edge_to):
            continue
        edge_type = G.get_edge_data(edge_from, edge_to).get("etype")
        if edge_type == "ride":
            stop_id = _gtfs_stop_id(edge_to[1])
            if stop_id and (not stops or stops[-1] != stop_id):
                stops.append(stop_id)
        elif edge_type == "alight":
            break
    return stops

def is_station_id(pid: str) -> bool:
    return isinstance(pid, str) and pid.startswith("odpt.Station:")

def is_toei(op):
    if isinstance(op, list): return any("Toei" in x for x in op)
    return isinstance(op, str) and "Toei" in op

def load_json(path):
    _phase_log("load_json begin", f"path={path}")
    t0 = time.perf_counter()
    size_b = _file_size_bytes(path)
    _mem_log("load_json begin", f"path={path} size={size_b}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    dt = time.perf_counter() - t0
    
    if isinstance(data, list):
        n = len(data)
    elif isinstance(data, dict):
        n = len(data.get("result", [])) if isinstance(data.get("result"), list) else 1
    else:
        n = 1

    _mem_log("load_json end", f"sec={dt:.2f} items={n}")
    if isinstance(data, dict):
        if "result" in data and isinstance(data["result"], list):
            return data["result"]
        return [data]
    return data if isinstance(data, list) else [data]

def get_id(o): return o.get("owl:sameAs") or o.get("@id") or o.get("id")
def get_lat(o): return o.get("geo:lat")
def get_lon(o): return o.get("geo:long")

def get_localized_en(o, key):
    value = o.get(key)
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError(f"{key} must be a language map: {get_id(o)}")
    english = value.get("en")
    if english is None:
        return None
    if not isinstance(english, str) or not english.strip():
        raise ValueError(f"{key}.en must be a non-empty string: {get_id(o)}")
    return english.strip()

def _bus_pattern_english_title(full_title, seq, phys):
    if not seq:
        return None
    destination_en = phys[seq[-1]].get("name_en")
    if not destination_en:
        return None
    route_code = str(full_title).strip().split(maxsplit=1)[0]
    if not route_code:
        return None
    return f"{route_code} · {destination_en}"

def time_str_to_min(t_str):
    if not t_str: return 99999
    h, m = map(int, t_str.split(":"))
    return h * 60 + m

def min_to_time_str(m):
    h = int(m // 60)
    mn = int(m % 60)
    return f"{h:02d}:{mn:02d}"


def serialized_transfer_wait_start_minute(
    current_minute: float,
    *,
    has_prior_ride: bool,
) -> float:
    if not math.isfinite(current_minute):
        raise RouteContractError(
            f"transfer wait start is not finite: {current_minute!r}"
        )
    if not has_prior_ride:
        return current_minute

    nearest_minute = round(current_minute)
    if abs(current_minute - nearest_minute) <= 1e-9:
        return float(nearest_minute)
    return float(math.ceil(current_minute))



# -------------------- Path Chain Logic (Integer Index Based) --------------------
def _chain_new(chain_store, node, parent_idx):
    chain_store.append((node, parent_idx))
    return len(chain_store) - 1

def reconstruct_path_idx(chain_store, idx):
    path = []
    cur = idx
    while cur is not None:
        node, parent = chain_store[cur]
        path.append(node)
        cur = parent
    path.reverse()
    return path


# -------------------- [追加] 共通化した日付判定ロジック --------------------
class ServiceDayType(str):
    """Legacy day-type string plus exact GTFS services for one date."""

    def __new__(
        cls,
        value: str,
        service_date: datetime.date,
        active_service_ids: frozenset[str],
        has_gtfs_calendar: bool,
    ):
        instance = str.__new__(cls, value)
        instance.service_date = service_date
        instance.active_service_ids = active_service_ids
        instance.has_gtfs_calendar = has_gtfs_calendar
        return instance


def determine_toei_rail_day(service_date: datetime.date) -> ServiceDayType:
    from app.services.train_service_calendar import train_calendar

    profile = train_calendar().rail_profile(service_date)
    return ServiceDayType(profile, service_date, frozenset(), False)


def determine_day_type(target_date: datetime.date | datetime.datetime | str | None) -> str:
    """
    日付を受け取り、平日(weekday)/土曜(saturday)/休日(holiday) を判定して返す。
    jpholiday があれば祝日判定も行う。
    """
    d = None
    if target_date is None:
        d = datetime.date.today()
    elif isinstance(target_date, str):
        try:
            d = datetime.datetime.strptime(target_date, "%Y-%m-%d").date()
        except ValueError:
            d = datetime.date.today()
    elif isinstance(target_date, datetime.datetime):
        d = target_date.date()
    elif isinstance(target_date, datetime.date):
        d = target_date
    else:
        d = datetime.date.today()

    weekday = d.weekday()

    # 祝日判定
    try:
        import jpholiday
        is_holiday = jpholiday.is_holiday(d)
    except ImportError:
        is_holiday = False

    if weekday == 6 or is_holiday:
        base_day_type = "holiday"
    elif weekday == 5:
        base_day_type = "saturday"
    else:
        base_day_type = "weekday"

    has_gtfs_calendar = bool(
        getattr(gtfs_repo, "is_loaded", False)
        and (
            getattr(gtfs_repo, "service_calendar", None)
            or getattr(gtfs_repo, "service_exceptions", None)
        )
    )
    active_service_ids = (
        gtfs_repo.get_active_service_ids(d)
        if has_gtfs_calendar
        else frozenset()
    )
    return ServiceDayType(
        base_day_type,
        d,
        active_service_ids,
        has_gtfs_calendar,
    )




# -------------------- 空間インデックス (Grid Index) --------------------
REF_LAT = 35.681236  # Tokyo Station
REF_LON = 139.767125
METERS_PER_DEG_LAT = 111_132.954
METERS_PER_DEG_LON = 91_387.818 

def to_local_meters(lat, lon):
    y = (lat - REF_LAT) * METERS_PER_DEG_LAT
    x = (lon - REF_LON) * METERS_PER_DEG_LON
    return x, y

class SpatialIndex:
    def __init__(self, G=None, cell_size_m=500.0):
        self.cell_size_m = cell_size_m
        self.grid = defaultdict(list)
        if G:
            self.build(G)

    def build(self, G):
        print(f"[INFO] Building SpatialIndex (cell={self.cell_size_m}m)...", flush=True)
        count = 0
        for n, d in G.nodes(data=True):
            if n[0] == "phys" and "lat" in d and "lon" in d:
                x, y = to_local_meters(d["lat"], d["lon"])
                cx = int(x // self.cell_size_m)
                cy = int(y // self.cell_size_m)
                self.grid[(cx, cy)].append((n, d["lat"], d["lon"]))
                count += 1
        print(f"[INFO] Indexed {count} phys nodes.", flush=True)

    def nearby_candidates(self, lat, lon, radius_m):
        x, y = to_local_meters(lat, lon)
        cx = int(x // self.cell_size_m)
        cy = int(y // self.cell_size_m)
        
        candidates = []
        range_val = int(math.ceil(radius_m / self.cell_size_m))
        
        for dx in range(-range_val, range_val + 1):
            for dy in range(-range_val, range_val + 1):
                cell = (cx + dx, cy + dy)
                for item in self.grid.get(cell, []):
                    candidates.append(item)
        return candidates

def pole_base(pid: str) -> str:
    # NOTE: With normalization removed, pole_base_index_* and finalize_indexes()
    # will effectively be non-merged indexes (harmless but less meaningful),
    # and are candidates for future cleanup if normalization is fully removed.
    return pid

# -------------------- 時刻表マネージャー (名寄せ強化版 + リアルタイム) --------------------
class TimetableManager:
    def __init__(self):
        # key: pole_id, value: { route_id: [{'dep': minutes, 'dest': dest_pole_id}, ...] }
        self.bus_departures_weekday = {}
        self.bus_departures_saturday = {}
        self.bus_departures_holiday = {}
        # pole_id -> route_id -> exact GTFS/ODPT service_id -> departures
        self.bus_departures_by_service = {}
        self._service_departures_cache = {}
        
        # ID-based indexes (pole_base -> [pole_id, ...])
        self.pole_base_index_weekday = defaultdict(list)
        self.pole_base_index_saturday = defaultdict(list)
        self.pole_base_index_holiday = defaultdict(list)
        
        self._resolved_pole_cache = {}
        
        self._debug_once = set()
        self._debug_counts = defaultdict(int)

        self.route_patterns_map = defaultdict(list) 
        self.pattern_stops_map = {}
        
        # key: station_id, value: [ {dep, arr, next_sta, train_id} ]
        self.train_patterns_weekday = {}
        self.train_patterns_weekend = {}
        
        self.name_to_pids = defaultdict(list)
        self.realtime_delays = {} # Train location delays

        # === Realtime Extensions ===
        self.bus_realtime_delays = defaultdict(float) # route_id -> avg_delay_min
        self.latest_bus_positions = [] # Store raw realtime bus data
        self.train_status_text = {} # railway_id -> text
        self.train_service_suspended = set() # railway_id
        self.latest_train_info = [] # Store raw realtime train info
        self.latest_gtfsrt_vehicles = {} # vehicle_id -> {lat, lon, timestamp, etc}

    def __setstate__(self, state):
        self.__dict__.update(state)
        # Fail-safe initializations for backward compatibility of pickle
        if not hasattr(self, "bus_realtime_delays"): self.bus_realtime_delays = defaultdict(float)
        if not hasattr(self, "latest_bus_positions"): self.latest_bus_positions = []
        if not hasattr(self, "train_status_text"): self.train_status_text = {}
        if not hasattr(self, "train_service_suspended"): self.train_service_suspended = set()
        if not hasattr(self, "latest_train_info"): self.latest_train_info = []
        if not hasattr(self, "latest_gtfsrt_vehicles"): self.latest_gtfsrt_vehicles = {}
        if not hasattr(self, "pattern_stops_map"): self.pattern_stops_map = {}
        if not hasattr(self, "bus_departures_by_service"): self.bus_departures_by_service = {}
        if not hasattr(self, "_service_departures_cache"): self._service_departures_cache = {}
        
        need_rebuild_indexes = False
        if (not hasattr(self, "pole_base_index_weekday")) or (self.pole_base_index_weekday is None): need_rebuild_indexes = True
        if need_rebuild_indexes:
            self.pole_base_index_weekday = defaultdict(list)
            self.pole_base_index_saturday = defaultdict(list)
            self.pole_base_index_holiday = defaultdict(list)

        if (not hasattr(self, "_resolved_pole_cache")) or (self._resolved_pole_cache is None):
            self._resolved_pole_cache = {}

        has_any_bus_data = False
        if hasattr(self, "bus_departures_weekday") and self.bus_departures_weekday: has_any_bus_data = True
        
        if has_any_bus_data:
            self.finalize_indexes()

    def update_train_info_text(self, info_list):
        self.train_status_text.clear()
        self.train_service_suspended.clear()
        for info in info_list:
            railway_id = info.get("odpt:railway")
            text_obj = info.get("odpt:trainInformationText") or {}
            text = text_obj.get("ja", "")
            if not railway_id: continue
            
            self.train_status_text[railway_id] = text
            if "見合わせ" in text or "運休" in text:
                self.train_service_suspended.add(railway_id)

    def _guess_railway_id(self, station_id):
        # odpt.Station:Toei.Asakusa.Oshiage -> odpt.Railway:Toei.Asakusa
        if "Toei." in station_id:
            parts = station_id.split(".")
            if len(parts) >= 2:
                return f"odpt.Railway:Toei.{parts[1]}"
        return None

    def debug_once(self, key, msg):
        self._debug_counts[key] += 1
        if key not in self._debug_once:
            self._debug_once.add(key)
            print(msg, flush=True)
            
    def _build_pole_base_index_for(self, departures_dict, out_index):
        out_index.clear()
        for pid in departures_dict.keys():
            out_index[pole_base(pid)].append(pid)

    def finalize_indexes(self):
        self._build_pole_base_index_for(self.bus_departures_weekday, self.pole_base_index_weekday)
        self._build_pole_base_index_for(self.bus_departures_saturday, self.pole_base_index_saturday)
        self._build_pole_base_index_for(self.bus_departures_holiday, self.pole_base_index_holiday)
        print("[INFO] Bus ID-based indexes finalized.", flush=True)
        
    def update_delays(self, train_data_list):
        count = 0
        for t in train_data_list:
            t_num = t.get("odpt:trainNumber")
            delay = t.get("odpt:delay", 0)
            if t_num:
                self.realtime_delays[t_num] = delay
                count += 1

    def get_delays_snapshot(self):
        return self.realtime_delays.copy()

    def load_bus_route_patterns(self, json_path):
        data = load_json(json_path)
        count = 0
        seen = defaultdict(set)
        for entry in data:
            route_id = entry.get("odpt:busroute")
            pattern_id = entry.get("odpt:busroutePattern") or entry.get("owl:sameAs")
            orders = entry.get("odpt:busstopPoleOrder") or []
            try: orders = sorted(orders, key=lambda x: x.get("odpt:index", 0))
            except: pass
            seq = [o.get("odpt:busstopPole") for o in orders if o.get("odpt:busstopPole")]
            if not route_id or not seq: continue
            if pattern_id:
                self.pattern_stops_map[pattern_id] = seq
            key = tuple(seq)
            if key in seen[route_id]:
                continue
            seen[route_id].add(key)
            if route_id not in self.route_patterns_map: self.route_patterns_map[route_id] = []
            self.route_patterns_map[route_id].append(seq)
            count += 1
        del data
        gc.collect()
        _mem_log("load_bus_route_patterns done", f"entries={count}")

    def load_bus_timetables(self, json_path):
        _phase_log("load_bus_timetables begin", f"path={json_path}")
        data = load_json(json_path)
        count = 0
        for entry in data:
            pole_id = entry.get("odpt:busstopPole")
            route_id = entry.get("odpt:busroute")
            calendar = entry.get("odpt:calendar", "")
            if not pole_id: continue
            times = []
            for obj in entry.get("odpt:busstopPoleTimetableObject", []):
                dep = obj.get("odpt:departureTime")
                dest = obj.get("odpt:destinationBusstopPole")
                # In our dataset, odpt:trip is missing. We use odpt:busroutePattern as a proxy for identification.
                pattern_id = obj.get("odpt:busroutePattern")
                if dep:
                    times.append({ "dep": time_str_to_min(dep), "dest": dest, "trip": pattern_id })
            times.sort(key=lambda x: x["dep"])
            if not times: continue

            service_id = calendar.rsplit(".", 1)[-1]
            if re.fullmatch(r"[^.]+-\d+", service_id):
                pole_services = self.bus_departures_by_service.setdefault(
                    pole_id, {}
                )
                route_services = pole_services.setdefault(route_id, {})
                route_services.setdefault(service_id, []).extend(times)

            targets = []
            is_wk = ("Weekday" in calendar or calendar.endswith("-170") or calendar.endswith("-174"))
            is_sat = ("Saturday" in calendar or calendar.endswith("-160"))
            is_hol = ("Holiday" in calendar or calendar.endswith("-100") or calendar.endswith("-109"))

            if is_wk: targets.append(self.bus_departures_weekday)
            if is_sat: targets.append(self.bus_departures_saturday)
            if is_hol: targets.append(self.bus_departures_holiday)
            
            for target_dict in targets:
                if pole_id not in target_dict: target_dict[pole_id] = {}
                if route_id not in target_dict[pole_id]: target_dict[pole_id][route_id] = []
                target_dict[pole_id][route_id].extend(times)
            count += 1
        
        del data
        gc.collect()
        for d in [self.bus_departures_weekday, self.bus_departures_saturday, self.bus_departures_holiday]:
            for pid in d:
                for rid in d[pid]:
                    d[pid][rid].sort(key=lambda x: x["dep"])
        for routes in self.bus_departures_by_service.values():
            for services in routes.values():
                for departures in services.values():
                    departures.sort(key=lambda x: x["dep"])
        self._service_departures_cache.clear()
        self.finalize_indexes()
        _phase_log("load_bus_timetables end", f"entries={count}")

    def load_train_timetables(self, json_path):
        # Loading appends to the existing dictionaries. Invalidate before the
        # first mutation so no interval minimum outlives its static data.
        from tokyo_time_bounds import invalidate_static_time_index
        invalidate_static_time_index(manager=self)
        _phase_log("load_train_timetables begin", f"path={json_path}")
        data = load_json(json_path)
        count = 0
        for entry_index, entry in enumerate(data):
            train_num = entry.get("odpt:trainNumber")
            calendar = entry.get("odpt:calendar", "")
            run_key = entry.get("owl:sameAs") or entry.get("@id") or (
                f"{calendar}|{entry.get('odpt:railway')}|{train_num}|{entry_index}"
            )
            objs = entry.get("odpt:trainTimetableObject", [])
            target_dict = self.train_patterns_weekend
            if "Weekday" in calendar: target_dict = self.train_patterns_weekday

            prev = None
            clock_floor = 0
            for stop_sequence, obj in enumerate(objs):
                sid = obj.get("odpt:departureStation") or obj.get("odpt:arrivalStation")
                if not sid: continue
                dep_str = obj.get("odpt:departureTime")
                arr_str = obj.get("odpt:arrivalTime")

                if prev:
                    prev_sid, prev_dep_str, prev_sequence = prev
                    if prev_sid and sid:
                        if prev_dep_str and arr_str:
                            real_dep = time_str_to_min(prev_dep_str)
                            real_arr = time_str_to_min(arr_str)
                            while real_dep < clock_floor:
                                real_dep += 1440
                            while real_arr < real_dep:
                                real_arr += 1440
                            clock_floor = real_arr
                            if real_dep < 99999 and real_arr < 99999 and real_arr >= real_dep:
                                if prev_sid not in target_dict: target_dict[prev_sid] = []
                                target_dict[prev_sid].append({
                                    "dep": real_dep, 
                                    "arr": real_arr, 
                                    "next_sta": sid,
                                    "train_num": train_num,
                                    "run_key": str(run_key),
                                    "stop_sequence": prev_sequence,
                                    "calendar": calendar,
                                })
                next_dep_str = dep_str if dep_str else arr_str
                prev = (sid, next_dep_str, stop_sequence)
            count += 1
        for d in [self.train_patterns_weekday, self.train_patterns_weekend]:
            for sid in d: d[sid].sort(key=lambda x: x["dep"])
        self.train_run_schema_version = 1
        _phase_log("load_train_timetables end", f"entries={count}")

    def build_name_index(self, G):
        print("[INFO] Building Name Index for fuzzy matching...", flush=True)
        count = 0
        for n, d in G.nodes(data=True):
            if n[0] == "phys":
                name = d.get("name")
                pid = n[1]
                if name:
                    self.name_to_pids[name].append(pid)
                    count += 1
        print(f"[INFO] Index built. Total {count} nodes.", flush=True)

    def _bus_candidates_for_day(self, pole_id, route_id, day_type):
        has_exact_calendar = getattr(day_type, "has_gtfs_calendar", False)
        if has_exact_calendar and self.bus_departures_by_service:
            route_services = (
                self.bus_departures_by_service.get(pole_id, {}).get(route_id)
            )
            if route_services is not None:
                date_key = day_type.service_date.isoformat()
                cache_key = (date_key, pole_id, route_id)
                cached = self._service_departures_cache.get(cache_key)
                if cached is not None:
                    return cached
                active = day_type.active_service_ids
                departures = [
                    trip
                    for service_id, trips in route_services.items()
                    if service_id in active
                    for trip in trips
                ]
                departures.sort(key=lambda trip: trip["dep"])
                self._service_departures_cache[cache_key] = departures
                return departures

        if day_type == "saturday":
            target_dict = self.bus_departures_saturday
        elif day_type == "holiday":
            target_dict = self.bus_departures_holiday
        else:
            target_dict = self.bus_departures_weekday
        return target_dict.get(pole_id, {}).get(route_id)

    def get_next_bus_departure(self, pole_id, route_id, current_time_min, pole_name=None, day_type="weekday", target_pole_id=None, debug=False, use_realtime=True):
        delay_min = (
            self.bus_realtime_delays.get(route_id, 0.0)
            if use_realtime
            else 0.0
        )
        effective_search_time = current_time_min - delay_min

        candidate_trips = self._bus_candidates_for_day(
            pole_id, route_id, day_type
        )
        if not candidate_trips:
            return None, None

        def is_valid_trip(trip, rid, board_pole_id):
            if not target_pole_id:
                return True
            dest_id = trip.get("dest")
            pattern_id = trip.get("trip")
            if pattern_id and pattern_id in self.pattern_stops_map:
                stops = self.pattern_stops_map[pattern_id]
                # Policy: when destination is missing or not in the pattern sequence, allow the trip.
                if not dest_id or dest_id not in stops:
                    return True
                if board_pole_id not in stops:
                    return True
                b = stops.index(board_pole_id)
                d = stops.index(dest_id)
                if d < b:
                    return False
                # Policy: if target stop is not in the pattern sequence, treat it as invalid.
                if target_pole_id not in stops:
                    return False
                t = stops.index(target_pole_id)
                return b <= t <= d

            patterns = self.route_patterns_map.get(rid) or []
            if not patterns:
                return True

            any_directional_pattern = False
            for stops in patterns:
                if board_pole_id not in stops:
                    continue
                if dest_id not in stops:
                    continue
                b = stops.index(board_pole_id)
                d = stops.index(dest_id)
                if d < b:
                    continue

                any_directional_pattern = True

                if target_pole_id not in stops:
                    continue
                t = stops.index(target_pole_id)
                if b <= t <= d:
                    return True

            if any_directional_pattern:
                return False
            return True

        L = len(candidate_trips)
        lo, hi = 0, L
        while lo < hi:
            mid = (lo + hi) // 2
            if candidate_trips[mid]["dep"] < effective_search_time:
                lo = mid + 1
            else:
                hi = mid

        for i in range(lo, L):
            trip = candidate_trips[i]
            if is_valid_trip(trip, route_id, pole_id):
                return trip["dep"] + delay_min, trip.get("trip")

        return None, None

    def get_future_bus_trips(self, pole_id, route_id, current_time_min, limit=10, pole_name=None, day_type="weekday", target_pole_id=None, debug=False):
        delay_min = self.bus_realtime_delays.get(route_id, 0.0)
        effective_search_time = current_time_min - delay_min

        if not debug:
            debug = os.getenv("DEBUG_BUS") == "1"

        candidate_trips = self._bus_candidates_for_day(
            pole_id, route_id, day_type
        )
        if not candidate_trips:
            return []

        def is_valid_trip(trip, rid, board_pole_id):
            if not target_pole_id:
                return True
            dest_id = trip.get("dest")
            if not dest_id:
                return True
            patterns = self.route_patterns_map.get(rid) or []
            if not patterns:
                return True

            for stops in patterns:
                if board_pole_id not in stops or dest_id not in stops:
                    continue
                b = stops.index(board_pole_id)
                d = stops.index(dest_id)
                if d < b:
                    continue
                if target_pole_id not in stops:
                    continue
                t = stops.index(target_pole_id)
                if b <= t <= d:
                    return True
            return True

        L = len(candidate_trips)
        lo, hi = 0, L
        while lo < hi:
            mid = (lo + hi) // 2
            if candidate_trips[mid]["dep"] < effective_search_time:
                lo = mid + 1
            else:
                hi = mid

        out = []
        for i in range(lo, L):
            trip = candidate_trips[i]
            if is_valid_trip(trip, route_id, pole_id):
                out.append(trip)
                if len(out) >= limit:
                    break
        return out

    def get_next_train_arrival(self, current_sta, next_sta, current_time_min, day_type="weekday", delays_snapshot=None, use_realtime=True):
        # 1. Suspension Check
        railway_id = self._guess_railway_id(current_sta)
        if (
            use_realtime
            and railway_id
            and railway_id in self.train_service_suspended
        ):
            return None # Line suspended

        rail_day = getattr(day_type, "toei_rail_day", day_type)
        from tokyo_timetable_choices import _calendar_matches

        target_dict = self.train_patterns_weekday if rail_day == "weekday" else self.train_patterns_weekend
        trains = target_dict.get(current_sta)
        if not trains: return None
        
        delays_source = (
            delays_snapshot
            if use_realtime and delays_snapshot is not None
            else (self.realtime_delays if use_realtime else {})
        )
        
        # 2. Status Text Fallback Check
        status_delay_penalty = 0.0
        if use_realtime and railway_id:
            text = self.train_status_text.get(railway_id, "")
            if "遅延" in text:
                 # If explicit delay data is missing but text says delay, apply penalty
                 status_delay_penalty = 10.0

        for t in trains:
            if not _calendar_matches(t.get("calendar"), rail_day):
                continue
            base_dep = t["dep"]
            base_arr = t["arr"]
            
            # Numeric delay from odpt:Train
            delay_sec = delays_source.get(t["train_num"], 0)
            delay_min = delay_sec / 60.0
            
            # If no numeric delay but status says delay, use penalty
            if delay_min == 0 and status_delay_penalty > 0:
                delay_min = status_delay_penalty

            actual_dep = base_dep + delay_min
            actual_arr = base_arr + delay_min

            if actual_dep >= current_time_min and t["next_sta"] == next_sta:
                return actual_arr
        return None

# -------------------- グラフ構築 --------------------
def build_graph(busstop_poles_path, busroute_patterns_path, stations_path, railways_path, walk_radius=300, *, reviewed_walk_links=()):
    _phase_log("build_graph begin", f"walk_radius={walk_radius}")
    G = nx.DiGraph()
    poles = load_json(busstop_poles_path)
    phys = {}
    for p in poles:
        pid = get_id(p)
        lat, lon = get_lat(p), get_lon(p)
        if pid and lat and lon:
            name_en = get_localized_en(p, "title")
            if name_en is None:
                raise ValueError(
                    f"ODPT BusstopPole has no official title.en: {pid}"
                )
            phys[pid] = {
                "lat": float(lat),
                "lon": float(lon),
                "name": p.get("dc:title") or pid,
                "name_en": name_en,
            }
    stations = load_json(stations_path)
    for s in stations:
        if not is_toei(s.get("odpt:operator")): continue
        sid = get_id(s)
        lat, lon = get_lat(s), get_lon(s)
        if sid and lat and lon:
            name_en = get_localized_en(s, "odpt:stationTitle")
            if name_en is None:
                raise ValueError(
                    f"ODPT Station has no official odpt:stationTitle.en: {sid}"
                )
            station_code = s.get("odpt:stationCode")
            if station_code is not None:
                station_code = str(station_code).strip() or None
            phys[sid] = {
                "lat": float(lat),
                "lon": float(lon),
                "name": s.get("dc:title") or sid,
                "name_en": name_en,
                "station_code": station_code,
            }
    for pid, d in phys.items():
        G.add_node(("phys", pid), **d, kind="phys")

    def ensure_line_node(
        phys_id,
        line_id,
        display_name,
        mode,
        real_route_id=None,
        display_name_en=None,
    ):
        n = ("line", phys_id, line_id)
        if n not in G:
            base = phys[phys_id]
            G.add_node(
                n,
                lat=base["lat"],
                lon=base["lon"],
                name=f"{base['name']}@{display_name}",
                name_en=(
                    f"{base['name_en']}@{display_name_en}"
                    if base.get("name_en") and display_name_en
                    else None
                ),
                line=line_id,
                kind="line",
                disp=display_name,
                disp_en=display_name_en,
                norm=_norm_line(display_name),
                mode=mode,
                route_id=real_route_id,
            )
            G.add_edge(("phys", phys_id), n, w=TRANSFER_PENALTY, etype="board")
            G.add_edge(n, ("phys", phys_id), w=0, etype="alight")
        return n

    patterns = load_json(busroute_patterns_path)
    for pat in patterns:
        if not is_toei(pat.get("odpt:operator")): continue
        route_id = pat.get("odpt:busroute")
        pattern_id = get_id(pat)
        full_title = pat.get("dc:title") or "???"
        disp = full_title
        line_id = f"buspat:{pattern_id}" if pattern_id else route_id
        orders = pat.get("odpt:busstopPoleOrder") or []
        try: orders = sorted(orders, key=lambda x: x.get("odpt:index", 0))
        except: pass
        seq = [o.get("odpt:busstopPole") for o in orders if o.get("odpt:busstopPole") in phys]
        disp_en = _bus_pattern_english_title(full_title, seq, phys)
        if seq and disp_en is None:
            raise ValueError(
                f"ODPT BusroutePattern has no English destination label: {pattern_id}"
            )

        for a, b in zip(seq, seq[1:]):
            na = ensure_line_node(
                a,
                line_id,
                disp,
                "bus",
                route_id,
                display_name_en=disp_en,
            )
            nb = ensure_line_node(
                b,
                line_id,
                disp,
                "bus",
                route_id,
                display_name_en=disp_en,
            )
            if not G.has_edge(na, nb):
                G.add_edge(na, nb, w=BUS_RIDE_COST, etype="ride", line=line_id, mode="bus")

    railways = load_json(railways_path)
    for rw in railways:
        if not is_toei(rw.get("odpt:operator")): continue
        line_id = get_id(rw)
        disp = rw.get("dc:title") or line_id
        disp_en = get_localized_en(rw, "odpt:railwayTitle")
        if disp_en is None:
            raise ValueError(
                f"ODPT Railway has no official odpt:railwayTitle.en: {line_id}"
            )
        orders = rw.get("odpt:stationOrder") or []
        try: orders = sorted(orders, key=lambda x: x.get("odpt:index", 0))
        except: pass
        seq = [o.get("odpt:station") for o in orders if o.get("odpt:station") in phys]
        for a, b in zip(seq, seq[1:]):
            na = ensure_line_node(
                a,
                line_id,
                disp,
                "rail",
                display_name_en=disp_en,
            )
            nb = ensure_line_node(
                b,
                line_id,
                disp,
                "rail",
                display_name_en=disp_en,
            )
            G.add_edge(na, nb, w=RAIL_RIDE_COST, etype="ride", line=line_id, mode="rail")
            G.add_edge(nb, na, w=RAIL_RIDE_COST, etype="ride", line=line_id, mode="rail")

    print("[INFO] Adding ConnectingStation edges...", flush=True)
    count_connect = 0
    for s in stations:
        if not is_toei(s.get("odpt:operator")): continue
        sid = get_id(s)
        connects = s.get("odpt:connectingStation")
        if connects:
            if isinstance(connects, str): connects = [connects]
            u = ("phys", sid)
            if u not in G: continue
            
            for target in connects:
                v = ("phys", target)
                if G.has_node(v):
                    if G.has_edge(u, v): continue
                    
                    d_u = G.nodes[u]
                    d_v = G.nodes[v]
                    dist = haversine(d_u.get("lat",0), d_u.get("lon",0), d_v.get("lat",0), d_v.get("lon",0))
                    
                    minutes = max(1.0, dist / WALK_SPEED_M_PER_MIN)
                    w = WALK_COST * minutes
                    G.add_edge(u, v, w=w, etype="walk", meters=dist, connecting_station=True)
                    G.add_edge(v, u, w=w, etype="walk", meters=dist, connecting_station=True)
                    count_connect += 1
    print(f"[INFO] Added {count_connect} connecting station edges.", flush=True)

    _phase_log("connect_walk_edges_phys begin", f"radius_m={walk_radius}")
    connect_walk_edges_phys(G, radius_m=walk_radius)
    _phase_log("connect_walk_edges_phys end")
    apply_reviewed_walking_links(G, reviewed_walk_links)

    del poles
    del stations
    del patterns
    del railways
    import gc
    gc.collect()
    _mem_log("build_graph done")
    _phase_log("build_graph end")
    return G

def apply_reviewed_walking_links(graph, links) -> None:
    """Apply explicitly evidenced, directional corrections to existing edges.

    Validates *all* entries before changing any graph edge; stale IDs, bad
    geometry and missing walk edges refuse the entire reviewed batch.
    Defaults to no changes when links are empty. Only reviewed station/platform
    access durations may affect public Tokyo graph search.
    """
    pending = []
    seen = set()
    for link in links:
        if not isinstance(link, ReviewedWalkingLink):
            raise ValueError("Tokyo reviewed walking links require ReviewedWalkingLink")
        first = ("phys", link.from_stop_id)
        second = ("phys", link.to_stop_id)
        key = (first, second)
        if key in seen:
            raise ValueError("duplicate directed Tokyo reviewed walk link")
        seen.add(key)
        if (first not in graph or second not in graph
                or not graph.has_edge(first, second)
                or graph.edges[first, second].get("etype") != "walk"):
            raise ValueError("Tokyo reviewed walking link refers to missing walk edge")
        a, b = graph.nodes[first], graph.nodes[second]
        straight = haversine(a["lat"], a["lon"], b["lat"], b["lon"])
        if not math.isfinite(straight) or link.walk_meters + 1 < straight:
            raise ValueError("reviewed walk is shorter than GTFS point distance")
        if link.walk_meters > MAX_WALK_SEG_M:
            raise ValueError("reviewed walk exceeds Tokyo per-segment walk limit")
        pending.append((first, second, link))
    for first, second, link in pending:
        edge = graph.edges[first, second]
        edge.update(
            meters=link.walk_meters,
            reviewed_walk_minutes=link.walk_minutes,
            walking_connection_verified=True,
            evidence_url=link.official_evidence_url,
            w=WALK_COST * link.walk_minutes,
        )


def connect_walk_edges_phys(G, radius_m=300):
    si = SpatialIndex(G)
    phys_nodes = []
    for n, d in G.nodes(data=True):
        if n[0] != "phys": continue
        phys_nodes.append((n, d))

    for u, du in phys_nodes:
        candidates = si.nearby_candidates(du["lat"], du["lon"], radius_m)
        for v, lat, lon in candidates:
            if u == v: continue
            dist = haversine(du["lat"], du["lon"], lat, lon)
            if dist <= radius_m:
                 minutes = walking_elapsed_minutes(dist, speed_m_per_min=WALK_SPEED_M_PER_MIN, minimum_minutes=1.0)
                 w = WALK_COST * minutes
                 if not G.has_edge(u, v):
                     G.add_edge(u, v, w=w, etype="walk", meters=dist)
                 if not G.has_edge(v, u):
                     G.add_edge(v, u, w=w, etype="walk", meters=dist)

def get_virtual_connections(G, lat, lon, name="目的地", walk_radius=300, spatial_index=None):
    dest_id = f"dest:{lat:.6f},{lon:.6f}"
    dest_node = ("phys", dest_id)
    if spatial_index:
        points = spatial_index.nearby_candidates(lat, lon, walk_radius)
    else:
        points = ((n, d.get("lat"), d.get("lon"))
                  for n, d in G.nodes(data=True) if n[0] == "phys")
    connections = []
    for node, dist in distance_candidates(points, lat, lon, radius_m=walk_radius, distance=haversine):
        minutes = walking_elapsed_minutes(dist, speed_m_per_min=WALK_SPEED_M_PER_MIN, minimum_minutes=1.0)
        connections.append((node, WALK_COST * minutes, dist))
    return dest_node, connections

def nearest_phys(G, lat, lon, station_only=False, spatial_index=None):
    candidates = []
    if spatial_index:
        raw_candidates = spatial_index.nearby_candidates(lat, lon, 1000)
        candidates = [(nid, G.nodes[nid]) for nid,_,_ in raw_candidates]
        if not candidates:
             candidates = G.nodes(data=True)
    else:
        candidates = G.nodes(data=True)

    points = ((n, d["lat"], d["lon"]) for n, d in candidates
              if n[0] == "phys" and (not station_only or is_station_id(n[1])))
    return nearest_candidate(points, lat, lon, distance=haversine)

# -------------------- 共通ロジック: 時間計算ヘルパー --------------------
def _edge_uses_rail(G, u, v):
    edge = G.get_edge_data(u, v) or {}
    if edge.get("mode") == "rail":
        return True
    for node in (u, v):
        if (
            node in G
            and node[0] == "line"
            and G.nodes[node].get("mode") == "rail"
        ):
            return True
    return False


def advance_time(G, tm, u, v, curr_time, day_type="weekday", delays_snapshot=None, use_realtime=True, *, edge=None, **kwargs):
    if edge is None:
        if not G.has_edge(u, v):
            return curr_time
        edge = G.edges[u, v]
    etype = edge.get("etype")
    meters = edge.get("meters", 0)

    if etype == "walk":
        elapsed = walk_edge_elapsed_minutes(edge, speed_m_per_min=WALK_SPEED_M_PER_MIN)
        if not walk_edge_is_available(
            edge, departure_minute=curr_time, elapsed_minutes=elapsed
        ):
            return None
        return curr_time + elapsed

    if etype == "board":
        node = v if v[0] == "line" else u
        mode = G.nodes[node].get("mode")

        if mode == "bus":
            route_id = G.nodes[node].get("route_id")
            stop_name = G.nodes[u].get("name")
            target_pid = kwargs.get("target_pole_id")

            dep, _ = tm.get_next_bus_departure(
                u[1], route_id, curr_time,
                pole_name=stop_name,
                day_type=day_type,
                target_pole_id=target_pid,
                use_realtime=use_realtime,
            )
            if dep is None:
                return None
            return dep
        elif mode == "rail":
            return curr_time + RAIL_BOARDING_MINUTES
        return curr_time

    if etype == "ride":
        mode = edge.get("mode")
        if mode == "rail":
            arr = tm.get_next_train_arrival(
                u[1],
                v[1],
                curr_time,
                day_type=day_type,
                delays_snapshot=delays_snapshot,
                use_realtime=use_realtime,
            )
            return arr
        elif mode == "bus":
            if meters > 0:
                return curr_time + (meters / 250.0) + 0.8
            else:
                return curr_time + 2.5
        return curr_time

    if etype in ("alight", "xfer"):
        return curr_time + 1.0

    return curr_time

# -------------------- 共通ロジック: セグメント詳細化 --------------------
def path_to_coords(G, path):
    points = []
    for u in path:
        if u[0] == "phys" and str(u[1]).startswith("dest:"):
            try:
                parts = str(u[1]).split(":")[1].split(",")
                lat, lon = float(parts[0]), float(parts[1])
                points.append([lat, lon])
            except: pass
        elif u in G.nodes:
            d = G.nodes[u]
            points.append([d["lat"], d["lon"]])
    return points

def _transit_path_signature(G, path):
    return transit_path_signature(G, path)


def _initial_bus_run_variant_key(G, path, signature):
    """Collapse different initial boarding stops only for the same concrete bus.

    Preserve all subsequent boarding/alighting points and the first transfer.
    The selected vehicle identity must come from the timetable search, never
    from matching display titles or guessing a trip from departure times.
    """
    if not signature or signature[0][0] != "bus":
        return None
    edge_rides = getattr(path, "edge_rides", None)
    if edge_rides is None:
        return None
    for index, (u, v) in enumerate(zip(path, path[1:])):
        edge = G.get_edge_data(u, v)
        if edge is None or edge.get("etype") != "board":
            continue
        if G.nodes[v].get("mode") != "bus":
            return None
        state = edge_rides.get(index)
        if state is None or state.provider != "bus" or not state.trip_id:
            return None  # Opaque graph/test runs do not establish trip identity.
        first_leg = signature[0]
        first_alight = first_leg[-1] if len(first_leg) == 5 else None
        return (
            state.service_key, state.run_id, state.trip_id,
            first_leg[0], first_leg[1], first_alight, signature[1:],
        )
    raise RouteContractError(
        f"transit signature has a bus leg but path has no board edge: {path!r}"
    )


def _virtual_destination_connections_by_node(
    target_node,
    virtual_dest_connections,
):
    if not (
        target_node
        and target_node[0] == "phys"
        and str(target_node[1]).startswith("dest:")
    ):
        return {}

    by_node = {}
    for node, weight, meters in virtual_dest_connections or []:
        if node in by_node:
            raise RouteContractError(
                f"duplicate virtual destination connection for node={node!r}"
            )
        by_node[node] = (weight, meters)
    return by_node


class TokyoSearchCandidates(list):
    """Legacy candidate list carrying a query-local safety-limit notice.

    This is returned only when detail validation leaves a usable partial
    result. The notice has no traceback retaining the abandoned frontier.
    """

    def __init__(self, candidates=(), *, search_limit_error=None):
        super().__init__(candidates)
        self.search_limit_error = search_limit_error


_TOKYO_PARTIAL_SEARCH_REASONS = frozenset({
    "max_visited", "max_expanded", "time_limit_sec", "queue_size",
    "g_score_size", "max_search",
})


def search_best_routes_once(G, tm, a_phys, mode="cost", start_time="10:00", limit=5, target_date_str=None, target_node=None, day_type=None, virtual_dest_connections=None, target_coords=None, use_realtime=True, bus_only=False, initial_nodes=None, *, journey_start_time=None):
    service_date = (datetime.date.today() if target_date_str is None
                    else datetime.date.fromisoformat(target_date_str))
    service_midnight = datetime.datetime.combine(service_date, datetime.time.min)
    if re.fullmatch(r"[0-9]+:[0-5][0-9]", start_time) is None:
        raise RouteContractError(f"Invalid Tokyo service-day clock: {start_time!r}")
    start_minute = time_str_to_min(start_time)
    start_dt = service_midnight + datetime.timedelta(minutes=start_minute)
    if day_type is None:
        day_type = determine_day_type(service_date)

    departure_dt = start_dt
    if start_minute >= 24 * 60:
        # The response's extended stop clocks are relative to the date on
        # which the passenger began the journey, before the access walk.
        if journey_start_time is None or re.fullmatch(r"[0-9]+:[0-5][0-9]", journey_start_time) is None:
            raise RouteContractError("Tokyo overnight search requires the original journey start")
        journey_minute = time_str_to_min(journey_start_time)
        if not 0 <= journey_minute < 24 * 60:
            raise RouteContractError(f"Invalid Tokyo journey start: {journey_start_time!r}")
        departure_dt = service_midnight + datetime.timedelta(minutes=journey_minute)

    # メインの探索ロジック(search_best_routes)を呼び出し
    # ここで graph探索(Dijkstra/A*) が走る
    candidates = search_best_routes(
        G, tm, a_phys, mode, start_time, limit, start_dt, target_node=target_node,
        day_type=day_type, virtual_dest_connections=virtual_dest_connections,
        target_coords=target_coords, use_realtime=use_realtime, bus_only=bus_only,
        initial_nodes=initial_nodes,
    )
    
    # 探索結果があれば、メタデータ（出発日時、提案タイプなど）を付与して返す
    if candidates:
        for cand in candidates:
            cand["departure_date"] = departure_dt.strftime("%Y-%m-%dT%H:%M:%S")
            cand["is_future_suggestion"] = False
        return candidates
    
    # 候補が見つからなかった場合は空リストを返す
    return []

def _few_transfers_trial_slack():
    """Explicit local trial parameter; absent means unchanged production mode."""
    raw = os.environ.get("TOKYO_FEW_TRANSFERS_ARRIVAL_SLACK_MIN")
    if raw is None:
        return None
    if re.fullmatch(r"[0-9]+", raw) is None or int(raw) > MAX_TRAVEL_MIN:
        raise RouteContractError(
            f"Invalid TOKYO_FEW_TRANSFERS_ARRIVAL_SLACK_MIN: {raw!r}"
        )
    return int(raw)


def _has_redundant_bus_reboarding(graph, path):
    """Reject immediate alight/reboard of the exact same bus occurrence.

    Compare selected run identity and stop sequence, not route names.
    Legitimate transfers to another run or after an intervening walk are
    outside this narrow rule. Never infer identity from a plain node list.
    """
    rides = path.edge_rides
    for i in range(1, len(path) - 1):
        before = graph.get_edge_data(path[i - 1], path[i]) or {}
        after = graph.get_edge_data(path[i], path[i + 1]) or {}
        if before.get("etype") != "alight" or after.get("etype") != "board":
            continue
        old, new = rides.get(i - 2), rides.get(i)
        if old is None or new is None or old.provider != "bus" or new.provider != "bus":
            continue
        if (old.service_key, old.run_id, old.trip_id, old.sequence) == (
                new.service_key, new.run_id, new.trip_id, new.sequence
        ) and old.trip_id:
            return True
    return False


def search_best_routes(G, tm, a_phys, mode="cost", start_time="10:00", limit=5, target_date=None, target_node=None, day_type=None, virtual_dest_connections=None, target_coords=None, use_realtime=True, bus_only=False, initial_nodes=None):
    """
    指定された出発地(a_phys)から目的地(b_phys)までの経路を探索し、候補リストを返す関数。
    
    Parameters:
    -----------
    G : networkx.DiGraph
        交通ネットワークグラフ (物理ノードと論理ノード、エッジを含む)
    tm : TimetableManager
        時刻表データの管理クラス。バス・電車の時刻取得に使用。
    a_phys : tuple ("phys", str)
        出発地の物理ノードID
    b_phys : tuple ("phys", str)
        目的地の物理ノードID (デフォルトのターゲット)
    mode : str
        探索モード。"cost" (運賃・楽さ重視) または "time"/"fast" (所要時間重視)
    start_time : str
        出発時刻の文字列表現 ("HH:MM")
    limit : int
        返す経路候補の最大数
    target_date : datetime, optional
        探索基準日。曜日判定に使用される。指定がない場合は現在日時。
    target_node : tuple, optional
        探索上の正確なターゲットノード。b_physと同じことが多いが、特定バス停など詳細指定がある場合に利用。
    day_type : str, optional
        "weekday", "saturday", "holiday" のいずれか。指定がない場合は target_date から自動判定。
    virtual_dest_connections : list, optional
        任意の座標地点を目的地とする場合の、最寄りバス停/駅からの仮想接続エッジリスト。
    target_coords : tuple (lat, lon), optional
        目的地の緯度経度。ヒューリスティック計算などで使用。

    Returns:
    --------
    list of dict
        経路候補のリスト。各辞書は以下のキーを持つ:
        - "id": 候補のID (Fastest, Comfort-1 など)
        - "lines": 利用する路線名のリスト
        - "total_time": 所要時間(分)
        - "arrival_time": 到着時刻文字列
        - "steps": 詳細な移動行程セグメントのリスト
        - "path": 探索されたノードのリスト
        - "points": 地図描画用の座標点リスト
        ...など
    """
    # 1. 日付・曜日の設定
    if target_date is None:
        target_date = datetime.datetime.now()
    if day_type is None:
        day_type = determine_day_type(target_date)
    
    candidates = []
    search_limit_error = None
    # 遅延情報のスナップショットを取得 (探索中盤で遅延情報が変わると整合性が取れなくなるため固定化)
    delays_snapshot = tm.get_delays_snapshot() if use_realtime else {}

    # 2. 探索モードによる分岐
    if mode == "time" or mode == "fast":
        # 時間優先モード (Fastest Path)
        # ダイクストラ法ベースで最短時間の経路を1つだけ探索
        print(
            "[ROUTE_DEBUG] fastest search start: "
            f"mode={mode} start={a_phys} target={target_node} "
            f"virtual_connections={len(virtual_dest_connections or [])} "
            f"start_time={start_time} day_type={day_type}",
            flush=True,
        )
        arr_min, path = find_fastest_path(G, tm, a_phys, target_node, start_time, day_type=day_type, delays_snapshot=delays_snapshot, virtual_dest_connections=virtual_dest_connections, target_coords=target_coords, use_realtime=use_realtime, bus_only=bus_only, initial_nodes=initial_nodes)
        print(
            "[ROUTE_DEBUG] fastest search raw result: "
            f"arr_min={arr_min} path_found={path is not None} "
            f"path_len={len(path) if path else 0}",
            flush=True,
        )
        if path:
            # 時刻表に基づいて到着時刻を再計算・検証
            real_arr = calculate_real_arrival_time(G, tm, path, start_time, day_type=day_type, delays_snapshot=delays_snapshot, virtual_dest_connections=virtual_dest_connections, use_realtime=use_realtime)
            print(
                "[ROUTE_DEBUG] fastest validation: "
                f"real_arr={real_arr} valid={real_arr is not None}",
                flush=True,
            )
            if real_arr is None:
                path = None

        if not path:
            print(
                "[ROUTE_DEBUG] fastest search produced no usable path",
                flush=True,
            )

        if path:
            # 経路が見つかった場合、詳細セグメント(UI用データ)を生成
            segs = segments_detailed(G, path, tm, start_time, day_type=day_type, delays_snapshot=delays_snapshot, virtual_dest_connections=virtual_dest_connections, use_realtime=use_realtime)
            if not segs:
                return []
            lines = list(dict.fromkeys([
                s["title"] for s in segs if s["kind"] in ("bus", "rail")
            ]))
            lines_en = list(dict.fromkeys([
                s["title_en"]
                for s in segs
                if s["kind"] in ("bus", "rail") and s.get("title_en")
            ]))
            start_min = time_str_to_min(start_time)
            final_arrival = math.ceil(real_arr)
            duration = int(final_arrival - start_min)
            num_rides = sum(1 for s in segs if s["kind"] in ("bus", "rail"))
            walk_dist = sum(s["meters"] for s in segs if s["kind"] == "walk")

            candidates.append({
                "id": "Fastest",
                "lines": lines,
                "lines_en": lines_en,
                "total_time": duration,
                "arrival_time": min_to_time_str(final_arrival),
                "steps": segs,
                "score_label": f"{duration}分",
                "cost_score": 0.0,
                "path": path,
                "points": path_to_coords(G, path),
                "route_geometry": path_to_route_geometry(
                    G, path, virtual_dest_connections=virtual_dest_connections,
                ),
                "total": duration,
                "transfers": max(0, num_rides - 1),
                "rides": num_rides,
                "walking_distance_meters": int(round(walk_dist)),
                "walking_segment_count": sum(
                    1 for step in segs if step["kind"] == "walk"
                ),
                "boards": num_rides,
            })
    else:
        # コスト/楽さ優先モード (Comfort Path)
        # A*探索などで複数の経路候補をジェネレータとして取得
        trial_slack = _few_transfers_trial_slack() if mode == "fewTransfers" else None
        trial_deadline = None
        travel_limit = MAX_TRAVEL_MIN
        if trial_slack is not None:
            # Planned first phase, NOT a fallback: same graph, scope, departure,
            # timetable and frozen delay snapshot as the bounded second phase.
            fastest_arrival, fastest_path = find_fastest_path(
                G, tm, a_phys, target_node, start_time, day_type=day_type,
                delays_snapshot=delays_snapshot,
                virtual_dest_connections=virtual_dest_connections,
                target_coords=target_coords, use_realtime=use_realtime,
                bus_only=bus_only, initial_nodes=initial_nodes,
            )
            if fastest_path is None and fastest_arrival is None:
                return []
            validated = calculate_real_arrival_time(
                G, tm, fastest_path, start_time, day_type=day_type,
                delays_snapshot=delays_snapshot,
                virtual_dest_connections=virtual_dest_connections,
                use_realtime=use_realtime,
            )
            if (fastest_path is None or validated is None
                    or not math.isfinite(validated) or validated != fastest_arrival):
                raise RouteContractError("Few-transfers trial fastest reference invalid")
            start_minute = time_str_to_min(start_time)
            if not start_minute <= validated <= start_minute + MAX_TRAVEL_MIN:
                raise RouteContractError("Few-transfers trial fastest reference outside horizon")
            # Use the same ceil-to-minute arrival contract as the HTTP response.
            travel_limit = min(MAX_TRAVEL_MIN, math.ceil(validated) + trial_slack - start_minute)
            trial_deadline = start_minute + travel_limit
            print(
                f"[ROUTE_DEBUG] fewTransfers arrival trial: fastest={validated} "
                f"slack={trial_slack} deadline={trial_deadline}", flush=True,
            )
        if mode == "fewTransfers":
            path_gen = find_few_transfers_paths_generator(G, tm, a_phys, target_node, start_time, day_type=day_type, max_search=30000, max_visited=100000, max_travel_min=travel_limit, delays_snapshot=delays_snapshot, virtual_dest_connections=virtual_dest_connections, target_coords=target_coords, use_realtime=use_realtime, bus_only=bus_only, initial_nodes=initial_nodes)
        else:
            path_gen = find_paths_generator(G, tm, a_phys, target_node, start_time, day_type=day_type, max_search=30000, max_visited=100000, max_travel_min=MAX_TRAVEL_MIN, delays_snapshot=delays_snapshot, virtual_dest_connections=virtual_dest_connections, target_coords=target_coords, use_realtime=use_realtime, bus_only=bus_only, initial_nodes=initial_nodes)
        # Examine only the same raw candidate budget requested by the caller.
        # Do not search farther merely to replace duplicate walk detours.
        raw_candidates = []
        redundant_reboardings = 0
        try:
            for cand in path_gen:
                if trial_slack is not None:
                    if cand["path"].arrival_minute > trial_deadline:
                        raise RouteContractError("Few-transfers trial yielded a path past its deadline")
                    if _has_redundant_bus_reboarding(G, cand["path"]):
                        redundant_reboardings += 1
                        continue
                raw_candidates.append(cand)
                if len(raw_candidates) >= limit:
                    break
        except RouteSearchLimitError as error:
            if trial_slack is not None or not raw_candidates or error.reason not in _TOKYO_PARTIAL_SEARCH_REASONS:
                raise
            # A limit is recoverable only if the existing validation below
            # leaves a usable candidate. Do not catch contract/data failures.
            # Tracebacks otherwise keep the generator's entire frontier alive
            # throughout detail generation and the returned result's lifetime.
            search_limit_error = error.with_traceback(None)
            search_limit_error.__context__ = None
            search_limit_error.__cause__ = None
        finally:
            close = getattr(path_gen, "close", None)
            if close is not None:
                close()

        if trial_slack is not None:
            print(
                f"[ROUTE_DEBUG] fewTransfers arrival trial: "
                f"redundant_bus_reboardings={redundant_reboardings} "
                f"raw={len(raw_candidates)}", flush=True,
            )

        # Keep the existing itinerary dedupe (including later departures).
        # Additionally merge different first boarding poles when both paths
        # actually select the same bus run and all later transfers match.
        signatures = [
            _transit_path_signature(G, cand["path"]) for cand in raw_candidates
        ]
        initial_bus_runs = [
            _initial_bus_run_variant_key(G, cand["path"], signature)
            for cand, signature in zip(raw_candidates, signatures)
        ]
        parent = list(range(len(raw_candidates)))

        def root(index):
            while parent[index] != index:
                index = parent[index]
            return index

        for index in range(len(raw_candidates)):
            for other in range(index):
                same_itinerary = signatures[index] == signatures[other]
                same_initial_bus = (
                    initial_bus_runs[index] is not None
                    and initial_bus_runs[index] == initial_bus_runs[other]
                )
                if same_itinerary or same_initial_bus:
                    parent[root(index)] = root(other)

        grouped_candidates = {}
        signature_order = []
        for index, candidate in enumerate(raw_candidates):
            representative = root(index)
            if representative not in grouped_candidates:
                grouped_candidates[representative] = []
                signature_order.append(representative)
            grouped_candidates[representative].append(candidate)

        duplicate_count = len(raw_candidates) - len(signature_order)
        if duplicate_count:
            print(
                "[ROUTE_DEBUG] dropped duplicate transit itineraries before detail "
                f"generation: raw={len(raw_candidates)} "
                f"unique={len(signature_order)} duplicates={duplicate_count}",
                flush=True,
            )

        valid_count = 0
        for signature in signature_order:
            # A different alighting stop can trade walking against ride cost.
            # Match search priority for those variants, while retaining the
            # shortest-walk choice for detours from the same alighting stop.
            group_rows = grouped_candidates[signature]
            different_final_stops = len(group_rows) > 1 and len({
                full_signature[-1][-1] if full_signature else None
                for full_signature in (
                    transit_path_signature(
                        G, candidate["path"], collapse_final_alight=False
                    )
                    for candidate in group_rows
                )
            }) > 1
            if different_final_stops:
                group = sorted(group_rows, key=lambda candidate: (
                    candidate["cost"],
                    getattr(candidate["path"], "arrival_minute", float("inf")),
                    candidate["walk_m"],
                ))
            else:
                group = sorted(group_rows, key=lambda candidate: (
                    candidate["walk_m"],
                    candidate["cost"],
                ))

            accepted = False
            for cand in group:
                path = cand["path"]
                # Try the preferred feasible representative of this itinerary.
                real_arr = calculate_real_arrival_time(G, tm, path, start_time, day_type=day_type, delays_snapshot=delays_snapshot, virtual_dest_connections=virtual_dest_connections, use_realtime=use_realtime)
                if trial_slack is not None and (real_arr is None
                        or not math.isfinite(real_arr) or real_arr > trial_deadline):
                    raise RouteContractError("Few-transfers trial candidate arrival invalid")
                if real_arr is None:
                    continue

                # 詳細情報の構築
                segs = segments_detailed(G, path, tm, start_time, day_type=day_type, delays_snapshot=delays_snapshot, virtual_dest_connections=virtual_dest_connections, use_realtime=use_realtime)
                if not segs:
                    if trial_slack is not None:
                        raise RouteContractError("Few-transfers trial candidate details missing")
                    continue

                lines = list(dict.fromkeys([
                    s["title"] for s in segs if s["kind"] in ("bus", "rail")
                ]))
                lines_en = list(dict.fromkeys([
                    s["title_en"]
                    for s in segs
                    if s["kind"] in ("bus", "rail") and s.get("title_en")
                ]))
                start_min = time_str_to_min(start_time)
                final_arrival = math.ceil(real_arr)
                duration = int(final_arrival - start_min)
                num_rides = sum(1 for s in segs if s["kind"] in ("bus", "rail"))

                candidates.append({
                    "id": f"Comfort-{valid_count+1}",
                    "lines": lines,
                    "lines_en": lines_en,
                    "total_time": duration,
                    "arrival_time": min_to_time_str(final_arrival),
                    "steps": segs,
                    "score_label": f"楽さ {cand['cost']:.1f} (所要{duration}分)",
                    "cost_score": cand['cost'],
                    "path": path,
                    "points": path_to_coords(G, path),
                "route_geometry": path_to_route_geometry(
                    G, path, virtual_dest_connections=virtual_dest_connections,
                ),
                    "total": int(cand['cost']),
                    "transfers": max(0, num_rides - 1),
                    "rides": num_rides,
                    "walking_distance_meters": int(
                        round(sum(
                            step["meters"]
                            for step in segs
                            if step["kind"] == "walk"
                        ))
                    ),
                    "walking_segment_count": sum(
                        1 for step in segs if step["kind"] == "walk"
                    ),
                    "boards": num_rides,
                })
                valid_count += 1
                accepted = True
                break

            if valid_count >= limit:
                break

            if not accepted:
                print(
                    "[ROUTE_DEBUG] no valid candidate for transit signature "
                    f"{signature!r}",
                    flush=True,
                )
        if trial_slack is not None and not candidates:
            raise RouteContractError(
                "Few-transfers trial found no valid candidate within the fastest-reference deadline"
            )
    if search_limit_error is not None:
        if not candidates:
            raise search_limit_error
        print(
            "[ROUTE_DEBUG] Tokyo search returning partial candidates: "
            f"mode={mode} reason={search_limit_error.reason} "
            f"raw={len(raw_candidates)} validated={len(candidates)} limit={limit}",
            flush=True,
        )
        return TokyoSearchCandidates(candidates, search_limit_error=search_limit_error)
    return candidates

def ensure_train_run_metadata(tm, source_path):
    """Upgrade an old prebuilt timetable from local source, before serving.

    Old pickles discarded the source run and Saturday/Holiday calendar.  Those
    facts cannot be recovered by guessing from train numbers.  Static graph,
    bus data and realtime containers are retained during this rail-only update.
    """
    if not isinstance(tm, TimetableManager):
        return False
    records = (record for target in (tm.train_patterns_weekday, tm.train_patterns_weekend)
               for entries in target.values() for record in entries)
    if all(record.get("run_key") and isinstance(record.get("stop_sequence"), int)
           and record.get("calendar") for record in records):
        tm.train_run_schema_version = 1
        return False
    if not source_path or not os.path.isfile(source_path):
        raise RuntimeError(
            "Tokyo prebuilt train run metadata is outdated; rebuild app_data.pkl "
            "with the current loader and odpt_TrainTimetable.json before rollout"
        )
    import copy
    upgraded = copy.copy(tm)
    upgraded.train_patterns_weekday = {}
    upgraded.train_patterns_weekend = {}
    upgraded.load_train_timetables(source_path)
    tm.train_patterns_weekday = upgraded.train_patterns_weekday
    tm.train_patterns_weekend = upgraded.train_patterns_weekend
    tm.train_run_schema_version = 1
    return True


def _tokyo_label_search(G, tm, start_node, target_node, start_time_str, day_type,
                        mode, max_search, max_visited, max_travel_min,
                        delays_snapshot, time_limit_sec, virtual_dest_connections,
                        target_coords, use_realtime, bus_only, max_expanded=None, *,
                        choices_factory=None, initial_nodes=None):
    from tokyo_search_labels import search_labels
    from tokyo_timetable_choices import TimetableChoices

    start_min = time_str_to_min(start_time_str)
    factory = TimetableChoices if choices_factory is None else choices_factory
    choice_kwargs = {
        "day_type": day_type, "use_realtime": use_realtime,
        "delays_snapshot": delays_snapshot,
        "deadline": start_min + max_travel_min,
        "bus_repository": gtfs_repo,
    }
    if choices_factory is None:
        # Concrete Tokyo choices may apply objective-specific reductions whose
        # proof does not extend to the other objectives.  No forward label can
        # become ready before the query clock, so earlier source rows cannot be
        # part of this query's transition set.
        choice_kwargs.update(search_mode=mode, earliest_ready_minute=start_min)
    choices = factory(G, tm, **choice_kwargs)
    target_lat, target_lon = target_coords if target_coords else (None, None)
    if target_lat is None and target_node in G:
        target_lat = G.nodes[target_node].get("lat")
        target_lon = G.nodes[target_node].get("lon")

    @lru_cache(maxsize=None)
    def legacy_cost_heuristic(node):
        if mode != "cost" or node == target_node or target_lat is None or node not in G:
            return 0.0
        data = G.nodes[node]
        return haversine(data.get("lat", 0), data.get("lon", 0), target_lat, target_lon) / 400.0

    def evaluate_time(u, v, current, edge):
        return advance_time(
            G, choices.manager, u, v, current, day_type,
            choices.manager.realtime_delays if hasattr(choices.manager, "realtime_delays") else delays_snapshot,
            use_realtime=use_realtime, edge=edge,
        )

    yield from search_labels(
        G, choices, start_node, target_node, mode=mode, start_minute=start_min,
        max_search=max_search, max_visited=max_visited, max_travel_min=max_travel_min,
        time_limit_sec=time_limit_sec, max_total_walk=MAX_TOTAL_WALK_M,
        max_segment_walk=MAX_WALK_SEG_M, walk_speed=WALK_SPEED_M_PER_MIN,
        rail_boarding_minutes=RAIL_BOARDING_MINUTES, advance_time=evaluate_time,
        virtual_connections=_virtual_destination_connections_by_node(target_node, virtual_dest_connections),
        edge_uses_rail=lambda u, v: bus_only and _edge_uses_rail(G, u, v),
        heuristic=legacy_cost_heuristic, max_expanded=max_expanded,
        prepare_choices=None if choices_factory is None else choices.prepare,
        time_bounds_choices=None if choices_factory is None else choices.time_bounds_choices,
        initial_nodes=initial_nodes,
    )


def find_paths_generator(G, tm, start_node, target_node, start_time_str="10:00", day_type="weekday", max_search=30000, max_visited=15000, max_travel_min=MAX_TRAVEL_MIN, delays_snapshot=None, time_limit_sec=15.0, virtual_dest_connections=None, target_coords=None, use_realtime=True, bus_only=False, initial_nodes=None):
    """Legacy comfort priority with safe time/walking/vehicle labels."""
    yield from _tokyo_label_search(
        G, tm, start_node, target_node, start_time_str, day_type, "cost",
        max_search, max_visited, max_travel_min, delays_snapshot, time_limit_sec,
        virtual_dest_connections, target_coords, use_realtime, bus_only,
        initial_nodes=initial_nodes,
    )


def find_few_transfers_paths_generator(
    G, tm, start_node, target_node, start_time_str="10:00", day_type="weekday",
    max_search=30000, max_visited=15000, max_travel_min=MAX_TRAVEL_MIN,
    delays_snapshot=None, time_limit_sec=15.0, virtual_dest_connections=None,
    target_coords=None, use_realtime=True, bus_only=False, initial_nodes=None,
):
    """A* for (boardings, comfort cost), retaining non-dominated labels."""
    yield from _tokyo_label_search(
        G, tm, start_node, target_node, start_time_str, day_type, "fewTransfers",
        max_search, max_visited, max_travel_min, delays_snapshot, time_limit_sec,
        virtual_dest_connections, target_coords, use_realtime, bus_only,
        initial_nodes=initial_nodes,
    )


def find_fastest_path(G, tm, start_node, target_node, start_time_str="10:00", day_type="weekday", max_travel_min=MAX_TRAVEL_MIN, delays_snapshot=None, virtual_dest_connections=None, target_coords=None, use_realtime=True, bus_only=False, initial_nodes=None):
    """Earliest-arrival A* with unchanged exact run and walking constraints."""
    generator = _tokyo_label_search(
        G, tm, start_node, target_node, start_time_str, day_type, "time", 1,
        200000, max_travel_min, delays_snapshot, 15.0,
        virtual_dest_connections, target_coords, use_realtime, bus_only,
        max_expanded=100000, initial_nodes=initial_nodes,
    )
    try:
        candidate = next(generator, None)
        if candidate is None:
            return None, None
        return candidate["path"].arrival_minute, candidate["path"]
    finally:
        generator.close()


def calculate_real_arrival_time(G, tm, path, start_time_str="10:00", day_type="weekday", max_search=30000, max_travel_min=MAX_TRAVEL_MIN, delays_snapshot=None, virtual_dest_connections=None, use_realtime=True):
    start_min = time_str_to_min(start_time_str)
    from tokyo_search_labels import SelectedPath
    if isinstance(path, SelectedPath):
        # The search evaluated this exact run/stop sequence against one frozen
        # timetable.  Re-selecting the next departure would change its meaning.
        arrival = path.arrival_minute
        if len(path.edge_times) != len(path) - 1 or arrival - start_min > max_travel_min:
            return None
        if any(right < left for left, right in zip(
                [start_min, *path.edge_times], path.edge_times)):
            return None
        return arrival
    curr_time = start_min
    active_bus_leg = None
    active_bus_sequence = -1
    legacy_choices = None
    for i in range(len(path) - 1):
        u, v = path[i], path[i+1]
        edge = G.get_edge_data(u, v)
        if not edge and virtual_dest_connections:
             for nid, w, dist in virtual_dest_connections:
                 if nid == u and v[0] == "phys" and str(v[1]).startswith("dest:"):
                      edge = {"etype": "walk", "meters": dist}
        if not edge: return None
        
        etype = edge.get("etype")

        if etype == "board" and G.nodes[v].get("mode") == "bus":
            if legacy_choices is None and len(v) >= 3 and str(v[2]).startswith("buspat:"):
                from tokyo_timetable_choices import TimetableChoices
                legacy_choices = TimetableChoices(
                    G, tm, day_type, use_realtime=use_realtime,
                    delays_snapshot=delays_snapshot, bus_repository=gtfs_repo,
                )
            target_pid = _find_bus_alight_pole(G, path, i)
            active_bus_leg = _resolve_gtfs_bus_leg(
                G,
                v,
                u[1],
                target_pid,
                curr_time,
                day_type,
                required_stop_ids=_bus_path_gtfs_stop_ids(G, path, i),
                timetable_choices=legacy_choices,
            )
            if active_bus_leg is None:
                return None
            curr_time = active_bus_leg.departure_minute
            active_bus_sequence = active_bus_leg.origin_sequence
            if curr_time - start_min > max_travel_min:
                return None
            continue

        if etype == "ride" and edge.get("mode") == "bus":
            if active_bus_leg is None:
                return None
            next_stop_id = _gtfs_stop_id(v[1])
            stop_time = gtfs_repo.get_trip_stop_time_after(
                active_bus_leg.trip_id,
                next_stop_id,
                after_sequence=active_bus_sequence,
            )
            if stop_time is None:
                return None
            active_bus_sequence, arrival_minute, _ = stop_time
            if active_bus_sequence > active_bus_leg.destination_sequence:
                return None
            curr_time = arrival_minute
            if curr_time - start_min > max_travel_min:
                return None
            continue

        if etype in ("alight", "xfer") and active_bus_leg is not None:
            if active_bus_sequence != active_bus_leg.destination_sequence:
                return None
            # A GTFS arrival is already the time the passenger reaches the
            # stop. Do not add a hidden minute after alighting.
            curr_time = active_bus_leg.arrival_minute
            active_bus_leg = None
            active_bus_sequence = -1
            if curr_time - start_min > max_travel_min:
                return None
            continue

        if not G.has_edge(u, v) and edge.get("etype") == "walk":
             next_time = curr_time + (edge.get("meters", 0) / WALK_SPEED_M_PER_MIN)
        else:
            next_time = advance_time(
                G,
                tm,
                u,
                v,
                curr_time,
                day_type,
                delays_snapshot,
                use_realtime=use_realtime,
                target_pole_id=None,
            )
            
        if next_time is None or next_time - start_min > max_travel_min: return None
        curr_time = next_time
    return curr_time

def _route_stop_identity(G, phys_key, mode):
    if phys_key not in G:
        raise RouteContractError(
            f"route stop node is missing from graph: {phys_key!r}"
        )
    source_id = str(phys_key[1])
    if mode == "bus":
        if _native_toei_bus_graph(G):
            return _native_route_stop_id(G, phys_key), None
        stop_id = _gtfs_stop_id(source_id)
        if stop_id is None or not str(stop_id).strip():
            raise RouteContractError(
                f"bus stop has no canonical GTFS stop_id: {source_id}"
            )
        return str(stop_id).strip(), None
    if mode == "rail":
        metro_stop_id = G.nodes[phys_key].get("gtfs_stop_id")
        if metro_stop_id is not None:
            normalized = str(metro_stop_id).strip()
            if not normalized.startswith("tokyo_metro:"):
                raise RouteContractError(
                    f"rail station has an invalid Tokyo Metro GTFS stop_id: {source_id}"
                )
            return normalized, source_id
        station_code = G.nodes[phys_key].get("station_code")
        if station_code is None or not str(station_code).strip():
            raise RouteContractError(
                f"rail station has no ODPT station code: {source_id}"
            )
        return str(station_code).strip(), source_id
    raise RouteContractError(
        f"unsupported transit mode for stop identity: mode={mode!r}, node={phys_key!r}"
    )


def _selected_rail_run(path, state):
    metadata = path.choices.metadata(state)
    metadata["origin_sequence"] = metadata.pop("board_sequence")
    metadata["destination_sequence"] = metadata.pop("sequence")
    metadata["segment_records"] = list(metadata.get("segment_records", ()))
    metadata.pop("stops", None)
    return metadata


def _selected_rail_run_with_operator_identity(tm, path, state, operator_id):
    selected = _selected_rail_run(path, state)
    if operator_id == "tokyo_metro" and selected.get("segment_records"):
        from tokyo_metro_gtfs import enrich_selected_metro_run
        selected = enrich_selected_metro_run(tm, selected)
    return selected


def _selected_bus_leg(G, path, board_index, state):
    from gtfs_loader import GtfsTripLeg
    for index in range(board_index + 1, len(path) - 1):
        edge = G.get_edge_data(path[index], path[index + 1]) or {}
        if edge.get("etype") not in ("alight", "xfer"):
            continue
        last = path.edge_rides.get(index - 1)
        if last is None or last.run_id != state.run_id or last.sequence == state.board_sequence:
            return None
        metadata = path.choices.metadata(last)
        return GtfsTripLeg(
            trip_id=state.trip_id, route_id=state.route_id, service_id=state.service_id,
            origin_stop_id=metadata["origin_stop_id"],
            destination_stop_id=metadata["destination_stop_id"],
            origin_sequence=state.board_sequence, destination_sequence=last.sequence,
            departure_minute=metadata["actual_departure_minute"],
            arrival_minute=metadata["actual_arrival_minute"],
        )
    return None


def _gtfs_bus_full_trip_stops(
    trip_id: str,
    *,
    origin_sequence: int,
    destination_sequence: int,
) -> list[dict]:
    stops_by_sequence = gtfs_repo.stop_times.get(trip_id)
    if not stops_by_sequence:
        raise RouteContractError(
            f"GTFS bus trip has no stop_times: trip_id={trip_id!r}"
        )
    if origin_sequence not in stops_by_sequence:
        raise RouteContractError(
            f"GTFS bus trip origin sequence is missing: "
            f"trip_id={trip_id!r} origin_sequence={origin_sequence}"
        )
    if destination_sequence not in stops_by_sequence:
        raise RouteContractError(
            f"GTFS bus trip destination sequence is missing: "
            f"trip_id={trip_id!r} destination_sequence={destination_sequence}"
        )
    if destination_sequence < origin_sequence:
        raise RouteContractError(
            f"GTFS bus trip destination precedes origin: "
            f"trip_id={trip_id!r} origin_sequence={origin_sequence} "
            f"destination_sequence={destination_sequence}"
        )

    result = []
    for sequence, stop_time in sorted(stops_by_sequence.items()):
        stop_id = stop_time[0]
        stop = gtfs_repo.stops.get(stop_id)
        if stop is None:
            raise RouteContractError(
                f"GTFS bus trip references unknown stop: "
                f"trip_id={trip_id!r} stop_id={stop_id!r}"
            )
        name = stop.get("name")
        if not isinstance(name, str) or not name.strip():
            raise RouteContractError(
                f"GTFS bus stop has no name: stop_id={stop_id!r}"
            )
        lat = stop.get("lat")
        lon = stop.get("lon")
        if lat is None or lon is None:
            raise RouteContractError(
                f"GTFS bus stop has no coordinate: stop_id={stop_id!r}"
            )
        result.append({
            "name": name,
            "name_en": stop.get("name_en"),
            "lat": float(lat),
            "lon": float(lon),
            "id": stop_id,
            "is_origin": sequence == origin_sequence,
            "is_destination": sequence == destination_sequence,
            "is_in_ride_range": origin_sequence <= sequence <= destination_sequence,
        })
    return result


def segments_detailed(G, path, tm, start_time_str="10:00", day_type="weekday", delays_snapshot=None, virtual_dest_connections=None, use_realtime=True):
    """
    探索されたパス(ノード列)を解析し、UI表示用のセグメント(移動行程)のリストを生成する。
    
    処理の流れ:
    1. path (探索結果のノード列) を順に読み込む
    2. エッジの種類(etype)に応じて処理を分岐:
       - walk: 連続する徒歩区間を1つのセグメントにまとめる
       - board (乗車): 新しい乗車セグメントを開始する。
          - バスの場合はここで時刻表を検索し、具体的な出発時刻とTrip IDを確定させる。
          - 降車予定のバス停を先読みし、その便が本当に目的地に行くか(Directional Check)も行う。
       - ride (移動中): 乗車中のセグメントに通過停留所(stops)を追加していく。
       - alight (降車): 乗車セグメントを終了(flush)する。
    3. curr_time (現在時刻) をシミュレーションしながら進める
       - 徒歩: 距離 / 速度 で加算
       - バス: GTFSの同一trip_idに含まれる各停留所時刻を使用する
       - 電車: 既存の時刻表データを使用する
    
    Note:
    - バスの `trip_id` と到着予定時刻は同じGTFS便から取得する。
    - GTFSに一致する便がなければ概算へフォールバックせず、その候補を無効にする。
    """
    segs = []
    print(
        f"[segments_detailed] start path_len={len(path)} start_time={start_time_str} day_type={day_type}",
        flush=True,
    )
    from tokyo_search_labels import SelectedPath
    selected_path = isinstance(path, SelectedPath)
    if _native_toei_bus_graph(G) and not selected_path:
        raise RouteContractError("Native Toei serialization requires a selected path")
    if selected_path:
        tm = path.timetable_manager
        use_realtime = path.use_realtime
    cur = None
    last_phys = None
    curr_time = time_str_to_min(start_time_str)
    active_bus_leg = None
    active_bus_sequence = -1
    legacy_choices = None

    def flush():
        """
        現在構築中のセグメント(cur)を確定させ、結果リスト(segs)に追加する処理
        """
        nonlocal cur
        if cur:
            if cur["kind"] == "walk":
                # 距離0の徒歩セグメントだけを除外する。
                # 表示名が同じでも、バス停と駅など別ノード間の移動はあり得る。
                if (cur.get("meters", 0) <= 0
                        and cur.get("_scheduled_transfer_edges", 0) == 0):
                    cur = None
                    return
                # Keep search and displayed walking clocks aligned, including
                # reviewed station-access durations (not just straight lines).
                minutes = cur.pop("_walk_elapsed", None)
                cur["minutes"] = max(1, math.ceil(
                    minutes if minutes is not None
                    else walking_elapsed_minutes(cur.get("meters", 0), speed_m_per_min=WALK_SPEED_M_PER_MIN)
                ))
                if cur.get("contains_osm_walk"):
                    cur["minutes"] = max(
                        1, time_str_to_min(cur["arrival_time"]) - time_str_to_min(cur["departure_time"])
                    )
                reviewed = cur.pop("_reviewed_edges", 0)
                unreviewed = cur.pop("_unreviewed_edges", 0)
                evidence = cur.pop("_evidence_urls", [])
                time_bases = cur.pop("_walking_time_bases", [])
                resource_meters = cur.pop("_walk_resource_meters", cur.get("meters", 0))
                estimated = cur.pop("_estimated_transfer_edges", 0)
                cur.pop("_scheduled_transfer_edges", None)
                distance_known = cur.pop("_physical_distance_known", True)
                reference_separations = cur.pop(
                    "_station_reference_point_separations_meters", []
                )
                walk_constraint_verified = cur.pop("_walk_constraint_verified", True)
                time_confidences = cur.pop("_transfer_time_confidences", [])
                transfer_evidence = cur.pop("_transfer_evidence", None)
                if reviewed:
                    cur["walking_connection_verified"] = unreviewed == 0 and estimated == 0
                    cur["walking_time_basis"] = (
                        time_bases[0]
                        if unreviewed == 0 and len(set(time_bases)) == 1
                        else "mixed_estimated"
                    )
                    cur["evidence_urls"] = evidence
                    cur["walking_time_estimated"] = estimated > 0
                    cur["physical_walk_distance_known"] = distance_known
                    if transfer_evidence is not None:
                        cur["transfer_evidence"] = transfer_evidence
                    if not distance_known:
                        cur["planning_walk_resource_meters"] = resource_meters
                        # Keep the legacy numeric ``meters`` field for the
                        # shared route contract, but give clients an explicit
                        # unknown value so they never render it as observed 0m.
                        cur["planning_details"] = {
                            "physical_walk_meters": None,
                            "station_reference_point_separations_meters": (
                                reference_separations
                            ),
                            "planning_walk_resource_meters": resource_meters,
                            "walk_constraint_verified": walk_constraint_verified,
                            "walking_time_measured": False,
                            "walking_time_basis": cur["walking_time_basis"],
                            "walking_time_confidence": (
                                time_confidences[0]
                                if len(set(time_confidences)) == 1
                                else "mixed_unverified"
                            ),
                        }
            elif cur["kind"] in ("bus", "rail"):
                # 公共交通機関の所要時間計算
                if cur.get("arrival_time"):
                    # 時刻表時刻に基づく正確な時間
                    d = time_str_to_min(cur.get("departure_time"))
                    a = time_str_to_min(cur.get("arrival_time"))
                    cur["minutes"] = max(1, int(a - d))
                else:
                    # 時刻不明時は駅数x2分で概算
                    cur["minutes"] = max(1, int(cur.get("edges", 0) * 2.0))
            segs.append(cur)
            print(
                f"[segments_detailed] flush kind={cur.get('kind')} title={cur.get('title')} "
                f"from={cur.get('from_')} to={cur.get('to')} "
                f"dep={cur.get('departure_time')} arr={cur.get('arrival_time')} "
                f"minutes={cur.get('minutes')} stops={len(cur.get('stops', []))} "
                f"route_id={cur.get('route_id')} trip_id={cur.get('trip_id')}",
                flush=True,
            )
            cur = None

    # 「現在地」と「次の目的地」のペア
    for i, (u, v) in enumerate(zip(path, path[1:])):
        selected_state = path.edge_rides.get(i) if selected_path else None
        selected_time = path.edge_times[i] if selected_path else None
        edge = G.get_edge_data(u, v)
        if not edge and virtual_dest_connections:
            for nid, w, dist in virtual_dest_connections:
                 if nid == u and v[0] == "phys" and str(v[1]).startswith("dest:"):
                      edge = {"etype": "walk", "meters": dist}
                      break
        if not edge: continue
        
        etype = edge.get("etype")
        if u[0] == "phys": last_phys = u

        if etype == "walk":
            print(f"[segments_detailed] edge[{i}] walk u={u} v={v}", flush=True)
            # 連続する徒歩エッジを一つのセグメントにまとめる
            if not cur or cur["kind"] != "walk":
                flush()
                from_name = G.nodes[u]["name"] if u[0]=="phys" else "???"
                from_name_en = (
                    G.nodes[u].get("name_en")
                    if u[0] == "phys" and u in G.nodes
                    else None
                )
                cur = {
                    "kind": "walk",
                    "title": "徒歩",
                    "edges": 0,
                    "from_": from_name,
                    "from_en": from_name_en,
                    "to": None,
                    "to_en": None,
                    "meters": 0,
                    "departure_time": min_to_time_str(curr_time),
                    "_walk_elapsed": 0.0,
                    "_reviewed_edges": 0,
                    "_unreviewed_edges": 0,
                    "_evidence_urls": [],
                    "_walking_time_bases": [],
                    "_walk_resource_meters": 0.0,
                    "_estimated_transfer_edges": 0,
                    "_scheduled_transfer_edges": 0,
                    "_physical_distance_known": True,
                    "_station_reference_point_separations_meters": [],
                    "_walk_constraint_verified": True,
                    "_transfer_time_confidences": [],
                    "_transfer_evidence": None,
                }
            cur["edges"] += 1
            if "osm_points" in edge:
                cur["contains_osm_walk"] = True
            cur["meters"] += edge.get("meters", 0)
            cur["_walk_resource_meters"] += walk_edge_resource_meters(edge)
            if edge.get("transfer_time_estimated") is True:
                cur["_estimated_transfer_edges"] += 1
            if "reviewed_walk_minutes" in edge:
                cur["_scheduled_transfer_edges"] += 1
            if edge.get("physical_walk_distance_known") is False:
                cur["_physical_distance_known"] = False
                separation = edge.get("station_reference_point_separation_meters")
                if separation is not None:
                    cur["_station_reference_point_separations_meters"].append(
                        separation
                    )
            if edge.get("walk_constraint_verified") is False:
                cur["_walk_constraint_verified"] = False
            confidence = edge.get("transfer_time_confidence")
            if confidence:
                cur["_transfer_time_confidences"].append(confidence)
            elapsed = walk_edge_elapsed_minutes(
                edge, speed_m_per_min=WALK_SPEED_M_PER_MIN
            )
            cur["_walk_elapsed"] += elapsed
            if "reviewed_walk_minutes" in edge:
                cur["_reviewed_edges"] += 1
                evidence_flags = {
                    "official_connection_verified": bool(
                        edge.get("official_connection_verified", False)
                    ),
                    "path_verified": bool(edge.get("transfer_path_verified", False)),
                    "physical_distance_verified": bool(
                        edge.get("transfer_distance_verified", False)
                    ),
                    "minimum_time_verified": bool(
                        edge.get("transfer_time_verified", False)
                    ),
                    "direction_restrictions_verified": bool(
                        edge.get("transfer_direction_verified", False)
                    ),
                    "availability_hours_verified": bool(
                        edge.get("transfer_hours_verified", False)
                    ),
                }
                if cur["_transfer_evidence"] is None:
                    cur["_transfer_evidence"] = evidence_flags
                else:
                    for key, value in evidence_flags.items():
                        cur["_transfer_evidence"][key] = (
                            cur["_transfer_evidence"][key] and value
                        )
                url = edge.get("evidence_url")
                if url and url not in cur["_evidence_urls"]:
                    cur["_evidence_urls"].append(url)
                for evidence_url in edge.get("evidence_urls") or ():
                    if evidence_url and evidence_url not in cur["_evidence_urls"]:
                        cur["_evidence_urls"].append(evidence_url)
                time_basis = edge.get("transfer_time_basis", "official_reviewed")
                cur["_walking_time_bases"].append(time_basis)
            else:
                cur["_unreviewed_edges"] += 1
            if v[0] == "phys":
                if str(v[1]).startswith("dest:"):
                    cur["to"] = "目的地"
                    cur["to_en"] = None
                elif v in G.nodes:
                    cur["to"] = G.nodes[v]["name"]
                    cur["to_en"] = G.nodes[v].get("name_en")
                else:
                    cur["to"] = str(v[1])
                    cur["to_en"] = None
            # 徒歩速度で時間を加算(分)
            curr_time = selected_time if selected_path else curr_time + elapsed
            cur["arrival_time"] = min_to_time_str(
                math.ceil(curr_time) if cur.get("contains_osm_walk") else curr_time
            )
            continue

        node = v if v[0] == "line" else (u if u[0] == "line" else None)
        if not node: continue
        line_disp = G.nodes[node].get("disp") or "???"
        line_disp_en = G.nodes[node].get("disp_en")
        mode = G.nodes[node].get("mode")

        if etype == "board":
            print(f"[segments_detailed] edge[{i}] board mode={mode} node={node}", flush=True)
            # 乗車開始: 待ち時間があればWaitセグメントを挟み、Rideセグメントを作る
            flush()
            from_name = G.nodes[last_phys]["name"] if last_phys else "???"
            from_name_en = (
                G.nodes[last_phys].get("name_en") if last_phys else None
            )
            origin_lat = G.nodes[last_phys].get("lat") if last_phys else None
            origin_lon = G.nodes[last_phys].get("lon") if last_phys else None

            if last_phys is None:
                raise RouteContractError(
                    f"board edge has no physical origin: step_index={i}, node={node!r}"
                )
            origin_stop_id, origin_odpt_id = _route_stop_identity(
                G,
                last_phys,
                mode,
            )
            curr_stops = [{
                "name": from_name,
                "name_en": from_name_en,
                "is_origin": True,
                "lat": origin_lat,
                "lon": origin_lon,
                "id": origin_stop_id,
                **({"odpt_id": origin_odpt_id} if origin_odpt_id else {}),
            }]
            
            phys_id = u[1]
            final_route_id = G.nodes[v].get("route_id")
            final_trip_id = None
            operator_id = G.nodes[v].get("operator_id")
            if mode == "bus":
                target_pid = _find_bus_alight_pole(G, path, i)
                if selected_state is not None and selected_state.provider == "bus":
                    active_bus_leg = _selected_bus_leg(G, path, i, selected_state)
                else:
                    if legacy_choices is None and len(v) >= 3 and str(v[2]).startswith("buspat:"):
                        from tokyo_timetable_choices import TimetableChoices
                        legacy_choices = TimetableChoices(
                            G, tm, day_type, use_realtime=use_realtime,
                            delays_snapshot=delays_snapshot, bus_repository=gtfs_repo,
                        )
                    active_bus_leg = _resolve_gtfs_bus_leg(
                        G, v, phys_id, target_pid, curr_time, day_type,
                        required_stop_ids=_bus_path_gtfs_stop_ids(G, path, i),
                        timetable_choices=legacy_choices,
                    )
                if active_bus_leg is None:
                    print(
                        f"[WARN] No exact GTFS bus trip: origin={phys_id} "
                        f"destination={target_pid} time={curr_time}",
                        flush=True,
                    )
                    return []

                dep = active_bus_leg.departure_minute
                final_route_id = active_bus_leg.route_id
                final_trip_id = active_bus_leg.trip_id
                line_disp = _gtfs_bus_trip_display_title(
                    final_route_id,
                    final_trip_id,
                )
                active_bus_sequence = active_bus_leg.origin_sequence
                print(
                    f"[segments_detailed] board bus route_id={final_route_id} "
                    f"trip_id={final_trip_id} origin={active_bus_leg.origin_stop_id} "
                    f"destination={active_bus_leg.destination_stop_id} dep={dep} "
                    f"arr={active_bus_leg.arrival_minute}",
                    flush=True,
                )
                
                # 出発時刻(dep)が現在時刻(curr_time)より未来の場合、待ち時間が発生する。
                # 乗換徒歩の内部時刻は小数分だが、徒歩表示は分単位で切り上げる。
                # その後の待ち開始だけ切り捨てると「徒歩18:00-18:01 / 待ち18:00-18:21」
                # のような重複が生じるため、既に乗車済みの経路では待ち開始を次の整数分へそろえる。
                has_prior_ride = any(
                    segment.get("kind") in ("bus", "rail")
                    for segment in segs
                )
                if segs and segs[-1].get("contains_osm_walk"):
                    wait_start_minute = math.ceil(curr_time)
                else:
                    wait_start_minute = serialized_transfer_wait_start_minute(
                        curr_time, has_prior_ride=has_prior_ride,
                    )
                if dep > wait_start_minute:
                    wait_min = int(dep - wait_start_minute)
                    if wait_min > 0:
                        # 待ち時間を独立したセグメントとして追加し、UIで表示可能にする
                        flush()
                        segs.append({
                            "kind": "wait",
                            "title": "待ち時間",
                            "minutes": wait_min,
                            "edges": 0,
                            "from_": from_name,
                            "from_en": from_name_en,
                            "to": from_name,
                            "to_en": from_name_en,
                            "meters": 0,
                            "departure_time": min_to_time_str(wait_start_minute),
                            "arrival_time": min_to_time_str(dep),
                            "startLabel": "待ち時間",
                            "place": from_name,
                            "place_en": from_name_en,
                        })
                
                # シミュレーション上の現在時刻を、バスの出発時刻に合わせて進める
                curr_time = dep
            else:
                curr_time = selected_time if selected_path else curr_time + RAIL_BOARDING_MINUTES

            cur = {
                "kind": mode,
                "title": line_disp,
                "title_en": line_disp_en,
                "edges": 0,
                "from_": from_name,
                "from_en": from_name_en,
                "to": None,
                "to_en": None,
                "stops": curr_stops,
                "departure_time": min_to_time_str(curr_time),
                "boarding_minutes": (
                    RAIL_BOARDING_MINUTES if mode == "rail" else 0
                ),
                "route_id": final_route_id,
                "trip_id": final_trip_id,
                **({"operator_id": operator_id} if operator_id else {}),
            }
            if mode == "bus":
                cur["departureStopId"] = active_bus_leg.origin_stop_id
                cur["arrivalPoleId"] = active_bus_leg.destination_stop_id
                cur["trip_stops"] = _gtfs_bus_full_trip_stops(
                    active_bus_leg.trip_id,
                    origin_sequence=active_bus_leg.origin_sequence,
                    destination_sequence=active_bus_leg.destination_sequence,
                )
            if selected_state is not None and selected_state.provider == "rail":
                selected_run = _selected_rail_run_with_operator_identity(
                    tm, path, selected_state, operator_id
                )
                cur["selected_run"] = selected_run
                for identity_key in ("trip_id", "route_id", "service_id"):
                    if selected_run.get(identity_key):
                        cur[identity_key] = selected_run[identity_key]

        elif etype == "ride":
            print(f"[segments_detailed] edge[{i}] ride mode={mode} node={node}", flush=True)
            # 移動中: 通過する停留所をリストに追加していく
            if cur and cur["kind"] in ("bus", "rail"):
                cur["edges"] += 1
                stop_name = "???"
                phys_key = ("phys", v[1]) if v[0] == "line" else ("phys", u[1])
                
                new_id, odpt_id = _route_stop_identity(G, phys_key, mode)

                stop_name_en = None
                if phys_key in G:
                    stop_name = G.nodes[phys_key]["name"]
                    stop_name_en = G.nodes[phys_key].get("name_en")

                if (mode == "bus" and _native_toei_bus_graph(G)) or not cur["stops"] or cur["stops"][-1].get("id") != new_id:
                    cur["stops"].append({
                        "name": stop_name,
                        "name_en": stop_name_en,
                        "lat": G.nodes[phys_key].get("lat"),
                        "lon": G.nodes[phys_key].get("lon"),
                        "id": new_id,
                        **({"odpt_id": odpt_id} if odpt_id else {}),
                    })
            
            # 時間を経過させる (電車は時刻表、その他は距離ベース)
            if mode == "rail":
                arr = selected_time if selected_path else tm.get_next_train_arrival(
                    u[1], v[1], curr_time, day_type, delays_snapshot,
                    use_realtime=use_realtime,
                )
                if arr: curr_time = arr
                else: curr_time += edge.get("w", 2.0)
                if cur and selected_state is not None and selected_state.provider == "rail":
                    selected_run = _selected_rail_run_with_operator_identity(
                        tm, path, selected_state, cur.get("operator_id")
                    )
                    cur["selected_run"] = selected_run
                    for identity_key in ("trip_id", "route_id", "service_id"):
                        if selected_run.get(identity_key):
                            cur[identity_key] = selected_run[identity_key]
            else:
                if active_bus_leg is None:
                    return []
                if _native_toei_bus_graph(G):
                    if (selected_state is None or selected_state.provider != "bus"
                            or selected_state.trip_id != active_bus_leg.trip_id):
                        raise RouteContractError("Native Toei bus ride lost its selected run")
                    sequence = selected_state.sequence
                    rows = gtfs_repo.stop_times[active_bus_leg.trip_id]
                    row = rows.get(sequence)
                    next_sequence = min((seq for seq in rows if seq > active_bus_sequence), default=None)
                    if sequence != next_sequence or row is None or row[0] != new_id:
                        raise RouteContractError("Native Toei bus ride lost its selected stop occurrence")
                    stop_time = (sequence, row[1], row[2])
                else:
                    stop_time = gtfs_repo.get_trip_stop_time_after(
                        active_bus_leg.trip_id,
                        new_id,
                        after_sequence=active_bus_sequence,
                    )
                if stop_time is None:
                    print(
                        f"[WARN] GTFS trip {active_bus_leg.trip_id} does not "
                        f"contain path stop {new_id} after {active_bus_sequence}",
                        flush=True,
                    )
                    return []
                active_bus_sequence, arrival_minute, _ = stop_time
                if active_bus_sequence > active_bus_leg.destination_sequence:
                    return []
                curr_time = selected_time if selected_path else arrival_minute

        elif etype in ("alight", "xfer"):
            print(f"[segments_detailed] edge[{i}] {etype} mode={mode} node={node}", flush=True)
            # 降車: 現在のRideセグメントを終了し、到着時刻などを記録・Flushする
            alighted_from_bus = bool(cur and cur.get("kind") == "bus")
            if cur and cur["kind"] in ("bus", "rail"):
                to_phys = v if v[0] == "phys" else last_phys
                if to_phys:
                    new_dest_id, destination_odpt_id = _route_stop_identity(
                        G,
                        to_phys,
                        mode,
                    )

                    to_name = G.nodes[to_phys]["name"]
                    to_name_en = G.nodes[to_phys].get("name_en")
                    cur["to"] = to_name
                    cur["to_en"] = to_name_en
                    stop_lat = G.nodes[to_phys].get("lat")
                    stop_lon = G.nodes[to_phys].get("lon")

                    if not cur["stops"] or cur["stops"][-1].get("id") != new_dest_id:
                        cur["stops"].append({
                            "name": to_name,
                            "name_en": to_name_en,
                            "is_destination": True,
                            "lat": stop_lat,
                            "lon": stop_lon,
                            "id": new_dest_id,
                            **(
                                {"odpt_id": destination_odpt_id}
                                if destination_odpt_id
                                else {}
                            ),
                        })
                    else:
                        cur["stops"][-1]["is_destination"] = True
                        cur["stops"][-1]["id"] = new_dest_id
                        if destination_odpt_id:
                            cur["stops"][-1]["odpt_id"] = destination_odpt_id
                        cur["stops"][-1]["lat"] = stop_lat
                        cur["stops"][-1]["lon"] = stop_lon
                        cur["stops"][-1]["name_en"] = to_name_en
                if cur["kind"] == "bus":
                    if (
                        active_bus_leg is None
                        or active_bus_sequence
                        != active_bus_leg.destination_sequence
                    ):
                        return []
                    curr_time = active_bus_leg.arrival_minute
                cur["arrival_time"] = min_to_time_str(curr_time)
                flush()
            if not alighted_from_bus:
                curr_time += 1.0
            if selected_path:
                curr_time = selected_time
            if active_bus_leg is not None:
                active_bus_leg = None
                active_bus_sequence = -1
            
    if cur: flush()
    print(
        f"[segments_detailed] done segments={len(segs)} summary="
        f"{[{'kind': s.get('kind'), 'from': s.get('from_'), 'to': s.get('to')} for s in segs]}",
        flush=True,
    )
    return segs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--busstop-poles", required=True)
    ap.add_argument("--busroute-patterns", required=True)
    ap.add_argument("--stations", required=True)
    ap.add_argument("--railways", required=True)
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--walk", type=int, default=300)
    ap.add_argument("--mode", choices=["cost", "time"], default="cost")
    ap.add_argument("--start-time", default="10:00")
    ap.add_argument("--date", default=None, help="YYYY-MM-DD")
    ap.add_argument("--bus-timetables", default="data/odpt_BusstopPoleTimetable.json")
    ap.add_argument("--train-timetables", default="data/odpt_TrainTimetable.json")
    args = ap.parse_args()

    print("[INFO] Building Graph...", flush=True)
    G = build_graph(args.busstop_poles, args.busroute_patterns, args.stations, args.railways, walk_radius=args.walk)
    
    alat, alon = map(float, args.a.split(","))
    blat, blon = map(float, args.b.split(","))
    a_phys, _ = nearest_phys(G, alat, alon)
    b_phys, bd = nearest_phys(G, blat, blon, station_only=True)
    if not b_phys or bd > 500: b_phys, bd = nearest_phys(G, blat, blon)

    if not a_phys or not b_phys:
        print("[FAIL] Start/End not found")
        sys.exit(1)

    dest_node, connections = get_virtual_connections(G, blat, blon, name="目的地", walk_radius=args.walk)

    tm = TimetableManager()
    tm.load_bus_timetables(args.bus_timetables)
    tm.load_bus_route_patterns(args.busroute_patterns)
    tm.load_train_timetables(args.train_timetables)
    
    results = search_best_routes_once(
        G, tm, a_phys, 
        mode=args.mode, 
        start_time=args.start_time, 
        limit=5, 
        target_node=dest_node, 
        virtual_dest_connections=connections,
        target_date_str=args.date
    )

    if not results:
        results = search_best_routes_once(
            G, tm, a_phys, 
            mode=args.mode, 
            start_time=args.start_time, 
            limit=5,
            target_node=b_phys,
            target_date_str=args.date
        )

    if not results:
        print("No valid route found.")
        return

    print(f"\n[INFO] Found {len(results)} Routes")
    for i, res in enumerate(results, 1):
        print(f"#{i} {res['score_label']}")
        for step in res["steps"]:
            kind = step.get("kind")
            title = step.get("title")
            dep = step.get("departure_time")
            arr = step.get("arrival_time")
            fro = step.get("from_")
            to = step.get("to")
            print(f"    [{kind}] {title} {fro} ({dep}) -> {to} ({arr})")

def get_reachable_stops(G, tm, lat, lon, limit_dist=1000, spatial_index=None):
    """
    指定された位置(lat, lon)から、乗り換えなしで到達可能なバス停・駅を検索して返す。
    「このバス停からどこに行けるか？」を可視化する機能などに使用される。

    Parameters:
    -----------
    G : networkx.DiGraph
        交通ネットワークグラフ
    tm : TimetableManager
        路線パターン(route_patterns_map)を持つデータ管理クラス
    lat, lon : float
        検索中心となる緯度・経度
    limit_dist : float
        最寄りバス停までの最大許容距離(メートル)。これを超えるとNot foundとなる。
    spatial_index : SpatialIndex, optional
        高速な近傍探索のための空間インデックス

    Returns:
    --------
    dict
        - "found": bool
        - "nearest_stop": 最寄りの出発地情報 {"id", "name", "name_en"}
        - "reachable_stops": 到達可能なバス停情報のリスト
            [{"id", "name", "name_en", "lat", "lon", "via_route"}, ...]
        - "count": 到達可能な総数
    """
    # 1. まず最寄りの物理ノード(バス停/駅)を探す
    nearest_node, nearest_dist = nearest_phys(G, lat, lon, spatial_index=spatial_index)
    if not nearest_node or nearest_dist > limit_dist:
        return {"found": False, "message": "Not found"}

    # 2. 検索半径(500m)以内にある出発候補バス停をすべて列挙する
    #    (最寄り1つだと、交差点の反対側のバス停などを逃す可能性があるため)
    start_candidates = []
    SEARCH_RADIUS_M = 500.0
    
    if spatial_index:
        raw_candidates = spatial_index.nearby_candidates(lat, lon, SEARCH_RADIUS_M)
        for nid, _, _ in raw_candidates:
             dist = haversine(lat, lon, G.nodes[nid]["lat"], G.nodes[nid]["lon"])
             if dist <= SEARCH_RADIUS_M: start_candidates.append(nid[1])
    else:
        for n, d in G.nodes(data=True):
             if n[0] == "phys":
                 if haversine(lat, lon, d["lat"], d["lon"]) <= SEARCH_RADIUS_M:
                     start_candidates.append(n[1])

    # 候補が見つからない場合は最寄りノードをフォールバックとして使う
    if not start_candidates: start_candidates.append(nearest_node[1])
    
    reachable_map = {}
    # 3. 出発バス停を通るすべての路線パターンを調べ、
    #    そのバス停より「後」にある停留所を到達可能リストに追加する
    for start_id in start_candidates:
        for route_id, patterns in tm.route_patterns_map.items():
            for seq in patterns:
                if start_id in seq:
                    idx = seq.index(start_id)
                    # 終点の場合は次がないのでスキップ
                    if idx == len(seq) - 1: continue
                    
                    # 出発地より後ろにあるバス停をすべて収集
                    future_stops = seq[idx+1:]
                    for next_stop_id in future_stops:
                        # 重複登録を防ぐ
                        if next_stop_id in reachable_map: continue
                        if next_stop_id in start_candidates: continue # 出発地周辺(自分自身や近隣)は除外
                        
                        node_key = ("phys", next_stop_id)
                        if node_key in G:
                            node_data = G.nodes[node_key]
                            reachable_map[next_stop_id] = {
                                "id": next_stop_id,
                                "name": node_data["name"],
                                "name_en": node_data["name_en"],
                                "lat": node_data.get("lat"),
                                "lon": node_data.get("lon"),
                                "via_route": route_id,
                            }
    reachable_list = list(reachable_map.values())
    nearest_data = G.nodes[nearest_node]
    return {
        "found": True,
        "nearest_stop": {
            "id": nearest_node[1],
            "name": nearest_data["name"],
            "name_en": nearest_data["name_en"],
            "lat": nearest_data.get("lat"),
            "lon": nearest_data.get("lon"),
            "dist_m": nearest_dist,
        },
        "reachable_stops": reachable_list,
        "count": len(reachable_list),
    }


# -------------------- GTFS-Realtime Parsing Logic (Merged from v2) --------------------

def parse_realtime_gtfs(content: bytes):
    """
    Parse GTFS-Realtime binary content and return a list of bus dictionaries
    compatible with the application's existing internal format.
    """
    if gtfs_repo.schema_version == TOEI_GTFS_SCHEMA_VERSION:
        from toei_gtfs_realtime import parse_native_vehicle_positions
        return parse_native_vehicle_positions(content, gtfs_repo)
    feed = gtfs_realtime_pb2.FeedMessage()
    try:
        feed.ParseFromString(content)
    except Exception as e:
        print(f"[WARN] Failed to parse GTFS-RT protobuf: {e}", flush=True)
        return []

    result_list = []
    feed_timestamp = int(feed.header.timestamp) if feed.header.timestamp else None
    
    for entity in feed.entity:
        if not entity.HasField('vehicle'):
            continue
            
        v = entity.vehicle
        trip_id = v.trip.trip_id
        raw_stop_id = v.stop_id or None
        raw_stop_info = gtfs_repo.stops.get(raw_stop_id) if raw_stop_id else None
        raw_stop_name = raw_stop_info.get('name') if raw_stop_info else None
        raw_stop_name_en = raw_stop_info.get('name_en') if raw_stop_info else None
        vehicle_timestamp = int(v.timestamp) if v.timestamp else None

        # GTFS-RT points at the stop the vehicle is approaching/currently at.
        # BusProgress is defined by the stop most recently departed.
        observed_seq = v.current_stop_sequence
        status_name = (
            gtfs_realtime_pb2.VehiclePosition.VehicleStopStatus.Name(
                v.current_status
            )
        )
        if status_name == "STOPPED_AT":
            from_seq = observed_seq
        else:
            from_seq = max(1, observed_seq - 1)

        # Link with static data
        details = gtfs_repo.get_bus_details(trip_id, from_seq)
        next_details = gtfs_repo.get_bus_details(trip_id, from_seq + 1)
        
        if details:
            route_id_raw = details.get('route_id') 
            route_short_name = details.get('route_short_name')
            
            bus_data = {
                "vehicle_id": v.vehicle.id,
                "lat": v.position.latitude,
                "lon": v.position.longitude,
                "trip_id": trip_id,
                "trip_stop_ids": gtfs_repo.get_trip_stop_ids(trip_id),
                "from_stop_sequence": from_seq,
                "observed_stop_sequence": observed_seq,
                "current_status": status_name,
                # Keep the source timestamps and raw GTFS-RT stop ID for
                # freshness diagnostics. They are not used as fallback data
                # and do not change the navigation decision.
                "feed_timestamp": feed_timestamp,
                "vehicle_timestamp": vehicle_timestamp,
                "raw_stop_id": raw_stop_id,
                "raw_stop_name": raw_stop_name,
                "raw_stop_name_en": raw_stop_name_en,

                "route_id": route_id_raw,
                "route_short_name": route_short_name,
                "destination": details.get('headsign'),
                "next_stop": (
                    next_details.get('next_stop_name')
                    if next_details else None
                ),
                "next_stop_en": (
                    next_details.get('next_stop_name_en')
                    if next_details else None
                ),
                "next_stop_id": (
                    next_details.get('next_stop_id')
                    if next_details else None
                ),
                
                # Use native IDs
                "odpt:busroute": route_id_raw, 
                "odpt:fromBusstopPole": details.get('next_stop_id'),
            }
            result_list.append(bus_data)
        else:
            if not trip_id:
                rejection_reason = "missing_trip_id"
            elif trip_id not in gtfs_repo.trips:
                rejection_reason = "static_trip_not_found"
            elif from_seq not in gtfs_repo.stop_times.get(trip_id, {}):
                rejection_reason = "static_stop_sequence_not_found"
            else:
                rejection_reason = "static_bus_details_not_found"

            print(
                "[GTFS-RT DROP] "
                f"reason={rejection_reason} "
                f"entity_id={entity.id!r} "
                f"vehicle_id={v.vehicle.id!r} "
                f"route_id={v.trip.route_id!r} "
                f"trip_id={trip_id!r} "
                f"raw_stop_id={raw_stop_id!r} "
                f"observed_stop_sequence={observed_seq} "
                f"from_stop_sequence={from_seq} "
                f"current_status={status_name} "
                f"feed_timestamp={feed_timestamp} "
                f"vehicle_timestamp={vehicle_timestamp}",
                flush=True,
            )
            
    return result_list

if __name__ == "__main__":
    main()
