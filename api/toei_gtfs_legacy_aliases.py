"""Explicit migration-only ODPT aliases; never inputs to native topology.

Capture once using the reviewed legacy graph AND the pinned reference feed.
Activate against a week's GTFS without discovering new aliases from labels.
A missing/ambiguous alias affects only legacy requests, not GTFS publication.
"""
from collections import defaultdict
from dataclasses import dataclass
import re

from gtfs_loader import TOEI_GTFS_SCHEMA_VERSION, _normalize_route_name
from tokyo_static_compatibility import TokyoStaticCompatibilityError


@dataclass(frozen=True)
class LegacyAliasReference:
    # ODPT ID -> (raw ID, reference parent or normalized route code)
    poles: dict[str, tuple[str, str]]
    routes: dict[str, tuple[str, str]]


@dataclass(frozen=True)
class ActiveLegacyAliases:
    poles: dict[str, str]
    routes: dict[str, str]
    destination_poles: dict[str, str]
    inactive_poles: tuple[str, ...]
    inactive_routes: tuple[str, ...]


def _check(repo):
    if (repo.feed_id != "toei_bus" or repo.schema_version != TOEI_GTFS_SCHEMA_VERSION
            or not repo.is_loaded or not repo.input_validation):
        raise TokyoStaticCompatibilityError("ODPT alias capture/activation requires validated Toei GTFS v3")


def _unique_pairs(matches):
    reverse = defaultdict(set)
    for raw, identities in matches.items():
        for identity in identities:
            reverse[identity].add(raw)
    return {next(iter(identities)): raw for raw, identities in matches.items()
            if len(identities) == 1 and len(reverse[next(iter(identities))]) == 1}


def capture_reference_aliases(graph, repo):
    """Reviewed migration bootstrap; call only with the pinned reference inputs."""
    _check(repo)
    if graph.graph:
        raise TokyoStaticCompatibilityError("Aliases must be captured from the reviewed ODPT base, not a rebuilt graph")
    poles = defaultdict(set)
    route_codes = defaultdict(set)
    for route, row in repo.routes.items():
        route_codes[_normalize_route_name(row["route_short_name"])].add(route)
    routes = defaultdict(set)
    for node, attrs in graph.nodes(data=True):
        if node[0] == "phys" and str(node[1]).startswith("odpt.BusstopPole:Toei."):
            match = re.fullmatch(r"odpt\.BusstopPole:Toei\..+\.(\d{1,5})\.(\d{1,2})", node[1])
            if match:
                raw = f"{int(match[1]):04d}-{int(match[2]):02d}"
                if raw in repo.stops and repo.stops[raw]["location_type"] == 0:
                    poles[raw].add(node[1])
        if node[0] == "line" and attrs.get("mode") == "bus":
            identity = attrs.get("route_id")
            code = attrs.get("disp", "").split(maxsplit=1)
            if isinstance(identity, str) and identity.startswith("odpt.Busroute:Toei.") and code:
                for raw in route_codes[_normalize_route_name(code[0])]:
                    routes[raw].add(identity)
    return LegacyAliasReference(
        {odpt: (raw, repo.stops[raw]["parent_station"])
         for odpt, raw in sorted(_unique_pairs(poles).items())},
        {odpt: (raw, _normalize_route_name(repo.routes[raw]["route_short_name"]))
         for odpt, raw in sorted(_unique_pairs(routes).items())},
    )


def activate_legacy_aliases(reference, repository, manager):
    _check(repository)
    if type(reference) is not LegacyAliasReference:
        raise TokyoStaticCompatibilityError("Expected a fixed reference alias table")
    # Do not reinterpret deleted IDs, changed parents or changed route codes.
    # Names/coordinates are not identities. A move or rename within the same
    # parent is allowed; reused IDs that preserve these fields require review.
    poles = {}
    routes = {}
    for odpt, (raw, parent) in reference.poles.items():
        stop = repository.stops.get(raw)
        if (stop is not None and stop["location_type"] == 0
                and stop["parent_station"] == parent
                and raw in manager.gtfs_bus_stop_nodes):
            poles[odpt] = raw
    for odpt, (raw, code) in reference.routes.items():
        route = repository.routes.get(raw)
        if route is not None and _normalize_route_name(route["route_short_name"]) == code:
            routes[odpt] = raw
    if len(set(poles.values())) != len(poles) or len(set(routes.values())) != len(routes):
        raise TokyoStaticCompatibilityError("Conflicting fixed ODPT reference aliases")
    result = ActiveLegacyAliases(poles, routes, {raw: old for old, raw in poles.items()},
                                 tuple(sorted(reference.poles.keys() - poles.keys())),
                                 tuple(sorted(reference.routes.keys() - routes.keys())))
    manager.gtfs_bus_legacy_aliases = result
    return result
