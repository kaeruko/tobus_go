from __future__ import annotations

import unittest
from copy import deepcopy
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.route_endpoint import register_route_endpoint, _temporarily_hide_transit_walk_geometry
from route_engine import (
    RouteCandidate,
    RouteContractError,
    RoutePreference,
    RouteSearchLimitError,
    RouteSearchResult,
)


class _RecordingEngine:
    def __init__(self, result=None, error: Exception | None = None) -> None:
        self.result = result or RouteSearchResult(candidates=[])
        self.error = error
        self.requests = []

    def search(self, request):
        self.requests.append(request)
        if self.error is not None:
            raise self.error
        return self.result


def _client(
    engine: _RecordingEngine, *, raise_server_exceptions: bool = True,
    city_key: str | None = None,
):
    app = FastAPI()
    if city_key is not None:
        app.state.city_key = city_key
    app.state.loading_status = "ready"
    app.state.route_engine = engine
    register_route_endpoint(app, warmup_message="warming up")
    return TestClient(app, raise_server_exceptions=raise_server_exceptions)


def _payload(**overrides):
    value = {
        "alat": 35.0,
        "alon": 139.0,
        "blat": 35.1,
        "blon": 139.1,
        "pref": "shortTime",
        "start_time": "09:55",
        "target_date_str": "2026-09-04",
    }
    value.update(overrides)
    return value


class SharedRouteEndpointTest(unittest.TestCase):
    def test_temporary_walk_map_projection_only_changes_mixed_geometry(self):
        walk = {"kind": "walk", "points": [[35, 139], [35.001, 139]]}
        bus = {"kind": "bus", "points": [[35.001, 139], [35.002, 139]]}
        rail = {"kind": "rail", "points": [[35.002, 139], [35.003, 139]]}
        payload = {"candidates": [
            {"route_geometry": [walk, bus, walk, rail], "steps": [{"kind": "walk"}],
             "points": [[35, 139], [35.003, 139]], "total_time": 20,
             "walking_distance_meters": 123, "fare": {"amount": 210}},
            {"route_geometry": [walk], "total_time": 5},
            {"route_geometry": [rail], "total_time": 8},
            {"points": [[35, 139], [35.001, 139]]},
        ], "meta": {"test": True}}
        expected = deepcopy(payload)
        expected["candidates"][0]["route_geometry"] = [bus, rail]
        _temporarily_hide_transit_walk_geometry(payload)
        self.assertEqual(payload, expected)

    def test_temporary_walk_map_capability_is_exact_and_preserves_other_fields(self):
        walk = {"kind": "walk", "points": [[35, 139], [35.001, 139]]}
        bus = {"kind": "bus", "points": [[35.001, 139], [35.002, 139]]}
        original = {"candidates": [
            {"route_geometry": [walk, bus], "steps": [{"kind": "walk"}],
             "points": [[35, 139], [35.002, 139]], "total_time": 20,
             "walking_distance_meters": 123, "fare": {"amount": 210}},
            {"route_geometry": [walk], "total_time": 5},
        ], "meta": {}}
        for flag, city, capability, hidden in (
            ("1", "tokyo", None, True),
            ("1", "tokyo", "unknown", True),
            ("1", "tokyo", "nonblocking-v1", False),
            ("0", "tokyo", None, False),
            ("1", "sendai", None, False),
        ):
            with self.subTest(flag=flag, city=city, capability=capability):
                expected = deepcopy(original)
                if hidden:
                    expected["candidates"][0]["route_geometry"] = [bus]
                with patch.dict("os.environ", {"TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY": flag}):
                    client = _client(_RecordingEngine(), city_key=city)
                    headers = {} if capability is None else {"X-ToeiGo-Walk-Display": capability}
                    with patch("app.route_endpoint.serialize_route_result",
                               return_value=deepcopy(original)):
                        response = client.post("/route", json=_payload(), headers=headers)
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json(), expected)

    def test_old_walk_only_protocol_retains_points_without_new_identity(self):
        payload = {"candidates": [{"route_geometry": [{
            "kind": "walk", "points": [[35, 139], [35.001, 139]],
            "end_station_id": "odpt.Station:fixture",
            "end_facility_id": "osm-relation-99",
        }]}]}
        _temporarily_hide_transit_walk_geometry(payload)
        self.assertEqual(payload, {"candidates": [{"route_geometry": [{
            "kind": "walk", "points": [[35, 139], [35.001, 139]],
        }]}]})

    def test_temporary_walk_map_flag_invalid_fails_at_registration(self):
        with patch.dict("os.environ", {"TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY": "true"}):
            with self.assertRaisesRegex(ValueError, "must be 0 or 1"):
                _client(_RecordingEngine(), city_key="tokyo")

    def test_api_alias_is_normalized_before_engine_call(self) -> None:
        engine = _RecordingEngine()
        response = _client(engine).post("/route", json=_payload())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"candidates": [], "meta": {}})
        self.assertEqual(engine.requests[0].preference, RoutePreference.FASTEST)

    def test_bus_only_flag_is_forwarded_to_engine(self) -> None:
        engine = _RecordingEngine()
        response = _client(engine).post(
            "/route",
            json=_payload(bus_only=True),
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(engine.requests[0].bus_only)

    def test_bus_only_defaults_to_false(self) -> None:
        engine = _RecordingEngine()
        response = _client(engine).post("/route", json=_payload())
        self.assertEqual(response.status_code, 200)
        self.assertFalse(engine.requests[0].bus_only)

    def test_unknown_preference_is_422_without_fallback(self) -> None:
        engine = _RecordingEngine()
        response = _client(engine).post(
            "/route",
            json=_payload(pref="unknown"),
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "unsupported_route_preference",
        )
        self.assertEqual(engine.requests, [])

    def test_unavailable_fare_scope_does_not_run_normal_search(self) -> None:
        engine = _RecordingEngine()
        for policy_id in ("unsupported_fixture_pass", "sendai_fureai_pass", "sendai_keiro_pass"):
            with self.subTest(policy_id=policy_id):
                response = _client(engine, city_key="sendai").post(
                    "/route", json=_payload(fare_policy_id=policy_id),
                )
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["detail"]["code"], "invalid_route_input")
        self.assertEqual(engine.requests, [])

    def test_fare_scope_id_is_not_coerced_from_a_number(self) -> None:
        engine = _RecordingEngine()
        response = _client(engine).post("/route", json=_payload(fare_policy_id=123))
        self.assertEqual(response.status_code, 422)
        self.assertEqual(engine.requests, [])

    def test_tokyo_metro_omission_includes_estimated_connections(self) -> None:
        # Same Android search parameters as the Kita-ayase -> Shibuya report.
        engine = _RecordingEngine()
        response = _client(engine, city_key="tokyo").post(
            "/route", json=_payload(
                alat=35.777013499999995, alon=139.83210119999998,
                blat=35.6580339, blon=139.7016358,
                pref="fewTransfers", transport_scope=["tokyo_metro"],
                start_time="12:38", target_date_str="2026-11-05",
            ),
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(len(engine.requests), 1)
        request = engine.requests[0]
        self.assertEqual(request.transport_scope, frozenset(("tokyo_metro",)))
        self.assertTrue(request.accept_experimental_transfer_model)
        self.assertEqual(request.departure_at.strftime("%Y-%m-%d %H:%M"), "2026-11-05 12:38")
        self.assertEqual(request.preference, RoutePreference.FEWEST_TRANSFERS)

    def test_tokyo_metro_explicit_estimated_transfer_flag_wins(self) -> None:
        for flag in (False, True):
            with self.subTest(flag=flag):
                engine = _RecordingEngine()
                response = _client(engine, city_key="tokyo").post(
                    "/route", json=_payload(
                        transport_scope=["tokyo_metro"],
                        accept_experimental_transfer_model=flag,
                    ),
                )
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(len(engine.requests), 1)
                self.assertIs(engine.requests[0].accept_experimental_transfer_model, flag)

    def test_tokyo_non_metro_keeps_default_off(self) -> None:
        for scope in (None, ["toei_bus"], ["toei_subway"], ["toei_bus", "toei_subway"]):
            with self.subTest(scope=scope):
                engine = _RecordingEngine()
                body = _payload() if scope is None else _payload(transport_scope=scope)
                response = _client(engine, city_key="tokyo").post("/route", json=body)
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(len(engine.requests), 1)
                self.assertFalse(engine.requests[0].accept_experimental_transfer_model)

    def test_non_tokyo_scope_does_not_inherit_metro_default(self) -> None:
        engine = _RecordingEngine()
        response = _client(engine, city_key="sendai").post(
            "/route", json=_payload(transport_scope=["tokyo_metro"]),
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(engine.requests[0].accept_experimental_transfer_model)

    def test_tokyo_estimated_transfer_input_remains_strict(self) -> None:
        for invalid in ("true", 1, None):
            with self.subTest(invalid=invalid):
                engine = _RecordingEngine()
                response = _client(engine, city_key="tokyo").post(
                    "/route", json=_payload(
                        transport_scope=["tokyo_metro"],
                        accept_experimental_transfer_model=invalid,
                    ),
                )
                self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(engine.requests, [])

    def test_tokyo_toei_pass_rejects_metro_scope_before_search(self) -> None:
        engine = _RecordingEngine()
        response = _client(engine, city_key="tokyo").post(
            "/route",
            json=_payload(
                transport_scope=["toei_subway", "tokyo_metro"],
                fare_policy_id="tokyo_toei_transport_pass",
            ),
        )
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(response.json()["detail"]["code"], "invalid_route_input")
        self.assertIn("cannot be used with Tokyo Metro", response.json()["detail"]["message"])
        self.assertEqual(engine.requests, [])

    def test_reviewed_quote_mismatch_fails_without_public_repricing(self) -> None:
        for policy_id, quoted_policy, status in (
            ("sendai_fureai_pass", "sendai_fureai_pass", "unavailable"),
            ("sendai_keiro_pass", "sendai_keiro_pass", "available"),
            ("sendai_keiro_pass", "sendai_fureai_pass", "unavailable"),
        ):
            with self.subTest(policy_id=policy_id, quoted_policy=quoted_policy, status=status):
                candidate = RouteCandidate.from_mapping({
                    "id": "fixture", "lines": ["bus"], "boards": 1, "transfers": 0,
                    "total_time": 1, "walking_distance_meters": 0, "walking_segment_count": 0,
                    "steps": [{"kind": "bus", "title": "bus", "from_": "A", "to": "B", "minutes": 1}],
                    "points": [], "arrival_time": "09:56",
                    "fare": {"policyId": quoted_policy, "status": status},
                })
                engine = _RecordingEngine(RouteSearchResult(candidates=[candidate]))
                engine.for_fare_policy = lambda selected: engine
                engine.verified_quote_policy_statuses = {
                    "sendai_fureai_pass": "available", "sendai_keiro_pass": "unavailable",
                }
                response = _client(engine, city_key="sendai").post(
                    "/route", json=_payload(fare_policy_id=policy_id),
                )
                self.assertEqual(response.status_code, 500, response.text)
                self.assertEqual(response.json()["detail"]["code"], "route_contract_violation")
                self.assertEqual(len(engine.requests), 1)

    def test_search_safety_limit_is_503_with_diagnostic(self) -> None:
        engine = _RecordingEngine(error=RouteSearchLimitError("visited=100"))
        response = _client(engine).post("/route", json=_payload())
        self.assertEqual(response.status_code, 503)
        detail = response.json()["detail"]
        self.assertEqual(detail["code"], "route_search_limit")
        self.assertEqual(detail["diagnostic"], "visited=100")

    def test_contract_failure_is_500(self) -> None:
        engine = _RecordingEngine(error=RouteContractError("broken candidate"))
        response = _client(engine).post("/route", json=_payload())
        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json()["detail"]["code"],
            "route_contract_violation",
        )

    def test_unclassified_runtime_error_is_not_rewritten_as_422(self) -> None:
        engine = _RecordingEngine(error=RuntimeError("internal failure"))
        response = _client(
            engine,
            raise_server_exceptions=False,
        ).post("/route", json=_payload())
        self.assertEqual(response.status_code, 500)


if __name__ == "__main__":
    unittest.main()
