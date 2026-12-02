"""Draw Tokyo route legs by search edge type, without fabricating streets.

Ground walks follow the selected OSM edges. Other stop-to-stop lines are schematic. Only explicit 'walk' and 'ride' edges
produce geometry; boarding, alighting, and waiting never invent a connection.
"""

import hashlib
import json
import math
import os
from pathlib import Path

from route_engine import RouteContractError


# Immutable trial evidence. Production selection requires explicit release mode.
_IDENTITY_CANDIDATES = {
    "45daab9e8f77bed7e2ba1731dc47a00a003b98a146a387b4e9c1397882e17d14": 206,
    "be37026a56e4c187c437e54b20b8b5b52451f9646e3f301758f0699d76853752": 241,
    "571b3328ae070d9ef927cea3a7eb74368da7e09922b90ef75b507729420d3fe5": 242,
    "917bf3d93c453f1d5d7c5ae072ffb1dc801c91628c13c658c3bd1dcb4c67c384": 245,
}
_IDENTITY_TRIAL_NETWORKS = {
    "917bf3d93c453f1d5d7c5ae072ffb1dc801c91628c13c658c3bd1dcb4c67c384":
        "8cdeb7c65e88879b5e635167b67d710f94b2438fc5b7df199227d65f37dbea99",
}


def _load_station_identity_candidate(path):
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest not in _IDENTITY_CANDIDATES:
        raise ValueError("Automatic station identity candidate SHA mismatch")
    candidate = json.loads(raw)
    if (candidate["schema"] != "station_facility_identity_candidate/v1"
            or candidate["production_mapping_approved"] is not False
            or len(candidate["mapping"]) != _IDENTITY_CANDIDATES[digest]):
        raise ValueError("Invalid local station identity candidate")
    required_network = _IDENTITY_TRIAL_NETWORKS.get(digest)
    if required_network is not None:
        if (candidate["trial_network_sha256"] != required_network
                or os.environ.get("OSM_DISPLAY_NETWORK_SHA256") != required_network
                or not os.environ.get("OSM_DISPLAY_NETWORK_PATH")):
            raise ValueError("Local station identity candidate/network configuration mismatch")
    mapping = candidate["mapping"]
    expected = {r["station_id"] for r in candidate["rows"]
                if r["status"] == "candidate_unique"}
    if set(mapping) != expected:
        raise ValueError("Station identity candidate evidence mismatch")
    return mapping


_IDENTITY_PATH = os.environ.get("OSM_STATION_IDENTITY_CANDIDATE")
_RELEASE_PATH = os.environ.get("OSM_STATION_IDENTITY_RELEASE")
if _RELEASE_PATH is not None:
    if (_IDENTITY_PATH is not None
            or os.environ.get("TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY") != "1"
            or not os.environ.get("OSM_DISPLAY_LEGACY_NETWORK_PATH")
            or os.environ.get("OSM_DISPLAY_LEGACY_NETWORK_SHA256") !=
               "747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d"
            or hashlib.sha256(Path(_RELEASE_PATH).read_bytes()).hexdigest() !=
               "917bf3d93c453f1d5d7c5ae072ffb1dc801c91628c13c658c3bd1dcb4c67c384"):
        raise ValueError("Invalid explicit station identity release configuration")
    _IDENTITY_PATH = _RELEASE_PATH
_STATION_MAP = (_load_station_identity_candidate(_IDENTITY_PATH)
                if _IDENTITY_PATH is not None else None)


def station_identity_trial_enabled():
    return _STATION_MAP is not None


def station_display_fields(node, side):
    """Use the exact selected physical graph node, never nearby coordinates."""
    if (_STATION_MAP is None or not isinstance(node, tuple) or len(node) != 2
            or node[0] != "phys" or not isinstance(node[1], str)
            or not node[1].startswith("odpt.Station:")):
        return {}
    station_id = node[1]
    fields = {f"{side}_station_id": station_id}
    if station_id in _STATION_MAP:
        fields[f"{side}_facility_id"] = _STATION_MAP[station_id]
    return fields


def _node_point(graph, node):
    if isinstance(node, tuple) and len(node) == 2 and (
        node[0] == "phys" and str(node[1]).startswith("dest:")
    ):
        parts = str(node[1])[5:].split(",")
        if len(parts) != 2:
            raise RouteContractError(f"invalid virtual destination coordinate: {node!r}")
        try:
            point = [float(parts[0]), float(parts[1])]
        except ValueError as error:
            raise RouteContractError(
                f"invalid virtual destination coordinate: {node!r}"
            ) from error
    else:
        if node not in graph:
            raise RouteContractError(f"route geometry node is absent: {node!r}")
        data = graph.nodes[node]
        try:
            point = [float(data["lat"]), float(data["lon"])]
        except (KeyError, TypeError, ValueError) as error:
            raise RouteContractError(
                f"route geometry node has invalid coordinates: {node!r}"
            ) from error

    lat, lon = point
    if (not math.isfinite(lat) or not math.isfinite(lon)
            or not -90 <= lat <= 90 or not -180 <= lon <= 180
            or (lat == 0 and lon == 0)):
        raise RouteContractError(
            f"route geometry node has unusable coordinates: {node!r}, {point!r}"
        )
    return point


def path_to_route_geometry(graph, path, *, virtual_dest_connections=None):
    """Return consecutive transit/walk polylines of the selected Tokyo path.

    'points' on the existing candidate remains unchanged for old clients.
    The final synthetic destination edge is only accepted when its exact
    connection is present in the explicit virtual destination input.
    """
    segments = []
    virtual_origins = {node for node, _, _ in (virtual_dest_connections or ())}
    for source, destination in zip(path, path[1:]):
        edge = graph.get_edge_data(source, destination)
        if edge is None:
            if (source in virtual_origins
                    and isinstance(destination, tuple)
                    and len(destination) == 2
                    and destination[0] == "phys"
                    and str(destination[1]).startswith("dest:")):
                edge = {"etype": "walk"}
            else:
                raise RouteContractError(
                    f"route geometry edge is absent: {source!r} -> {destination!r}"
                )

        etype = edge.get("etype")
        if etype in ("board", "alight", "xfer"):
            continue
        if etype == "walk":
            kind = "walk"
        elif etype == "ride":
            # The Tokyo graph stores the vehicle mode on its line node.
            # Some ride edges repeat that metadata; both must agree if set.
            edge_mode = edge.get("mode")
            node_mode = graph.nodes[source].get("mode")
            if (edge_mode is not None and node_mode is not None
                    and edge_mode != node_mode):
                raise RouteContractError(
                    f"route geometry ride mode disagrees with node: "
                    f"{source!r} edge={edge_mode!r} node={node_mode!r}"
                )
            kind = edge_mode if edge_mode is not None else node_mode
            if kind not in ("bus", "rail"):
                raise RouteContractError(
                    f"route geometry ride has invalid mode: "
                    f"{source!r} -> {destination!r}, mode={kind!r}"
                )
        else:
            raise RouteContractError(
                f"route geometry has unsupported edge type: "
                f"{source!r} -> {destination!r}, etype={etype!r}"
            )

        osm = "osm_points" in edge
        if osm:
            if kind != "walk" or len(edge["osm_points"]) < 2:
                raise RouteContractError("OSM geometry requires a walk with at least two points")
            points = [list(point) for point in edge["osm_points"]]
        else:
            points = [_node_point(graph, source), _node_point(graph, destination)]
        attribution = {"source": "openstreetmap"} if osm else {}
        start_fields = station_display_fields(source, "start") if kind == "walk" and not osm else {}
        end_fields = station_display_fields(destination, "end") if kind == "walk" and not osm else {}
        if (segments and segments[-1]["kind"] == kind
                and segments[-1].get("source") == attribution.get("source")
                and segments[-1]["points"][-1] == points[0]):
            segments[-1]["points"].extend(
                b for a, b in zip(points, points[1:]) if a != b
            )
            if kind == "walk" and not osm:
                segments[-1].pop("end_station_id", None)
                segments[-1].pop("end_facility_id", None)
                segments[-1].update(end_fields)
        else:
            segments.append({"kind": kind, "points": points, **attribution,
                             **start_fields, **end_fields})
    return segments
