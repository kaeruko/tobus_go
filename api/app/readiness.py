import re

from fastapi.responses import JSONResponse


GTFS_VERSION_HEADER = "X-ToeiGo-GTFS-SHA256"
_SHA256 = re.compile(r"[a-f0-9]{64}")


def validated_gtfs_version(state):
    version = getattr(state, "validated_gtfs_sha256", None)
    if getattr(state, "loading_status", None) == "ready" and isinstance(version, str) and _SHA256.fullmatch(version):
        return version
    return None


def readiness_payload(state, *, warmup=False, failed=False):
    status = getattr(state, "loading_status", "starting")
    version = validated_gtfs_version(state)
    if failed or status == "failed":
        status = "failed"
    elif status != "ready" or (
        getattr(state, "runtime_mode", None) == "lambda"
        and getattr(state, "city_key", None) == "tokyo"
        and version is None
    ):
        status = "starting"
    ready = status == "ready"
    payload = {"status": status}
    if warmup:
        payload["city"] = state.city_key
    else:
        payload["ok"] = ready
    if ready and version:
        payload["gtfs_sha256"] = version
    stage = getattr(state, "gtfs_stage_manifest_sha256", None)
    release = getattr(state, "gtfs_release_sha256", None)
    if ready and version and isinstance(release, str) and _SHA256.fullmatch(release):
        payload["gtfs_release_sha256"] = release
    elif ready and version and isinstance(stage, str) and _SHA256.fullmatch(stage):
        payload["gtfs_stage_manifest_sha256"] = stage
    return (200 if ready else 503), payload


def readiness_response(state, *, warmup=False):
    code, payload = readiness_payload(state, warmup=warmup)
    return JSONResponse(payload, status_code=code, headers={"Cache-Control": "no-store"})
