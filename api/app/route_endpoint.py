from __future__ import annotations

import asyncio
import os
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import Header, HTTPException, Response
from pydantic import BaseModel, StrictStr, StrictBool

from fare_policy import decorate_route_result_with_fare
from route_fare_scope import search_with_fare_scope

from route_engine import (
    GeoPoint,
    RouteContractError,
    RouteEngineUnavailableError,
    RouteInputError,
    RouteSearchLimitError,
    RouteSearchRequest,
    UnsupportedPreferenceError,
    normalize_route_preference,
    serialize_route_result,
)
from .readiness import GTFS_VERSION_HEADER, validated_gtfs_version


_JST = ZoneInfo("Asia/Tokyo")


class ApiRouteRequest(BaseModel):
    alat: float
    alon: float
    blat: float
    blon: float
    pref: str = "cost"
    bus_only: bool = False
    transport_scope: list[StrictStr] | None = None
    start_time: str = "10:00"
    target_date_str: str | None = None
    limit: int = 5
    fare_policy_id: StrictStr | None = None
    accept_experimental_transfer_model: StrictBool = False


def to_domain_request(
    request: ApiRouteRequest, *, city_key: str | None = None
) -> RouteSearchRequest:
    from transport_scope import normalize_transport_scope

    date_value = request.target_date_str or datetime.now(_JST).date().isoformat()
    try:
        departure = datetime.strptime(
            f"{date_value} {request.start_time}",
            "%Y-%m-%d %H:%M",
        )
    except ValueError as error:
        raise RouteInputError(
            "target_date_str and start_time must use YYYY-MM-DD and HH:MM"
        ) from error
    if departure.strftime("%Y-%m-%d") != date_value:
        raise RouteInputError("target_date_str must be zero-padded YYYY-MM-DD")
    if departure.strftime("%H:%M") != request.start_time:
        raise RouteInputError("start_time must be zero-padded HH:MM")
    scope = normalize_transport_scope(
        request.transport_scope,
        bus_only=request.bus_only,
    )
    # Distinguish omission from explicit False without changing the wire type.
    # In Tokyo, a Metro search defaults to the existing 15-minute estimated
    # interchange network when this option was not sent by an older client.
    include_estimated_transfers = request.accept_experimental_transfer_model
    if (
        city_key == "tokyo"
        and "tokyo_metro" in scope
        and "accept_experimental_transfer_model" not in request.model_fields_set
    ):
        include_estimated_transfers = True
    return RouteSearchRequest(
        origin=GeoPoint(request.alat, request.alon),
        destination=GeoPoint(request.blat, request.blon),
        departure_at=departure.replace(tzinfo=_JST),
        preference=normalize_route_preference(request.pref),
        bus_only=request.bus_only,
        transport_scope=scope,
        limit=request.limit,
        accept_experimental_transfer_model=include_estimated_transfers,
    )


def _http_error(error: Exception) -> HTTPException:
    detail: dict[str, Any] = {
        "code": "route_engine_error",
        "message": str(error),
    }
    if isinstance(error, UnsupportedPreferenceError):
        detail["code"] = "unsupported_route_preference"
        return HTTPException(422, detail=detail)
    if isinstance(error, RouteInputError):
        detail["code"] = "invalid_route_input"
        return HTTPException(422, detail=detail)
    if isinstance(error, RouteSearchLimitError):
        detail["code"] = "route_search_limit"
        detail["diagnostic"] = str(error)
        if "coordinate_access" in error.diagnostics:
            detail["search_diagnostics"] = error.diagnostics
        return HTTPException(503, detail=detail)
    if isinstance(error, RouteEngineUnavailableError):
        detail["code"] = "route_engine_unavailable"
        return HTTPException(503, detail=detail)
    if isinstance(error, RouteContractError):
        detail["code"] = "route_contract_violation"
        return HTTPException(500, detail=detail)
    return HTTPException(500, detail=detail)


def _temporarily_hide_transit_walk_geometry(payload: dict[str, Any]) -> None:
    """Explicit incident mitigation: keep transit map, suppress only walk lines.

    Do not change route steps, points, times, metrics, or fares. Walking-only
    routes retain their full geometry; never emit an empty typed geometry or
    label an unverified line as OSM. This is not a walking routing fix.
    """
    for candidate in payload["candidates"]:
        if "route_geometry" not in candidate:
            continue
        geometry = candidate["route_geometry"]
        if any(segment["kind"] in ("bus", "rail") for segment in geometry):
            candidate["route_geometry"] = [
                segment for segment in geometry if segment["kind"] != "walk"
            ]
        # The legacy protocol predates exact station identity metadata.
        # Retain walking-only geometry, but do not expose new facility IDs.
        for segment in candidate["route_geometry"]:
            for side in ("start", "end"):
                segment.pop(f"{side}_station_id", None)
                segment.pop(f"{side}_facility_id", None)


def register_route_endpoint(
    app: Any,
    *,
    warmup_message: str,
    lock: asyncio.Lock | None = None,
    request_model: type[ApiRouteRequest] = ApiRouteRequest,
) -> None:
    if not isinstance(request_model, type) or not issubclass(request_model, ApiRouteRequest):
        raise ValueError("explicit route request model required")
    route_lock = lock or asyncio.Lock()
    temporary_walk_setting = os.environ.get("TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY", "0")
    if temporary_walk_setting not in ("0", "1"):
        raise ValueError("TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY must be 0 or 1")

    async def route_start(
        request: ApiRouteRequest,
        response: Response,
        walk_display_capability: str | None = Header(default=None, alias="X-ToeiGo-Walk-Display"),
    ):
        if getattr(app.state, "loading_status", "starting") != "ready":
            raise HTTPException(503, warmup_message)

        engine = getattr(app.state, "route_engine", None)
        if engine is None:
            raise _http_error(
                RouteEngineUnavailableError("route engine is not initialized")
            )

        try:
            policy_id = request.fare_policy_id if request.fare_policy_id is not None else "normal"
            city_key = getattr(app.state, "city_key", None)
            domain_request = to_domain_request(request, city_key=city_key)
            if (
                city_key == "tokyo"
                and policy_id == "tokyo_toei_transport_pass"
                and "tokyo_metro" in domain_request.transport_scope
            ):
                raise RouteInputError(
                    "tokyo_toei_transport_pass cannot be used with Tokyo Metro scope"
                )
            loop = asyncio.get_running_loop()
            async with route_lock:
                result = await loop.run_in_executor(
                    None,
                    search_with_fare_scope,
                    engine,
                    domain_request,
                    policy_id,
                )
            payload = serialize_route_result(result)
            # A reviewed city scope may return quotes produced by its existing
            # concrete-run Policy, including an explicitly unavailable debit.
            # Do not reinterpret those through a public
            # policy registry which deliberately excludes development options.
            prequoted = getattr(engine, "verified_quote_policy_statuses", {})
            if policy_id in prequoted:
                for candidate in payload["candidates"]:
                    quote = candidate.get("fare", {})
                    if quote.get("policyId") != policy_id or quote.get("status") != prequoted[policy_id]:
                        raise RouteContractError("reviewed scope did not return its verified fare quote")
            elif policy_id != "normal":
                if not isinstance(city_key, str) or not city_key:
                    raise RouteContractError("Backend city is required for scoped route fares")
                try:
                    decorate_route_result_with_fare(
                        city_key=city_key,
                        result=payload,
                        policy_id=policy_id,
                    )
                except ValueError as error:
                    raise RouteContractError(f"Scoped route fare context is invalid: {error}") from error
            # Old clients continue to receive the incident-safe projection.
            # Only the exact capability of the fixed renderer opts into walk lines.
            if (city_key == "tokyo" and temporary_walk_setting == "1"
                    and walk_display_capability != "nonblocking-v1"):
                _temporarily_hide_transit_walk_geometry(payload)
            version = validated_gtfs_version(app.state)
            if version:
                response.headers[GTFS_VERSION_HEADER] = version
            return payload
        except (
            RouteInputError,
            RouteSearchLimitError,
            RouteEngineUnavailableError,
            RouteContractError,
        ) as error:
            raise _http_error(error) from error

    # Tokyo retains ApiRouteRequest (including its existing default). Other
    # cities declare their own input defaults before FastAPI builds the schema.
    route_start.__annotations__["request"] = request_model
    app.post("/route")(route_start)

