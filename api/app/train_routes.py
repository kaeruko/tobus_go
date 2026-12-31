import asyncio

from fastapi import HTTPException, Query
from pydantic import BaseModel

from app.services.train_realtime import (
    StaticTrainGtfs,
    TrainRealtimeError,
    build_location_response,
    get_realtime_vehicles,
    get_static_gtfs,
    resolve_train_vehicle,
)
from app.services.train_route_identity import (
    TrainRouteIdentityError,
    enrich_route_result_train_trip_ids,
    route_result_has_toei_rail,
)
from app.services.train_service_calendar import get_active_train_trip_ids, parse_service_date
from toei_engine import determine_day_type, determine_toei_rail_day


class TrainRouteIdentityRequest(BaseModel):
    candidates: list[dict]
    target_date_str: str | None = None


def register_train_routes(app) -> None:
    @app.get("/train/timetable")
    async def train_timetable(
        station_id: str = Query(...),
        destination_id: str = Query(...),
        route_id: str = Query(...),
        operator_id: str = Query(...),
        date: str = Query(...),
    ):
        from datetime import date as calendar_date

        from app.services.train_timetable import build_train_timetable

        if getattr(app.state, "loading_status", "starting") != "ready":
            raise HTTPException(503, detail={
                "code": "train_timetable_not_ready",
                "message": "Tokyo timetable data is not ready",
            })
        manager = getattr(app.state, "TM", None)
        if manager is None:
            raise HTTPException(503, detail={
                "code": "train_timetable_manager_missing",
                "message": "Tokyo timetable manager is not initialized",
            })
        try:
            service_date = calendar_date.fromisoformat(date)
            if service_date.isoformat() != date:
                raise ValueError("non-canonical ISO date")
        except ValueError as error:
            raise HTTPException(400, detail={
                "code": "train_timetable_date_invalid",
                "message": "date must use YYYY-MM-DD",
            }) from error

        if operator_id == "toei_subway":
            try:
                day_type = await asyncio.to_thread(determine_toei_rail_day, service_date)
            except TrainRealtimeError as error:
                raise HTTPException(
                    error.status_code, detail={"code": error.code, "message": error.message}
                ) from error
        else:
            day_type = determine_day_type(service_date)
        return build_train_timetable(
            manager,
            station_id=station_id,
            destination_id=destination_id,
            route_id=route_id,
            operator_id=operator_id,
            service_date=service_date,
            day_type=day_type,
        )

    @app.get("/train/location")
    async def train_location(
        trip_id: str | None = Query(None),
        from_stop_id: str | None = Query(None),
        to_stop_id: str | None = Query(None),
        force_refresh: bool = Query(False),
    ):
        try:
            vehicles, fetched_at = await get_realtime_vehicles(
                force_refresh=force_refresh,
            )
            static_gtfs = await get_static_gtfs()
            resolved = resolve_train_vehicle(
                vehicles,
                static_gtfs,
                trip_id=trip_id,
                from_stop_id=from_stop_id,
                to_stop_id=to_stop_id,
            )
            return build_location_response(
                resolved,
                realtime_fetched_at=fetched_at,
            )
        except TrainRealtimeError as error:
            raise HTTPException(
                error.status_code,
                detail={"code": error.code, "message": error.message},
            ) from error

    @app.post("/train/resolve-route-identities")
    async def resolve_route_identities(req: TrainRouteIdentityRequest):
        timetable_manager = getattr(app.state, "TM", None)
        if timetable_manager is None:
            raise HTTPException(
                503,
                detail={
                    "code": "train_timetable_manager_unavailable",
                    "message": "Train timetable manager is not initialized",
                },
            )

        try:
            route_payload = {"candidates": req.candidates, "meta": {}}
            if route_result_has_toei_rail(route_payload):
                service_date = parse_service_date(req.target_date_str)
                active_trip_ids = await get_active_train_trip_ids(req.target_date_str)
                day_type = determine_toei_rail_day(service_date)
                static_gtfs = await get_static_gtfs()
                active_static_gtfs = StaticTrainGtfs(
                    trips={
                        trip_id: trip
                        for trip_id, trip in static_gtfs.trips.items()
                        if trip_id in active_trip_ids
                    }
                )
                if not active_static_gtfs.trips:
                    raise TrainRealtimeError(
                        "train_static_service_date_no_matching_trips",
                        "Static train GTFS has no trips active for the requested service date",
                        502,
                    )
            else:
                day_type = determine_day_type(req.target_date_str)
                active_static_gtfs = StaticTrainGtfs(trips={})

            enriched = enrich_route_result_train_trip_ids(
                route_payload,
                timetable_manager=timetable_manager,
                day_type=day_type,
                static_gtfs=active_static_gtfs,
            )
        except TrainRealtimeError as error:
            raise HTTPException(
                error.status_code,
                detail={"code": error.code, "message": error.message},
            ) from error
        except TrainRouteIdentityError as error:
            raise HTTPException(
                409,
                detail={"code": error.code, "message": error.message},
            ) from error

        meta = enriched.get("meta") or {}
        return {
            "candidates": enriched.get("candidates", []),
            "rejections": meta.get("train_identity_rejected_candidates", []),
        }
