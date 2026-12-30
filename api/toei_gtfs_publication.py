"""Manual activation and separately authorized weekly v3 publication.

The approval prefix must be writable only by an independent release authority.
The publishing role reads that prefix and cannot grant itself approval.
"""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import tempfile

from toei_gtfs_native_stage import (
    BLOCKERS, MODE, PREFIX, _json, _load_verified_assets, _put_immutable,
    load_stage_manifest,
)
from toei_gtfs_release_manifest import (
    ARTIFACTS, NativeReleaseError, _keys, _require, _sha, canonical_bytes,
)

PRODUCTION_MODE = "native-v3-production"
SCHEMA = "toei-gtfs-production/v1"
APPROVALS = "gtfs/toei/production/approvals/"
WEEKLY = "gtfs/toei/production/weekly/"
AUTOMATIC = "weekly-v1"
MANIFESTS = "gtfs/toei/production/manifests/"
STATE = "gtfs/toei/state.json"
MODE_KEY = "TOEI_GTFS_NATIVE_MODE"
STAGE_BUCKET = "S3_GTFS_NATIVE_STAGING_BUCKET"


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def _read(s3, bucket, key):
    response = s3.get_object(Bucket=bucket, Key=key)
    with response["Body"] as stream:
        payload = stream.read(1024 * 1024 + 1)
    _require(0 < len(payload) <= 1024 * 1024, "Invalid publication metadata length")
    return payload, response["ETag"]


@dataclass(frozen=True)
class Release:
    stage: object
    approval: dict
    sha256: str

    @property
    def draft(self):
        return self.stage.draft

    @property
    def mode(self):
        # Always use the seven-object runtime contract.
        return MODE

    def pins(self):
        return {**self.draft.proposed_api_pins(), MODE_KEY: PRODUCTION_MODE,
                "S3_GTFS_STATE_KEY": MANIFESTS + self.sha256 + ".json"}


def _parse(raw, sha, bucket):
    _require(digest(raw) == _sha(sha, "release"), "Release checksum mismatch")
    data = _json(raw)
    _keys(data, ("schema", "sha256", "object_key", "stage", "approval"), "production release")
    _require(data["schema"] == SCHEMA and canonical_bytes(data) == raw, "Invalid release schema")
    approval = data["approval"]
    weekly = approval["decision"] == AUTOMATIC
    _keys(approval, ("decision", "bucket", "function_arn", "api_code_sha256", "previous_sha256",
                     "stage_sha256", "anchor_sha256" if weekly else "evidence"), "approval")
    _require((weekly or approval["decision"] == "approved") and approval["bucket"] == bucket and bucket,
             "Release not approved for this bucket")
    _sha(approval["previous_sha256"], "previous state")
    _sha(approval["api_code_sha256"], "API code")
    stage = load_stage_manifest(canonical_bytes(data["stage"]), approval["stage_sha256"],
                                expected_mode=MODE)
    _require(stage.draft.data["sha256"] == data["sha256"]
             and stage.draft.data["object_key"] == data["object_key"], "Source pin mismatch")
    _require(set(stage.draft.data["publication"]["blockers"]) == set(BLOCKERS),
             "Unknown or missing release blockers")
    if weekly:
        _sha(approval["anchor_sha256"], "manual release")
        return Release(stage, approval, sha)
    _keys(approval["evidence"], BLOCKERS, "release evidence")
    for key, value in approval["evidence"].items():
        _sha(value, key)
    return Release(stage, approval, sha)


def _same_policy(anchor, stage):
    from toei_gtfs_native_stage import REFERENCE_NAMES

    a, b = anchor.draft.data, stage.draft.data
    _require(all(a[k] == b[k] for k in ("builder_revision", "builder_code_sha256", "bus_topology"))
             and all(a["artifacts"][k] == b["artifacts"][k] for k in REFERENCE_NAMES),
             "Weekly policy changed")


def _approved(s3, bucket, raw, sha, *, manual_only=False):
    release = _parse(raw, sha, bucket)
    receipt = canonical_bytes(release.approval)
    if release.approval["decision"] == AUTOMATIC:
        _require(not manual_only, "Manual anchor required")
        trusted, _ = _read(s3, bucket, WEEKLY + digest(receipt) + ".json")
        _require(trusted == receipt, "Weekly receipt mismatch")
        key = release.approval["anchor_sha256"]
        original, _ = _read(s3, bucket, MANIFESTS + key + ".json")
        anchor = _approved(s3, bucket, original, key, manual_only=True)
        _same_policy(anchor, release.stage)
        _require(all(anchor.approval[k] == release.approval[k]
                     for k in ("function_arn", "api_code_sha256")), "Weekly API mismatch")
        return release
    trusted, _ = _read(s3, bucket, APPROVALS + digest(receipt) + ".json")
    _require(trusted == receipt, "Approval receipt mismatch")
    for label, proof in release.approval["evidence"].items():
        record, _ = _read(s3, bucket, "gtfs/toei/production/evidence/" + proof + ".json")
        _require(digest(record) == proof, "Release evidence checksum mismatch")
        decision = _json(record)
        _require(decision["stage_sha256"] == release.stage.sha256 and decision["check"] == label
                 and decision["passed"] is True, "Missing positive review for this generation")
    return release


def load_production(s3, environ, directory):
    bucket = environ["S3_BUCKET_NAME"]
    _require(environ.get(MODE_KEY) == PRODUCTION_MODE and STAGE_BUCKET not in environ,
             "Invalid production configuration")
    key = environ["S3_GTFS_STATE_KEY"]
    _require(key.startswith(MANIFESTS) and key.endswith(".json"), "Not a production manifest")
    sha = _sha(key[len(MANIFESTS):-5], "production key")
    raw, _ = _read(s3, bucket, key)
    release = _approved(s3, bucket, raw, sha)
    _require(all(environ[k] == v for k, v in release.pins().items()), "Production pins mismatch")
    root = Path(directory) / "assets"
    root.mkdir()
    return _load_verified_assets(s3, bucket, release, root)


def _configuration(client, function, approval, *, update=None):
    cfg = client.get_function_configuration(FunctionName=function)
    _require(cfg["State"] == "Active" and cfg["LastUpdateStatus"] == "Successful"
             and cfg["FunctionArn"] == approval["function_arn"]
             and cfg["PackageType"] == "Image" and cfg["CodeSha256"] == approval["api_code_sha256"],
             "Unstable or unexpected API deployment")
    env = cfg["Environment"]["Variables"]
    _require(env["S3_BUCKET_NAME"] == approval["bucket"] and STAGE_BUCKET not in env,
             "API bucket mismatch")
    if update is not None:
        # Lambda can assign a new revision when an InProgress change succeeds.
        # Correlate the completed configuration with the accepted operation.
        _require(update["LastUpdateStatus"] in ("InProgress", "Successful")
                 and update["LastModified"] == cfg["LastModified"]
                 and update["FunctionArn"] == cfg["FunctionArn"]
                 and update["CodeSha256"] == cfg["CodeSha256"]
                 and update["Environment"]["Variables"] == env
                 and (update["LastUpdateStatus"] == "InProgress"
                      or update["RevisionId"] == cfg["RevisionId"]),
                 "API completion does not match accepted update")
    return cfg["RevisionId"], env


def _previous(s3, bucket, raw, env):
    sha = digest(raw)
    if MODE_KEY in env:
        _require(env[MODE_KEY] == PRODUCTION_MODE, "Unexpected previous mode")
        pins = _approved(s3, bucket, raw, sha).pins()
    else:
        state = _json(raw)
        _require(state["compiled_state_schema_version"] == 2 and
                 state["bus_topology"]["schema"] == "toei-gtfs-topology/v1", "Unexpected v2 state")
        graph = _sha(state["bus_topology"]["base_graph_sha256"], "v2 graph")
        pins = {"GTFS_DATA_VERSION": _sha(state["sha256"], "v2 source"),
                "S3_GTFS_STATE_KEY": f"gtfs/toei/manifests/{sha}.json",
                "S3_PREBUILT_KEY": f"deployments/prebuilt/{graph}/app_data.pkl"}
    _require(all(env[k] == v for k, v in pins.items()), "Active API and state diverged")
    previous, _ = _read(s3, bucket, pins["S3_GTFS_STATE_KEY"])
    _require(previous == raw, "Active snapshot mismatch")


def verify_service(path, first_day, adult_fare):
    import zipfile
    from gtfs_observability import reviewed_adult_fare, trip_counts

    with zipfile.ZipFile(path) as archive:
        _require(reviewed_adult_fare(archive) == adult_fare, "Reviewed fare mismatch")
        coverage = trip_counts(archive, first_day, 8)
        _require(all(count > 0 for count in coverage.values()), "GTFS service gap")
    return coverage


def publish(*, s3, client, bucket, stage_bucket, function, approval_sha256, probe,
            first_day, adult_fare, weekly_anchor=None):
    """Promote an independently reviewed generation. Caller supplies a live health probe.

    Probe returns the public readiness JSON after representative checks. Failure
    after the configuration request is ambiguous and requires manual reconciliation.
    """
    _require(bucket and stage_bucket and bucket != stage_bucket and callable(probe),
             "Separate source bucket and readiness probe required")
    sha = _sha(approval_sha256, "approval")
    prefix = APPROVALS if weekly_anchor is None else WEEKLY
    receipt, _ = _read(s3, bucket, prefix + sha + ".json")
    _require(digest(receipt) == sha, "Approval checksum mismatch")
    approval = _json(receipt)
    if weekly_anchor is not None:
        _require(approval["decision"] == AUTOMATIC and
                 approval["anchor_sha256"] == _sha(weekly_anchor, "weekly anchor"), "Wrong weekly authority")
    else:
        _require(approval["decision"] == "approved", "Manual approval required")
    _require(canonical_bytes(approval) == receipt, "Noncanonical approval")
    stage_sha = _sha(approval["stage_sha256"], "stage")
    stage_raw, _ = _read(s3, stage_bucket, PREFIX + stage_sha + ".json")
    stage = load_stage_manifest(stage_raw, stage_sha, expected_mode=MODE)
    raw = canonical_bytes(dict(schema=SCHEMA, sha256=stage.draft.data["sha256"],
                               object_key=stage.draft.data["object_key"],
                               stage=_json(stage_raw), approval=approval))
    release = _approved(s3, bucket, raw, digest(raw))
    revision, env = _configuration(client, function, approval)
    current, etag = _read(s3, bucket, STATE)
    _previous(s3, bucket, current, env)
    if weekly_anchor is not None:
        _require(env.get(MODE_KEY) == PRODUCTION_MODE, "Manual migration required")
        active = _json(current)["approval"]
        _require(active.get("anchor_sha256", digest(current)) == weekly_anchor, "Inactive anchor")
    same_stage = (weekly_anchor is not None and digest(current) == approval["previous_sha256"]
                  and active["stage_sha256"] == stage_sha)
    if current == raw or same_stage:
        with tempfile.TemporaryDirectory() as tmp:
            load_production(s3, env, tmp)
            verify_service(Path(tmp) / "assets" / "source_zip", first_day, adult_fare)
        _probe(probe, _parse(current, digest(current), bucket))
        s3.head_object(Bucket=bucket, Key=STATE, IfMatch=etag)
        _require(_configuration(client, function, approval) == (revision, env), "API changed during probe")
        return "unchanged"
    _require(digest(current) == approval["previous_sha256"], "Stale release approval")
    updated = {**env, **release.pins()}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # Validate all candidate bytes and semantic bindings before the first PUT.
        _load_verified_assets(s3, stage_bucket, stage, root)
        verify_service(root / "source_zip", first_day, adult_fare)
        for name in sorted(ARTIFACTS):
            ref = stage.draft.data["artifacts"][name]
            _put_immutable(s3, bucket, ref["key"], root / name, ref["sha256"])
        manifest = root / "manifest.json"
        manifest.write_bytes(raw)
        _put_immutable(s3, bucket, updated["S3_GTFS_STATE_KEY"], manifest, release.sha256)
    with tempfile.TemporaryDirectory() as tmp:
        load_production(s3, updated, tmp)
    _require(_configuration(client, function, approval) == (revision, env), "API revision changed")
    s3.head_object(Bucket=bucket, Key=STATE, IfMatch=etag)
    try:
        response = client.update_function_configuration(
            FunctionName=function, RevisionId=revision, Environment={"Variables": updated})
        # FunctionUpdatedV2 reads GetFunction (including the code location).
        # The publisher only has GetFunctionConfiguration on this API.
        client.get_waiter("function_updated").wait(FunctionName=function)
        expected = _configuration(client, function, approval, update=response)
        _require(expected[0] != revision and expected[1] == updated, "API update mismatch")
        try:
            _probe(probe, release)
        except Exception:
            if weekly_anchor is not None:
                # Compensate only a known failed probe before any state PUT.
                _require(_configuration(client, function, approval) == expected, "API changed during probe")
                s3.head_object(Bucket=bucket, Key=STATE, IfMatch=etag)
                revert = client.update_function_configuration(
                    FunctionName=function, RevisionId=expected[0], Environment={"Variables": env})
                client.get_waiter("function_updated").wait(FunctionName=function)
                _require(_configuration(client, function, approval, update=revert)[1] == env,
                         "Previous API not restored")
                _previous(s3, bucket, _read(s3, bucket, STATE)[0], env)
            raise
        _require(_configuration(client, function, approval) == expected, "API changed during probe")
        s3.put_object(Bucket=bucket, Key=STATE, Body=raw, IfMatch=etag,
                      ContentType="application/json", CacheControl="no-cache")
        _require(_read(s3, bucket, STATE)[0] == raw and
                 _configuration(client, function, approval) == expected, "Activation readback failed")
    except Exception as error:
        raise NativeReleaseError(
            f"Reconcile manually before retry: previous={digest(current)} candidate={release.sha256} "
            f"cause={type(error).__name__}"
        ) from error
    return "published"


def _probe(probe, release):
    health = probe(release.pins())
    _require(health.get("ok") is True and health.get("status") == "ready" and
             health.get("gtfs_sha256") == release.pins()["GTFS_DATA_VERSION"] and
             health.get("gtfs_release_sha256") == release.sha256, "Published generation not ready")


def lambda_handler(event, context):
    """Separate, manually invoked publisher. No trigger in the existing weekly path."""
    _keys(event, ("approval_sha256",), "publication request")
    return _run(event["approval_sha256"])


def weekly_handler(event, context):
    import os

    _keys(event, ("weekly_sha256",), "weekly publication")
    return _run(event["weekly_sha256"], _sha(os.environ["TOEI_WEEKLY_ANCHOR"], "weekly anchor"))


def _run(receipt, anchor=None):
    import os
    from datetime import datetime
    import boto3
    from botocore.config import Config
    from production_health_probe import JST, fetch_json, verify_published_routes

    env = os.environ
    url = env["MONITORING_API_BASE_URL"]
    _require(url.startswith("https://"), "HTTPS health endpoint required")
    settings = Config(retries={"total_max_attempts": 1})

    def probe(pins):
        verify_published_routes(url, pins["GTFS_DATA_VERSION"])
        return fetch_json(url, "/healthz", 25)[0]

    status = publish(s3=boto3.client("s3", config=settings),
                     client=boto3.client("lambda", config=settings),
                     bucket=env["S3_BUCKET_NAME"], stage_bucket=env[STAGE_BUCKET],
                     function=env["API_FUNCTION_NAME"], approval_sha256=receipt, weekly_anchor=anchor,
                     first_day=datetime.now(JST).date(),
                     adult_fare=int(env["MONITORING_EXPECTED_BUS_FARE_YEN"]),
                     probe=probe)
    return {"status": status, "approval_sha256": receipt}
