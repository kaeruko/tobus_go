"""Generate the complete Toei bus line layer from the loaded static GTFS."""

import hashlib
import json
from collections import defaultdict

from gtfs_loader import _normalize_route_name
from toei_engine import BUS_RIDE_COST, TRANSFER_PENALTY, _bus_pattern_english_title, _norm_line
from tokyo_static_compatibility import TokyoStaticCompatibilityError
from tokyo_timetable_choices import TimetableChoices


GTFS_TOPOLOGY_SCHEMA = "toei-gtfs-topology/v1"


def topology_from_manifest(manifest, graph_sha256):
    # Manifests created before the migration explicitly retain the old version
    # of the loading contract. Errors on a migrated manifest never take it.
    if "bus_topology" not in manifest:
        return False
    if not graph_sha256 or manifest["bus_topology"] != {
        "schema": GTFS_TOPOLOGY_SCHEMA, "base_graph_sha256": graph_sha256,
    }:
        raise TokyoStaticCompatibilityError("GTFS topology schema or pinned ODPT base graph mismatch")
    return True


def _unique(identities, key, label):
    values = identities.get(key, set())
    if len(values) != 1:
        raise TokyoStaticCompatibilityError(f"Expected one ODPT {label} for GTFS {key!r}; found {len(values)}")
    return next(iter(values))


def rebuild_toei_bus_topology(graph, manager, repository):
    """Replace bus line nodes using ODPT identity/labels, retaining the physical graph."""
    if not repository.is_loaded or not repository.trips:
        raise TokyoStaticCompatibilityError("GTFS must contain concrete bus trips before rebuilding")
    if repository.trips.keys() != repository.stop_times.keys():
        raise TokyoStaticCompatibilityError("GTFS trips and ordered stop-time records do not match")
    choices = TimetableChoices(graph, manager, use_realtime=False, bus_repository=repository)
    poles, routes = defaultdict(set), defaultdict(set)
    physical = {}
    old_lines = []
    for node, attributes in graph.nodes(data=True):
        if node[0] == "phys" and str(node[1]).startswith("odpt.BusstopPole:Toei."):
            poles[choices._stop_id(node[1])].add(node[1])
            physical[node[1]] = attributes
        if node[0] == "line" and attributes.get("mode") == "bus":
            old_lines.append(node)
            route = attributes.get("route_id")
            label = attributes.get("disp", "").split(maxsplit=1)
            if isinstance(route, str) and route.startswith("odpt.Busroute:Toei.") and label:
                routes[_normalize_route_name(label[0])].add(route)

    route_codes = {key: route["route_short_name"] for key, route in repository.routes.items()}
    trip_patterns = {}
    patterns = {}
    for trip_id, trip in repository.trips.items():
        route = trip["route_id"]
        rows = repository.stop_times[trip_id]
        stops = tuple(row[0] for _, row in sorted(rows.items()))
        if len(stops) < 2 or route not in route_codes:
            raise TokyoStaticCompatibilityError(f"GTFS trip {trip_id!r} lacks a usable stop sequence or route")
        identity = route, stops
        if identity not in patterns:
            identity_bytes = json.dumps(identity, ensure_ascii=False, separators=(",", ":")).encode()
            patterns[identity] = "buspat:gtfs." + hashlib.sha256(identity_bytes).hexdigest()
        trip_patterns[trip_id] = patterns[identity]

    new_nodes, new_edges = [], []
    route_patterns, pattern_stops = defaultdict(list), {}
    route_ids, pole_ids = defaultdict(set), {}
    exact_patterns = {}
    for (route, stops), line in sorted(patterns.items()):
        code = route_codes[route]
        if not code or not code.strip():
            raise TokyoStaticCompatibilityError(f"GTFS route {route!r} is missing a display code")
        odpt_route = _unique(routes, _normalize_route_name(code), "route ID")
        ordered_poles = tuple(_unique(poles, stop, "physical pole") for stop in stops)
        route_patterns[odpt_route].append(ordered_poles)
        route_ids[odpt_route].add(route)
        pole_ids.update(zip(ordered_poles, stops))
        pattern_stops[line.removeprefix("buspat:")] = ordered_poles
        exact_patterns[line] = stops
        label = f"{code} {physical[ordered_poles[-1]]['name']}行"
        english = _bus_pattern_english_title(label, ordered_poles, physical)
        if not english:
            raise TokyoStaticCompatibilityError(f"ODPT route {odpt_route!r} is missing an English terminal label")
        line_nodes = []
        for position, pole in enumerate(ordered_poles):
            stop = physical[pole]
            if not stop.get("name_en"):
                raise TokyoStaticCompatibilityError(f"ODPT pole {pole!r} is missing its English label")
            # Occurrences stay distinct when a route returns to the same pole.
            node = ("line", pole, line, position)
            line_nodes.append(node)
            new_nodes.append((node, {"lat": stop["lat"], "lon": stop["lon"], "name": f"{stop['name']}@{label}",
                "name_en": f"{stop['name_en']}@{english}", "line": line, "kind": "line", "disp": label,
                "disp_en": english, "norm": _norm_line(label), "mode": "bus", "route_id": odpt_route,
                "gtfs_route_id": route, "gtfs_stop_position": position}))
            new_edges.append((("phys", pole), node, {"w": TRANSFER_PENALTY, "etype": "board"}))
            new_edges.append((node, ("phys", pole), {"w": 0, "etype": "alight"}))
        new_edges.extend((a, b, {"w": BUS_RIDE_COST, "etype": "ride", "line": line, "mode": "bus"})
                         for a, b in zip(line_nodes, line_nodes[1:]))

    for node in old_lines:
        for a, b, edge in (*graph.in_edges(node, data=True), *graph.out_edges(node, data=True)):
            if not (edge.get("etype") == "board" and a[0] == "phys" and a[1] == b[1]
                    or edge.get("etype") == "alight" and b[0] == "phys" and a[1] == b[1]
                    or edge.get("etype") == "ride" and edge.get("mode") == "bus"):
                raise TokyoStaticCompatibilityError(f"Unexpected non-bus connection on ODPT bus node {node!r}")

    graph.remove_nodes_from(old_lines)
    graph.add_nodes_from(new_nodes)
    graph.add_edges_from(new_edges)
    manager.route_patterns_map = route_patterns
    manager.pattern_stops_map = pattern_stops
    manager.gtfs_bus_patterns = exact_patterns
    manager.gtfs_bus_trip_patterns = trip_patterns
    manager.gtfs_bus_route_ids = dict(route_ids)
    manager.gtfs_bus_pole_ids = pole_ids
    manager.gtfs_bus_poles_by_id = {stop: pole for pole, stop in pole_ids.items()}
    return {"routes": len({route for route, _ in patterns}), "patterns": len(patterns), "trips": len(trip_patterns)}
