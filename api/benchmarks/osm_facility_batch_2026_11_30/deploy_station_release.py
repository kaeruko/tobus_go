"""Explicit release of the exact tested dual-protocol image.

Verify anonymous ODbL downloads, source, CI, existing Lambda and ECR manifest
identity before updating code only. Preserve evidence; stop on any mismatch.
No automatic rollback, rebuild, data replacement or configuration update.
"""
import argparse
import hashlib
import json
import os
import subprocess
import time
from urllib.request import Request, build_opener, ProxyHandler
from urllib.parse import urlencode
from urllib.error import HTTPError

from prepare_station_release import (
    IMAGE, OUT, ROOT, OVERLAY, PRODUCT, RELEASE_TAG, NETWORK_SHA, MAPPING_SHA,
    BASE_DIGEST, cmd, sha, git_blob, require, save,
)
from verify_station_release import BUILT, REPORT, project, probe, HEADER, compare_geometry

REPO = "kaeruko/tobus_go"
ACCOUNT = "314267685786"
REGION = "us-west-2"
REGISTRY = ACCOUNT + ".dkr.ecr." + REGION + ".amazonaws.com"
FUNCTION = "toeigo-api"
OLD = REGISTRY + "/" + FUNCTION + "@" + BASE_DIGEST
TAG = "osm-walk-426-20261202"
DEST = REGISTRY + "/" + FUNCTION + ":" + TAG
CI_SHA = "55a80e98e72628e9284d3e037993d2f183e5206f"
CI_RUN = "46905659687"
EVIDENCE = OUT / "production-release"
OPENER = build_opener(ProxyHandler({}))
ASSETS = {
    "network.json.gz": NETWORK_SHA,
    "artifact-manifest.json": "30c9be2fb5519d02333719ce3f4e0a8996ba6532ab74cfe496a4ed94a9a09503",
    "OSM-DATA-NOTICE.txt": "bfc83ee2d207c5a6d3ccf2683ae88c93502aa6fd094b161151bed56005ba03de",
    "SHA256SUMS.txt": "6e76cf8b97b620a8e4e833b71c47e53caf6b755a7e711725c9658c5859f96afa",
}


def aws(*args):
    return json.loads(cmd("aws", *args, "--region", REGION, "--output", "json"))


def current():
    return aws("lambda", "get-function", "--function-name", FUNCTION,
               "--query", "{Image:Code.ResolvedImageUri,Revision:Configuration.RevisionId,State:Configuration.State,Update:Configuration.LastUpdateStatus}")


def configuration():
    # Compare values internally only; never persist environment or credentials.
    return aws("lambda", "get-function-configuration", "--function-name", FUNCTION,
               "--query", "{Memory:MemorySize,Timeout:Timeout,Architecture:Architectures,Storage:EphemeralStorage,Role:Role,Environment:Environment,ImageConfig:ImageConfigResponse,Vpc:VpcConfig,Tracing:TracingConfig}")


def source_gate():
    require(cmd("git", "branch", "--show-current") == "main", "main required")
    head = cmd("git", "rev-parse", "HEAD")
    require(head == cmd("git", "ls-remote", "origin", "refs/heads/main").split()[0],
            "main not synchronized")
    subprocess.run(["git", "merge-base", "--is-ancestor", CI_SHA, head], cwd=ROOT, check=True)
    changed = cmd("git", "diff", "--name-only", CI_SHA, head).splitlines()
    require(set(changed) <= {"pubspec.yaml", "api/benchmarks/osm_facility_batch_2026_11_30/deploy_station_release.py",
                            "docs/osm-remaining-station-geometry-trial-2026-12-01.md"},
            "untested changes since successful CI")
    for path in OVERLAY:
        require(git_blob(head, "api/" + path) == git_blob(PRODUCT, "api/" + path),
                f"product source changed: {path}")
    run = json.loads(cmd("gh", "api", f"repos/{REPO}/actions/runs/{CI_RUN}"))
    require(run["head_sha"] == CI_SHA and run["conclusion"] == "success", "CI gate failed")
    require(cmd("gh", "variable", "get", "TOKYO_API_AUTO_DEPLOY", "--repo", REPO) == "false",
            "automatic deployment must be disabled")
    return head


def read_http(url, body=None, *, new=False):
    headers = {"Content-Type": "application/json"}
    if new:
        headers.update(HEADER)
    req = Request(url, data=None if body is None else json.dumps(body).encode(), headers=headers)
    try:
        with OPENER.open(req, timeout=120) as response:
            return json.load(response)
    except HTTPError as error:
        error.add_note(error.read().decode("utf-8"))
        raise


def health(url):
    value = read_http(url + "/healthz")
    require(value["ok"] is True and value["status"] == "ready", "production not ready")


def fetch_manifest(digest=None, tag=None):
    selector = "imageDigest=" + digest if digest else "imageTag=" + tag
    result = aws("ecr", "batch-get-image", "--repository-name", FUNCTION, "--image-ids", selector)
    require(not result.get("failures") and len(result["images"]) == 1, "ECR image lookup failed")
    image, = result["images"]
    raw = image["imageManifest"]
    actual = "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()
    require(actual == image["imageId"]["imageDigest"], "ECR manifest digest mismatch")
    if digest:
        require(actual == digest, "ECR returned wrong manifest")
    return image, json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deploy", action="store_true", required=True)
    parser.parse_args()
    require(not EVIDENCE.exists(), "existing release attempt; inspect evidence before retry")
    head = source_gate()
    require(aws("sts", "get-caller-identity", "--query", "Account") == ACCOUNT, "wrong AWS account")
    prep = json.loads((OUT / "prepare-result.json").read_bytes())
    rows = [json.loads(line) for line in REPORT.read_text(encoding="utf-8").splitlines()]
    summary = rows[-1]
    require(prep["image_id"] == BUILT and prep["status"] == "PASS"
            and summary["kind"] == "summary" and summary["status"] == "PASS"
            and summary["image_id"] == BUILT and summary["legacy_route_cases"] == 20
            and summary["new_route_cases"] == 20 and summary["legacy_geometry_cases"] == 12
            and summary["new_geometry_cases"] == 78 and summary["concurrent_geometry_cases"] == 32,
            "release verification evidence mismatch")
    require(cmd("docker", "image", "inspect", IMAGE, "--format", "{{.Id}}") == BUILT,
            "tested local image changed")
    EVIDENCE.mkdir()
    for name, digest in ASSETS.items():
        require(sha(OUT / "public" / name) == digest, f"local public asset changed: {name}")
        url = f"https://github.com/{REPO}/releases/download/{RELEASE_TAG}/{name}"
        # No authenticated GitHub request or token is used for these downloads.
        with OPENER.open(Request(url), timeout=120) as response:
            received = hashlib.file_digest(response, "sha256").hexdigest()
        require(received == digest, f"anonymous public asset SHA mismatch: {name}")
        print(f"Public asset verified: {name}", flush=True)
    save(EVIDENCE / "publication-proof.json", ASSETS)
    old = current()
    require(old["Image"] == OLD and old["State"] == "Active" and old["Update"] == "Successful",
            "unexpected production image or state")
    config = configuration()
    require(config["Memory"] == 3008 and config["Timeout"] == 900
            and config["Architecture"] == ["x86_64"], "production resource settings changed")
    env = config["Environment"].get("Variables", {}) if config["Environment"] else {}
    require(not any(k.startswith("OSM_DISPLAY_") or k.startswith("OSM_STATION_IDENTITY_")
                    or k in {"TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY", "TOKYO_FEW_TRANSFERS_ARRIVAL_SLACK_MIN"}
                    for k in env), "Lambda environment overrides image release settings")
    url = aws("lambda", "get-function-url-config", "--function-name", FUNCTION)["FunctionUrl"].rstrip("/")
    health(url)
    previous = [json.loads(line) for line in
        (ROOT / ".automation/few-transfers-arrival-comparison-2026-12-01.jsonl").read_text(encoding="utf-8").splitlines()]
    require(previous[-1]["kind"] == "summary" and previous[-1]["status"] == "pass", "route evidence incomplete")
    queries = [r["request"] for r in previous if r["kind"] == "request" and r["server"] == "before"
               and r["case"] in {"court", "toei_bus_only", "tokyo_metro_only", "all_three_services"}]
    require(len(queries) == 8, "smoke corpus mismatch")
    # Use actual production as baseline; traffic inputs may have refreshed.
    before = [read_http(url + "/route", q) for q in queries]
    require(all(p["candidates"] for p in before), "production smoke has no route")
    require(any(any(s["kind"] in ("bus", "rail") for s in c["route_geometry"])
                for p in before for c in p["candidates"]), "no transit candidate tested")
    history = [json.loads(line) for line in
        (OUT.parent / "http-integration-resume.jsonl").read_text(encoding="utf-8").splitlines()]
    require(history[-1]["status"] == "PASS", "geometry evidence incomplete")
    ordinary = [r for r in history if r["kind"] == "geometry"
                and r["label"].startswith("existing-")
                and not any(k.endswith("_facility_id") for k in r["query"])]
    added = [r for r in history if r["kind"] == "geometry" and r["label"].startswith("new-")]
    require(len(ordinary) == 12 and len(added) == 12, "geometry corpus mismatch")
    selected_old = ordinary[:3]
    selected_new = added
    def geo(row, new=False):
        return read_http(url + "/display/walk-geometry?" + urlencode(row["query"]), new=new)
    before_geo = [geo(r) for r in selected_old]
    save(EVIDENCE / "before.json", dict(routes=before, geometry=before_geo, state=old))
    require(current() == old and configuration() == config, "production changed before push")
    print("Production baseline verified. Push exact tested image.", flush=True)
    # Docker auth is local and temporary. Password never appears in argv/logs.
    auth = EVIDENCE / "docker-auth"
    auth.mkdir()
    password = subprocess.check_output(["aws", "ecr", "get-login-password", "--region", REGION])
    try:
        subprocess.run(["docker", "--config", str(auth), "login", "--username", "AWS",
                        "--password-stdin", REGISTRY], input=password, check=True)
        subprocess.run(["docker", "tag", IMAGE, DEST], check=True)
        subprocess.run(["docker", "--config", str(auth), "push", DEST], check=True)
    finally:
        del password
        subprocess.run(["docker", "--config", str(auth), "logout", REGISTRY], check=True)
    outer, manifest = fetch_manifest(tag=TAG)
    outer_digest = outer["imageId"]["imageDigest"]
    child = outer
    if outer["imageManifestMediaType"] in ("application/vnd.oci.image.index.v1+json",
                                           "application/vnd.docker.distribution.manifest.list.v2+json"):
        runnable = [d for d in manifest["manifests"] if d.get("platform") ==
                    {"architecture": "amd64", "os": "linux"}]
        require(len(runnable) == 1, "expected one runnable amd64 manifest")
        descriptor, = runnable
        for d in manifest["manifests"]:
            if d is not descriptor:
                require(d.get("platform") == {"architecture": "unknown", "os": "unknown"}
                        and d.get("annotations", {}).get("vnd.docker.reference.type") == "attestation-manifest"
                        and d.get("annotations", {}).get("vnd.docker.reference.digest") == descriptor["digest"],
                        "unexpected index entry")
        child, manifest = fetch_manifest(digest=descriptor["digest"])
    require(child["imageManifestMediaType"] in ("application/vnd.oci.image.manifest.v1+json",
                                                 "application/vnd.docker.distribution.manifest.v2+json"),
            "Lambda requires a runnable image manifest")
    child_digest = child["imageId"]["imageDigest"]
    config_digest = manifest["config"]["digest"]
    proof = dict(tested=BUILT, index_or_manifest=outer_digest, runnable=child_digest, config=config_digest)
    save(EVIDENCE / "manifest-proof.json", proof)
    require(BUILT in (outer_digest, child_digest, config_digest), "pushed image identity not proven")
    new_image = REGISTRY + "/" + FUNCTION + "@" + child_digest
    require(source_gate() == head and current() == old and configuration() == config,
            "source or production changed before update")
    save(EVIDENCE / "deployment-plan.json", dict(old=old, new=new_image, source=head))
    print("Updating existing Lambda code image only.", flush=True)
    update = aws("lambda", "update-function-code", "--function-name", FUNCTION,
                 "--image-uri", new_image, "--revision-id", old["Revision"],
                 "--query", "{RevisionId:RevisionId}")
    save(EVIDENCE / "update-response.json", update)
    subprocess.run(["aws", "lambda", "wait", "function-updated", "--function-name", FUNCTION,
                    "--region", REGION], check=True)
    installed = current()
    require(installed["Image"] == new_image and installed["State"] == "Active"
            and installed["Update"] == "Successful", "unexpected installed state")
    require(configuration() == config, "production configuration changed")
    health(url)
    after_old = [read_http(url + "/route", q) for q in queries]
    after_new = [read_http(url + "/route", q, new=True) for q in queries]
    save(EVIDENCE / "after-routes.json", dict(legacy=after_old, new=after_new))
    require(probe.normalized(before) == probe.normalized(after_old), "legacy production route mismatch")
    require(probe.normalized(before) == [project(p) for p in after_new], "new production route projection mismatch")
    require(any(any(s["kind"] == "walk" for s in c["route_geometry"])
                and any(s["kind"] in ("bus", "rail") for s in c["route_geometry"])
                for p in after_new for c in p["candidates"]), "new mixed walking geometry missing")
    legacy_catalog = read_http(url + "/display/walk-facilities")
    new_catalog = read_http(url + "/display/walk-facilities", new=True)
    expected_catalog = next(r["payload"] for r in rows if r["kind"] == "new_catalog")
    require(legacy_catalog["groups"] == [] and new_catalog == expected_catalog, "production catalog mismatch")
    after_geo = [geo(r) for r in selected_old]
    new_geo = [geo(r, True) for r in selected_new]
    save(EVIDENCE / "after-geometry.json", dict(legacy=after_geo, new=new_geo))
    differences = [d for a,b in zip(before_geo, after_geo, strict=True) for d in compare_geometry(a,b)]
    differences += [d for r,b in zip(selected_new, new_geo, strict=True) for d in compare_geometry(r["payload"],b)]
    require(current() == installed and configuration() == config, "production changed during smoke")
    result = dict(status="PASS", installed=installed, rollback_image=OLD, legacy_route_cases=8,
                  new_route_cases=8, legacy_geometry_cases=3, new_geometry_cases=12,
                  new_catalog_groups=426, accepted_offset_differences=differences)
    save(EVIDENCE / "result.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
