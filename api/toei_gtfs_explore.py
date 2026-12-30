"""GTFS-native Explore and frozen editorial bindings, independent of weekly ODPT masters.

Only an explicitly installed, source-pinned snapshot may be served. The legacy
projection contains only known ODPT identities; it never fabricates an alias.
"""
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import math

from app.services.explore_editorial_content import ExploreContentError, validate_payload
from gtfs_loader import _normalize_route_name
from toei_engine import haversine
from toei_gtfs_legacy_aliases import _check, ActiveLegacyAliases


def _fail(message):
    raise ExploreContentError(message)


def _route_membership(repo):
    return {(trip["route_id"], row[0]) for trip_id, trip in repo.trips.items()
            for row in repo.stop_times[trip_id].values()}


def capture_editorial_reference(groups, old_catalog, reference_aliases, repo):
    """One-time migration from explicitly supplied legacy catalog.

    Names are used here only, never in weekly identity selection. The result is
    the authoring source to review and retain, including exact pole locations.
    """
    _check(repo)
    served = _route_membership(repo)
    claimed = set()
    bindings = []
    for group in groups:
        name, old_route = group["stop_name"], group["route_id"]
        key = name, old_route
        if old_route not in reference_aliases.routes or not old_catalog.get(key):
            _fail(f"Unresolved legacy editorial group: {key!r}")
        route, code = reference_aliases.routes[old_route]
        members = []
        for old_pole in sorted(old_catalog[key]):
            if old_pole not in reference_aliases.poles:
                _fail(f"Unresolved legacy editorial pole: {key!r} {old_pole!r}")
            stop, parent = reference_aliases.poles[old_pole]
            row = repo.stops[stop]
            if ((route, stop) not in served or row["name"] != name
                    or row["parent_station"] != parent or stop in claimed):
                _fail(f"Editorial reference conflict: {key!r} {stop!r}")
            claimed.add(stop)
            members.append({"stop_id": stop, "parent_station": parent,
                            "lat": row["lat"], "lon": row["lon"],
                            "reference_name": name, "legacy_pole_id": old_pole})
        if len({m["parent_station"] for m in members}) != 1:
            _fail(f"Editorial reference spans different parents: {key!r}")
        identity = hashlib.sha256(json.dumps(key, ensure_ascii=False).encode("utf-8")).hexdigest()
        bindings.append({"editorial_id": "explore:" + identity, "route_id": route,
                         "reference_route_code": code, "legacy_route_id": old_route,
                         "members": members, "comment": group["comment"],
                         "comment_en": group["comment_en"], "images": group["images"]})
    # Validate comments/images and uniqueness as a complete editorial payload.
    validate_payload({"spots": [{"stop_id": m["stop_id"], "comment": b["comment"],
                                "comment_en": b["comment_en"], "images": b["images"]}
                               for b in bindings for m in b["members"]]})
    return bindings


def render_editorial(bindings, repo, aliases):
    """Revalidate fixed identity/location; changed or removed poles need review.

    New poles are never added by matching a name, parent or nearby coordinate.
    Renaming a stationary member keeps its binding; labels come from current GTFS.
    """
    _check(repo)
    served = _route_membership(repo)
    native, legacy, review = [], [], []
    ids, claims = set(), set()
    for b in bindings:
        editorial_id, route = b["editorial_id"], b["route_id"]
        if editorial_id in ids or not b["members"]:
            _fail(f"Duplicate or empty editorial group: {editorial_id!r}")
        ids.add(editorial_id)
        r = repo.routes.get(route)
        for m in b["members"]:
            stop = m["stop_id"]
            if stop in claims:
                _fail(f"Editorial pole claimed more than once: {stop!r}")
            claims.add(stop)
            row = repo.stops.get(stop)
            reasons = []
            if r is None:
                reasons.append("route_removed")
            elif _normalize_route_name(r["route_short_name"]) != b["reference_route_code"]:
                reasons.append("route_code_changed")
            if row is None or row["location_type"] != 0:
                reasons.append("pole_removed")
            else:
                if row["parent_station"] != m["parent_station"]:
                    reasons.append("parent_changed")
                if (row["lat"], row["lon"]) != (m["lat"], m["lon"]):
                    reasons.append("coordinates_changed")
                if (route, stop) not in served:
                    reasons.append("route_no_longer_serves_pole")
            if reasons:
                review.append({"editorial_id": editorial_id, "stop_id": stop, "reasons": reasons})
                continue
            spot = {"stop_id": stop, "comment": b["comment"], "comment_en": b["comment_en"],
                    "images": b["images"]}
            native.append(spot)
            old = aliases.destination_poles.get(stop)
            if old is not None and old == m["legacy_pole_id"] and aliases.routes.get(b["legacy_route_id"]) == route:
                legacy.append({**spot, "stop_id": old})
            else:
                review.append({"editorial_id": editorial_id, "stop_id": stop,
                               "reasons": ["legacy_alias_unavailable"]})
    return validate_payload({"spots": native}), validate_payload({"spots": legacy}), review


@dataclass
class NativeExploreSnapshot:
    source_sha256: str
    stops: dict
    routes: dict
    # source -> destination -> raw routes
    reachable: dict
    aliases: ActiveLegacyAliases
    native_content: dict
    legacy_content: dict
    review: list

    def content(self, namespace):
        if namespace == "gtfs":
            return self.native_content
        if namespace == "odpt":
            return self.legacy_content
        _fail(f"Unsupported Explore namespace: {namespace!r}")

    def search(self, lat, lon, namespace):
        if (not math.isfinite(lat) or not math.isfinite(lon)
                or abs(lat) > 90 or abs(lon) > 180):
            _fail("Invalid Explore search coordinates")
        if namespace not in ("odpt", "gtfs"):
            _fail(f"Unsupported Explore namespace: {namespace!r}")
        distances = sorted((haversine(lat, lon, s["lat"], s["lon"]), stop)
                           for stop, s in self.stops.items())
        old_routes = {raw: old for old, raw in self.aliases.routes.items()}
        old_stops = self.aliases.destination_poles

        def select(legacy):
            eligible = [(d, s) for d, s in distances if not legacy or s in old_stops]
            if not eligible or eligible[0][0] > 1000:
                return None, {}
            nearest = eligible[0]
            # Explicit geometric rule from the old feature: within 500 m,
            # otherwise the one nearest bus pole, up to 1000 m.
            origins = {s for d, s in eligible if d <= 500} or {nearest[1]}
            destinations = defaultdict(set)
            for origin in sorted(origins):
                for dest, routes in self.reachable.get(origin, {}).items():
                    if dest in origins or (legacy and dest not in old_stops):
                        continue
                    destinations[dest].update(r for r in routes if not legacy or r in old_routes)
            return nearest, {s: rs for s, rs in destinations.items() if rs}

        nearest, destinations = select(namespace == "odpt")
        metadata = {"id_namespace": namespace, "scope": "static_regular_boarding"}
        if namespace == "odpt":
            _, full = select(False)
            metadata["native_only_destination_count"] = len(full.keys() - destinations.keys())
        if nearest is None:
            return {"found": False, "message": "Not found", **metadata}

        def present(stop):
            row = self.stops[stop]
            payload = {"id": stop if namespace == "gtfs" else old_stops[stop],
                       "name": row["name"], "name_en": row["name_en"],
                       "lat": row["lat"], "lon": row["lon"]}
            if namespace == "gtfs":
                payload["parent_station"] = row["parent_station"]
            return payload

        result = []
        for stop, rs in sorted(destinations.items()):
            route = min(rs)
            value = present(stop)
            value["via_route"] = route if namespace == "gtfs" else old_routes[route]
            value["route_short_name"] = self.routes[route]["route_short_name"]
            result.append(value)
        return {"found": True, "nearest_stop": {**present(nearest[1]), "dist_m": nearest[0]},
                "reachable_stops": result, "count": len(result), **metadata}


def build_native_explore_snapshot(repo, manager, bindings, source_sha256):
    _check(repo)
    if not isinstance(source_sha256, str) or len(source_sha256) != 64 or any(
            c not in "0123456789abcdef" for c in source_sha256):
        _fail("Explore requires the pinned static source SHA-256")
    aliases = getattr(manager, "gtfs_bus_legacy_aliases", None)
    if type(aliases) is not ActiveLegacyAliases:
        _fail("Explore requires the active fixed legacy alias table")
    # Each signature represents an actual trip, preserving sparse sequences and
    # repeated occurrences. Never combine boarding from one trip and alighting
    # from another. Conditional pickup/dropoff is intentionally out of scope.
    signatures = set()
    for trip_id, trip in repo.trips.items():
        rows = repo.stop_times[trip_id]
        line = manager.gtfs_bus_trip_patterns[trip_id]
        sequences = sorted(rows)
        stops = tuple(rows[seq][0] for seq in sequences)
        if (stops != manager.gtfs_bus_patterns[line]
                or trip["route_id"] != manager.gtfs_bus_pattern_routes[line]):
            _fail(f"Explore pattern mismatch for {trip_id!r}")
        flags = tuple(repo.stop_time_boarding[trip_id][seq] for seq in sequences)
        signatures.add((line, flags))
    reachable = defaultdict(lambda: defaultdict(set))
    for line, flags in sorted(signatures):
        stops = manager.gtfs_bus_patterns[line]
        route = manager.gtfs_bus_pattern_routes[line]
        boardable = set()
        for stop, (pickup, dropoff) in zip(stops, flags):
            if dropoff == 0:
                for origin in boardable:
                    if origin != stop:
                        reachable[origin][stop].add(route)
            if pickup == 0:
                boardable.add(stop)
    native, legacy, review = render_editorial(bindings, repo, aliases)
    return NativeExploreSnapshot(source_sha256,
        {sid: dict(repo.stops[sid]) for sid in manager.gtfs_bus_stop_nodes},
        {rid: dict(route) for rid, route in repo.routes.items()},
        {origin: dict(destinations) for origin, destinations in reachable.items()},
        aliases, native, legacy, review)
