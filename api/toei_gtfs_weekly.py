"""Separate scheduler and validation Lambdas. Neither can switch the API."""
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

import boto3
from botocore.config import Config

import toei_gtfs_native_stage as native
import toei_gtfs_publication as pub
from production_health_probe import JST
from toei_gtfs_release_manifest import _keys, _require, _sha, canonical_bytes

NO_RETRY = Config(retries={"total_max_attempts": 1})


def validate_candidate(s3, source, stage, root, day, fare):
    assets = native._load_verified_assets(s3, source, stage, root)
    pub.verify_service(root / "source_zip", day, fare)
    rail = native.load_tokyo_prebuilt(str(root / "rail_reference_graph"))
    graph = assets.data
    native.validate_direct_toei_bus_topology(
        native.extract_rail_base(rail["G"]), graph["G"], graph["TM"], assets.repository,
        spatial_index=graph["SI"])
    _require(all(getattr(graph["TM"], k) == getattr(rail["TM"], k)
                 for k in native._RAIL_MANAGER_FIELDS if hasattr(rail["TM"], k)),
             "Weekly rail timetable mismatch")
    refs = {k: root / k for k in native.REFERENCE_NAMES}
    _, bindings = native._read_references(refs, stage.draft.data["bus_topology"]["base_graph_sha256"])
    snapshot = native.build_native_explore_snapshot(
        assets.repository, graph["TM"], bindings, stage.draft.data["sha256"])
    _require(canonical_bytes(native.explore_payload(snapshot)) == (root / "explore_snapshot").read_bytes(),
             "Weekly Explore mismatch")


def review_handler(event, context):
    _keys(event, ("previous_sha256", "stage_sha256"), "weekly review")
    previous = _sha(event["previous_sha256"], "previous state")
    candidate = _sha(event["stage_sha256"], "candidate")
    anchor = _sha(os.environ["TOEI_WEEKLY_ANCHOR"], "manual anchor")
    bucket, source = os.environ["S3_BUCKET_NAME"], os.environ[pub.STAGE_BUCKET]
    _require(bucket and source and source != bucket, "Separate buckets required")
    s3 = boto3.client("s3", config=NO_RETRY)
    raw, etag = pub._read(s3, bucket, pub.STATE)
    _require(pub.digest(raw) == previous, "Concurrent generation change")
    active = pub._approved(s3, bucket, raw, previous)
    _require(active.approval.get("anchor_sha256", previous) == anchor, "Inactive anchor")
    _require(pub._read(s3, bucket, pub.MANIFESTS + previous + ".json")[0] == raw,
             "Active snapshot mismatch")
    payload, _ = pub._read(s3, source, native.PREFIX + candidate + ".json")
    stage = native.load_stage_manifest(payload, candidate, expected_mode=native.MODE)
    pub._same_policy(active, stage)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        validate_candidate(s3, source, stage, root, datetime.now(JST).date(),
                           int(os.environ["MONITORING_EXPECTED_BUS_FARE_YEN"]))
        receipt = canonical_bytes(dict(decision=pub.AUTOMATIC, bucket=bucket,
            function_arn=active.approval["function_arn"], api_code_sha256=active.approval["api_code_sha256"],
            previous_sha256=previous, stage_sha256=candidate, anchor_sha256=anchor))
        sha = pub.digest(receipt)
        path = root / "weekly.json"
        path.write_bytes(receipt)
        s3.head_object(Bucket=bucket, Key=pub.STATE, IfMatch=etag)
        native._put_immutable(s3, bucket, pub.WEEKLY + sha + ".json", path, sha)
    return {"weekly_sha256": sha}


def _invoke(client, role, event):
    response = client.invoke(FunctionName=os.environ["TOEI_WEEKLY_" + role],
                             InvocationType="RequestResponse", Payload=canonical_bytes(event))
    with response["Payload"] as body:
        _require(response["StatusCode"] == 200 and not response.get("FunctionError"),
                 "Weekly function failed: " + role)
        return native._json(body.read())


def lambda_handler(event, context):
    phase = "input"
    try:
        _require(event == {"source": "eventbridge-scheduler"}, "Unexpected scheduler event")
        client = boto3.client("lambda", config=NO_RETRY.merge(Config(read_timeout=600)))
        phase = "snapshot"
        state, _ = pub._read(boto3.client("s3", config=NO_RETRY), os.environ["S3_BUCKET_NAME"], pub.STATE)
        _require(native._json(state).get("schema") == pub.SCHEMA, "Manual migration required")
        phase = "build"
        stage = _invoke(client, "BUILDER", event)
        _require(stage["status"] == "staged_only" and stage["production_publication"] is False,
                 "Unexpected stage result")
        phase = "review"
        receipt = _invoke(client, "REVIEWER", dict(previous_sha256=pub.digest(state),
                          stage_sha256=_sha(stage["manifest_sha256"], "stage")))
        _keys(receipt, ("weekly_sha256",), "weekly response")
        sha = _sha(receipt["weekly_sha256"], "weekly receipt")
        phase = "publish"
        result = _invoke(client, "PUBLISHER", receipt)
        _require(result["status"] in ("published", "unchanged") and result["approval_sha256"] == sha,
                 "Unexpected publication result")
        print(json.dumps(result))
        return result
    except Exception as error:
        failure = dict(phase=phase, error=type(error).__name__,
                       request_id=getattr(context, "aws_request_id", None))
        print(json.dumps(failure))
        boto3.client("sns", config=NO_RETRY).publish(
            TopicArn=os.environ["TOEI_WEEKLY_ALERT_TOPIC"], Subject="Toei GTFS weekly failure",
            Message=json.dumps(failure))
        raise
