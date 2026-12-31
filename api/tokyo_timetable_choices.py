"""Query-local Tokyo timetable choices with a concrete vehicle run.

Waiting is represented by choosing any departure after the ready time.  Once
boarded, a state can only move to the next occurrence on that same run.  The
old small timetable doubles used by graph-only tests retain an opaque fallback;
they do not supply enough data to claim the concrete-run contract.
"""

from __future__ import annotations

import bisect
import copy
import datetime
import re
from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Any

from gtfs_loader import TOEI_GTFS_SCHEMA_VERSION


_BUS_POLE_STOP_PATTERN = re.compile(r"\.(\d{1,5})\.(\d{1,2})(?:\.|$)")


@dataclass(frozen=True, slots=True)
class RideState:
    provider: str
    service_key: str
    run_id: str
    line_id: Any
    sequence: int
    board_sequence: int
    departure_minute: float
    trip_id: str | None = None
    train_number: str | None = None
    route_id: str | None = None
    service_id: str | None = None

    @property
    def future_key(self):
        # Only a state that has travelled on its run may alight. A fresh
        # boarding cannot reproduce a continuing state's transfer choices,
        # even when both reach the same run and stop at the same clock.
        moved = self.sequence != self.board_sequence
        return (self.provider, self.service_key, self.run_id,
                self.line_id, self.sequence, moved)


@dataclass(frozen=True, slots=True)
class _Stop:
    stop_id: str
    sequence: int
    arrival: float
    departure: float


@dataclass(frozen=True, slots=True)
class _Run:
    provider: str
    run_id: str
    stops: tuple[_Stop, ...]
    train_number: str | None = None
    trip_id: str | None = None
    route_id: str | None = None
    service_id: str | None = None
    source_run_key: str | None = None


def _railway_id(station_id):
    if not isinstance(station_id, str) or not station_id.startswith("odpt.Station:"):
        return None
    return "odpt.Railway:" + station_id.split(":", 1)[1].rsplit(".", 1)[0]


def _normalize_route(value):
    table = str.maketrans("０１２３４５６７８９　（）", "0123456789 ()")
    return str(value).translate(table).replace(" ", "")


def _scheduled_clock(value):
    # ODPT and GTFS source clocks are integral service-day minutes.  Preserve
    # that wire type in pinned identity metadata after internal float math.
    return int(value) if float(value).is_integer() else value


def _calendar_matches(calendar, day_type):
    if not calendar:
        return True  # Legacy saved tables do not retain this source field.
    day = str(day_type)
    if "Weekday" in calendar:
        return day == "weekday"
    saturday, holiday = "Saturday" in calendar, "Holiday" in calendar
    if day == "weekday" and (saturday or holiday):
        return False
    if day == "saturday":
        return saturday
    if day == "holiday":
        return holiday
    return True  # Historical callers used a generic 'weekend' string.


def _freeze_manager(manager, use_realtime, delays_snapshot):
    """Copy mutable inputs, leaving static large departure arrays shared.

    Static graph/feed data is installed as a complete version outside a query.
    Realtime containers can be updated during a query, so none of those remain
    shared with the live manager.  A fresh cache avoids modifying its caches.
    """
    frozen = copy.copy(manager)
    for attribute in (
        "realtime_delays", "bus_realtime_delays", "latest_bus_positions",
        "train_status_text", "train_service_suspended", "latest_train_info",
        "latest_gtfsrt_vehicles",
    ):
        if hasattr(manager, attribute):
            setattr(frozen, attribute, copy.deepcopy(getattr(manager, attribute)))
    if hasattr(manager, "realtime_delays"):
        frozen.realtime_delays = dict(
            delays_snapshot if use_realtime and delays_snapshot is not None
            else (getattr(manager, "realtime_delays", {}) if use_realtime else {})
        )
    if not use_realtime:
        for attribute in ("bus_realtime_delays", "train_status_text"):
            if hasattr(frozen, attribute):
                setattr(frozen, attribute, {})
        if hasattr(frozen, "train_service_suspended"):
            frozen.train_service_suspended = set()
    if hasattr(manager, "_service_departures_cache"):
        frozen._service_departures_cache = {}
    return frozen


class TimetableChoices:
    """Enumerate feasible boarding choices and same-run continuations.

    ``ready_minute`` already includes rail boarding preparation.  All clocks
    are service-day minutes (including values greater than 1440), and every
    option is checked against the original query's common ``deadline``.
    """

    def __init__(self, graph, manager, day_type="weekday", use_realtime=True,
                 delays_snapshot=None, deadline=float("inf"),
                 bus_repository=None, rail_boarding_minutes=2,
                 search_mode=None, earliest_ready_minute=None):
        self.graph = graph
        self.day_type = day_type
        self.use_realtime = use_realtime
        self.deadline = deadline
        self.rail_boarding_minutes = rail_boarding_minutes
        self.repository = bus_repository
        self._direct_bus_gtfs = (
            getattr(bus_repository, "schema_version", None) == TOEI_GTFS_SCHEMA_VERSION
        )
        if self._direct_bus_gtfs:
            if getattr(bus_repository, "feed_id", None) != "toei_bus":
                raise RuntimeError("GTFS v3 timetable choices require the Toei feed")
            if getattr(manager, "bus_realtime_delays", {}):
                raise RuntimeError("GTFS v3 does not accept legacy route-average bus delays")
            if graph.graph.get("toei_bus_topology_schema") != "toei-gtfs-topology/v2":
                raise RuntimeError("GTFS v3 timetable choices require the explicit native graph contract")
        self.manager = _freeze_manager(manager, use_realtime, delays_snapshot)
        date = getattr(day_type, "service_date", None)
        self.service_key = date.isoformat() if date is not None else str(day_type)
        self.active_services = (
            frozenset(day_type.active_service_ids)
            if getattr(day_type, "has_gtfs_calendar", False) else None
        )
        if self._direct_bus_gtfs and self.active_services is not None:
            if (type(date) is not datetime.date
                    or self.active_services != bus_repository.get_active_service_ids(date)):
                raise RuntimeError("GTFS v3 service date and active service IDs disagree")
        self._runs = {}
        self._positions = {}
        self._rail_departures = defaultdict(list)
        self._rail_clocks = {}
        self._rail_delays = {}
        self._rail_segments = {}
        self._rail_built = False
        self._bus_departures = {}
        self._bus_run_cache = {}
        self._line_route_cache = {}
        self._bus_pattern_terminals = {}
        self._bus_pole_stop_ids = {}
        self._bus_boarding_compatibility = {}
        self._bus_option_streams = {}
        self._concrete_board_options = {}
        self.search_mode = search_mode
        self.earliest_ready_minute = earliest_ready_minute
        self._delays = dict(getattr(self.manager, "realtime_delays", {}))
        self._has_rail_data = hasattr(self.manager, "train_patterns_weekday")
        self._has_bus_data = hasattr(self.manager, "bus_departures_weekday")
        # Opaque custom timetable objects do not establish arbitrary waiting
        # choices; the search must compare their times conservatively.
        self.can_wait_offboard = (
            self._has_rail_data and self._has_bus_data
            and self.repository is not None
            and bool(getattr(self.repository, "trips", {}))
        )

    def _save_run(self, run):
        self._runs[(run.provider, run.run_id)] = run
        self._positions[(run.provider, run.run_id)] = {
            stop.sequence: index for index, stop in enumerate(run.stops)
        }

    def _rail_delay(self, station, train_number):
        if not self.use_realtime:
            return 0.0
        delay = float(self._delays.get(train_number, 0.0)) / 60.0
        if delay == 0 and "遅延" in getattr(self.manager, "train_status_text", {}).get(
            _railway_id(station), ""
        ):
            delay = 10.0
        return delay

    def _rail_suspended(self, station):
        return self.use_realtime and _railway_id(station) in getattr(
            self.manager, "train_service_suspended", set()
        )

    def _build_rail(self):
        if self._rail_built:
            return
        self._rail_built = True
        rail_day = getattr(self.day_type, "toei_rail_day", self.day_type)
        target = getattr(
            self.manager,
            "train_patterns_weekday" if rail_day == "weekday"
            else "train_patterns_weekend", {},
        )
        groups = defaultdict(list)
        seen = set()
        for station, records in target.items():
            for record in records:
                if not _calendar_matches(record.get("calendar"), rail_day):
                    continue
                number = str(record.get("train_num") or "")
                explicit = record.get("run_key") or record.get("run_id")
                # Saved Tokyo data has one entry for each calendar/railway/num.
                # New loads retain the source run key and stop sequence, which
                # also distinguish repeated numbers in independently supplied
                # runs.  Calendar and railway are included in legacy keys.
                run_key = str(explicit or (
                    f"legacy:{rail_day}:{_railway_id(station)}:{number}"
                ))
                sequence = record.get("stop_sequence")
                identity = (run_key, station, record.get("next_sta"),
                            record.get("dep"), record.get("arr"), sequence)
                if identity in seen:
                    continue
                seen.add(identity)
                dep, arr = float(record["dep"]), float(record["arr"])
                following = record.get("next_sta")
                if following is None or arr < dep:
                    continue
                groups[(run_key, number)].append((station, following, dep, arr, sequence))

        for (run_key, number), edges in groups.items():
            explicit_order = all(edge[4] is not None for edge in edges)
            edges.sort(key=(lambda e: (e[4], e[2], e[0], e[1])) if explicit_order
                       else (lambda e: (e[2], e[3], e[0], e[1])))
            chains = []
            for edge in edges:
                current, following, dep, arr, sequence = edge
                compatible = [
                    chain for chain in chains
                    if chain[-1][1] == current and chain[-1][3] <= dep
                    and (not explicit_order or chain[-1][4] + 1 == sequence)
                ]
                # Ambiguous unannotated data is split, never guessed into a
                # continuation.  A split remains boardable at its own origin.
                if len(compatible) == 1:
                    compatible[0].append(edge)
                else:
                    chains.append([edge])
            for chain_index, chain in enumerate(chains):
                concrete_key = f"{self.service_key}|{run_key}|part:{chain_index}"
                first = chain[0]
                first_sequence = int(first[4]) if explicit_order else 0
                stops = [_Stop(first[0], first_sequence, first[2], first[2])]
                for index, edge in enumerate(chain):
                    sequence = int(edge[4]) + 1 if explicit_order else index + 1
                    departure = chain[index + 1][2] if index + 1 < len(chain) else edge[3]
                    stops.append(_Stop(edge[1], sequence, edge[3], departure))
                run = _Run("rail", concrete_key, tuple(stops), train_number=number,
                           source_run_key=run_key)
                self._save_run(run)
                delay = self._rail_delay(stops[0].stop_id, number)
                self._rail_delays[concrete_key] = delay
                self._rail_segments[concrete_key] = tuple({
                    "origin_id": edge[0], "next_sta": edge[1],
                    "dep": _scheduled_clock(edge[2]), "arr": _scheduled_clock(edge[3]),
                    "train_num": number,
                    "run_key": run_key,
                    "stop_sequence": stops[index].sequence,
                    "actual_dep": edge[2] + delay, "actual_arr": edge[3] + delay,
                } for index, edge in enumerate(chain))
                for index, stop in enumerate(run.stops[:-1]):
                    actual = stop.departure + delay
                    self._rail_departures[stop.stop_id].append((actual, concrete_key, stop.sequence))
        for station, entries in self._rail_departures.items():
            entries.sort()
            self._rail_clocks[station] = tuple(entry[0] for entry in entries)

    def _line_id(self, node):
        return node[2] if len(node) > 2 else self.graph.nodes[node].get("line")

    def _rail_options(self, u, v, ready):
        station = v[1]
        if self._rail_suspended(station):
            return ()
        self._build_rail()
        entries = self._rail_departures.get(station, ())
        start = bisect.bisect_left(self._rail_clocks.get(station, ()), ready)
        out = []
        for departure, run_id, sequence in entries[start:]:
            if departure > self.deadline:
                break
            run = self._runs[("rail", run_id)]
            index = self._positions[("rail", run_id)][sequence]
            next_station = run.stops[index + 1].stop_id
            next_node = ("line", next_station, self._line_id(v))
            if not self.graph.has_edge(v, next_node):
                continue
            edge = self.graph[v][next_node]
            if edge.get("etype") != "ride" or edge.get("mode", "rail") != "rail":
                continue
            state = RideState("rail", self.service_key, run_id, self._line_id(v),
                              sequence, sequence, departure, train_number=run.train_number)
            out.append((departure, state))
        return tuple(out)

    def _stop_id(self, pole):
        if self._direct_bus_gtfs:
            # New physical IDs are qualified graph identities; a source ID
            # comes only from the graph's typed attributes, never string parsing.
            if not isinstance(pole, str):
                return None
            attrs = self.graph.nodes.get(("phys", pole))
            if attrs is None:
                return None
            if attrs.get("transport_services") != frozenset(("toei_bus",)):
                return None
            stop = attrs.get("gtfs_stop_id")
            if (attrs.get("gtfs_feed_id") != "toei_bus" or type(stop) is not str
                    or stop not in self.repository.stops
                    or self.repository.stops[stop].get("location_type") != 0
                    or pole != "gtfs:toei_bus:stop:" + stop):
                raise RuntimeError(f"Invalid GTFS v3 physical bus identity: {pole!r}")
            return stop
        if not isinstance(pole, str):
            return None
        if "BusstopPole" in pole:
            if pole not in self._bus_pole_stop_ids:
                match = _BUS_POLE_STOP_PATTERN.search(pole)
                self._bus_pole_stop_ids[pole] = (
                    f"{int(match[1]):04d}-{int(match[2]):02d}" if match else None
                )
            return self._bus_pole_stop_ids[pole]
        return pole if pole in getattr(self.repository, "stops", {}) else None

    def _bus_pattern_terminal_stop_id(self, line_node):
        line_id = str(self._line_id(line_node))
        if not line_id.startswith("buspat:"):
            return None
        exact = self.graph.nodes.get(line_node, {}).get("gtfs_stop_position")
        if exact is not None:
            stops = self.manager.gtfs_bus_patterns[line_id]
            if stops[exact] != self._stop_id(line_node[1]):
                raise RuntimeError(f"GTFS pattern occurrence disagrees with the graph: {line_node!r}")
            return stops[-1]
        cached = self._bus_pattern_terminals.get(line_id)
        if cached is not None:
            terminal_stop_id, pattern_nodes = cached
            if line_node not in pattern_nodes:
                raise RuntimeError(
                    f"bus boarding node is absent from its ordered pattern: "
                    f"line_id={line_id!r} node={line_node!r}"
                )
            return terminal_stop_id

        def ride_successors(current):
            successors = []
            for neighbor in self.graph.successors(current):
                edge = self.graph.get_edge_data(current, neighbor) or {}
                if edge.get("etype") != "ride" or edge.get("mode") != "bus":
                    continue
                if (
                    isinstance(neighbor, tuple)
                    and len(neighbor) >= 3
                    and neighbor[0] == "line"
                    and str(self._line_id(neighbor)) == line_id
                ):
                    successors.append(neighbor)

            if len(successors) > 1:
                raise RuntimeError(
                    f"bus route pattern branches unexpectedly: "
                    f"line_id={line_id!r} node={current!r} successors={successors!r}"
                )
            return successors

        pattern_id = line_id.removeprefix("buspat:")
        ordered_stops = getattr(self.manager, "pattern_stops_map", {}).get(pattern_id)
        if ordered_stops is not None:
            if not isinstance(ordered_stops, (list, tuple)) or len(ordered_stops) < 2:
                raise RuntimeError(
                    f"bus route pattern has invalid ordered stops: line_id={line_id!r}"
                )
            # A circular ODPT pattern repeats its terminal pole as the last
            # occurrence. Graph construction merges those occurrences into
            # one line node, so its outgoing edge cannot identify the terminal.
            terminal_stop_id = self._stop_id(ordered_stops[-1])
            if terminal_stop_id is None:
                raise RuntimeError(
                    f"bus route-pattern terminal has no GTFS stop identity: "
                    f"line_id={line_id!r} pole={ordered_stops[-1]!r}"
                )
            expected = {("line", pole, self._line_id(line_node)): set()
                        for pole in ordered_stops}
            for left, right in zip(ordered_stops, ordered_stops[1:]):
                expected[("line", left, self._line_id(line_node))].add(
                    ("line", right, self._line_id(line_node)))
            if line_node not in expected:
                raise RuntimeError(
                    f"bus boarding node is absent from its ordered pattern: "
                    f"line_id={line_id!r} node={line_node!r}"
                )
            for node in expected:
                if node not in self.graph:
                    raise RuntimeError(
                        f"bus ordered pattern stop is absent from the graph: "
                        f"line_id={line_id!r} node={node!r}"
                    )
            for node, following in expected.items():
                if set(ride_successors(node)) != following:
                    raise RuntimeError(
                        f"bus ride graph disagrees with its ordered pattern: "
                        f"line_id={line_id!r} node={node!r}"
                    )
            # Graph and ordered static data are fixed for this query. Cache
            # only a fully checked pattern, retaining its node membership for
            # every later boarding call on the same exact pattern identity.
            self._bus_pattern_terminals[line_id] = terminal_stop_id, frozenset(expected)
            return terminal_stop_id

        # Old acyclic graph fixtures do not retain ODPT ordered occurrences.
        # Their unique graph terminal remains exact; a cycle has no unique
        # terminal and must supply the authoritative ordered pattern instead.
        current = line_node
        visited = set()
        while True:
            if current in visited:
                raise RuntimeError(
                    f"bus route pattern contains a ride cycle without ordered stops: "
                    f"line_id={line_id!r}"
                )
            visited.add(current)
            successors = ride_successors(current)
            if not successors:
                terminal_stop_id = self._stop_id(current[1])
                if terminal_stop_id is None:
                    raise RuntimeError(
                        f"bus route-pattern terminal has no GTFS stop identity: "
                        f"line_id={line_id!r} node={current!r}"
                    )
                return terminal_stop_id

            current = successors[0]

    def _bus_route(self, node):
        line_id = self._line_id(node)
        if line_id in self._line_route_cache:
            return self._line_route_cache[line_id]
        attrs = self.graph.nodes[node]
        if self._direct_bus_gtfs:
            route = attrs.get("gtfs_route_id")
            if (attrs.get("transport_service") != "toei_bus"
                    or attrs.get("gtfs_feed_id") != "toei_bus"
                    or type(route) is not str or route not in self.repository.routes
                    or attrs.get("route_id") != "gtfs:toei_bus:route:" + route):
                raise RuntimeError(f"Invalid GTFS v3 bus route identity: {node!r}")
            self._line_route_cache[line_id] = route
            return route
        if "gtfs_route_id" in attrs:
            route = attrs["gtfs_route_id"]
            if route not in self.repository.routes:
                raise RuntimeError(f"GTFS route identity does not resolve: {route!r}")
            self._line_route_cache[line_id] = route
            return route
        raw = attrs.get("route_id")
        route = raw if raw in getattr(self.repository, "routes", {}) else None
        if route is None:
            display = self.graph.nodes[node].get("disp") or ""
            if display:
                route = getattr(self.repository, "route_name_to_id", {}).get(
                    _normalize_route(display.split()[0])
                )
        self._line_route_cache[line_id] = route
        return route

    def _bus_delay(self, node):
        if self._direct_bus_gtfs:
            # VehiclePositions are identity/progress observations, not
            # TripUpdates. Train realtime remains independently supported.
            return 0.0
        route = self.graph.nodes[node].get("route_id")
        return float(getattr(self.manager, "bus_realtime_delays", {}).get(route, 0.0)) \
            if self.use_realtime else 0.0

    def _bus_run(self, trip_id):
        if trip_id in self._bus_run_cache:
            return self._bus_run_cache[trip_id]
        trip = self.repository.trips.get(trip_id)
        times = self.repository.stop_times.get(trip_id, {})
        if not trip or not times:
            self._bus_run_cache[trip_id] = None
            return None
        stops = tuple(_Stop(stop_id, int(sequence), float(arrival), float(departure))
                      for sequence, (stop_id, arrival, departure) in sorted(times.items()))
        if any(stop.arrival > stop.departure for stop in stops) or any(
            right.arrival < left.departure for left, right in zip(stops, stops[1:])
        ):
            self._bus_run_cache[trip_id] = None
            return None
        run_id = f"{getattr(self.repository, 'feed_id', 'toei-bus')}|{self.service_key}|{trip_id}"
        run = _Run("bus", run_id, stops, trip_id=trip_id,
                   route_id=trip.get("route_id"), service_id=trip.get("service_id"))
        self._save_run(run)
        self._bus_run_cache[trip_id] = run
        return run

    def _compatible_bus_boarding(self, u, v, trip_id, sequence,
                                 required_terminal_stop_id):
        """Return the fixed concrete run when this exact boarding is legal.

        Graph, repository, service day and boarding metadata are immutable for
        one ``TimetableChoices`` query.  Readiness and a frozen realtime delay
        only select the departure window; they cannot change whether a trip
        occurrence belongs to the requested pattern.  Cache both accepted and
        rejected occurrences, but never cache an exception from malformed
        source data.
        """
        key = (u, v, trip_id, sequence)
        if key in self._bus_boarding_compatibility:
            return self._bus_boarding_compatibility[key]

        occurrence = self.graph.nodes[v].get("gtfs_stop_position")
        trip = self.repository.trips.get(trip_id)
        run = None
        if (
            trip
            and (occurrence is None or self.manager.gtfs_bus_trip_patterns[trip_id] == self._line_id(v))
            and (
                self.active_services is None
                or trip.get("service_id") in self.active_services
            )
        ):
            candidate = self._bus_run(trip_id)
            if candidate is not None and (
                required_terminal_stop_id is None
                or candidate.stops[-1].stop_id == required_terminal_stop_id
            ):
                position = self._positions[("bus", candidate.run_id)].get(sequence)
                if position is not None and position + 1 < len(candidate.stops) and (
                    occurrence is None or position == occurrence
                ):
                    pickup, _ = self.repository.get_stop_time_boarding(
                        trip_id, sequence
                    )
                    if pickup in (2, 3):
                        raise ValueError(
                            "Tokyo conditional pickup is unsupported: "
                            f"trip={trip_id} sequence={sequence} "
                            f"pickup_type={pickup}"
                        )
                    if pickup != 1:
                        following = candidate.stops[position + 1].stop_id
                        if any(
                            edge.get("etype") == "ride"
                            and edge.get("mode", "bus") == "bus"
                            and self._stop_id(node[1]) == following
                            for node, edge in self.graph[v].items()
                        ):
                            run = candidate

        self._bus_boarding_compatibility[key] = run
        return run

    def _build_bus_option_stream(self, u, v):
        """Build the ordered legal occurrences for one boarding edge.

        Service day, graph, timetable and the realtime-delay snapshot are
        immutable for a ``TimetableChoices`` instance.  Build this stream once
        rather than rescanning inactive and pattern-incompatible trips for
        every distinct ready minute.  Publish only a completely validated
        stream so malformed source data remains fail-fast and is not cached.
        """
        route = self._bus_route(v)
        stop_id = self._stop_id(u[1])
        if route is None or stop_id is None:
            return (), ()
        key = (route, stop_id)
        if key not in self._bus_departures:
            source_key = (self.repository.timetable_key(route, stop_id)
                          if self._direct_bus_gtfs else f"{route}|{stop_id}")
            entries = tuple(getattr(self.repository, "timetable_index", {}).get(source_key, ()))
            self._bus_departures[key] = (entries, tuple(entry[0] for entry in entries))
        entries, clocks = self._bus_departures[key]
        required_terminal_stop_id = self._bus_pattern_terminal_stop_id(v)
        delay = self._bus_delay(v)
        start = (0 if self.earliest_ready_minute is None else
                 bisect.bisect_left(clocks, self.earliest_ready_minute - delay))
        out = []
        for scheduled, sequence, trip_id in entries[start:]:
            departure = float(scheduled) + delay
            if departure > self.deadline:
                break
            run = self._compatible_bus_boarding(
                u, v, trip_id, sequence, required_terminal_stop_id
            )
            if run is None:
                continue
            state = RideState("bus", self.service_key, run.run_id, self._line_id(v),
                              sequence, sequence, departure, trip_id=trip_id,
                              route_id=run.route_id, service_id=run.service_id)
            out.append((departure, state))
        stream = tuple(out)
        return stream, tuple(item[0] for item in stream)

    def _bus_option_stream(self, u, v):
        key = (u, v)
        if key not in self._bus_option_streams:
            self._bus_option_streams[key] = self._build_bus_option_stream(u, v)
        return self._bus_option_streams[key]

    def _bus_future_profile(self, state):
        """Return the exact searchable stop suffix and arrival vector."""
        run = self._runs.get((state.provider, state.run_id))
        if run is None:
            return None
        position = self._positions[(state.provider, state.run_id)].get(state.sequence)
        if position is None or position + 1 >= len(run.stops):
            return None
        board = run.stops[position]
        delay = state.departure_minute - board.departure
        following = run.stops[position + 1:]
        # In v3 a faster run with no legal drop-off at a later stop must
        # never dominate another run which does allow alighting there.
        suffix = tuple((stop.stop_id, self.repository.get_stop_time_boarding(
            state.trip_id, stop.sequence)[1]) for stop in following) if self._direct_bus_gtfs else tuple(
            stop.stop_id for stop in following)
        return suffix, tuple(stop.arrival + delay for stop in following)

    def _time_bus_skyline(self, options):
        """Drop only later occurrences strictly worse at every future stop.

        All compared occurrences use the same boarding edge, cost and boarding
        count.  Equal arrival at even one stop is retained so the existing
        concrete-trip tie and candidate identity cannot change.  Different
        stop suffixes, overtaking trips and short turns are never compared.
        This rule is intentionally limited to earliest-arrival search; the
        multi-candidate objectives retain every concrete occurrence.
        """
        prior = defaultdict(list)
        kept = []
        for option in options:
            profile = self._bus_future_profile(option[1])
            if profile is None:
                kept.append(option)
                continue
            stop_suffix, arrivals = profile
            if any(
                all(first < second for first, second in zip(earlier, arrivals))
                for earlier in prior[stop_suffix]
            ):
                continue
            prior[stop_suffix].append(arrivals)
            kept.append(option)
        return tuple(kept)

    def _bus_options(self, u, v, ready):
        stream, clocks = self._bus_option_stream(u, v)
        start = bisect.bisect_left(clocks, ready)
        options = stream[start:]
        if self.search_mode == "time" and len(options) > 1:
            return self._time_bus_skyline(options)
        return options

    def _fallback_options(self, u, v, ready, mode):
        # Only managers without concrete timetable data use this compatibility
        # path.  Production managers with empty schedules yield no options.
        if mode == "rail":
            departure = ready
            identity = "opaque-rail"
        else:
            route = self.graph.nodes[v].get("route_id")
            departure, identity = self.manager.get_next_bus_departure(
                u[1], route, ready, pole_name=self.graph.nodes[u].get("name"),
                day_type=self.day_type, use_realtime=self.use_realtime,
            )
            if departure is None:
                return ()
        if departure > self.deadline:
            return ()
        # Opaque runs cannot identify equivalent continuations.  Distinguish
        # boarding place and departure to prevent accidental cross-run merging.
        run_id = repr((mode, self._line_id(v), u, v, identity, departure))
        state = RideState("opaque-" + mode, self.service_key, run_id,
                          self._line_id(v), 0, 0, float(departure))
        return ((float(departure), state),)

    def _cached_concrete_board_options(self, u, v, ready_minute, evaluate):
        # Concrete runs, graph and timetable inputs are fixed for this query.
        # Exact readiness retains float boundaries and the original tuple
        # order; frozen states can be shared while ride transitions replace
        # them. Cache empty results too, but only after successful evaluation.
        # The earliest-arrival objective may use a strictly dominated-trip
        # skyline while the other objectives intentionally retain every
        # concrete occurrence.  Keep those results in separate cache slots so
        # a diagnostic caller cannot change modes and observe stale options.
        key = (u, v, ready_minute, self.search_mode)
        if key not in self._concrete_board_options:
            self._concrete_board_options[key] = evaluate(u, v, ready_minute)
        return self._concrete_board_options[key]

    def board_options(self, u, v, ready_minute):
        if ready_minute > self.deadline:
            return ()
        mode = self.graph.nodes[v].get("mode")
        if mode == "rail":
            if self._has_rail_data:
                return self._cached_concrete_board_options(u, v, ready_minute, self._rail_options)
            return self._fallback_options(u, v, ready_minute, mode)
        if mode == "bus":
            if self._direct_bus_gtfs:
                if self.active_services is None:
                    raise RuntimeError("GTFS v3 boarding requires an exact service date")
                if "gtfs_stop_position" not in self.graph.nodes[v]:
                    raise RuntimeError(f"Missing GTFS v3 pattern occurrence: {v!r}")
            if "gtfs_stop_position" in self.graph.nodes[v]:
                if self.repository is None or self._bus_route(v) is None or self._stop_id(u[1]) is None:
                    raise RuntimeError(f"Missing GTFS boarding identity: {u!r} -> {v!r}")
                return self._cached_concrete_board_options(u, v, ready_minute, self._bus_options)
            if self.repository is not None and getattr(self.repository, "trips", {}):
                # A canonical GTFS graph can use exact bus data even with a
                # small injected manager that only models train clocks.
                if self._bus_route(v) is not None and self._stop_id(u[1]) is not None:
                    return self._cached_concrete_board_options(u, v, ready_minute, self._bus_options)
                if self._has_bus_data and "BusstopPole" in str(u[1]):
                    # Production ODPT poles without an exact feed match do
                    # not acquire a fabricated run.  Synthetic non-ODPT graph
                    # fixtures retain their existing injected evaluator.
                    return ()
            return self._fallback_options(u, v, ready_minute, mode)
        return ()

    def ride_options(self, u, v, current_minute, state):
        if state is None or self._line_id(u) != state.line_id or self._line_id(v) != state.line_id:
            return ()
        edge = self.graph[u][v]
        if state.provider.startswith("opaque-"):
            if state.provider == "opaque-rail":
                arrival = self.manager.get_next_train_arrival(
                    u[1], v[1], current_minute, day_type=self.day_type,
                    delays_snapshot=self._delays, use_realtime=self.use_realtime,
                )
            else:
                meters = edge.get("meters", 0)
                arrival = current_minute + (float(meters) / 250.0 + 0.8 if meters > 0 else 2.5)
            if arrival is None or arrival < current_minute or arrival > self.deadline:
                return ()
            return ((float(arrival), replace(state, sequence=state.sequence + 1)),)
        run = self._runs.get((state.provider, state.run_id))
        if run is None:
            return ()
        position = self._positions[(state.provider, state.run_id)].get(state.sequence)
        if position is None or position + 1 >= len(run.stops):
            return ()
        current, following = run.stops[position:position + 2]
        if state.provider == "rail":
            if current.stop_id != u[1] or following.stop_id != v[1] or self._rail_suspended(u[1]):
                return ()
            delay = self._rail_delays[state.run_id]
            departure, arrival = current.departure + delay, following.arrival + delay
        else:
            if current.stop_id != self._stop_id(u[1]) or following.stop_id != self._stop_id(v[1]):
                return ()
            occurrence = self.graph.nodes[u].get("gtfs_stop_position")
            if occurrence is not None and (occurrence != position or
                    self.graph.nodes[v].get("gtfs_stop_position") != position + 1):
                return ()
            board = run.stops[self._positions[("bus", state.run_id)][state.board_sequence]]
            delay = state.departure_minute - board.departure
            departure, arrival = current.departure + delay, following.arrival + delay
        if departure < current_minute or arrival < departure or arrival > self.deadline:
            return ()
        return ((arrival, replace(state, sequence=following.sequence)),)

    def alight_allowed(self, state):
        """No arrival may consume a prohibited/conditional drop-off."""
        if not self._direct_bus_gtfs or state.provider != "bus":
            return True
        _, dropoff = self.repository.get_stop_time_boarding(state.trip_id, state.sequence)
        if dropoff in (2, 3):
            raise ValueError(f"Tokyo conditional dropoff is unsupported: trip={state.trip_id} "
                             f"sequence={state.sequence} drop_off_type={dropoff}")
        return dropoff == 0

    def metadata(self, state):
        if state is None:
            return {}
        result = {
            "provider": state.provider, "run_key": state.run_id,
            "run_id": state.run_id,
            "service_key": state.service_key, "train_number": state.train_number,
            "trip_id": state.trip_id, "route_id": state.route_id,
            "service_id": state.service_id, "board_sequence": state.board_sequence,
            "sequence": state.sequence, "actual_departure_minute": state.departure_minute,
        }
        run = self._runs.get((state.provider, state.run_id))
        if run is None:
            return result
        if run.source_run_key is not None:
            result["run_key"] = run.source_run_key
        positions = self._positions[(state.provider, state.run_id)]
        board, current = run.stops[positions[state.board_sequence]], run.stops[positions[state.sequence]]
        result["origin_stop_id"] = board.stop_id
        result["destination_stop_id"] = current.stop_id
        result["scheduled_departure_minute"] = _scheduled_clock(board.departure)
        result["scheduled_arrival_minute"] = _scheduled_clock(current.arrival)
        if state.provider == "rail":
            delay = self._rail_delays[state.run_id]
            begin, end = positions[state.board_sequence], positions[state.sequence]
            result["segment_records"] = tuple(dict(record) for record in
                self._rail_segments[state.run_id][begin:end])
        else:
            # Actual bus delay at board time is fixed for the complete run.
            delay = state.departure_minute - board.departure
        result["actual_arrival_minute"] = current.arrival + delay
        result["stops"] = tuple(stop.stop_id for stop in run.stops)
        return result

