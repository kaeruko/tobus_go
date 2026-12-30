"""Disposable AWS rehearsal adapter. Excluded from normal images by .dockerignore."""
import json
import os
import re
import time
from unittest.mock import patch

import boto3
from botocore.config import Config
from requests.structures import CaseInsensitiveDict


def handler(event, context):
    import production_health_probe
    import toei_gtfs_publication

    match = re.fullmatch(r"(toeigo-v3check-[0-9a-f]{12})-publisher", context.function_name)
    if not match:
        raise ValueError("isolated publisher required")
    prefix = match[1]
    target = prefix + "-api"
    if (os.environ["API_FUNCTION_NAME"] != target or
            os.environ["S3_BUCKET_NAME"] != prefix + "-dest" or
            os.environ["S3_GTFS_NATIVE_STAGING_BUCKET"] != prefix + "-source" or
            os.environ["MONITORING_API_BASE_URL"] != "https://isolated.invalid"):
        raise ValueError("unexpected rehearsal resources")
    probes = []

    def invoke(base_url, path, timeout, payload=None):
        if base_url != "https://isolated.invalid" or path not in (
                "/healthz", "/warmup", "/route", "/fare/apply"):
            raise ValueError("unknown probe")
        method = "POST" if payload is not None else "GET"
        request = dict(version="2.0", rawPath=path, rawQueryString="",
                       headers={"host": "isolated.invalid", "content-type": "application/json",
                                "x-app-city": "tokyo"},
                       requestContext={"http": dict(method=method, path=path, sourceIp="127.0.0.1")},
                       body=json.dumps(payload) if payload is not None else "", isBase64Encoded=False)
        config = Config(read_timeout=timeout, retries={"total_max_attempts": 1})
        client = boto3.client("lambda", config=config)
        start = time.monotonic()
        result = client.invoke(FunctionName=target, InvocationType="RequestResponse",
                               Payload=json.dumps(request).encode())
        raw = result["Payload"].read()
        if result.get("FunctionError") or result["StatusCode"] != 200:
            raise RuntimeError("API invocation failed " + path)
        response = json.loads(raw)
        if response["statusCode"] != 200 or response.get("isBase64Encoded"):
            raise RuntimeError("API contract failure " + path)
        seconds = time.monotonic() - start
        if seconds > timeout:
            raise TimeoutError(path)
        probes.append(dict(path=path, seconds=seconds))
        return json.loads(response["body"]), CaseInsensitiveDict(response["headers"]), seconds

    with patch.object(production_health_probe, "fetch_json", invoke):
        status = toei_gtfs_publication.lambda_handler(event, context)
    return dict(status, probes=probes)
