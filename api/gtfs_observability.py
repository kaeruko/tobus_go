"""Validate operating dates and persist the weekly GTFS verification result."""

import csv
import hashlib
import io
import json
import tempfile
import zipfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import PurePosixPath

from production_health_probe import (
    JST, PROBE_ROUTE_ID, SHA256, ProbeFailure, verify_published_routes,
)


PREFIX = "gtfs/toei/monitoring"
LATEST_RESULT = f"{PREFIX}/latest.json"
_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_MAX_ZIP = 128 * 1024 * 1024


def s3_json(s3, bucket, key, *, optional=False):
    if optional:
        matches = s3.list_objects_v2(Bucket=bucket, Prefix=key, MaxKeys=1)
        if not any(item["Key"] == key for item in matches.get("Contents", [])):
            return None, None
    response = s3.get_object(Bucket=bucket, Key=key)
    with response["Body"] as file:
        raw = file.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise ValueError("GTFS monitoring JSON exceeds the size limit")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("GTFS monitoring JSON must be an object")
    return value, hashlib.sha256(raw).hexdigest()


def _put_json(s3, bucket, key, data, **conditions):
    s3.put_object(Bucket=bucket, Key=key, ContentType="application/json",
                  Body=(json.dumps(data, ensure_ascii=False, sort_keys=True) + "\n").encode(),
                  **conditions)


def _table(archive, name, *, optional=False):
    matches = [member for member in archive.infolist()
               if not member.is_dir() and PurePosixPath(member.filename).name == name]
    if not matches and optional:
        return
    if len(matches) != 1 or matches[0].file_size > 32 * 1024 * 1024:
        raise ValueError(f"Invalid GTFS monitoring table {name}")
    with archive.open(matches[0]) as raw:
        yield from csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig"))


def trip_counts(archive, first_day, days):
    trips = Counter(row["service_id"] for row in _table(archive, "trips.txt"))
    calendars = list(_table(archive, "calendar.txt", optional=True))
    overrides = {}
    for row in _table(archive, "calendar_dates.txt", optional=True):
        if row["exception_type"] not in ("1", "2"):
            raise ValueError("Invalid GTFS service exception")
        overrides.setdefault(row["date"], {})[row["service_id"]] = row["exception_type"]
    if not trips or not (calendars or overrides):
        raise ValueError("GTFS has no dated trip services")
    result = {}
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        key = day.strftime("%Y%m%d")
        active = {
            row["service_id"] for row in calendars
            if row["start_date"] <= key <= row["end_date"] and row[_WEEKDAYS[day.weekday()]] == "1"
        }
        for service, exception in overrides.get(key, {}).items():
            if exception == "1":
                active.add(service)
            else:
                active.discard(service)
        result[day.isoformat()] = sum(trips[service] for service in active)
    return result


def reviewed_adult_fare(archive):
    rules = [row for row in _table(archive, "fare_rules.txt") if row["route_id"] == PROBE_ROUTE_ID]
    if len(rules) != 1 or any(rules[0].get(key) for key in ("origin_id", "destination_id", "contains_id")):
        raise ValueError("Representative GTFS route no longer has a single flat fare")
    attributes = [row for row in _table(archive, "fare_attributes.txt") if row["fare_id"] == rules[0]["fare_id"]]
    if len(attributes) != 1 or attributes[0]["currency_type"] != "JPY":
        raise ValueError("Representative GTFS route has invalid fare attributes")
    return int(attributes[0]["price"])


def inspect_feed(s3, bucket, manifest, inspect):
    source, key = manifest["sha256"], manifest["object_key"]
    if not SHA256.fullmatch(source) or not key.endswith(f"/{source}.zip"):
        raise ValueError("GTFS ZIP key does not identify the manifest source")
    response = s3.get_object(Bucket=bucket, Key=key)
    with response["Body"] as stream, tempfile.TemporaryFile() as target:
        digest, length = hashlib.sha256(), 0
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            length += len(chunk)
            if length > _MAX_ZIP:
                raise ValueError("GTFS ZIP exceeds the monitoring size limit")
            digest.update(chunk)
            target.write(chunk)
        if digest.hexdigest() != source:
            raise ValueError("GTFS ZIP checksum mismatch")
        target.seek(0)
        with zipfile.ZipFile(target) as archive:
            return inspect(archive)


def verify_current_release(store, api_url, *, expected_sha256, expected_adult_fare, now):
    manifest, fingerprint = s3_json(store.s3, store.bucket_name, store.state_key)
    if manifest["sha256"] != expected_sha256:
        raise ProbeFailure("/healthz", "published_manifest_changed")
    key = f"{PREFIX}/verified/{fingerprint}-{expected_adult_fare}.json"
    receipt, _ = s3_json(store.s3, store.bucket_name, key, optional=True)
    if receipt is not None:
        if (receipt["manifest_sha256"], receipt["gtfs_sha256"], receipt["adult_fare_yen"]) != (
            fingerprint, expected_sha256, expected_adult_fare
        ):
            raise ValueError("Release observation receipt does not match the configured GTFS and fare")
        return receipt
    summary = verify_published_routes(api_url, expected_sha256, now=now)
    adult_fare = inspect_feed(store.s3, store.bucket_name, manifest, reviewed_adult_fare)
    if adult_fare != expected_adult_fare:
        raise ProbeFailure("/route", "reviewed_adult_fare_changed")
    result = {
        **summary, "manifest_sha256": fingerprint, "gtfs_sha256": expected_sha256,
        "adult_fare_yen": adult_fare, "observed_at_jst": now.astimezone(JST).isoformat(),
    }
    _put_json(store.s3, store.bucket_name, key, result, IfNoneMatch="*")
    return result


def record_outcome(store, status, *, active_sha256, candidate_sha256=None, reason=None, now=None):
    now = (now or datetime.now(JST)).astimezone(JST)
    # Scheduler/Lambda retries share the same Monday. Count different weeks.
    week = now.date() - timedelta(days=now.weekday())
    streak = 0
    if status == "rejected":
        previous, _ = s3_json(
            store.s3, store.bucket_name, f"{PREFIX}/weeks/{week - timedelta(days=7)}.json",
            optional=True,
        )
        streak = 1 + (previous["consecutive_rejections"] if previous and previous["status"] == "rejected" else 0)
    result = {
        "event": "gtfs_update_outcome", "status": status, "failure": int(status != "success"),
        "observed_at_jst": now.isoformat(), "active_sha256": active_sha256,
        "candidate_sha256": candidate_sha256, "reason": reason, "consecutive_rejections": streak,
    }
    _put_json(store.s3, store.bucket_name, f"{PREFIX}/weeks/{week}.json", result)
    _put_json(store.s3, store.bucket_name, LATEST_RESULT, result)
    print(json.dumps(result, ensure_ascii=False), flush=True)
