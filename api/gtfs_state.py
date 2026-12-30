from __future__ import annotations

import gzip
import hashlib
import json
import os
import pickle
import re
import shutil
import tempfile
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Mapping

from gtfs_loader import GtfsRepository, LEGACY_GTFS_SCHEMA_VERSION, TOEI_GTFS_SCHEMA_VERSION


# The deployed manifest/publication contract remains v2 until the full
# topology and API migration is ready. v3 generation is explicit/offline.
GTFS_STATE_SCHEMA_VERSION = LEGACY_GTFS_SCHEMA_VERSION
_COMPILED_STATE_SUFFIX = ".pkl.gz"
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_PREBUILT_KEY_RE = re.compile(r"deployments/prebuilt/([0-9a-f]{64})/app_data\.pkl")
_REQUIRED_PAYLOAD_KEYS = {
    "trips",
    "stop_times",
    "stop_time_boarding",
    "stops",
    "routes",
    "route_name_to_id",
    "timetable_index",
    "service_calendar",
    "service_exceptions",
}


class CompiledGtfsStateError(RuntimeError):
    pass


@dataclass(frozen=True)
class CompiledGtfsArtifact:
    path: str
    sha256: str
    source_sha256: str
    schema_version: int
    record_counts: dict[str, int]


@dataclass(frozen=True)
class LambdaCompiledAssets:
    prebuilt_path: str
    compiled_state_path: str
    source_sha256: str
    rebuild_bus_topology: bool = False


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prebuilt_key_sha256(key: str) -> str | None:
    matched = _PREBUILT_KEY_RE.fullmatch(key)
    return matched[1] if matched else None


def _require_sha256(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
        raise CompiledGtfsStateError(f"{field_name} must be a lowercase SHA-256 hex string")
    return value


def _record_counts(payload: Mapping[str, Any]) -> dict[str, int]:
    stop_times = payload["stop_times"]
    return {
        "stops": len(payload["stops"]),
        "routes": len(payload["routes"]),
        "trips": len(payload["trips"]),
        "stop_times": sum(len(rows) for rows in stop_times.values()),
        "timetable_keys": len(payload["timetable_index"]),
        "service_calendar": len(payload["service_calendar"]),
        "service_exception_dates": len(payload["service_exceptions"]),
    }


def _boarding_metadata(stop_times, boarding):
    if not isinstance(boarding, Mapping) or set(boarding) != set(stop_times):
        raise CompiledGtfsStateError('Compiled GTFS boarding trip scope mismatch')
    result = {}
    for trip_id, rows in stop_times.items():
        flags = boarding[trip_id]
        if not isinstance(flags, Mapping) or set(flags) != set(rows):
            raise CompiledGtfsStateError(f'Compiled GTFS boarding occurrence scope mismatch: {trip_id}')
        for sequence, value in flags.items():
            if (type(value) is not tuple or len(value) != 2
                    or any(type(flag) is not int or flag not in (0, 1, 2, 3) for flag in value)):
                raise CompiledGtfsStateError(f'Compiled GTFS boarding metadata invalid: {trip_id} sequence={sequence}')
        result[trip_id] = dict(flags)
    return result


def _strict_equal(actual: Any, expected: Any) -> bool:
    """Versioned diagnostics must not treat bools or floats as integer counts."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _strict_equal(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, tuple):
        return len(actual) == len(expected) and all(
            _strict_equal(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


def repository_state_payload(
    repository: GtfsRepository,
    source_sha256: str,
) -> dict[str, Any]:
    if not repository.is_loaded:
        raise CompiledGtfsStateError("GTFS repository must be loaded before serialization")
    source_sha256 = _require_sha256(source_sha256, "source_sha256")

    schema_version = repository.schema_version
    validation = None
    if schema_version == TOEI_GTFS_SCHEMA_VERSION:
        # Check the original types, not a normalized copy that could conceal
        # malformed nested structures.
        from toei_gtfs_input import ToeiGtfsInputError, validate_toei_payload

        raw_payload = {key: getattr(repository, key) for key in _REQUIRED_PAYLOAD_KEYS}
        try:
            validation = validate_toei_payload(raw_payload)
        except ToeiGtfsInputError as error:
            raise CompiledGtfsStateError(f"Invalid GTFS v3 payload: {error}") from error
        if not _strict_equal(repository.input_validation, validation):
            raise CompiledGtfsStateError("GTFS v3 input validation metadata mismatch")
    elif schema_version != GTFS_STATE_SCHEMA_VERSION:
        raise CompiledGtfsStateError(f"Unsupported GTFS schema: {schema_version!r}")

    payload: dict[str, Any] = {
        "trips": dict(repository.trips),
        "stop_times": {
            trip_id: dict(rows) for trip_id, rows in repository.stop_times.items()
        },
        "stop_time_boarding": _boarding_metadata(repository.stop_times, repository.stop_time_boarding),
        "stops": dict(repository.stops),
        "routes": dict(repository.routes),
        "route_name_to_id": dict(repository.route_name_to_id),
        "timetable_index": {
            key: list(rows) for key, rows in repository.timetable_index.items()
        },
        "service_calendar": dict(repository.service_calendar),
        "service_exceptions": {
            date: dict(rows) for date, rows in repository.service_exceptions.items()
        },
    }
    counts = _record_counts(payload)
    if counts["stops"] <= 0 or counts["routes"] <= 0 or counts["trips"] <= 0:
        raise CompiledGtfsStateError(f"GTFS repository has invalid record counts: {counts}")
    if counts["stop_times"] <= 0:
        raise CompiledGtfsStateError("GTFS repository has no stop times")

    result = {
        "schema_version": schema_version,
        "feed_id": repository.feed_id,
        "source_sha256": source_sha256,
        "record_counts": counts,
        "payload": payload,
    }
    if schema_version == TOEI_GTFS_SCHEMA_VERSION:
        result["input_validation"] = validation
    return result


def hydrate_repository_state(
    repository: GtfsRepository,
    state: Mapping[str, Any],
    *,
    expected_source_sha256: str,
) -> None:
    if repository.is_loaded:
        raise CompiledGtfsStateError(
            f"GTFS repository {repository.feed_id!r} is already loaded from {repository.source_dir}"
        )
    if not isinstance(state, Mapping):
        raise CompiledGtfsStateError("Compiled GTFS state root must be an object")

    schema_version = state.get("schema_version")
    expected_schema = repository.schema_version
    if (type(schema_version) is not int or schema_version != expected_schema
            or schema_version not in (GTFS_STATE_SCHEMA_VERSION, TOEI_GTFS_SCHEMA_VERSION)):
        raise CompiledGtfsStateError(
            "Compiled GTFS state schema mismatch: "
            f"expected={expected_schema}, actual={schema_version!r}"
        )

    feed_id = state.get("feed_id")
    if feed_id != repository.feed_id:
        raise CompiledGtfsStateError(
            f"Compiled GTFS feed mismatch: expected={repository.feed_id!r}, actual={feed_id!r}"
        )

    expected_source_sha256 = _require_sha256(
        expected_source_sha256,
        "expected_source_sha256",
    )
    source_sha256 = _require_sha256(state.get("source_sha256"), "source_sha256")
    if source_sha256 != expected_source_sha256:
        raise CompiledGtfsStateError(
            "Compiled GTFS source mismatch: "
            f"expected={expected_source_sha256}, actual={source_sha256}"
        )

    payload = state.get("payload")
    if not isinstance(payload, Mapping):
        raise CompiledGtfsStateError("Compiled GTFS state payload must be an object")
    missing = sorted(_REQUIRED_PAYLOAD_KEYS.difference(payload))
    if missing:
        raise CompiledGtfsStateError(
            "Compiled GTFS state payload is missing keys: " + ", ".join(missing)
        )

    validation = None
    if schema_version == TOEI_GTFS_SCHEMA_VERSION:
        from toei_gtfs_input import ToeiGtfsInputError, validate_toei_payload

        try:
            validation = validate_toei_payload(payload)
        except ToeiGtfsInputError as error:
            raise CompiledGtfsStateError(f"Invalid GTFS v3 payload: {error}") from error
        if not _strict_equal(state.get("input_validation"), validation):
            raise CompiledGtfsStateError("Compiled GTFS v3 input validation metadata mismatch")

    materialized: dict[str, Any] = {}
    for key in _REQUIRED_PAYLOAD_KEYS:
        value = payload[key]
        if not isinstance(value, Mapping):
            raise CompiledGtfsStateError(f"Compiled GTFS payload {key!r} must be an object")
        materialized[key] = dict(value)

    stop_times = {
        trip_id: dict(rows) for trip_id, rows in materialized["stop_times"].items()
    }
    timetable_index = {
        key: list(rows) for key, rows in materialized["timetable_index"].items()
    }
    service_exceptions = {
        date: dict(rows)
        for date, rows in materialized["service_exceptions"].items()
    }
    materialized["stop_times"] = stop_times
    # v3's full semantic validator checked the same occurrence scope and
    # exact tuple/flag types above. Copy the rows without repeating that scan.
    # The v2 contract has no such full validation and keeps the existing check.
    materialized['stop_time_boarding'] = (
        {trip_id: dict(rows) for trip_id, rows in materialized['stop_time_boarding'].items()}
        if schema_version == TOEI_GTFS_SCHEMA_VERSION
        else _boarding_metadata(stop_times, materialized['stop_time_boarding'])
    )
    materialized["timetable_index"] = timetable_index
    materialized["service_exceptions"] = service_exceptions

    counts = _record_counts(materialized)
    expected_counts = state.get("record_counts")
    if not isinstance(expected_counts, Mapping):
        raise CompiledGtfsStateError("Compiled GTFS record_counts must be an object")
    normalized_expected_counts = {
        str(key): value for key, value in expected_counts.items()
    }
    if (normalized_expected_counts != counts
            or (schema_version == TOEI_GTFS_SCHEMA_VERSION
                and not _strict_equal(expected_counts, counts))):
        raise CompiledGtfsStateError(
            "Compiled GTFS record count mismatch: "
            f"expected={normalized_expected_counts}, actual={counts}"
        )
    if counts["stops"] <= 0 or counts["routes"] <= 0 or counts["trips"] <= 0:
        raise CompiledGtfsStateError(f"Compiled GTFS has invalid record counts: {counts}")
    if counts["stop_times"] <= 0:
        raise CompiledGtfsStateError("Compiled GTFS has no stop times")

    repository.trips = materialized["trips"]
    repository.stop_times = defaultdict(dict, stop_times)
    repository.stop_time_boarding = defaultdict(dict, materialized['stop_time_boarding'])
    repository.stops = materialized["stops"]
    repository.routes = materialized["routes"]
    repository.route_name_to_id = materialized["route_name_to_id"]
    repository.timetable_index = defaultdict(list, timetable_index)
    repository.service_calendar = materialized["service_calendar"]
    repository.service_exceptions = defaultdict(dict, service_exceptions)
    repository._active_service_cache = {}
    repository.source_dir = f"compiled:{source_sha256}"
    repository.input_validation = validation
    repository.is_loaded = True


def write_compiled_state(
    repository: GtfsRepository,
    *,
    source_sha256: str,
    output_path: str,
) -> CompiledGtfsArtifact:
    state = repository_state_payload(repository, source_sha256)
    output_dir = os.path.dirname(os.path.realpath(output_path))
    os.makedirs(output_dir, exist_ok=True)

    temporary_path = output_path + ".tmp"
    try:
        # The compiled object is addressed by the source GTFS SHA. Make its bytes
        # reproducible so a retry after a partial S3 publish produces the same
        # artifact checksum instead of failing because gzip embedded wall time.
        with open(temporary_path, "wb") as raw:
            with gzip.GzipFile(
                filename="",
                mode="wb",
                compresslevel=6,
                fileobj=raw,
                mtime=0,
            ) as compressed:
                pickle.dump(state, compressed, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(temporary_path, output_path)
    finally:
        try:
            os.remove(temporary_path)
        except FileNotFoundError:
            pass

    return CompiledGtfsArtifact(
        path=output_path,
        sha256=sha256_file(output_path),
        source_sha256=state["source_sha256"],
        schema_version=state["schema_version"],
        record_counts=dict(state["record_counts"]),
    )


def load_compiled_state(
    repository: GtfsRepository,
    path: str,
    *,
    expected_source_sha256: str,
    expected_record_counts: Mapping[str, int] | None = None,
) -> None:
    try:
        with gzip.open(path, "rb") as compressed:
            state = pickle.load(compressed)
    except Exception as error:
        raise CompiledGtfsStateError(
            f"Could not read compiled GTFS state from {path}"
        ) from error
    if expected_record_counts is not None and (
        not isinstance(state, Mapping) or state.get("record_counts") != expected_record_counts
    ):
        raise CompiledGtfsStateError("Compiled GTFS record counts do not match the manifest")
    hydrate_repository_state(
        repository,
        state,
        expected_source_sha256=expected_source_sha256,
    )



NATIVE_BUFFERED_STATE_MAX_BYTES = 256 * 1024 * 1024


def load_native_compiled_state_buffered(
    repository: GtfsRepository,
    path: str,
    *,
    expected_source_sha256: str,
    expected_record_counts: Mapping[str, int],
) -> None:
    """Explicit v3 bounded gzip-buffer reader; all semantic checks stay identical.

    Caller must verify the compressed artifact's exact SHA/size first. The
    decompressed buffer is bounded and released before hydration. Reading to
    EOF also verifies gzip's CRC; we never try the streaming reader on failure.
    """
    if repository.schema_version != TOEI_GTFS_SCHEMA_VERSION or repository.feed_id != "toei_bus":
        raise CompiledGtfsStateError("Buffered native state requires Toei GTFS v3")
    try:
        with gzip.open(path, "rb") as compressed:
            raw = compressed.read(NATIVE_BUFFERED_STATE_MAX_BYTES + 1)
        if len(raw) > NATIVE_BUFFERED_STATE_MAX_BYTES:
            raise CompiledGtfsStateError(
                f"Native compiled state exceeds {NATIVE_BUFFERED_STATE_MAX_BYTES} decompressed bytes")
        state = pickle.loads(raw)
        del raw
    except CompiledGtfsStateError:
        raise
    except Exception as error:
        raise CompiledGtfsStateError(f"Could not read buffered native GTFS state from {path}") from error
    if not isinstance(state, Mapping) or not _strict_equal(state.get("record_counts"), expected_record_counts):
        raise CompiledGtfsStateError("Compiled GTFS record counts do not match the manifest")
    hydrate_repository_state(repository, state, expected_source_sha256=expected_source_sha256)


def publish_compiled_repository(repository: GtfsRepository, staged: GtfsRepository) -> None:
    if repository.is_loaded:
        raise CompiledGtfsStateError(
            f"GTFS repository {repository.feed_id!r} is already loaded from {repository.source_dir}"
        )
    if (repository.feed_id != staged.feed_id
            or repository.schema_version != staged.schema_version or not staged.is_loaded):
        raise CompiledGtfsStateError("Cannot publish an unloaded or different GTFS feed/schema")
    repository.__dict__ = vars(staged).copy()


def _safe_zip_members(archive: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    members: dict[str, zipfile.ZipInfo] = {}
    for info in archive.infolist():
        if info.is_dir():
            continue
        path = PurePosixPath(info.filename.replace("\\", "/"))
        if path.is_absolute() or ".." in path.parts:
            raise CompiledGtfsStateError(f"Unsafe path in GTFS ZIP: {info.filename}")
        basename = path.name
        if basename in members:
            raise CompiledGtfsStateError(
                f"Duplicate GTFS filename in ZIP: {basename}"
            )
        members[basename] = info
    return members


def build_compiled_state_from_zip(
    zip_path: str,
    *,
    source_sha256: str,
    output_path: str,
    feed_id: str = "toei_bus",
    schema_version: int = GTFS_STATE_SCHEMA_VERSION,
) -> CompiledGtfsArtifact:
    source_sha256 = _require_sha256(source_sha256, "source_sha256")
    actual_source_sha256 = sha256_file(zip_path)
    if actual_source_sha256 != source_sha256:
        raise CompiledGtfsStateError(
            "GTFS ZIP checksum mismatch before compilation: "
            f"expected={source_sha256}, actual={actual_source_sha256}"
        )

    repository = GtfsRepository(feed_id, schema_version=schema_version)
    required = set(GtfsRepository.REQUIRED_FILES)
    optional = {"calendar.txt", "calendar_dates.txt", "translations.txt"}

    with tempfile.TemporaryDirectory(prefix="toeigo-gtfs-compile-") as directory:
        try:
            with zipfile.ZipFile(zip_path, "r") as archive:
                members = _safe_zip_members(archive)
                if schema_version == TOEI_GTFS_SCHEMA_VERSION and "frequencies.txt" in members:
                    raise CompiledGtfsStateError("GTFS v3 does not support frequencies.txt")
                missing = sorted(required.difference(members))
                if missing:
                    raise CompiledGtfsStateError(
                        "GTFS ZIP is missing files required by GtfsRepository: "
                        + ", ".join(missing)
                    )
                for filename in sorted(required | optional):
                    info = members.get(filename)
                    if info is None:
                        continue
                    target = os.path.join(directory, filename)
                    with archive.open(info, "r") as source, open(target, "wb") as destination:
                        shutil.copyfileobj(source, destination)
        except (zipfile.BadZipFile, OSError) as error:
            raise CompiledGtfsStateError("Could not extract GTFS ZIP for compilation") from error

        try:
            repository.load_data(directory)
        except Exception as error:
            raise CompiledGtfsStateError(f"Could not parse GTFS for compiled state: {error}") from error
        return write_compiled_state(
            repository,
            source_sha256=source_sha256,
            output_path=output_path,
        )


def _load_manifest(s3, bucket_name: str, state_key: str) -> dict[str, Any]:
    try:
        response = s3.get_object(Bucket=bucket_name, Key=state_key)
        with response["Body"] as body:
            payload = body.read()
        if state_key.startswith("gtfs/toei/manifests/"):
            expected_key = f"gtfs/toei/manifests/{hashlib.sha256(payload).hexdigest()}.json"
            if state_key != expected_key:
                raise CompiledGtfsStateError("Pinned GTFS manifest checksum mismatch")
        raw = json.loads(payload)
    except Exception as error:
        raise CompiledGtfsStateError(
            f"Could not load GTFS state manifest from S3 key {state_key}"
        ) from error
    if not isinstance(raw, dict):
        raise CompiledGtfsStateError("GTFS state manifest must be a JSON object")
    return raw


def download_compiled_lambda_assets(data_dir: str = "/tmp/data") -> LambdaCompiledAssets:
    bucket_name = os.getenv("S3_BUCKET_NAME")
    if not bucket_name:
        raise CompiledGtfsStateError("S3_BUCKET_NAME is required in lambda mode")
    state_key = os.getenv("S3_GTFS_STATE_KEY")
    if not state_key:
        raise CompiledGtfsStateError(
            "S3_GTFS_STATE_KEY is required for compiled Tokyo GTFS startup"
        )

    import boto3

    s3 = boto3.client("s3")
    manifest = _load_manifest(s3, bucket_name, state_key)
    source_sha256 = _require_sha256(manifest.get("sha256"), "state.sha256")
    expected_source_sha256 = os.getenv("GTFS_DATA_VERSION")
    if expected_source_sha256 and expected_source_sha256 != source_sha256:
        raise CompiledGtfsStateError(
            f"GTFS manifest source mismatch: expected={expected_source_sha256}, actual={source_sha256}"
        )
    compiled_key = manifest.get("compiled_state_key")
    if not isinstance(compiled_key, str) or not compiled_key:
        raise CompiledGtfsStateError(
            "GTFS state manifest is missing compiled_state_key; "
            "run the compiled GTFS refresh before deploying the API"
        )
    compiled_sha256 = _require_sha256(
        manifest.get("compiled_state_sha256"),
        "state.compiled_state_sha256",
    )
    schema_version = manifest.get("compiled_state_schema_version")
    if type(schema_version) is not int or schema_version != GTFS_STATE_SCHEMA_VERSION:
        raise CompiledGtfsStateError(
            "GTFS state manifest compiled schema mismatch: "
            f"expected={GTFS_STATE_SCHEMA_VERSION}, actual={schema_version!r}"
        )

    os.makedirs(data_dir, exist_ok=True)
    prebuilt_key = os.getenv("S3_PREBUILT_KEY", "app_data.pkl")
    graph_sha256 = prebuilt_key_sha256(prebuilt_key)
    rebuild_bus_topology = False
    if "bus_topology" in manifest:
        from toei_gtfs_topology import topology_from_manifest

        rebuild_bus_topology = topology_from_manifest(manifest, graph_sha256)
        if expected_source_sha256 != source_sha256 or not state_key.startswith("gtfs/toei/manifests/"):
            raise CompiledGtfsStateError("GTFS topology requires an immutable manifest and the exact source pin")
    prebuilt_path = os.path.join(data_dir, "app_data.pkl")
    compiled_state_path = os.path.join(
        data_dir,
        f"gtfs_state-v{GTFS_STATE_SCHEMA_VERSION}-{source_sha256}{_COMPILED_STATE_SUFFIX}",
    )

    if not os.path.exists(prebuilt_path):
        print(f"[INFO] Downloading prebuilt data from S3 key {prebuilt_key}...")
        try:
            s3.download_file(bucket_name, prebuilt_key, prebuilt_path)
        except Exception as error:
            raise CompiledGtfsStateError(
                f"Could not download app_data.pkl from S3 key {prebuilt_key}"
            ) from error
    if graph_sha256 is not None and sha256_file(prebuilt_path) != graph_sha256:
        raise CompiledGtfsStateError("Downloaded API graph checksum does not match its key")

    if not os.path.exists(compiled_state_path):
        print(f"[INFO] Downloading compiled GTFS state from S3 key {compiled_key}...")
        try:
            s3.download_file(bucket_name, compiled_key, compiled_state_path)
        except Exception as error:
            raise CompiledGtfsStateError(
                f"Could not download compiled GTFS state from S3 key {compiled_key}"
            ) from error

    actual_compiled_sha256 = sha256_file(compiled_state_path)
    if actual_compiled_sha256 != compiled_sha256:
        raise CompiledGtfsStateError(
            "Downloaded compiled GTFS state checksum mismatch: "
            f"expected={compiled_sha256}, actual={actual_compiled_sha256}"
        )

    return LambdaCompiledAssets(
        prebuilt_path=prebuilt_path,
        compiled_state_path=compiled_state_path,
        source_sha256=source_sha256,
        rebuild_bus_topology=rebuild_bus_topology,
    )

