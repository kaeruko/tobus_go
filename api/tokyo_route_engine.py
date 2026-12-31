from __future__ import annotations

import datetime
import gc
from dataclasses import dataclass
from typing import Any, Callable
from zoneinfo import ZoneInfo

import networkx as nx

from app.services.route_step_ids import assign_candidate_step_ids
from app.services.train_realtime import TrainRealtimeError
from route_engine import (
    RouteCandidate,
    RouteContractError,
    RouteEngineUnavailableError,
    RouteSearchRequest,
    RouteSearchResult,
    WalkStep,
)
from walking_access import walking_minutes, walking_metrics
from toei_engine import (
    MAX_WALK_SEG_M,
    TokyoSearchCandidates,
    _rss_mb,
    determine_day_type,
    determine_toei_rail_day,
    get_virtual_connections,
    haversine,
    min_to_time_str,
    nearest_phys,
    search_best_routes_once,
    time_str_to_min,
    SpatialIndex,
)
from transport_scope import (
    LEGACY_DEFAULT_SCOPE,
    TOEI_BUS,
    TOEI_SUBWAY,
    TOKYO_METRO,
    normalize_transport_scope,
    physical_transports,
    transport_for_line_node,
)
from tokyo_metro_gtfs import scoped_timetable_manager
from tokyo_osm_walk import coordinate_routes, endpoint_graph, loaded_network
from tokyo_route_geometry import station_display_fields, station_identity_trial_enabled


_TOKYO_TIMEZONE = ZoneInfo("Asia/Tokyo")
_REALTIME_SEARCH_HORIZON_MINUTES = 60
_REALTIME_SEARCH_PAST_GRACE_MINUTES = 5


def _tokyo_now() -> datetime.datetime:
    return datetime.datetime.now(_TOKYO_TIMEZONE)


def _should_use_realtime(
    *,
    date_str: str | None,
    start_time: str,
    now: datetime.datetime,
) -> bool:
    if now.tzinfo is None:
        raise RouteContractError("Tokyo route realtime policy requires a timezone-aware now")

    now_tokyo = now.astimezone(_TOKYO_TIMEZONE)
    service_date = (
        datetime.date.fromisoformat(date_str)
        if date_str is not None
        else now_tokyo.date()
    )
    hour, minute = map(int, start_time.split(":"))
    departure_at = datetime.datetime(
        service_date.year,
        service_date.month,
        service_date.day,
        tzinfo=_TOKYO_TIMEZONE,
    ) + datetime.timedelta(hours=hour, minutes=minute)
    delta_minutes = (departure_at - now_tokyo).total_seconds() / 60.0
    return (
        -_REALTIME_SEARCH_PAST_GRACE_MINUTES
        <= delta_minutes
        <= _REALTIME_SEARCH_HORIZON_MINUTES
    )


@dataclass(frozen=True, slots=True)
class TokyoRouteDependencies:
    nearest_phys: Callable[..., Any] = nearest_phys
    haversine: Callable[..., float] = haversine
    get_virtual_connections: Callable[..., Any] = get_virtual_connections
    search_best_routes_once: Callable[..., list[dict[str, Any]]] = (
        search_best_routes_once
    )
    time_str_to_min: Callable[[str], int] = time_str_to_min
    min_to_time_str: Callable[[int], str] = min_to_time_str
    determine_day_type: Callable[[str | None], str] = determine_day_type
    assign_candidate_step_ids: Callable[[dict[str, Any]], Any] = (
        assign_candidate_step_ids
    )
    rss_mb: Callable[[], float] = _rss_mb
    now: Callable[[], datetime.datetime] = _tokyo_now


def _require_official_english_candidate(candidate: dict[str, Any]) -> None:
    ride_steps = [
        step
        for step in candidate.get("steps", [])
        if step.get("kind") in ("bus", "rail")
    ]
    if not ride_steps:
        return

    lines = candidate.get("lines")
    lines_en = candidate.get("lines_en")
    if not isinstance(lines, list) or not isinstance(lines_en, list):
        raise RouteContractError("Tokyo route candidate is missing lines/lines_en")
    if len(lines_en) != len(lines):
        raise RouteContractError(
            "Tokyo route candidate has incomplete official English line labels: "
            f"ja={lines!r}, en={lines_en!r}"
        )

    for step in ride_steps:
        step_id = step.get("step_id") or "<unassigned>"
        for key in ("title_en", "from_en", "to_en"):
            value = step.get(key)
            if not isinstance(value, str) or not value.strip():
                raise RouteContractError(
                    "Tokyo ride step is missing official English transit text: "
                    f"step_id={step_id}, field={key}"
                )
        stops = step.get("stops")
        if not isinstance(stops, list) or not stops:
            raise RouteContractError(
                f"Tokyo ride step has no stops for English validation: {step_id}"
            )
        for index, stop in enumerate(stops):
            value = stop.get("name_en") if isinstance(stop, dict) else None
            if not isinstance(value, str) or not value.strip():
                raise RouteContractError(
                    "Tokyo route stop is missing official English name: "
                    f"step_id={step_id}, stop_index={index}"
                )


def _static_path_is_possible(graph, start, targets) -> bool:
    """Return false only when a complete scoped graph proves disconnection.

    The static graph is a relaxation of the production search: it ignores
    clocks, concrete runs, walking totals and the travel-time deadline. Every
    legal itinerary is therefore a directed graph path. Absence of such a path
    is sufficient to return no candidate; presence says nothing about temporal
    feasibility and must still run the exact search. Test doubles and other
    incomplete graphs without transport metadata conservatively return true.
    """
    remaining = set(targets)
    if not remaining:
        return False
    proof_nodes = remaining | {start}
    if any(
        node not in graph
        or not set(graph.nodes[node].get("transport_services") or ())
        for node in proof_nodes
    ):
        return True
    if start in remaining:
        return True
    seen = {start}
    stack = [start]
    while stack:
        current = stack.pop()
        for following in graph.successors(current):
            if following in remaining:
                return True
            if following not in seen:
                seen.add(following)
                stack.append(following)
    return False


def _candidate_uses_estimated_transfer(candidate: dict[str, Any]) -> bool:
    """Return whether an itinerary actually traverses an estimated transfer."""

    return any(
        isinstance(step, dict)
        and step.get("kind") == "walk"
        and step.get("walking_time_estimated") is True
        for step in candidate.get("steps", [])
    )


def _origin_station_access_nodes(graph, origin_node) -> tuple:
    """Return official same-station alternatives that are valid query starts.

    This is origin-only access. Mid-route transfer edges keep their existing
    estimated duration and availability rules unchanged.
    """
    if origin_node not in graph:
        raise RouteContractError(f"Tokyo origin node is missing from graph: {origin_node!r}")
    found = []
    seen = {origin_node}
    queue = [origin_node]
    while queue:
        current = queue.pop(0)
        found.append(current)
        for following in graph.successors(current):
            edge = graph.get_edge_data(current, following) or {}
            if (
                following not in seen
                and isinstance(following, tuple)
                and following
                and following[0] == "phys"
                and edge.get("etype") == "walk"
                and edge.get("official_connection") is True
                and edge.get("transfer_time_estimated") is True
                and edge.get("transfer_path_class") == "same_station_unclassified"
            ):
                seen.add(following)
                queue.append(following)
    return tuple(found)


class TokyoRouteEngine:
    """Adapter from the shared route contract to the existing ODPT engine."""

    def __init__(
        self,
        app: Any,
        *,
        dependencies: TokyoRouteDependencies | None = None,
    ) -> None:
        self.app = app
        self.dependencies = dependencies or TokyoRouteDependencies()
        self._scope_graphs: dict[tuple[frozenset[str], bool], tuple[Any, Any]] = {}

    def _graph_for_scope(
        self,
        scope: frozenset[str],
        *,
        include_estimated_transfers: bool = False,
    ):
        graph = self.app.state.G
        if scope == LEGACY_DEFAULT_SCOPE and not getattr(
            self.app.state.TM, "tokyo_metro_feed_version", None
        ):
            return graph, self.app.state.SI
        cache_key = (scope, include_estimated_transfers)
        cached = self._scope_graphs.get(cache_key)
        if cached is not None:
            return cached

        physical = {
            node: physical_transports(graph, node)
            for node in graph.nodes
            if isinstance(node, tuple) and node and node[0] == "phys"
        }

        def include_node(node):
            if not isinstance(node, tuple) or not node:
                return False
            if node[0] == "phys":
                return bool(physical.get(node, frozenset()) & scope)
            if node[0] == "line":
                return transport_for_line_node(node, graph.nodes[node]) in scope
            return False

        def include_edge(source, target):
            if include_estimated_transfers:
                return True
            edge = graph.get_edge_data(source, target) or {}
            return edge.get("transfer_time_estimated") is not True

        # Filter before the exact search. Removing estimated candidates after
        # enumeration could lose the correct top five ordinary candidates.
        scoped = nx.subgraph_view(
            graph,
            filter_node=include_node,
            filter_edge=include_edge,
        )
        spatial = SpatialIndex(scoped)
        cached = (scoped, spatial)
        self._scope_graphs[cache_key] = cached
        return cached

    def search(self, request: RouteSearchRequest) -> RouteSearchResult:
        payload = self.search_legacy(
            alat=request.origin.lat,
            alon=request.origin.lon,
            blat=request.destination.lat,
            blon=request.destination.lon,
            pref=request.preference.api_value,
            bus_only=request.bus_only,
            transport_scope=request.transport_scope,
            include_estimated_transfers=request.accept_experimental_transfer_model,
            start_time=request.departure_at.strftime("%H:%M"),
            date_str=request.departure_at.date().isoformat(),
            limit=request.limit,
        )

        candidates = [
            RouteCandidate.from_mapping(candidate)
            for candidate in payload.get("candidates", [])
        ]
        extra = {
            key: value
            for key, value in payload.items()
            if key not in ("candidates", "meta")
        }
        return RouteSearchResult(
            candidates=candidates,
            meta=dict(payload.get("meta", {})),
            extra=extra,
        )

    def search_legacy(
        self,
        *,
        alat: float,
        alon: float,
        blat: float,
        blon: float,
        pref: str,
        bus_only: bool = False,
        transport_scope: frozenset[str] | None = None,
        include_estimated_transfers: bool = False,
        start_time: str = "10:00",
        date_str: str | None = None,
        limit: int = 5,
    ) -> dict[str, Any]:
        """Run Tokyo search and preserve its Flutter-compatible dictionary."""

        deps = self.dependencies
        scope = normalize_transport_scope(transport_scope, bus_only=bus_only)
        use_realtime = _should_use_realtime(
            date_str=date_str,
            start_time=start_time,
            now=deps.now(),
        )
        print(f"[MEM] enter TokyoRouteEngine.search rss={deps.rss_mb():.1f}MB")
        print(
            "[USER_DEBUG] TokyoRouteEngine.search: "
            f"pref={pref}, bus_only={bus_only}, transport_scope={sorted(scope)}, "
            f"include_estimated_transfers={include_estimated_transfers}, "
            f"start_time={start_time}, date_str={date_str}, "
            f"use_realtime={use_realtime}",
            flush=True,
        )

        g, spatial_index = self._graph_for_scope(
            scope,
            include_estimated_transfers=include_estimated_transfers,
        )
        source_timetable = self.app.state.TM
        walk_radius = self.app.state.WALK_RAD

        timetable_graph = g
        destination_label = "目的地"
        destination_walk_radius = MAX_WALK_SEG_M
        network = loaded_network(g)
        walk_meta = {}
        if network is not None:
            access, origin_status = coordinate_routes(network, g, (alat, alon), MAX_WALK_SEG_M)
            egress, destination_status = coordinate_routes(
                network, g, (blat, blon), MAX_WALK_SEG_M, reverse=True
            )
            g, origin_node, virtual_destination = endpoint_graph(
                g, (alat, alon), (blat, blon), access, egress
            )
            walk_meta = {"walking_network": {
                **network["source"], "schema": network["schema"], "bounds": network["bounds"],
                "origin": origin_status, "destination": destination_status,
            }}
            destination_reachable = bool(egress)
            destination_node = None
            virtual_connections = None
            active_start_time = start_time
            initial_nodes = (origin_node,)
            initial_walk_minutes = 0
            primary_graph_reachable = bool(access and egress) and nx.has_path(
                g, origin_node, virtual_destination
            )
        else:
            origin_node, origin_distance = deps.nearest_phys(
                g,
                alat,
                alon,
                station_only=False,
                spatial_index=spatial_index,
            )
            destination_node, destination_distance = deps.nearest_phys(
                g,
                blat,
                blon,
                station_only=True,
                spatial_index=spatial_index,
            )
            if not destination_node or destination_distance > 500:
                destination_node, _ = deps.nearest_phys(
                    g,
                    blat,
                    blon,
                    station_only=False,
                    spatial_index=spatial_index,
                )

            if not origin_node or not destination_node:
                return {
                    "error": "Nearby stations or busstops not found",
                    "candidates": [],
                    "meta": {},
                }

            initial_walk_minutes = 0
            if origin_distance and origin_distance > 0:
                initial_walk_minutes = max(1, walking_minutes(origin_distance))

            initial_nodes = _origin_station_access_nodes(g, origin_node)
            active_start_time = start_time
            if initial_walk_minutes > 0:
                active_start_time = deps.min_to_time_str(
                    deps.time_str_to_min(start_time) + initial_walk_minutes
                )

            virtual_destination, virtual_connections = deps.get_virtual_connections(
                g,
                blat,
                blon,
                name=destination_label,
                walk_radius=destination_walk_radius,
                spatial_index=spatial_index,
            )
            destination_reachable = bool(virtual_connections)
            primary_graph_reachable = _static_path_is_possible(
                g, origin_node, (item[0] for item in virtual_connections)
            )

        day_type = deps.determine_day_type(date_str)
        rail_day = day_type
        if TOEI_SUBWAY in scope and (
            getattr(source_timetable, "train_patterns_weekday", None)
            or getattr(source_timetable, "train_patterns_weekend", None)
        ):
            # Keep the bus day and its service IDs separate from Toei rail.
            try:
                rail_day = determine_toei_rail_day(day_type.service_date)
            except TrainRealtimeError as error:
                raise RouteEngineUnavailableError(error.message) from error
            day_type.toei_rail_day = rail_day
        timetable = scoped_timetable_manager(
            source_timetable,
            timetable_graph,
            scope,
            rail_day,
        )

        connection_count = len(egress) if network is not None else len(virtual_connections)
        print(
            "[ROUTE_DEBUG] Tokyo destination setup: "
            f"pref={pref} origin_node={origin_node} "
            f"selected_destination_node={destination_node} "
            f"graph_walk_radius={walk_radius} "
            f"destination_walk_radius={destination_walk_radius} "
            f"virtual_destination={virtual_destination} "
            f"virtual_connections={connection_count} "
            f"destination_reachable={destination_reachable}",
            flush=True,
        )

        results: list[dict[str, Any]] = []
        if destination_reachable and primary_graph_reachable:
            print(
                "[ROUTE_DEBUG] Tokyo primary search start: "
                f"pref={pref} target=virtual_destination "
                f"connections={connection_count}",
                flush=True,
            )
            results = deps.search_best_routes_once(
                g,
                timetable,
                origin_node,
                mode=pref,
                start_time=active_start_time,
                target_date_str=date_str,
                limit=limit,
                target_node=virtual_destination,
                day_type=day_type,
                virtual_dest_connections=virtual_connections,
                target_coords=[blat, blon],
                use_realtime=use_realtime,
                bus_only=False,
                initial_nodes=initial_nodes,
                journey_start_time=start_time,
            )
            print(
                "[ROUTE_DEBUG] Tokyo primary search done: "
                f"pref={pref} candidates={len(results)}",
                flush=True,
            )

        fallback_graph_reachable = network is None and _static_path_is_possible(
            g, origin_node, (destination_node,)
        )
        if not results and fallback_graph_reachable:
            print(
                "[ROUTE_DEBUG] Tokyo fallback search start: "
                f"pref={pref} target={destination_node}",
                flush=True,
            )
            results = deps.search_best_routes_once(
                g,
                timetable,
                origin_node,
                mode=pref,
                start_time=active_start_time,
                target_date_str=date_str,
                limit=limit,
                target_node=destination_node,
                day_type=day_type,
                virtual_dest_connections=None,
                target_coords=None,
                use_realtime=use_realtime,
                bus_only=False,
                initial_nodes=initial_nodes,
                journey_start_time=start_time,
            )
            print(
                "[ROUTE_DEBUG] Tokyo fallback search done: "
                f"pref={pref} candidates={len(results)}",
                flush=True,
            )
        elif not results and not primary_graph_reachable and not fallback_graph_reachable:
            print(
                "[ROUTE_DEBUG] Tokyo exact search skipped: "
                "timetable-free scoped graph has no directed path",
                flush=True,
            )

        for candidate in results:
            uses_estimated_transfer = _candidate_uses_estimated_transfer(candidate)
            if uses_estimated_transfer and not include_estimated_transfers:
                raise RouteContractError(
                    "ordinary Tokyo search returned an estimated transfer"
                )
            candidate["contains_estimated_transfer"] = uses_estimated_transfer
            if initial_walk_minutes > 0:
                origin_name = g.nodes[origin_node]["name"]
                origin_name_en = g.nodes[origin_node].get("name_en")
                if candidate["steps"] and candidate["steps"][0]["kind"] == "walk":
                    first = candidate["steps"][0]
                    first["from_"] = "現在地"
                    first["from_en"] = "Current location"
                    first["departure_time"] = start_time
                    first["minutes"] += int(initial_walk_minutes)
                    first["meters"] += int(origin_distance)
                    first["edges"] = first.get("edges", 0) + 1
                    candidate["points"].insert(0, [alat, alon])
                    candidate["total_time"] += initial_walk_minutes
                    candidate["walking_distance_meters"] += int(origin_distance)
                else:
                    candidate["steps"].insert(
                        0,
                        WalkStep("徒歩", "現在地", origin_name, int(initial_walk_minutes),
                            int(origin_distance), extra={"edges": 0, "from_en": "Current location",
                                "to_en": origin_name_en, "departure_time": start_time,
                                "arrival_time": active_start_time}).to_mapping(),
                    )
                    candidate["points"].insert(0, [alat, alon])
                    candidate["total_time"] += initial_walk_minutes
                    candidate["walking_distance_meters"] += int(origin_distance)
                    candidate["walking_segment_count"] += 1

            # The coordinate-to-first-stop approach is also a walking leg,
            # separate from the transit graph's path.
            if initial_walk_minutes > 0 and "route_geometry" in candidate:
                geometry = candidate["route_geometry"]
                if not isinstance(geometry, list) or len(candidate["points"]) < 2:
                    raise RouteContractError(
                        "Tokyo route geometry has no origin walking endpoint"
                    )
                approach = {
                    "kind": "walk",
                    "points": [[alat, alon], candidate["points"][1]],
                }
                if station_identity_trial_enabled():
                    selected_origin = candidate["path"][0]
                    if selected_origin not in g:
                        raise RouteContractError("Selected origin node is absent")
                    data = g.nodes[selected_origin]
                    if list(candidate["points"][1]) != [float(data["lat"]), float(data["lon"])]:
                        raise RouteContractError("Selected origin geometry identity mismatch")
                    approach.update(station_display_fields(selected_origin, "end"))
                geometry.insert(0, approach)

            _require_official_english_candidate(candidate)
            candidate["official_english_names"] = True
            candidate["origin_coords"] = [alat, alon]
            candidate["destination_coords"] = [blat, blon]
            candidate.pop("path", None)
            deps.assign_candidate_step_ids(candidate)

            # The legacy graph may retain sub-meter floats on walk edges. The
            # adapter owns conversion to the integer Flutter contract.
            walk_steps = [
                step for step in candidate["steps"] if step.get("kind") == "walk"
            ]
            for step in walk_steps:
                step["meters"] = int(round(step.get("meters", 0)))
            candidate.update(walking_metrics(candidate["steps"]))

        fallback_distance_m = None
        fallback_node_name = None
        fallback_node_name_en = None
        if destination_node is not None and destination_node in g:
            fallback_node_name = g.nodes[destination_node].get("name")
            fallback_node_name_en = g.nodes[destination_node].get("name_en")
            fallback_lat = g.nodes[destination_node].get("lat")
            fallback_lon = g.nodes[destination_node].get("lon")
            if fallback_lat is not None and fallback_lon is not None:
                fallback_distance_m = deps.haversine(
                    blat,
                    blon,
                    fallback_lat,
                    fallback_lon,
                )

        gc.collect()
        print(f"[MEM] leave TokyoRouteEngine.search rss={deps.rss_mb():.1f}MB")
        search_meta = {}
        if isinstance(results, TokyoSearchCandidates) and results.search_limit_error is not None:
            error = results.search_limit_error
            search_meta = {
                "truncated": True,
                "termination_reason": error.reason,
                "search_diagnostics": dict(error.diagnostics),
            }
        return {
            "candidates": results,
            "meta": {
                "destination_reachable": destination_reachable,
                "destination_label": destination_label,
                "fallback_node_name": fallback_node_name,
                "fallback_node_name_en": fallback_node_name_en,
                "fallback_distance_m": fallback_distance_m,
                "walk_limit_m": MAX_WALK_SEG_M,
                "realtime_applied": (use_realtime and bool(scope - {TOEI_BUS}))
                    if g.graph.get("toei_bus_topology_schema") == "toei-gtfs-topology/v2" else use_realtime,
                **({"bus_realtime_applied": False,
                    "rail_realtime_applied": use_realtime and bool(scope - {TOEI_BUS})}
                   if g.graph.get("toei_bus_topology_schema") == "toei-gtfs-topology/v2" else {}),
                "bus_only": bus_only,
                "transport_scope": sorted(scope),
                "estimated_transfers_enabled": include_estimated_transfers,
                **(
                    {
                        "tokyo_metro_feed_version": timetable.tokyo_metro_feed_version,
                        "tokyo_metro_feed_start_date": timetable.tokyo_metro_feed_start_date,
                        "tokyo_metro_feed_end_date": timetable.tokyo_metro_feed_end_date,
                        "tokyo_metro_data_obtained_at": timetable.tokyo_metro_data_obtained_at,
                    }
                    if TOKYO_METRO in scope
                    and getattr(timetable, "tokyo_metro_feed_version", None)
                    else {}
                ),
                **walk_meta,
                **search_meta,
            },
        }
