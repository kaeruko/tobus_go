from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import tempfile
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from gtfs_refresh import (
    DEFAULT_SOURCE_URL,
    DEFAULT_STATE_KEY,
    DEFAULT_VERSION_PREFIX,
    DownloadResult,
    GtfsDownloadError,
    GtfsRefreshError,
    RefreshResult,
    RefreshState,
    S3GtfsStore,
    UrllibDownloader,
    build_authenticated_source_url,
    s3_body_sha256,
    s3_sha256_checksum,
    validate_gtfs_zip,
)
from gtfs_loader import GtfsRepository
from gtfs_observability import record_outcome, verify_current_release
from gtfs_state import (
    GTFS_STATE_SCHEMA_VERSION,
    CompiledGtfsArtifact,
    build_compiled_state_from_zip,
    load_compiled_state,
    prebuilt_key_sha256,
    sha256_file,
)
from tokyo_static_compatibility import (
    TokyoStaticCompatibilityError,
    load_tokyo_prebuilt,
    validate_toei_bus_graph_gtfs,
)
from toei_gtfs_topology import rebuild_toei_bus_topology, topology_from_manifest
from production_health_probe import ProbeFailure


DEFAULT_COMPILED_PREFIX = "gtfs/toei/compiled"
logger = logging.getLogger(__name__)


def _error_code(error: Exception) -> str | None:
    response = getattr(error, "response", None)
    if not isinstance(response, dict):
        return None
    return response.get("Error", {}).get("Code")


@dataclass(frozen=True)
class ActiveManifest:
    data: dict[str, Any]
    payload: bytes
    etag: str


def _load_state_json(store: S3GtfsStore) -> ActiveManifest | None:
    try:
        response = store.s3.get_object(
            Bucket=store.bucket_name,
            Key=store.state_key,
        )
    except Exception as error:
        if _error_code(error) in {"NoSuchKey", "404", "NotFound"}:
            return None
        raise GtfsRefreshError("Could not read GTFS state from S3") from error

    try:
        with response["Body"] as body:
            payload = body.read()
        raw = json.loads(payload)
    except Exception as error:
        raise GtfsRefreshError("GTFS state JSON is invalid") from error
    if not isinstance(raw, dict):
        raise GtfsRefreshError("GTFS state JSON must be an object")

    # Reuse the existing strict validation for the authoritative raw GTFS fields.
    RefreshState.from_json(payload)
    return ActiveManifest(raw, payload, response["ETag"])


def _compiled_pointer_is_current(state: dict[str, Any]) -> bool:
    return (
        isinstance(state.get("compiled_state_key"), str)
        and bool(state["compiled_state_key"])
        and isinstance(state.get("compiled_state_sha256"), str)
        and len(state["compiled_state_sha256"]) == 64
        and state.get("compiled_state_schema_version") == GTFS_STATE_SCHEMA_VERSION
        and isinstance(state.get("compiled_state_record_counts"), dict)
    )


def _store_compiled_state(
    store: S3GtfsStore,
    artifact: CompiledGtfsArtifact,
    *,
    compiled_prefix: str,
) -> str:
    object_key = (
        f"{compiled_prefix.strip('/')}/v{artifact.schema_version}/"
        f"{artifact.source_sha256}/{artifact.sha256}.pkl.gz"
    )
    try:
        with open(artifact.path, "rb") as body:
            store.s3.put_object(
                Bucket=store.bucket_name,
                Key=object_key,
                Body=body,
                ContentType="application/gzip",
                IfNoneMatch="*",
                ChecksumSHA256=s3_sha256_checksum(artifact.sha256),
                Metadata={
                    "sha256": artifact.sha256,
                    "source-sha256": artifact.source_sha256,
                    "schema-version": str(artifact.schema_version),
                },
            )
    except Exception as error:
        if _error_code(error) not in {"412", "PreconditionFailed"}:
            raise GtfsRefreshError("Could not upload compiled GTFS state to S3") from error
        response = store.s3.get_object(
            Bucket=store.bucket_name,
            Key=object_key,
        )
        metadata = response.get("Metadata", {})
        actual_sha256 = s3_body_sha256(response)
        if (
            metadata.get("sha256") != artifact.sha256
            or metadata.get("source-sha256") != artifact.source_sha256
            or metadata.get("schema-version") != str(artifact.schema_version)
            or actual_sha256 != artifact.sha256
        ):
            raise GtfsRefreshError(
                f"Existing compiled GTFS object metadata does not match: {object_key}"
            ) from error
    return object_key


def _extended_state(
    *,
    base_state: dict[str, Any],
    artifact: CompiledGtfsArtifact,
    compiled_state_key: str,
) -> dict[str, Any]:
    state = dict(base_state)
    state.update(
        {
            "compiled_state_key": compiled_state_key,
            "compiled_state_sha256": artifact.sha256,
            "compiled_state_schema_version": artifact.schema_version,
            "compiled_state_record_counts": artifact.record_counts,
        }
    )
    return state


def _json_bytes(data: dict) -> bytes:
    return (json.dumps(data, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


class GraphCheckedPublication:
    """Pin each Lambda environment to a validated immutable GTFS manifest."""

    def __init__(self, store, lambda_client, function_name, active):
        self.store = store
        self.client = lambda_client
        self.function_name = function_name
        self.active = active
        if not function_name or active is None:
            raise GtfsRefreshError("Initialize the canonical and API GTFS manifests before refresh")
        config = self._configuration()
        self.revision = config["RevisionId"]
        self.variables = dict(config["Environment"]["Variables"])
        self.graph_key = self.variables.get("S3_PREBUILT_KEY", "")
        self.graph_sha256 = prebuilt_key_sha256(self.graph_key)
        if not self.graph_sha256 or self.variables.get("S3_BUCKET_NAME") != self.store.bucket_name:
            raise GtfsRefreshError("API Lambda must use a content-addressed graph in the data bucket")
        self.rebuild_bus_topology = topology_from_manifest(active.data, self.graph_sha256)
        if (
            self.variables.get("GTFS_DATA_VERSION") != active.data["sha256"]
            or self.variables.get("S3_GTFS_STATE_KEY") != self._snapshot_key(active.payload)
        ):
            raise GtfsRefreshError("API GTFS pin and canonical manifest diverged; reconcile before refresh")
        snapshot = self._get(self._snapshot_key(active.payload))
        if s3_body_sha256(snapshot) != hashlib.sha256(active.payload).hexdigest():
            raise GtfsRefreshError("Pinned API GTFS manifest checksum mismatch")

    def _configuration(self):
        config = self.client.get_function_configuration(FunctionName=self.function_name)
        if config.get("State") != "Active" or config.get("LastUpdateStatus") != "Successful":
            raise GtfsRefreshError("API Lambda configuration is not stable")
        return config

    def _get(self, key):
        return self.store.s3.get_object(Bucket=self.store.bucket_name, Key=key)

    def _snapshot_key(self, payload):
        return f"gtfs/toei/manifests/{hashlib.sha256(payload).hexdigest()}.json"

    def _put_immutable(self, key, payload):
        try:
            self.store.s3.put_object(
                Bucket=self.store.bucket_name, Key=key, Body=payload,
                ContentType="application/json", IfNoneMatch="*",
            )
        except Exception as error:
            if _error_code(error) not in {"412", "PreconditionFailed"}:
                raise
            if s3_body_sha256(self._get(key)) != hashlib.sha256(payload).hexdigest():
                raise GtfsRefreshError(f"Immutable GTFS object checksum mismatch: {key}") from error

    def publish(self, state, artifact):
        if self.rebuild_bus_topology:
            state["bus_topology"] = self.active.data["bus_topology"]
        repository = GtfsRepository("toei_bus")
        if sha256_file(artifact.path) != state["compiled_state_sha256"]:
            raise GtfsRefreshError("Candidate compiled GTFS file checksum mismatch")
        load_compiled_state(
            repository, artifact.path, expected_source_sha256=state["sha256"],
            expected_record_counts=state["compiled_state_record_counts"],
        )
        with tempfile.TemporaryDirectory(prefix="toei-graph-validation-") as directory:
            graph_path = os.path.join(directory, "app_data.pkl")
            response = self._get(self.graph_key)
            with response["Body"] as body, open(graph_path, "wb") as output:
                shutil.copyfileobj(body, output)
            if sha256_file(graph_path) != self.graph_sha256:
                raise GtfsRefreshError("API graph checksum does not match its content-addressed key")
            data = load_tokyo_prebuilt(graph_path)
            try:
                if self.rebuild_bus_topology:
                    started = time.monotonic()
                    counts = rebuild_toei_bus_topology(data["G"], data["TM"], repository)
                    print(f"GTFS topology generated in {time.monotonic() - started:.3f}s: {counts}", flush=True)
                validate_toei_bus_graph_gtfs(data["G"], data["TM"], repository)
            except TokyoStaticCompatibilityError as error:
                error.gtfs_candidate_sha256 = state["sha256"]
                diagnostic = _json_bytes({
                    "candidate": state,
                    "graph_sha256": self.graph_sha256,
                    "error": str(error),
                    "topology": error.report.to_dict() if error.report is not None else None,
                })
                key = f"gtfs/toei/rejected/{state['sha256']}/{hashlib.sha256(diagnostic).hexdigest()}.json"
                self._put_immutable(key, diagnostic)
                print(f"GTFS candidate rejected: diagnostics={key}", flush=True)
                raise
        self._activate(state, response["ETag"])

    def _activate(self, state, graph_etag):
        payload = _json_bytes(state)
        snapshot_key = self._snapshot_key(payload)
        self._put_immutable(snapshot_key, payload)
        config = self._configuration()
        if config["RevisionId"] != self.revision:
            raise GtfsRefreshError("API Lambda configuration changed during GTFS validation")
        self.store.s3.head_object(
            Bucket=self.store.bucket_name, Key=self.graph_key, IfMatch=graph_etag
        )
        self.store.s3.head_object(
            Bucket=self.store.bucket_name, Key=self.store.state_key, IfMatch=self.active.etag
        )
        variables = dict(self.variables, GTFS_DATA_VERSION=state["sha256"],
                         S3_GTFS_STATE_KEY=snapshot_key)
        try:
            self.client.update_function_configuration(
                FunctionName=self.function_name, RevisionId=self.revision,
                Environment={"Variables": variables},
            )
            self.client.get_waiter("function_updated").wait(
                FunctionName=self.function_name, WaiterConfig={"Delay": 2, "MaxAttempts": 15}
            )
            if self._configuration()["Environment"]["Variables"] != variables:
                raise GtfsRefreshError("API Lambda settings changed during GTFS activation")
            self.store.s3.put_object(
                Bucket=self.store.bucket_name, Key=self.store.state_key, Body=payload,
                ContentType="application/json", CacheControl="no-cache", IfMatch=self.active.etag,
            )
        except Exception as error:
            raise GtfsRefreshError(
                f"GTFS activation incomplete: graph={self.graph_sha256} "
                f"previous={self._snapshot_key(self.active.payload)} candidate={snapshot_key}; "
                "verify API and canonical pins before retrying"
            ) from error


def _compile_and_publish(
    store: S3GtfsStore,
    *,
    source_zip_path: str,
    source_sha256: str,
    base_state: dict[str, Any],
    compiled_prefix: str,
    publication: GraphCheckedPublication,
) -> CompiledGtfsArtifact:
    compiled_path = os.path.join(
        tempfile.gettempdir(),
        f"toeigo-gtfs-v{GTFS_STATE_SCHEMA_VERSION}-{source_sha256}.pkl.gz",
    )
    try:
        artifact = build_compiled_state_from_zip(
            source_zip_path,
            source_sha256=source_sha256,
            output_path=compiled_path,
        )
        compiled_key = _store_compiled_state(
            store,
            artifact,
            compiled_prefix=compiled_prefix,
        )
        state = _extended_state(
            base_state=base_state,
            artifact=artifact,
            compiled_state_key=compiled_key,
        )
        publication.publish(state, artifact)
        return artifact
    finally:
        try:
            os.remove(compiled_path)
        except FileNotFoundError:
            pass


def _backfill_compiled_state(
    store: S3GtfsStore,
    previous: dict[str, Any],
    *,
    compiled_prefix: str,
    publication: GraphCheckedPublication,
) -> RefreshResult:
    previous_state = RefreshState.from_json(json.dumps(previous))
    with tempfile.NamedTemporaryFile(
        prefix="toei-gtfs-backfill-",
        suffix=".zip",
        delete=False,
    ) as temporary:
        source_path = temporary.name
    try:
        try:
            store.s3.download_file(
                store.bucket_name,
                previous_state.object_key,
                source_path,
            )
        except Exception as error:
            raise GtfsRefreshError(
                "Could not download the active GTFS ZIP for compiled-state backfill"
            ) from error
        actual_sha256 = sha256_file(source_path)
        if actual_sha256 != previous_state.sha256:
            raise GtfsRefreshError(
                "Active GTFS ZIP checksum does not match state during compiled-state backfill"
            )
        validate_gtfs_zip(source_path)
        _compile_and_publish(
            store,
            source_zip_path=source_path,
            source_sha256=previous_state.sha256,
            base_state=previous,
            compiled_prefix=compiled_prefix,
            publication=publication,
        )
        return RefreshResult(
            status="updated",
            reason="compiled_state_backfill",
            old_sha256=previous_state.sha256,
            new_sha256=previous_state.sha256,
            object_key=previous_state.object_key,
        )
    finally:
        try:
            os.remove(source_path)
        except FileNotFoundError:
            pass


def refresh_gtfs_with_compiled_state(
    *,
    downloader,
    store: S3GtfsStore,
    request_url: str,
    lambda_client,
    api_function_name: str,
    source_url: str = DEFAULT_SOURCE_URL,
    compiled_prefix: str = DEFAULT_COMPILED_PREFIX,
    now: datetime | None = None,
) -> RefreshResult:
    active = _load_state_json(store)
    publication = GraphCheckedPublication(store, lambda_client, api_function_name, active)
    previous_raw = active.data

    # Migration is explicit and atomic: derive the compiled artifact from the
    # already-authoritative immutable ZIP, then add its pointer to state.json.
    if previous_raw is not None and not _compiled_pointer_is_current(previous_raw):
        return _backfill_compiled_state(
            store,
            previous_raw,
            compiled_prefix=compiled_prefix,
            publication=publication,
        )

    previous = RefreshState.from_json(active.payload)
    conditional_headers: dict[str, str] = {}
    if previous.etag:
        conditional_headers["If-None-Match"] = previous.etag
    if previous.last_modified:
        conditional_headers["If-Modified-Since"] = previous.last_modified

    with tempfile.NamedTemporaryFile(
        prefix="toei-gtfs-",
        suffix=".zip",
        delete=False,
    ) as temporary:
        source_path = temporary.name

    try:
        downloaded: DownloadResult = downloader.download(
            request_url,
            conditional_headers,
            source_path,
        )
        if downloaded.status_code == 304:
            return RefreshResult(
                status="unchanged",
                reason="http_304",
                old_sha256=previous.sha256,
                new_sha256=previous.sha256,
                object_key=previous.object_key,
            )
        if downloaded.status_code != 200 or not downloaded.sha256:
            raise GtfsDownloadError(
                f"Unexpected GTFS download result: {downloaded.status_code}"
            )
        if downloaded.sha256 == previous.sha256:
            return RefreshResult(
                status="unchanged",
                reason="same_sha256",
                old_sha256=previous.sha256,
                new_sha256=previous.sha256,
                object_key=previous.object_key,
            )

        validate_gtfs_zip(source_path)
        if sha256_file(source_path) != downloaded.sha256:
            raise GtfsRefreshError("Downloaded GTFS ZIP checksum mismatch")
        object_key = store.store_version(source_path, downloaded.sha256)
        timestamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        next_state = RefreshState(
            etag=downloaded.etag,
            last_modified=downloaded.last_modified,
            sha256=downloaded.sha256,
            updated_at=timestamp.isoformat().replace("+00:00", "Z"),
            object_key=object_key,
            source_url=source_url,
        )
        base_state = asdict(next_state)

        # state.json is not switched until both the immutable source ZIP and the
        # compiled artifact have been uploaded and validated.
        _compile_and_publish(
            store,
            source_zip_path=source_path,
            source_sha256=downloaded.sha256,
            base_state=base_state,
            compiled_prefix=compiled_prefix,
            publication=publication,
        )
        return RefreshResult(
            status="updated",
            reason="sha256_changed",
            old_sha256=previous.sha256,
            new_sha256=downloaded.sha256,
            object_key=object_key,
        )
    finally:
        try:
            os.remove(source_path)
        except FileNotFoundError:
            pass


def lambda_handler(event, context):
    import boto3

    del event, context
    source_url = os.getenv("GTFS_SOURCE_URL", DEFAULT_SOURCE_URL)
    request_url = build_authenticated_source_url(
        source_url,
        os.getenv("ODPT_API_TOKEN", ""),
    )
    store = S3GtfsStore(
        bucket_name=os.getenv("S3_BUCKET_NAME", ""),
        state_key=os.getenv("GTFS_STATE_KEY", DEFAULT_STATE_KEY),
        version_prefix=os.getenv("GTFS_VERSION_PREFIX", DEFAULT_VERSION_PREFIX),
    )
    probe_url = os.getenv("MONITORING_API_BASE_URL")
    publish_result = None
    try:
        result = refresh_gtfs_with_compiled_state(
            downloader=UrllibDownloader(),
            store=store,
            request_url=request_url,
            source_url=source_url,
            lambda_client=boto3.client("lambda"),
            api_function_name=os.getenv("API_FUNCTION_NAME", ""),
            compiled_prefix=os.getenv(
                "GTFS_COMPILED_PREFIX",
                DEFAULT_COMPILED_PREFIX,
            ),
        )
        publish_result = result
        if probe_url:
            verify_current_release(
                store, probe_url, expected_sha256=result.new_sha256,
                expected_adult_fare=int(os.environ["MONITORING_EXPECTED_BUS_FARE_YEN"]),
                now=datetime.now(timezone.utc),
            )
            record_outcome(
                store, "success", active_sha256=result.new_sha256,
                candidate_sha256=result.new_sha256 if result.status == "updated" else None,
                reason=result.reason,
            )
    except Exception as error:
        if probe_url:
            try:
                active = _load_state_json(store)
                is_rejection = isinstance(error, TokyoStaticCompatibilityError) and getattr(error, "gtfs_candidate_sha256", None) is not None
                record_outcome(
                    store, "rejected" if is_rejection else "failed",
                    active_sha256=active.data["sha256"] if active else None,
                    candidate_sha256=(publish_result.new_sha256 if publish_result is not None
                                      else getattr(error, "gtfs_candidate_sha256", None)),
                    reason=error.details["reason"] if isinstance(error, ProbeFailure) else type(error).__name__,
                )
            except Exception as audit_error:
                error.add_note(f"Could not persist the update outcome: {type(audit_error).__name__}")
                logger.exception("GTFS update outcome could not be recorded")
        print(f"GTFS refresh failed: {error}", flush=True)
        raise

    if result.status == "updated":
        print(
            "GTFS updated: "
            f"{result.old_sha256 or 'none'} -> {result.new_sha256} "
            f"reason={result.reason}",
            flush=True,
        )
    else:
        print("GTFS unchanged", flush=True)
    return asdict(result)

