"""Scheduler probes and GTFS CloudWatch alarm notifications."""

import json
import os
from datetime import datetime, timedelta
from urllib.parse import quote

from gtfs_observability import LATEST_RESULT, inspect_feed, s3_json, trip_counts
from production_health_probe import JST, ProbeFailure, check_readiness


def emit_metric(client, name, value, scheduled_time):
    metric = {"MetricName": name, "Value": value, "Unit": "Count"}
    if scheduled_time:
        metric["Timestamp"] = datetime.fromisoformat(scheduled_time.replace("Z", "+00:00"))
    client.put_metric_data(
        Namespace=os.environ.get("MONITORING_METRIC_NAMESPACE", "Toeigo/Monitoring/local"),
        MetricData=[metric],
    )


def probe_api(client, base_url, scheduled_time):
    try:
        result = {"ok": True, **check_readiness(base_url)}
    except ProbeFailure as failure:
        result = {"ok": False, **failure.details}
    emit_metric(client, "ApiProbeFailure", int(not result["ok"]), scheduled_time)
    print(json.dumps({"event": "api_probe", "observed_at_jst": datetime.now(JST).isoformat(), **result}), flush=True)
    return result


def probe_coverage(client, s3, base_url, bucket, state_key, scheduled_time, now):
    try:
        manifest, _ = s3_json(s3, bucket, state_key)
        source = manifest["sha256"]
        check_readiness(base_url, expected_sha256=source)
        counts = inspect_feed(
            s3, bucket, manifest, lambda archive: trip_counts(archive, now.astimezone(JST).date(), 8)
        )
    except Exception as error:
        print(json.dumps({"event": "gtfs_coverage", "ok": False, "reason": type(error).__name__}), flush=True)
        emit_metric(client, "GtfsCoverageFailure", 1, scheduled_time)
        raise
    gap_dates = [day for day, count in counts.items() if count == 0]
    result = {"event": "gtfs_coverage", "observed_at_jst": now.astimezone(JST).isoformat(),
              "ok": not gap_dates, "gtfs_sha256": source,
              "missing_service_dates": gap_dates, "daily_trips": counts}
    emit_metric(client, "GtfsCoverageFailure", int(not result["ok"]), scheduled_time)
    print(json.dumps(result), flush=True)
    return result


def _logs_url(region, function):
    escaped = quote(quote(f"/aws/lambda/{function}", safe=""), safe="").replace("%", "$")
    return f"https://{region}.console.aws.amazon.com/cloudwatch/home?region={region}#logsV2:log-groups/log-group/{escaped}"


def notify_gtfs_alarm(sns, s3, event, *, bucket, state_key, topic, functions, runbook, region):
    detail = event["detail"]
    alarm = detail["alarmName"]
    state = detail["state"]["value"]
    previous_state = detail["previousState"]["value"]
    if alarm not in functions or state not in ("ALARM", "OK"):
        raise ValueError("Unexpected GTFS alarm event")
    consecutive = alarm.endswith("-gtfs-consecutive-rejections")
    if state == "OK" and (previous_state != "ALARM" or consecutive):
        return {"notified": False, "reason": "no_recovery_transition"}

    stamp = datetime.fromisoformat(detail["state"]["timestamp"].replace("Z", "+00:00"))
    manifest, _ = s3_json(s3, bucket, state_key)
    outcome, _ = s3_json(s3, bucket, LATEST_RESULT, optional=True)
    if outcome is not None:
        observed = datetime.fromisoformat(outcome["observed_at_jst"])
        desired = outcome["status"] == "success" if state == "OK" else outcome["status"] != "success"
        if abs(stamp - observed) > timedelta(minutes=30) or not desired:
            outcome = None
    target = "GTFS連続更新拒否" if consecutive else "GTFS週次更新"
    label = "復旧" if state == "OK" else "障害"
    summary = outcome["reason"] if outcome else "週次実行の状態変化。CloudWatchログを確認"
    candidate = outcome.get("candidate_sha256") if outcome else None
    message = "\n".join([
        f"発生日時 (JST) {stamp.astimezone(JST).isoformat(timespec='seconds')}",
        f"対象 {target}",
        f"概要 {summary}",
        f"現行manifestのGTFS {manifest['sha256']}",
        f"候補GTFS {candidate or '未記録'}",
        f"CloudWatchログ {_logs_url(region, functions[alarm])}",
        f"復旧手順 {runbook}",
    ])
    response = sns.publish(TopicArn=topic, Subject=f"[都営でGO] {target} {label}", Message=message)
    result = {"notified": True, "event": "gtfs_alarm_notification",
              "alarm": alarm, "state": state, "sns_message_id": response["MessageId"]}
    print(json.dumps(result), flush=True)
    return result


def lambda_handler(event, context):
    import boto3

    if event.get("source") == "aws.cloudwatch":
        refresh = os.environ["GTFS_REFRESH_FUNCTION"]
        prefix = os.environ["ALARM_PREFIX"]
        return notify_gtfs_alarm(
            boto3.client("sns"), boto3.client("s3"), event,
            bucket=os.environ["GTFS_BUCKET"], state_key=os.environ["GTFS_STATE_KEY"],
            topic=os.environ["ALERT_TOPIC"], functions={
                f"{prefix}-gtfs-update-failure": refresh,
                f"{prefix}-gtfs-consecutive-rejections": refresh,
            },
            runbook=os.environ["RUNBOOK_URL"], region=os.environ["AWS_REGION"],
        )
    scheduled_time = event.get("scheduled_time")
    kind = event.get("check")
    if kind == "api":
        return probe_api(boto3.client("cloudwatch"), os.environ["API_BASE_URL"], scheduled_time)
    if kind == "gtfs-coverage":
        return probe_coverage(
            boto3.client("cloudwatch"), boto3.client("s3"), os.environ["API_BASE_URL"],
            os.environ["GTFS_BUCKET"], os.environ["GTFS_STATE_KEY"], scheduled_time, datetime.now(JST),
        )
    raise ValueError("Unknown production monitor invocation")
