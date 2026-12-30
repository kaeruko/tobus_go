"""Isolated GTFS-native Toei graph builder (not the deployed v1 contract).

The immutable rail base is extracted once from the reviewed legacy graph.
Every weekly candidate is built on a fresh copy of that base. ODPT bus
identities never participate in generating or validating GTFS bus patterns.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass

import networkx as nx

from gtfs_loader import TOEI_GTFS_SCHEMA_VERSION
from toei_engine import (
    BUS_RIDE_COST, TRANSFER_PENALTY, WALK_COST, WALK_SPEED_M_PER_MIN,
    SpatialIndex, TimetableManager, _norm_line, haversine,
)
from tokyo_static_compatibility import TokyoStaticCompatibilityError
from transport_scope import TOEI_BUS, TOEI_SUBWAY, TOKYO_METRO
from walking_access import walking_elapsed_minutes


GTFS_TOPOLOGY_SCHEMA_V2 = "toei-gtfs-topology/v2"
_FEED = "toei_bus"
_RAIL = frozenset((TOEI_SUBWAY, TOKYO_METRO))
_STOP_PREFIX = "gtfs:toei_bus:stop:"
_ROUTE_PREFIX = "gtfs:toei_bus:route:"


def _fail(message):
    raise TokyoStaticCompatibilityError(message)


def _key(raw, prefix):
    if type(raw) is not str or not raw:
        _fail(f"Invalid GTFS source identity: {raw!r}")
    return prefix + raw


def stop_key(stop_id):
    return _key(stop_id, _STOP_PREFIX)


def route_key(route_id):
    return _key(route_id, _ROUTE_PREFIX)


def pattern_key(route_id, stops):
    # Length/escaping of JSON components prevents delimiter ambiguity. The
    # digest does not depend on names, coordinates, trip IDs or row ordering.
    payload = json.dumps(
        (_FEED, route_id, stops), ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    return "buspat:gtfs.toei_bus." + hashlib.sha256(payload).hexdigest()


def _legacy_node_classes(graph):
    if type(graph) is not nx.DiGraph:
        _fail("Tokyo rail base requires a directed, non-multigraph NetworkX DiGraph")
    if graph.graph:
        _fail("Rail base extraction requires the reviewed graph without embedded graph metadata/OSM")
    classes = {}
    for node, attrs in graph.nodes(data=True):
        if not isinstance(node, tuple) or len(node) < 2 or not isinstance(node[1], str):
            _fail(f"Unknown legacy graph node identity: {node!r}")
        kind, identity = node[:2]
        if kind == "phys" and len(node) == 2:
            declared = frozenset(attrs.get("transport_services") or ())
            if identity.startswith("odpt.BusstopPole:Toei."):
                if declared - {TOEI_BUS}:
                    _fail(f"Shared/ambiguous physical bus node: {node!r}")
                classes[node] = "bus"
            elif identity.startswith("odpt.Station:") and not declared - _RAIL:
                classes[node] = "rail"
            else:
                _fail(f"Unknown or mixed physical graph node: {node!r}, services={declared!r}")
        elif kind == "line" and len(node) in (3, 4):
            mode, service = attrs.get("mode"), attrs.get("transport_service")
            if mode == "bus" and service in (None, TOEI_BUS):
                classes[node] = "bus"
            elif mode == "rail" and service in (None, TOEI_SUBWAY, TOKYO_METRO):
                classes[node] = "rail"
            else:
                _fail(f"Unknown or mixed line node: {node!r}, mode={mode!r}, service={service!r}")
        else:
            _fail(f"Unknown legacy graph node kind: {node!r}")
    for node, owner in classes.items():
        if node[0] == "line" and classes.get(("phys", node[1])) != owner:
            _fail(f"Line/physical ownership mismatch: {node!r}")
    return classes


def extract_rail_base(legacy_graph):
    """One-time extraction from the reviewed ODPT-based graph, no mutation.

    Reject shared nodes, unknown bus connections and reviewed bus walks rather
    than silently deleting evidence. This is intentionally not an extractor for
    a previous week's GTFS-native completed graph or an OSM graph.
    """
    classes = _legacy_node_classes(legacy_graph)
    for a, b, edge in legacy_graph.edges(data=True):
        if classes[a] == classes[b] == "rail":
            continue
        kind = edge.get("etype")
        if (edge.get("walking_connection_verified") or "reviewed_walk_minutes" in edge
                or edge.get("evidence_url")):
            _fail(f"Reviewed or evidenced bus connection requires an explicit migration: {a!r} -> {b!r}")
        valid = (
            (kind == "walk" and a[0] == b[0] == "phys")
            or (classes[a] == classes[b] == "bus" and (
                (kind == "board" and a[0] == "phys" and b[0] == "line" and a[1] == b[1])
                or (kind == "alight" and a[0] == "line" and b[0] == "phys" and a[1] == b[1])
                or (kind == "ride" and a[0] == b[0] == "line"
                    and a[2] == b[2] and edge.get("mode") == "bus")
            ))
        )
        if not valid:
            _fail(f"Unexpected bus connection in reviewed base: {a!r} -> {b!r}, edge={edge!r}")
    base = nx.DiGraph()
    base.add_nodes_from((node, copy.deepcopy(attrs))
                        for node, attrs in legacy_graph.nodes(data=True) if classes[node] == "rail")
    base.add_edges_from((a, b, copy.deepcopy(attrs)) for a, b, attrs in legacy_graph.edges(data=True)
                        if classes[a] == classes[b] == "rail")
    return base


def _check_rail_base(base):
    classes = _legacy_node_classes(base)
    if any(owner != "rail" for owner in classes.values()):
        _fail("Build requires the immutable rail-only base, not an old bus graph")


def _check_rail_unchanged(base, graph):
    rail_nodes = set(base)
    if set(graph.subgraph(rail_nodes)) != rail_nodes:
        _fail("Rail node scope changed")
    for node, attrs in base.nodes(data=True):
        if attrs != graph.nodes[node]:
            _fail(f"Rail node attributes changed: {node!r}")
    actual = {(a, b) for a, b in graph.edges if a in rail_nodes and b in rail_nodes}
    if actual != set(base.edges):
        _fail("Rail edge scope changed")
    for a, b, attrs in base.edges(data=True):
        if attrs != graph.edges[a, b]:
            _fail(f"Rail edge attributes changed: {a!r} -> {b!r}")


def _require_repository(repository):
    if (getattr(repository, "feed_id", None) != _FEED
            or getattr(repository, "schema_version", None) != TOEI_GTFS_SCHEMA_VERSION
            or not getattr(repository, "is_loaded", False)
            or not getattr(repository, "input_validation", None)):
        _fail("GTFS-native topology requires an explicitly loaded Toei compiled v3 repository")
    if not repository.trips or repository.trips.keys() != repository.stop_times.keys():
        _fail("GTFS trip scope and ordered stop-time scope differ")


_RAIL_MANAGER_FIELDS = frozenset((
    "train_patterns_weekday", "train_patterns_weekend", "train_run_schema_version",
    "tokyo_metro_service_calendar", "tokyo_metro_service_exceptions",
    "tokyo_metro_patterns_by_service", "tokyo_metro_run_metadata",
    "tokyo_metro_feed_version", "tokyo_metro_feed_start_date",
    "tokyo_metro_feed_end_date", "tokyo_metro_data_obtained_at",
    "tokyo_metro_transfer_model_report",
))
_OLD_GTFS_MANAGER_FIELDS = frozenset((
    "gtfs_bus_patterns", "gtfs_bus_trip_patterns", "gtfs_bus_route_ids",
    "gtfs_bus_pole_ids", "gtfs_bus_poles_by_id",
))


def _rail_manager(source):
    # Do not copy.copy(TimetableManager): __setstate__ finalizes the old bus
    # indexes and may mutate the source's shared dictionaries. Static railway
    # maps are shared read-only; all bus and runtime/cache state is fresh.
    if type(source) is not TimetableManager:
        _fail("Rail base requires a concrete TimetableManager")
    target = TimetableManager()
    # load_train_timetables invalidates the static interval index before
    # populating the rail data, so a persisted manager may have a generation
    # counter even when no interval index was ever built. It belongs to the
    # old cache owner, not to the immutable railway schedule.
    generation = "_tokyo_time_bounds_generation"
    if hasattr(source, generation):
        value = getattr(source, generation)
        if type(value) is not int or value < 0:
            _fail(f"Invalid legacy static time bounds generation: {value!r}")
    allowed = set(vars(target)) | _RAIL_MANAGER_FIELDS | _OLD_GTFS_MANAGER_FIELDS | {generation}
    unknown = set(vars(source)) - allowed
    if unknown:
        _fail(f"Unclassified legacy manager attributes: {sorted(unknown)!r}")
    for name in sorted(_RAIL_MANAGER_FIELDS):
        if hasattr(source, name):
            setattr(target, name, getattr(source, name))
    return target


def _walk_attrs(meters):
    minutes = walking_elapsed_minutes(
        meters, speed_m_per_min=WALK_SPEED_M_PER_MIN, minimum_minutes=1.0,
    )
    return {"w": WALK_COST * minutes, "etype": "walk", "meters": meters}


def _connect_bus_walks(graph, bus_nodes, spatial_index, radius):
    # Only bus-involving pairs, never regenerate existing rail connections.
    for u in bus_nodes:
        data = graph.nodes[u]
        for v, lat, lon in spatial_index.nearby_candidates(data["lat"], data["lon"], radius):
            if v == u or graph.has_edge(u, v):
                continue
            meters = haversine(data["lat"], data["lon"], lat, lon)
            if meters <= radius:
                if graph.has_edge(v, u):
                    _fail(f"Unexpected pre-existing directional bus walk: {v!r} -> {u!r}")
                attrs = _walk_attrs(meters)
                graph.add_edge(u, v, **attrs)
                graph.add_edge(v, u, **attrs)


@dataclass(frozen=True)
class DirectBusTopology:
    graph: nx.DiGraph
    manager: TimetableManager
    spatial_index: SpatialIndex
    counts: dict


def build_direct_toei_bus_topology(rail_base, base_manager, repository, *, walk_radius=300):
    """Create a fresh GTFS physical/line layer and bus-involving walk edges.

    This isolated builder is not wired to the live manifest/API contract.
    """
    _check_rail_base(rail_base)
    _require_repository(repository)
    if type(walk_radius) not in (int, float) or not math.isfinite(walk_radius) or walk_radius != 300:
        _fail("Unreviewed walk radius; GTFS-native topology currently requires exactly 300m")

    # Group complete ordered occurrences, not distinct adjacent stops. Same
    # pole reached more than once gets separate occurrence nodes.
    identities, trip_patterns, pattern_routes, patterns = {}, {}, {}, {}
    used = set()
    for trip_id, trip in repository.trips.items():
        route = trip["route_id"]
        stops = tuple(row[0] for _, row in sorted(repository.stop_times[trip_id].items()))
        if route not in repository.routes or len(stops) < 2:
            _fail(f"Invalid route or stop sequence: trip={trip_id!r}")
        identity = (route, stops)
        line = identities.get(identity)
        if line is None:
            line = pattern_key(route, stops)
            if line in patterns:
                _fail(f"GTFS pattern digest collision: {identity!r}")
            identities[identity] = line
            patterns[line] = stops
            pattern_routes[line] = route
            used.update(stops)
        trip_patterns[trip_id] = line

    graph = copy.deepcopy(rail_base)
    manager = _rail_manager(base_manager)
    graph.graph["toei_bus_topology_schema"] = GTFS_TOPOLOGY_SCHEMA_V2
    stop_nodes = {}
    for stop in sorted(used):
        row = repository.stops.get(stop)
        if (not row or row.get("location_type") != 0 or not row.get("name_en")
                or not row.get("parent_station")):
            _fail(f"Missing validated GTFS boarding pole: {stop!r}")
        node = ("phys", stop_key(stop))
        if node in graph:
            _fail(f"GTFS physical identity collides with base: {node!r}")
        stop_nodes[stop] = node
        graph.add_node(node, kind="phys", lat=row["lat"], lon=row["lon"],
                       name=row["name"], name_en=row["name_en"],
                       name_en_source=row["name_en_source"],
                       gtfs_feed_id=_FEED, gtfs_stop_id=stop,
                       gtfs_parent_station=row["parent_station"],
                       location_type=0, transport_services=frozenset((TOEI_BUS,)))

    route_patterns, pattern_stops = defaultdict(list), {}
    for identity, line in sorted(identities.items()):
        route, stops = identity
        code = repository.routes[route]["route_short_name"]
        if not code or not code.strip():
            _fail(f"GTFS route has no display code: {route!r}")
        terminal = graph.nodes[stop_nodes[stops[-1]]]
        label = f"{code} {terminal['name']}行"
        english = f"{code} · {terminal['name_en']}"
        qualified_route = route_key(route)
        poles = tuple(stop_nodes[stop][1] for stop in stops)
        route_patterns[qualified_route].append(poles)
        pattern_stops[line.removeprefix("buspat:")] = poles
        previous = None
        for position, stop in enumerate(stops):
            phys = stop_nodes[stop]
            attrs = graph.nodes[phys]
            node = ("line", phys[1], line, position)
            graph.add_node(node, kind="line", lat=attrs["lat"], lon=attrs["lon"],
                           name=f"{attrs['name']}@{label}", name_en=f"{attrs['name_en']}@{english}",
                           line=line, disp=label, disp_en=english, norm=_norm_line(label),
                           mode="bus", transport_service=TOEI_BUS, route_id=qualified_route,
                           gtfs_feed_id=_FEED, gtfs_route_id=route, gtfs_stop_id=stop,
                           gtfs_stop_position=position)
            graph.add_edge(phys, node, w=TRANSFER_PENALTY, etype="board")
            graph.add_edge(node, phys, w=0, etype="alight")
            if previous is not None:
                graph.add_edge(previous, node, w=BUS_RIDE_COST, etype="ride", line=line, mode="bus")
            previous = node

    manager.route_patterns_map = route_patterns
    manager.pattern_stops_map = pattern_stops
    manager.gtfs_bus_patterns = patterns
    manager.gtfs_bus_trip_patterns = trip_patterns
    manager.gtfs_bus_pattern_routes = pattern_routes
    manager.gtfs_bus_stop_nodes = stop_nodes

    spatial_index = SpatialIndex(graph)
    _connect_bus_walks(graph, stop_nodes.values(), spatial_index, walk_radius)
    manager.build_name_index(graph)
    counts = validate_direct_toei_bus_topology(rail_base, graph, manager, repository,
                                               spatial_index=spatial_index, walk_radius=walk_radius)
    return DirectBusTopology(graph, manager, spatial_index, counts)


def validate_direct_toei_bus_topology(rail_base, graph, manager, repository, *,
                                      spatial_index, walk_radius=300):
    """Compare complete graph patterns and every trip (not only adjacency sets)."""
    _require_repository(repository)
    _check_rail_unchanged(rail_base, graph)
    if graph.graph != {"toei_bus_topology_schema": GTFS_TOPOLOGY_SCHEMA_V2}:
        _fail("GTFS-native topology metadata mismatch")
    if manager.gtfs_bus_trip_patterns.keys() != repository.trips.keys():
        _fail("Graph trip-pattern scope mismatch")
    exact, pattern_routes, used, adjacency = {}, {}, set(), set()
    for trip, rows in repository.stop_times.items():
        route = repository.trips[trip]["route_id"]
        stops = tuple(row[0] for _, row in sorted(rows.items()))
        line = manager.gtfs_bus_trip_patterns[trip]
        if line not in exact:
            exact[line] = stops
            pattern_routes[line] = route
            used.update(stops)
            adjacency.update((route, a, b) for a, b in zip(stops, stops[1:]))
            if line != pattern_key(route, stops):
                _fail(f"Graph pattern digest disagrees with trip {trip!r}")
        elif exact[line] != stops or pattern_routes[line] != route:
            _fail(f"Graph pattern merges different ordered trips: {trip!r}")
    if exact != manager.gtfs_bus_patterns or pattern_routes != manager.gtfs_bus_pattern_routes:
        _fail("Graph ordered pattern tables mismatch")
    expected_phys = {stop: ("phys", stop_key(stop)) for stop in used}
    if expected_phys != manager.gtfs_bus_stop_nodes:
        _fail("Graph physical stop index mismatch")

    bus_phys = set(expected_phys.values())
    expected_nodes = set(bus_phys)
    expected_edges = {}
    expected_patterns, expected_routes = {}, defaultdict(list)
    for stop, node in expected_phys.items():
        row = repository.stops[stop]
        expected = {
            "kind": "phys", "lat": row["lat"], "lon": row["lon"],
            "name": row["name"], "name_en": row["name_en"], "name_en_source": row["name_en_source"],
            "gtfs_feed_id": _FEED, "gtfs_stop_id": stop,
            "gtfs_parent_station": row["parent_station"], "location_type": 0,
            "transport_services": frozenset((TOEI_BUS,)),
        }
        if graph.nodes.get(node) != expected:
            _fail(f"Graph physical metadata mismatch: {stop!r}")
    for line, stops in sorted(exact.items(), key=lambda item: (pattern_routes[item[0]], item[1])):
        route = pattern_routes[line]
        qual_route = route_key(route)
        poles = tuple(expected_phys[s][1] for s in stops)
        expected_patterns[line.removeprefix("buspat:")] = poles
        expected_routes[qual_route].append(poles)
        previous = None
        code = repository.routes[route]["route_short_name"]
        terminal = repository.stops[stops[-1]]
        label = f"{code} {terminal['name']}行"
        english = f"{code} · {terminal['name_en']}"
        for position, stop in enumerate(stops):
            phys = expected_phys[stop]
            node = ("line", phys[1], line, position)
            expected_nodes.add(node)
            row = repository.stops[stop]
            expected = {
                "kind": "line", "lat": row["lat"], "lon": row["lon"],
                "name": f"{row['name']}@{label}", "name_en": f"{row['name_en']}@{english}",
                "line": line, "disp": label, "disp_en": english, "norm": _norm_line(label),
                "mode": "bus", "transport_service": TOEI_BUS, "route_id": qual_route,
                "gtfs_feed_id": _FEED, "gtfs_route_id": route, "gtfs_stop_id": stop,
                "gtfs_stop_position": position,
            }
            if graph.nodes.get(node) != expected:
                _fail(f"Graph line occurrence metadata mismatch: {node!r}")
            expected_edges[(phys, node)] = {"w": TRANSFER_PENALTY, "etype": "board"}
            expected_edges[(node, phys)] = {"w": 0, "etype": "alight"}
            if previous is not None:
                expected_edges[(previous, node)] = {
                    "w": BUS_RIDE_COST, "etype": "ride", "line": line, "mode": "bus",
                }
            previous = node
    if expected_patterns != manager.pattern_stops_map or expected_routes != manager.route_patterns_map:
        _fail("Graph ordered route/pole indexes mismatch")
    if set(graph) - set(rail_base) != expected_nodes:
        _fail("Graph has missing or stale bus nodes")

    actual_walks, actual_edges = set(), set()
    for a, b, attrs in graph.edges(data=True):
        if a in rail_base and b in rail_base:
            continue
        if attrs.get("etype") == "walk":
            if (a == b or a[0] != "phys" or b[0] != "phys"
                    or not (a in bus_phys or b in bus_phys)):
                _fail(f"Unexpected bus walking edge: {a!r} -> {b!r}")
            first, second = graph.nodes[a], graph.nodes[b]
            meters = haversine(first["lat"], first["lon"], second["lat"], second["lon"])
            if (meters > walk_radius or attrs != _walk_attrs(meters)
                    or not graph.has_edge(b, a) or graph.edges[b, a] != attrs):
                _fail(f"Bus walking edge geometry or direction mismatch: {a!r} -> {b!r}")
            actual_walks.add((a, b))
            continue
        if expected_edges.get((a, b)) != attrs:
            _fail(f"Unexpected bus transition: {a!r} -> {b!r}")
        actual_edges.add((a, b))
    if actual_edges != set(expected_edges):
        _fail("Missing bus board/alight/ride edges")

    # Compare every physical point and its cell entry, then independently
    # enumerate the expected near-neighbor set. A missing pair in both
    # directions is as invalid as a stale or one-directional connection.
    wanted_points = {n: (a["lat"], a["lon"]) for n, a in graph.nodes(data=True)
                     if n[0] == "phys"}
    indexed_points = {}
    for points in spatial_index.grid.values():
        for node, lat, lon in points:
            if node in indexed_points:
                _fail(f"Duplicate point in spatial index: {node!r}")
            indexed_points[node] = (lat, lon)
    if wanted_points != indexed_points:
        _fail("Graph spatial index disagrees with physical points")
    expected_walks = set()
    for node in bus_phys:
        lat, lon = wanted_points[node]
        for other, other_lat, other_lon in spatial_index.nearby_candidates(lat, lon, walk_radius):
            if other != node and haversine(lat, lon, other_lat, other_lon) <= walk_radius:
                expected_walks.add((node, other))
                expected_walks.add((other, node))
    if actual_walks != expected_walks:
        _fail("Missing or unexpected bus pedestrian connections")

    names = defaultdict(list)
    for node, attrs in graph.nodes(data=True):
        if node[0] == "phys" and attrs.get("name"):
            names[attrs["name"]].append(node[1])
    if names != manager.name_to_pids:
        _fail("Graph name index disagrees with physical nodes")
    return {
        "rail_nodes": len(rail_base), "rail_edges": rail_base.number_of_edges(),
        "poles": len(used), "routes": len(set(pattern_routes.values())),
        "patterns": len(exact), "trips": len(repository.trips),
        "line_occurrences": len(expected_nodes) - len(used),
        "route_adjacencies": len(adjacency), "bus_walk_edges": len(actual_walks),
        "isolated_poles": sum(not any(e["etype"] == "walk" for e in graph[node].values())
                              for node in bus_phys),
    }
