"""Read-only preflight for the existing v2 Tokyo Lambda deployment.

Run from repository root with --account, --expected-source and --output-dir.
Does not export Lambda secrets, invoke functions or write to AWS.
"""
import argparse
import base64
import hashlib
import json
import re
import urllib.request
from pathlib import Path

import boto3


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--account", required=True)
    parser.add_argument("--expected-source", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    session = boto3.Session(region_name="us-west-2")
    require(session.client("sts").get_caller_identity()["Account"] == args.account, "account mismatch")
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    functions = session.client("lambda")
    s3 = session.client("s3")
    report = {}

    def save():
        (out / "baseline.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf8")

    for name in ("toeigo-api", "toeigo-gtfs-refresh"):
        fn = functions.get_function(FunctionName=name)
        cfg = fn["Configuration"]
        require(cfg["State"] == "Active" and cfg["LastUpdateStatus"] == "Successful", name)
        report[name] = {k: cfg.get(k) for k in ("RevisionId", "LastModified", "CodeSha256",
                         "PackageType", "Handler", "Runtime", "MemorySize", "Timeout", "EphemeralStorage")}
        if name == "toeigo-api":
            env = cfg["Environment"]["Variables"]
            require(env["GTFS_DATA_VERSION"] == args.expected_source, "source changed")
            require("TOEI_GTFS_NATIVE_MODE" not in env, "unexpected native mode")
            bucket = env["S3_BUCKET_NAME"]
            report["pins"] = {k: env[k] for k in ("GTFS_DATA_VERSION", "S3_GTFS_STATE_KEY", "S3_PREBUILT_KEY")}
            uri = fn["Code"]["ResolvedImageUri"]
            repo, digest = uri.split("/", 1)[1].split("@")
            images = session.client("ecr").describe_images(repositoryName=repo,
                         imageIds=[{"imageDigest": digest}])["imageDetails"]
            require(len(images) == 1 and images[0]["imageDigest"] == digest, "missing API image")
            report[name]["image"] = uri
        else:
            require(cfg["Handler"] == "gtfs_refresh_compiled.lambda_handler", "unexpected weekly handler")
            with urllib.request.urlopen(fn["Code"]["Location"], timeout=60) as response:
                code = response.read()
            require(hashlib.sha256(code).digest() == base64.b64decode(cfg["CodeSha256"]), "weekly hash")
            (out / "weekly.zip").write_bytes(code)
        save()

    def fetch(key, filename, sha=None):
        obj = s3.get_object(Bucket=bucket, Key=key, ExpectedBucketOwner=args.account)
        h = hashlib.sha256()
        path = out / filename
        with obj["Body"] as stream, path.open("xb") as f:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
                f.write(block)
        require(path.stat().st_size == obj["ContentLength"], "size mismatch " + filename)
        require(sha is None or h.hexdigest() == sha, "checksum mismatch " + filename)
        report[filename] = dict(key=key, sha256=h.hexdigest(), etag=obj["ETag"],
                                version=obj.get("VersionId"), size=path.stat().st_size)
        save()
        print(filename, path.stat().st_size, flush=True)
        return path

    state_key = "gtfs/toei/state.json"
    state = json.loads(fetch(state_key, "state.json").read_bytes())
    sha = report["state.json"]["sha256"]
    require(env["S3_GTFS_STATE_KEY"] == f"gtfs/toei/manifests/{sha}.json", "manifest pin mismatch")
    fetch(env["S3_GTFS_STATE_KEY"], "manifest.json", sha)
    require(state["sha256"] == args.expected_source, "state mismatch")
    graph = env["S3_PREBUILT_KEY"]
    match = re.fullmatch(r"deployments/prebuilt/([0-9a-f]{64})/app_data\.pkl", graph)
    require(match, "graph key mismatch")
    fetch(state["object_key"], "source.zip", args.expected_source)
    fetch(state["compiled_state_key"], "compiled.pkl.gz", state["compiled_state_sha256"])
    fetch(graph, "graph.pkl", match[1])
    for name in ("toeigo-api", "toeigo-gtfs-refresh"):
        require(functions.get_function_configuration(FunctionName=name)["RevisionId"] ==
                report[name]["RevisionId"], "Lambda changed during snapshot")
    require(s3.head_object(Bucket=bucket, Key=state_key, ExpectedBucketOwner=args.account)["ETag"] ==
            report["state.json"]["etag"], "canonical state changed")
    report["verified"] = True
    save()


if __name__ == "__main__":
    main()
