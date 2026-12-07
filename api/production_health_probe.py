"""Public API contract checks shared by scheduled monitoring and GTFS releases."""

import json
import re
import socket
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone


JST = timezone(timedelta(hours=9), "JST")
SHA256 = re.compile(r"[a-f0-9]{64}")
GTFS_VERSION_HEADER = "X-ToeiGo-GTFS-SHA256"
PROBE_ROUTE_ID = "070"
PROBE_FARE_POLICY = "tokyo_toei_transport_pass"


class ProbeFailure(RuntimeError):
    def __init__(self, path, reason, *, status=None, loading_status=None, seconds=None):
        super().__init__(f"{path}: {reason}")
        self.details = {
            "path": path, "reason": reason, "http_status": status,
            "loading_status": loading_status, "seconds": seconds,
        }


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_json(base_url, path, timeout, payload=None):
    started = time.monotonic()
    request = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Accept": "application/json", "Content-Type": "application/json",
                 "X-App-City": "tokyo", "Cache-Control": "no-cache"},
    )
    try:
        with urllib.request.build_opener(_RejectRedirects()).open(request, timeout=timeout) as response:
            raw = response.read(1024 * 1024 + 1)
            status, headers = response.status, response.headers
    except urllib.error.HTTPError as error:
        # A readiness 503 still carries a useful public loading status.
        try:
            with error:
                raw = error.read(256) if error.code == 503 else b""
        except OSError as body_error:
            raise ProbeFailure(path, "unreadable_error_body", status=error.code,
                               seconds=time.monotonic() - started) from body_error
        raise ProbeFailure(path, "http_error", status=error.code,
                           loading_status=_loading_status(raw),
                           seconds=time.monotonic() - started) from error
    except (OSError, urllib.error.URLError) as error:
        reason = "timeout" if isinstance(
            getattr(error, "reason", error), (TimeoutError, socket.timeout)
        ) else "transport_error"
        raise ProbeFailure(path, reason, seconds=time.monotonic() - started) from error
    elapsed = time.monotonic() - started
    if elapsed > timeout:
        raise ProbeFailure(path, "timeout", status=status, seconds=elapsed)
    if status != 200:
        raise ProbeFailure(path, "unexpected_http_status", status=status, seconds=elapsed)
    try:
        if len(raw) > 1024 * 1024:
            raise ValueError("response too large")
        body = json.loads(raw)
        if not isinstance(body, dict):
            raise ValueError("expected object")
    except (UnicodeError, ValueError) as error:
        raise ProbeFailure(path, "invalid_json", status=status, seconds=elapsed) from error
    return body, headers, elapsed


def _loading_status(raw):
    try:
        body = json.loads(raw)
    except (UnicodeError, ValueError):
        return None
    status = body.get("status") if isinstance(body, dict) else None
    return status if status in ("starting", "failed", "ready") else None


def check_readiness(base_url, *, path="/healthz", timeout=25, expected_sha256=None):
    body, _, elapsed = fetch_json(base_url, path, timeout)
    version = body.get("gtfs_sha256")
    ready = body.get("ok") is True if path == "/healthz" else body.get("city") == "tokyo"
    if (
        not ready or body.get("status") != "ready"
        or not isinstance(version, str) or SHA256.fullmatch(version) is None
        or (expected_sha256 is not None and expected_sha256 != version)
    ):
        status = body.get("status")
        raise ProbeFailure(path, "readiness_contract_or_version", status=200,
                           loading_status=status if status in ("starting", "failed", "ready") else None,
                           seconds=elapsed)
    return {"path": path, "http_status": 200, "loading_status": "ready",
            "seconds": elapsed, "gtfs_sha256": version}


def verify_published_routes(base_url, expected_sha256, *, now=None, timeout=75):
    deadline = time.monotonic() + timeout

    def remaining(path):
        value = deadline - time.monotonic()
        if value <= 0:
            raise ProbeFailure(path, "release_probe_deadline")
        return min(25, value)

    observations = [
        check_readiness(base_url, path=path, timeout=remaining(path), expected_sha256=expected_sha256)
        for path in ("/healthz", "/warmup")
    ]
    today = (now or datetime.now(JST)).astimezone(JST).date().isoformat()
    body, headers, elapsed = fetch_json(base_url, "/route", remaining("/route"), {
        "alat": 35.710941, "alon": 139.795197, "blat": 35.714891, "blon": 139.842325,
        "target_date_str": today, "start_time": "10:00", "pref": "fewTransfers",
        "transport_scope": ["toei_bus"], "limit": 5,
    })
    if headers.get(GTFS_VERSION_HEADER) != expected_sha256:
        raise ProbeFailure("/route", "route_version_mismatch", status=200, seconds=elapsed)
    candidates = body.get("candidates")
    if not isinstance(candidates, list):
        raise ProbeFailure("/route", "invalid_candidates", status=200, seconds=elapsed)
    for candidate in candidates:
        if not isinstance(candidate, dict) or not isinstance(candidate.get("steps"), list):
            raise ProbeFailure("/route", "invalid_candidate", status=200, seconds=elapsed)
        if any(not isinstance(step, dict) for step in candidate["steps"]):
            raise ProbeFailure("/route", "invalid_route_step", status=200, seconds=elapsed)
        rides = [step for step in candidate.get("steps", []) if step.get("kind") in ("bus", "rail")]
        duration = candidate.get("total_time")
        if (
            len(rides) == 1 and rides[0].get("route_id") == PROBE_ROUTE_ID
            and rides[0].get("trip_id") and type(duration) in (int, float) and 10 <= duration <= 90
        ):
            break
    else:
        raise ProbeFailure("/route", "representative_bus_route_or_duration", status=200, seconds=elapsed)
    fares, _, fare_seconds = fetch_json(
        base_url, "/fare/apply", remaining("/fare/apply"),
        {"policy_id": PROBE_FARE_POLICY, "candidates": [candidate]},
    )
    quotes = fares.get("candidates")
    fare = quotes[0].get("fare") if (
        isinstance(quotes, list) and len(quotes) == 1 and isinstance(quotes[0], dict)
    ) else None
    if (
        not isinstance(fare, dict) or fare.get("policyId") != PROBE_FARE_POLICY or fare.get("status") != "available"
        or type(fare.get("effectiveFareYen")) is not int or fare["effectiveFareYen"] != 0
    ):
        raise ProbeFailure("/fare/apply", "unexpected_pass_fare", status=200, seconds=fare_seconds)
    return {"readiness": observations, "route_id": PROBE_ROUTE_ID, "duration_minutes": duration,
            "pass_fare_yen": 0, "route_seconds": elapsed, "service_date": today, "fare_seconds": fare_seconds}
