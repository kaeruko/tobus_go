from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from tokyo_timetable_choices import _calendar_matches

from app.services.train_realtime import (
    StaticTrainGtfs,
    StaticTrainStop,
    StaticTrainTrip,
)


class TrainRouteIdentityError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class _ResolvedOdptRailRun:
    train_number: str
    scheduled_departure_minute: int
    scheduled_arrival_minute: int
    actual_departure_minute: float
    actual_arrival_minute: float


def route_result_has_rail(result: dict[str, Any]) -> bool:
    candidates = result.get("candidates")
    if candidates is None:
        return False
    if not isinstance(candidates, list):
        raise TrainRouteIdentityError(
            "route_candidates_invalid",
            "route result candidates must be a list",
        )
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise TrainRouteIdentityError(
                "route_candidate_invalid",
                "route candidate must be an object",
            )
        steps = candidate.get("steps")
        if not isinstance(steps, list):
            raise TrainRouteIdentityError(
                "route_steps_invalid",
                f"route candidate {candidate.get('id')!r} has invalid steps",
            )
        for step in steps:
            if isinstance(step, dict) and step.get("kind") == "rail":
                return True
    return False


def route_result_has_toei_rail(result: dict[str, Any]) -> bool:
    candidates = result.get("candidates")
    if not isinstance(candidates, list):
        raise TrainRouteIdentityError(
            "route_candidates_invalid", "route result candidates must be a list"
        )
    return any(
        isinstance(step, dict)
        and step.get("kind") == "rail"
        and step.get("operator_id") != "tokyo_metro"
        for candidate in candidates if isinstance(candidate, dict)
        for step in candidate.get("steps", ()) if isinstance(candidate.get("steps"), list)
    )


def enrich_route_result_train_trip_ids(
    result: dict[str, Any],
    *,
    timetable_manager: Any,
    day_type: Any,
    static_gtfs: StaticTrainGtfs,
) -> dict[str, Any]:
    candidates = result.get("candidates")
    if candidates is None:
        return result
    if not isinstance(candidates, list):
        raise TrainRouteIdentityError(
            "route_candidates_invalid",
            "route result candidates must be a list",
        )

    enriched_candidates: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []

    for raw_candidate in candidates:
        if not isinstance(raw_candidate, dict):
            raise TrainRouteIdentityError(
                "route_candidate_invalid",
                "route candidate must be an object",
            )
        candidate = dict(raw_candidate)
        raw_steps = candidate.get("steps")
        if not isinstance(raw_steps, list):
            raise TrainRouteIdentityError(
                "route_steps_invalid",
                f"route candidate {candidate.get('id')!r} has invalid steps",
            )
        steps = [dict(step) if isinstance(step, dict) else step for step in raw_steps]
        candidate["steps"] = steps

        try:
            for step in steps:
                if not isinstance(step, dict):
                    raise TrainRouteIdentityError(
                        "route_step_invalid",
                        f"route candidate {candidate.get('id')!r} contains a non-object step",
                    )
                if step.get("kind") != "rail":
                    continue
                _enrich_rail_step(
                    step,
                    timetable_manager=timetable_manager,
                    day_type=day_type,
                    static_gtfs=static_gtfs,
                )
        except TrainRouteIdentityError as error:
            rejected.append(
                {
                    "candidate_id": str(candidate.get("id") or ""),
                    "code": error.code,
                    "message": error.message,
                }
            )
            continue

        enriched_candidates.append(candidate)

    out = dict(result)
    out["candidates"] = enriched_candidates
    if rejected:
        raw_meta = out.get("meta")
        if raw_meta is None:
            meta: dict[str, Any] = {}
        elif isinstance(raw_meta, dict):
            meta = dict(raw_meta)
        else:
            raise TrainRouteIdentityError(
                "route_meta_invalid",
                "route result meta must be an object",
            )
        meta["train_identity_rejected_candidates"] = rejected
        out["meta"] = meta
    return out


def _enrich_rail_step(
    step: dict[str, Any],
    *,
    timetable_manager: Any,
    day_type: Any,
    static_gtfs: StaticTrainGtfs,
) -> None:
    if step.get("operator_id") == "tokyo_metro":
        _validate_tokyo_metro_rail_step(step)
        return
    step_id = _required_text(step.get("step_id"), "step_id")
    stops = _required_route_stops(step, step_id)
    boarding_minutes = step.get("boarding_minutes")
    if (
        isinstance(boarding_minutes, bool)
        or not isinstance(boarding_minutes, int)
        or boarding_minutes < 0
    ):
        raise TrainRouteIdentityError(
            "rail_boarding_minutes_invalid",
            f"rail step {step_id} must contain non-negative integer boarding_minutes",
        )
    ready_minute = _clock_to_minute(
        _required_text(step.get("departure_time"), "departure_time"),
        label=f"rail step {step_id} departure_time",
    )
    route_arrival_minute = _clock_to_minute(
        _required_text(step.get("arrival_time"), "arrival_time"),
        label=f"rail step {step_id} arrival_time",
    )

    if "selected_run" in step:
        resolved_odpt = _resolve_selected_odpt_rail_run(
            step["selected_run"],
            stops,
            ready_minute=ready_minute,
            route_arrival_minute=route_arrival_minute,
            timetable_manager=timetable_manager,
            day_type=day_type,
        )
    else:
        resolved_odpt = _resolve_odpt_rail_run(
            stops,
            ready_minute=ready_minute,
            route_arrival_minute=route_arrival_minute,
            timetable_manager=timetable_manager,
            day_type=day_type,
        )

    static_trip, static_segment = _resolve_static_trip(
        static_gtfs,
        station_codes=[stop["id"] for stop in stops],
        scheduled_departure_minute=resolved_odpt.scheduled_departure_minute,
        scheduled_arrival_minute=resolved_odpt.scheduled_arrival_minute,
        step_id=step_id,
    )

    existing_trip_id = step.get("trip_id")
    if existing_trip_id is not None and str(existing_trip_id).strip():
        normalized_existing = str(existing_trip_id).strip()
        if normalized_existing != static_trip.trip_id:
            raise TrainRouteIdentityError(
                "rail_existing_trip_id_mismatch",
                "route rail trip_id conflicts with exact static GTFS match: "
                f"step={step_id}, existing={normalized_existing}, "
                f"resolved={static_trip.trip_id}",
            )

    step["trip_id"] = static_trip.trip_id
    step["route_id"] = static_trip.route_id
    raw_stops = step["stops"]
    for route_stop, raw_stop, static_stop in zip(
        stops,
        raw_stops,
        static_segment,
        strict=True,
    ):
        raw_stop["station_code"] = route_stop["id"]
        raw_stop["id"] = static_stop.stop_id
        raw_stop.pop("stop_id", None)

    # The route engine's rail departure_time is a boarding-ready time
    # (historically curr_time + 2 minutes), not the selected train's actual
    # departure. Once the exact ODPT/static-GTFS run is known, replace the
    # provisional clock with the effective train clocks so downstream
    # ScheduleEntry / transfer-risk logic does not treat the ready time as the
    # train departure time.
    step["departure_time"] = _minute_to_clock(
        resolved_odpt.actual_departure_minute
    )
    step["arrival_time"] = _minute_to_clock(
        resolved_odpt.actual_arrival_minute
    )
    duration_minutes = (
        int(resolved_odpt.actual_arrival_minute)
        - int(resolved_odpt.actual_departure_minute)
    )
    if duration_minutes <= 0:
        raise TrainRouteIdentityError(
            "rail_odpt_run_duration_invalid",
            "resolved ODPT train run has non-positive duration: "
            f"train={resolved_odpt.train_number}, "
            f"departure={resolved_odpt.actual_departure_minute}, "
            f"arrival={resolved_odpt.actual_arrival_minute}",
        )
    step["minutes"] = duration_minutes
    # The verified static trip and clocks carry the selected run to clients.
    # The search's internal source records are no longer needed in the payload.
    step.pop("selected_run", None)


def _validate_tokyo_metro_rail_step(step: dict[str, Any]) -> None:
    """Accept only the concrete GTFS run pinned by the Metro search feed."""

    step_id = _required_text(step.get("step_id"), "step_id")
    trip_id = _required_text(step.get("trip_id"), "trip_id")
    route_id = _required_text(step.get("route_id"), "route_id")
    service_id = _required_text(step.get("service_id"), "service_id")
    if not trip_id.startswith("tokyo_metro:") or not route_id.startswith("tokyo_metro:"):
        raise TrainRouteIdentityError(
            "metro_gtfs_identity_invalid",
            f"Tokyo Metro rail step has an unqualified GTFS identity: {step_id}",
        )
    stops = _required_route_stops(step, step_id)
    if any(not stop["id"].startswith("tokyo_metro:") for stop in stops):
        raise TrainRouteIdentityError(
            "metro_gtfs_stop_identity_invalid",
            f"Tokyo Metro rail step has a non-Metro stop identity: {step_id}",
        )
    selected = step.get("selected_run")
    if not isinstance(selected, dict):
        raise TrainRouteIdentityError(
            "metro_selected_run_missing",
            f"Tokyo Metro rail step has no concrete selected run: {step_id}",
        )
    expected = {
        "trip_id": trip_id,
        "route_id": route_id,
        "service_id": service_id,
        "origin_gtfs_stop_id": stops[0]["id"],
        "destination_gtfs_stop_id": stops[-1]["id"],
    }
    for key, value in expected.items():
        actual = selected.get(key)
        if actual != value:
            raise TrainRouteIdentityError(
                "metro_selected_run_mismatch",
                f"Tokyo Metro selected run {key} mismatch: step={step_id}",
            )
    records = selected.get("segment_records")
    if not isinstance(records, list) or not records:
        raise TrainRouteIdentityError(
            "metro_selected_run_segments_missing",
            f"Tokyo Metro selected run has no segment records: {step_id}",
        )
    if any(
        not isinstance(record, dict)
        or record.get("trip_id") != trip_id
        or record.get("route_id") != route_id
        or record.get("service_id") != service_id
        or not isinstance(record.get("origin_gtfs_stop_id"), str)
        or not isinstance(record.get("next_gtfs_stop_id"), str)
        for record in records
    ):
        raise TrainRouteIdentityError(
            "metro_selected_run_segments_invalid",
            f"Tokyo Metro selected-run segments disagree with the GTFS trip: {step_id}",
        )
    if records[0]["origin_gtfs_stop_id"] != stops[0]["id"]:
        raise TrainRouteIdentityError(
            "metro_selected_run_origin_mismatch",
            f"Tokyo Metro selected run starts at another GTFS stop: {step_id}",
        )
    if records[-1]["next_gtfs_stop_id"] != stops[-1]["id"]:
        raise TrainRouteIdentityError(
            "metro_selected_run_destination_mismatch",
            f"Tokyo Metro selected run ends at another GTFS stop: {step_id}",
        )
    for previous, following in zip(records, records[1:]):
        if previous["next_gtfs_stop_id"] != following["origin_gtfs_stop_id"]:
            raise TrainRouteIdentityError(
                "metro_selected_run_chain_invalid",
                f"Tokyo Metro selected run has a discontinuous GTFS stop chain: {step_id}",
            )
    step.pop("selected_run", None)


def _selected_run_failure(message: str) -> TrainRouteIdentityError:
    return TrainRouteIdentityError("rail_selected_run_invalid", message)


def _selected_number(value: Any, label: str, *, integer: bool = False) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
        or (integer and int(value) != value)
    ):
        raise _selected_run_failure(f"selected run {label} is invalid: {value!r}")
    return float(value)


def _resolve_selected_odpt_rail_run(
    selected: Any,
    stops: list[dict[str, str]],
    *,
    ready_minute: int,
    route_arrival_minute: int,
    timetable_manager: Any,
    day_type: Any,
) -> _ResolvedOdptRailRun:
    """Verify the exact search-selected run without consulting mutable delays.

    Scheduled records must still belong to the requested service timetable.
    Effective clocks come from the search snapshot, so enrichment cannot switch
    trains or change their clocks when live realtime information has changed.
    """
    if not isinstance(selected, dict) or selected.get("provider") != "rail":
        raise _selected_run_failure("selected rail run must have provider='rail'")
    for key in ("service_key", "run_key", "train_number"):
        if not isinstance(selected.get(key), str) or not selected[key].strip():
            raise _selected_run_failure(f"selected run {key} must be non-empty text")
    run_key = selected["run_key"]
    train_number = selected["train_number"]
    service_date = getattr(day_type, "service_date", None)
    expected_service_key = service_date.isoformat() if service_date is not None else str(day_type)
    if selected["service_key"] != expected_service_key:
        raise _selected_run_failure("selected run belongs to a different service day")
    origin_sequence = int(_selected_number(
        selected.get("origin_sequence"), "origin_sequence", integer=True,
    ))
    destination_sequence = int(_selected_number(
        selected.get("destination_sequence"), "destination_sequence", integer=True,
    ))
    records = selected.get("segment_records")
    if not isinstance(records, list) or len(records) != len(stops) - 1:
        raise _selected_run_failure("selected run must cover every route stop pair")
    if destination_sequence != origin_sequence + len(records):
        raise _selected_run_failure("selected run stop sequence does not match its segments")
    source = getattr(
        timetable_manager,
        "train_patterns_weekday" if str(day_type) == "weekday" else "train_patterns_weekend",
        None,
    )
    if not isinstance(source, dict):
        raise _selected_run_failure("selected run service timetable is missing")

    previous_scheduled_arrival = None
    previous_actual_arrival = None
    clocks = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise _selected_run_failure("selected run segment must be an object")
        origin_id = stops[index]["odpt_id"]
        next_id = stops[index + 1]["odpt_id"]
        sequence = origin_sequence + index
        record_sequence = int(_selected_number(
            record.get("stop_sequence"), "segment.stop_sequence", integer=True,
        ))
        if (
            record.get("origin_id") != origin_id
            or record.get("next_sta") != next_id
            or record.get("train_num") != train_number
            or record.get("run_key") != run_key
            or record_sequence != sequence
        ):
            raise _selected_run_failure("selected run station, train or sequence identity conflicts")
        dep = int(_selected_number(record.get("dep"), "segment.dep", integer=True))
        arr = int(_selected_number(record.get("arr"), "segment.arr", integer=True))
        actual_dep = _selected_number(record.get("actual_dep"), "segment.actual_dep")
        actual_arr = _selected_number(record.get("actual_arr"), "segment.actual_arr")
        if (
            arr < dep
            or actual_arr < actual_dep
            or not math.isclose(actual_dep - dep, actual_arr - arr, rel_tol=0.0, abs_tol=1e-9)
            or (previous_scheduled_arrival is not None and dep < previous_scheduled_arrival)
            or (previous_actual_arrival is not None and actual_dep < previous_actual_arrival)
        ):
            raise _selected_run_failure("selected run clocks are backwards or discontinuous")

        # Old persisted graphs have no source run_key/stop_sequence. In that
        # case exact scheduled record identity is the compatibility boundary.
        # New records retain both fields, and a conflicting key cannot fall
        # through to a different run with the same train number and clocks.
        matches = {}
        for raw in source.get(origin_id, ()):
            if not isinstance(raw, dict):
                raise _selected_run_failure("selected run source record must be an object")
            if (
                raw.get("next_sta") != next_id
                or raw.get("train_num") != train_number
                or raw.get("dep") != dep
                or raw.get("arr") != arr
                or ("run_key" in raw and raw["run_key"] != run_key)
                or ("stop_sequence" in raw and raw["stop_sequence"] != sequence)
                or ("service_key" in raw and raw["service_key"] != selected["service_key"])
                or not _calendar_matches(raw.get("calendar"), day_type)
            ):
                continue
            identity = (
                raw.get("dep"), raw.get("arr"), raw.get("next_sta"),
                raw.get("train_num"), raw.get("run_key"), raw.get("stop_sequence"),
                raw.get("service_key"),
            )
            matches[identity] = raw
        if len(matches) != 1:
            raise _selected_run_failure(
                "selected run does not uniquely match its service timetable: "
                f"run={run_key}, {origin_id}->{next_id}, matches={len(matches)}"
            )
        clocks.append((dep, arr, actual_dep, actual_arr))
        previous_scheduled_arrival = arr
        previous_actual_arrival = actual_arr

    scheduled_departure = int(_selected_number(
        selected.get("scheduled_departure_minute"), "scheduled_departure_minute", integer=True,
    ))
    scheduled_arrival = int(_selected_number(
        selected.get("scheduled_arrival_minute"), "scheduled_arrival_minute", integer=True,
    ))
    actual_departure = _selected_number(
        selected.get("actual_departure_minute"), "actual_departure_minute",
    )
    actual_arrival = _selected_number(
        selected.get("actual_arrival_minute"), "actual_arrival_minute",
    )
    if (
        scheduled_departure != clocks[0][0]
        or scheduled_arrival != clocks[-1][1]
        or actual_departure != clocks[0][2]
        or actual_arrival != clocks[-1][3]
        or actual_departure < ready_minute
        or int(actual_arrival) != route_arrival_minute
    ):
        raise _selected_run_failure("selected run aggregate clocks conflict with its route")
    return _ResolvedOdptRailRun(
        train_number=train_number,
        scheduled_departure_minute=scheduled_departure,
        scheduled_arrival_minute=scheduled_arrival,
        actual_departure_minute=actual_departure,
        actual_arrival_minute=actual_arrival,
    )


def _required_route_stops(
    step: dict[str, Any],
    step_id: str,
) -> list[dict[str, str]]:
    raw_stops = step.get("stops")
    if not isinstance(raw_stops, list) or len(raw_stops) < 2:
        raise TrainRouteIdentityError(
            "rail_route_stops_missing",
            f"rail step {step_id} must contain at least two stops",
        )
    stops: list[dict[str, str]] = []
    for index, raw_stop in enumerate(raw_stops):
        if not isinstance(raw_stop, dict):
            raise TrainRouteIdentityError(
                "rail_route_stop_invalid",
                f"rail step {step_id} stop[{index}] is not an object",
            )
        station_id = _required_text(
            raw_stop.get("id") or raw_stop.get("stop_id"),
            "id",
        )
        odpt_id = _required_text(raw_stop.get("odpt_id"), "odpt_id")
        name = _required_text(raw_stop.get("name"), "name")
        stops.append({"id": station_id, "odpt_id": odpt_id, "name": name})
    return stops


def _resolve_odpt_rail_run(
    stops: list[dict[str, str]],
    *,
    ready_minute: int,
    route_arrival_minute: int,
    timetable_manager: Any,
    day_type: Any,
) -> _ResolvedOdptRailRun:
    target = (
        timetable_manager.train_patterns_weekday
        if str(day_type) == "weekday"
        else timetable_manager.train_patterns_weekend
    )
    origin_id = stops[0]["odpt_id"]
    second_id = stops[1]["odpt_id"]
    first_records = target.get(origin_id)
    if not first_records:
        raise TrainRouteIdentityError(
            "rail_odpt_origin_missing",
            f"ODPT train timetable has no departures from {origin_id}",
        )

    eligible: list[tuple[float, str]] = []
    seen_train_numbers: set[str] = set()
    for record in _dedupe_train_records(first_records):
        if not _calendar_matches(record.get("calendar"), day_type):
            continue
        if record.get("next_sta") != second_id:
            continue
        train_number = _required_text(record.get("train_num"), "train_num")
        actual_departure = _actual_train_minute(
            timetable_manager,
            origin_id,
            train_number,
            _required_int(record.get("dep"), "dep"),
        )
        if actual_departure < ready_minute:
            continue
        # For ordinary same-day route steps, a train that departs after the
        # route's stated arrival time cannot be the train represented by the
        # step. Excluding it prevents unrelated late-night runs from poisoning
        # an afternoon candidate while leaving overnight behavior unchanged.
        if route_arrival_minute >= ready_minute and actual_departure > route_arrival_minute:
            continue
        if train_number in seen_train_numbers:
            continue
        seen_train_numbers.add(train_number)
        eligible.append((actual_departure, train_number))

    if not eligible:
        raise TrainRouteIdentityError(
            "rail_odpt_run_not_found",
            f"no ODPT train can serve {origin_id}->{second_id} after {ready_minute}",
        )

    eligible.sort(key=lambda item: (item[0], item[1]))
    complete_runs: list[tuple[int, _ResolvedOdptRailRun]] = []
    incomplete_errors: list[TrainRouteIdentityError] = []
    for _, train_number in eligible:
        try:
            run, actual_arrival = _resolve_odpt_run_for_train(
                stops,
                train_number=train_number,
                ready_minute=ready_minute,
                target=target,
                timetable_manager=timetable_manager,
                day_type=day_type,
            )
        except TrainRouteIdentityError as error:
            if error.code == "rail_odpt_run_segment_missing":
                incomplete_errors.append(error)
                continue
            raise
        complete_runs.append((int(actual_arrival), run))

    if not complete_runs:
        if len(eligible) == 1 and len(incomplete_errors) == 1:
            raise incomplete_errors[0]
        raise TrainRouteIdentityError(
            "rail_odpt_run_not_found",
            "no single ODPT train covers the complete route stop sequence: "
            f"stops={[stop['id'] for stop in stops]}, "
            f"eligible={[train_number for _, train_number in eligible]}",
        )

    matching = [
        run
        for actual_arrival, run in complete_runs
        if actual_arrival == route_arrival_minute
    ]
    if not matching:
        resolved_arrivals = [
            f"{run.train_number}:{actual_arrival}"
            for actual_arrival, run in complete_runs
        ]
        raise TrainRouteIdentityError(
            "rail_route_arrival_mismatch",
            "no complete ODPT train run matches the route rail arrival: "
            f"route={route_arrival_minute}, candidates={resolved_arrivals}",
        )
    if len(matching) != 1:
        raise TrainRouteIdentityError(
            "rail_odpt_run_ambiguous",
            "multiple complete ODPT trains match the route rail arrival: "
            f"route={route_arrival_minute}, "
            f"trains={[run.train_number for run in matching]}",
        )
    return matching[0]


def _resolve_odpt_run_for_train(
    stops: list[dict[str, str]],
    *,
    train_number: str,
    ready_minute: int,
    target: dict[str, Any],
    timetable_manager: Any,
    day_type: Any,
) -> tuple[_ResolvedOdptRailRun, float]:
    first_scheduled_departure: int | None = None
    first_actual_departure: float | None = None
    final_scheduled_arrival: int | None = None
    final_actual_arrival: float | None = None
    previous_actual_arrival: float | None = None

    for index in range(len(stops) - 1):
        current_id = stops[index]["odpt_id"]
        next_id = stops[index + 1]["odpt_id"]
        records = [
            record
            for record in _dedupe_train_records(target.get(current_id) or [])
            if record.get("next_sta") == next_id
            and _calendar_matches(record.get("calendar"), day_type)
            and _required_text(record.get("train_num"), "train_num") == train_number
        ]
        if len(records) != 1:
            raise TrainRouteIdentityError(
                "rail_odpt_run_segment_missing",
                "the selected ODPT train does not uniquely cover the route segment: "
                f"train={train_number}, {current_id}->{next_id}, matches={len(records)}",
            )
        record = records[0]
        scheduled_departure = _required_int(record.get("dep"), "dep")
        scheduled_arrival = _required_int(record.get("arr"), "arr")
        if scheduled_arrival < scheduled_departure:
            raise TrainRouteIdentityError(
                "rail_odpt_clock_invalid",
                f"ODPT train segment goes backwards in time: {scheduled_departure}->{scheduled_arrival}",
            )

        actual_departure = _actual_train_minute(
            timetable_manager,
            current_id,
            train_number,
            scheduled_departure,
        )
        actual_arrival = _actual_train_minute(
            timetable_manager,
            current_id,
            train_number,
            scheduled_arrival,
        )
        if index == 0 and actual_departure < ready_minute:
            raise TrainRouteIdentityError(
                "rail_odpt_run_departed",
                f"selected ODPT train already departed: {actual_departure} < {ready_minute}",
            )
        if previous_actual_arrival is not None and actual_departure < previous_actual_arrival:
            raise TrainRouteIdentityError(
                "rail_odpt_run_discontinuous",
                "selected ODPT train timetable is discontinuous: "
                f"train={train_number}, previous_arrival={previous_actual_arrival}, "
                f"departure={actual_departure}",
            )

        if first_scheduled_departure is None:
            first_scheduled_departure = scheduled_departure
            first_actual_departure = actual_departure
        final_scheduled_arrival = scheduled_arrival
        final_actual_arrival = actual_arrival
        previous_actual_arrival = actual_arrival

    if (
        first_scheduled_departure is None
        or first_actual_departure is None
        or final_scheduled_arrival is None
        or final_actual_arrival is None
    ):
        raise TrainRouteIdentityError(
            "rail_odpt_run_empty",
            f"ODPT train run contains no segments: train={train_number}",
        )
    return (
        _ResolvedOdptRailRun(
            train_number=train_number,
            scheduled_departure_minute=first_scheduled_departure,
            scheduled_arrival_minute=final_scheduled_arrival,
            actual_departure_minute=first_actual_departure,
            actual_arrival_minute=final_actual_arrival,
        ),
        final_actual_arrival,
    )


def _resolve_static_trip(
    static_gtfs: StaticTrainGtfs,
    *,
    station_codes: list[str],
    scheduled_departure_minute: int,
    scheduled_arrival_minute: int,
    step_id: str,
) -> tuple[StaticTrainTrip, tuple[StaticTrainStop, ...]]:
    if len(station_codes) < 2:
        raise TrainRouteIdentityError(
            "rail_static_stops_missing",
            f"rail step {step_id} must contain at least two station codes",
        )

    matches: list[tuple[StaticTrainTrip, tuple[StaticTrainStop, ...]]] = []
    for trip in static_gtfs.trips.values():
        trip_station_codes = [
            (stop.stop_code or "").strip()
            for stop in trip.stops
        ]
        starts = [
            index
            for index in range(
                0,
                len(trip_station_codes) - len(station_codes) + 1,
            )
            if trip_station_codes[index : index + len(station_codes)]
            == station_codes
        ]
        if not starts:
            continue
        if len(starts) != 1:
            raise TrainRouteIdentityError(
                "rail_static_segment_ambiguous",
                f"static trip {trip.trip_id} contains the route station-code "
                "sequence more than once",
            )
        start = starts[0]
        segment = tuple(
            trip.stops[start : start + len(station_codes)]
        )
        origin = segment[0]
        destination = segment[-1]
        if origin.departure_time is None or destination.arrival_time is None:
            continue
        static_departure = _clock_to_minute(
            origin.departure_time,
            label=f"static trip {trip.trip_id} departure_time",
        )
        static_arrival = _clock_to_minute(
            destination.arrival_time,
            label=f"static trip {trip.trip_id} arrival_time",
        )
        if (
            static_departure == scheduled_departure_minute
            and static_arrival == scheduled_arrival_minute
        ):
            matches.append((trip, segment))

    if not matches:
        raise TrainRouteIdentityError(
            "rail_static_trip_not_found",
            "no static GTFS trip exactly matches the ODPT train run: "
            f"step={step_id}, station_codes={station_codes}, "
            f"departure={scheduled_departure_minute}, "
            f"arrival={scheduled_arrival_minute}",
        )
    if len(matches) != 1:
        raise TrainRouteIdentityError(
            "rail_static_trip_ambiguous",
            "multiple static GTFS trips exactly match the ODPT train run: "
            f"step={step_id}, "
            f"trip_ids={[trip.trip_id for trip, _ in matches]}",
        )
    return matches[0]


def _actual_train_minute(
    timetable_manager: Any,
    station_id: str,
    train_number: str,
    scheduled_minute: int,
) -> float:
    delays = getattr(timetable_manager, "realtime_delays", None)
    if not isinstance(delays, dict):
        raise TrainRouteIdentityError(
            "rail_delay_state_invalid",
            "timetable manager realtime_delays must be a dict",
        )
    raw_delay = delays.get(train_number, 0)
    if not isinstance(raw_delay, (int, float)):
        raise TrainRouteIdentityError(
            "rail_delay_value_invalid",
            f"train delay must be numeric: train={train_number}, delay={raw_delay!r}",
        )
    delay_minutes = float(raw_delay) / 60.0

    status_text = getattr(timetable_manager, "train_status_text", None)
    if not isinstance(status_text, dict):
        raise TrainRouteIdentityError(
            "rail_status_state_invalid",
            "timetable manager train_status_text must be a dict",
        )
    if delay_minutes == 0:
        railway_id = _railway_id_from_station_id(station_id)
        if railway_id is not None and "遅延" in str(status_text.get(railway_id, "")):
            delay_minutes = 10.0
    return scheduled_minute + delay_minutes


def _railway_id_from_station_id(station_id: str) -> str | None:
    if "Toei." not in station_id:
        return None
    parts = station_id.split(".")
    if len(parts) < 2:
        return None
    return f"odpt.Railway:Toei.{parts[1]}"


def _dedupe_train_records(records: list[Any]) -> list[dict[str, Any]]:
    unique: dict[tuple[Any, ...], dict[str, Any]] = {}
    for raw in records:
        if not isinstance(raw, dict):
            raise TrainRouteIdentityError(
                "rail_odpt_record_invalid",
                f"ODPT train timetable record must be an object: {raw!r}",
            )
        key = (
            raw.get("dep"),
            raw.get("arr"),
            raw.get("next_sta"),
            raw.get("train_num"),
        )
        unique[key] = raw
    return list(unique.values())


def _required_text(value: Any, label: str) -> str:
    if not isinstance(value, str):
        raise TrainRouteIdentityError(
            "rail_identity_text_missing",
            f"{label} must be a string: {value!r}",
        )
    normalized = value.strip()
    if not normalized:
        raise TrainRouteIdentityError(
            "rail_identity_text_missing",
            f"{label} must not be empty",
        )
    return normalized


def _required_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TrainRouteIdentityError(
            "rail_identity_number_missing",
            f"{label} must be numeric: {value!r}",
        )
    integer = int(value)
    if integer != value:
        raise TrainRouteIdentityError(
            "rail_identity_number_invalid",
            f"{label} must be an integer minute: {value!r}",
        )
    return integer


def _minute_to_clock(value: float) -> str:
    if value < 0:
        raise TrainRouteIdentityError(
            "rail_identity_clock_invalid",
            f"train minute must not be negative: {value}",
        )
    # Route step clocks are minute-granularity. The existing identity matching
    # also compares int(actual_arrival), so preserve that same truncation
    # semantics for sub-minute realtime delays.
    minute = int(value)
    return f"{minute // 60:02d}:{minute % 60:02d}"


def _clock_to_minute(value: str, *, label: str) -> int:
    parts = value.strip().split(":")
    if len(parts) < 2:
        raise TrainRouteIdentityError(
            "rail_identity_clock_invalid",
            f"{label} is invalid: {value!r}",
        )
    try:
        hour = int(parts[0])
        minute = int(parts[1])
    except ValueError as error:
        raise TrainRouteIdentityError(
            "rail_identity_clock_invalid",
            f"{label} is invalid: {value!r}",
        ) from error
    if hour < 0 or minute < 0 or minute >= 60:
        raise TrainRouteIdentityError(
            "rail_identity_clock_invalid",
            f"{label} is invalid: {value!r}",
        )
    return hour * 60 + minute
