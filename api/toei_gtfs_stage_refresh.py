"""Dedicated non-production weekly Lambda handler for native stage artifacts.

Configure handler toei_gtfs_stage_refresh.lambda_handler in a separate Lambda.
The role must not have production S3 writes or lambda:UpdateFunctionConfiguration.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile

from gtfs_refresh import DEFAULT_SOURCE_URL, UrllibDownloader, build_authenticated_source_url
from gtfs_state import sha256_file
from toei_gtfs_native_stage import (
    REFERENCE_NAMES, _read_verified, build_native_stage, staging_bucket, store_native_stage,
)
from toei_gtfs_release_manifest import _require, _sha, artifact_key

REFERENCE_ENV = {
    "rail_reference_graph": "TOEI_STAGE_RAIL_REFERENCE_SHA256",
    "legacy_alias_reference": "TOEI_STAGE_LEGACY_ALIAS_SHA256",
    "editorial_bindings": "TOEI_STAGE_EDITORIAL_SHA256",
}


def builder_code_sha256():
    """Digest the deployed Python sources, excluding tests and benchmarks."""
    root = Path(__file__).resolve().parent
    files = sorted(p for p in root.rglob("*.py")
                   if not {"tests", "benchmarks", "__pycache__"}.intersection(p.relative_to(root).parts))
    digest = hashlib.sha256()
    for p in files:
        name = p.relative_to(root).as_posix().encode()
        body = p.read_bytes()
        digest.update(len(name).to_bytes(4, "big") + name)
        digest.update(len(body).to_bytes(8, "big") + body)
    return digest.hexdigest()


def refresh_stage(*, s3, downloader, environ, directory):
    bucket = staging_bucket(environ)
    code_sha = builder_code_sha256()
    _require(code_sha == _sha(environ.get("TOEI_STAGE_BUILDER_CODE_SHA256"), "stage builder"),
             "Deployed stage builder code checksum mismatch")
    revision = environ["TOEI_STAGE_BUILDER_REVISION"]
    ref_shas = {name: _sha(environ.get(key), name) for name, key in REFERENCE_ENV.items()}
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=False)
    references = {}
    for name in sorted(REFERENCE_NAMES):
        path = root / name
        sha = ref_shas[name]
        _read_verified(s3, bucket, artifact_key(name, sha, sha), path, sha)
        references[name] = path
    source = root / "source.zip"
    url = build_authenticated_source_url(environ.get("GTFS_SOURCE_URL", DEFAULT_SOURCE_URL),
                                         environ.get("ODPT_API_TOKEN", ""))
    download = downloader.download(url, {}, str(source))
    _require(download.status_code == 200 and download.size > 0 and download.sha256 is not None,
             "Native stage requires a complete newly downloaded ZIP")
    _require(source.stat().st_size == download.size
             and sha256_file(str(source)) == download.sha256, "Downloaded ZIP receipt mismatch")
    stage, paths, counts = build_native_stage(
        source, references, root / "release", expected_source_sha=download.sha256,
        reference_shas=ref_shas, builder_revision=revision, builder_code_sha=code_sha,
        mode=environ["TOEI_GTFS_NATIVE_MODE"])
    pins = store_native_stage(s3, bucket, stage, paths, root / "release" / "manifest.json")
    return {"status": "staged_only", "manifest_sha256": stage.sha256,
            "source_sha256": download.sha256, "api_pins_not_applied": pins,
            "counts": counts, "production_publication": False}


def lambda_handler(event, context):
    import boto3

    staging_bucket(os.environ)
    with tempfile.TemporaryDirectory(prefix="toei-stage-refresh-") as tmp:
        result = refresh_stage(s3=boto3.client("s3"), downloader=UrllibDownloader(),
                               environ=os.environ, directory=Path(tmp) / "generation")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return result
