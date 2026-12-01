"""Explicit emergency release of the already verified single-file image."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
import urllib.error

from prepare import BASE, TAG, OUT, ROOT, PATH, require, cmd, probe

REGION = "us-west-2"
ACCOUNT = "314267685786"
REGISTRY = ACCOUNT + ".dkr.ecr." + REGION + ".amazonaws.com"
REPO = "toeigo-api"
DEST = REGISTRY + "/" + REPO + ":walk-overlay-emergency-20261201"
QUERY = "{Image:Code.ResolvedImageUri,Revision:Configuration.RevisionId,State:Configuration.State,Update:Configuration.LastUpdateStatus}"


def aws(*args):
    return json.loads(cmd("aws", *args, "--region", REGION, "--output", "json"))


def current():
    return aws("lambda", "get-function", "--function-name", REPO, "--query", QUERY)


def request(url, body=None):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        error.add_note(error.read().decode("utf-8"))
        raise


def save(name, obj):
    with (OUT / name).open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def projected(payload):
    result = probe.normalized(payload)
    for c in result["candidates"]:
        geometry = c.get("route_geometry")
        if geometry is not None and any(s["kind"] in ("bus", "rail") for s in geometry):
            c["route_geometry"] = [s for s in geometry if s["kind"] != "walk"]
    return result


def health(url):
    value = request(url + "/healthz")
    require(value["ok"] is True and value["status"] == "ready", f"unhealthy: {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deploy", action="store_true", required=True)
    parser.add_argument("--resume-pushed-index", action="store_true",
                        help="Use only the pinned already-pushed index, verify its single runnable image")
    parser.add_argument("--verify-manifest-id", action="store_true",
                        help="Explicitly verify the tested Docker ID against the pinned index or runnable manifest digest")
    args = parser.parse_args()
    require(not args.verify_manifest_id or args.resume_pushed_index,
            "--verify-manifest-id requires --resume-pushed-index")
    require(not (OUT / "deployment-plan.json").exists(), "existing deployment attempt; inspect evidence")
    build = json.loads((OUT / "build.json").read_text(encoding="utf-8"))
    result = json.loads((OUT / "result.json").read_text(encoding="utf-8"))
    require(result["passed"] is True and result["removed_walk_segments"] > 0, "local comparison not passed")
    require(build["base"] == BASE and build["image_id"] == result["image_id"], "build evidence mismatch")
    require(cmd("git", "branch", "--show-current") == "main", "main required")
    source = subprocess.check_output(["git", "show", "HEAD:" + PATH], cwd=ROOT)
    require(hashlib.sha256(source).hexdigest() == build["endpoint_sha256"], "source changed")
    require(cmd("docker", "image", "inspect", TAG, "--format", "{{.Id}}") == build["image_id"], "local image changed")
    require(cmd("gh", "variable", "get", "TOKYO_API_AUTO_DEPLOY", "--repo", "kaeruko/tobus_go") == "false", "auto deployment must be false")
    require(aws("sts", "get-caller-identity", "--query", "Account") == ACCOUNT, "wrong AWS account")
    old = current()
    require(old["Image"] == BASE and old["State"] == "Active" and old["Update"] == "Successful", f"unexpected production state: {old}")
    url = aws("lambda", "get-function-url-config", "--function-name", REPO)["FunctionUrl"].rstrip("/")
    health(url)
    queries = result["queries"]
    before = [request(url + "/route", q) for q in queries]
    require(all(p["candidates"] for p in before), "production baseline returned no route")
    require(any(any(s["kind"] == "walk" for s in c.get("route_geometry", []))
                and any(s["kind"] in ("bus", "rail") for s in c.get("route_geometry", []))
                for p in before for c in p["candidates"]), "production baseline has no mixed route")
    if args.resume_pushed_index:
        # Explicit resume of the stopped 2026-12-01 attempt. No repush or
        # format conversion; identify the exact already-tested image by config.
        previous = json.loads((OUT / "production-before.json").read_text(encoding="utf-8"))
        require(probe.normalized(previous) == probe.normalized(before),
                "production route baseline changed since first attempt")
        if args.verify_manifest_id:
            prior = json.loads((OUT / "production-before-resume.json").read_text(encoding="utf-8"))
            require(probe.normalized(prior) == probe.normalized(before),
                    "production baseline changed since resume")
            save("production-before-manifest-verification.json", before)
        else:
            save("production-before-resume.json", before)
        digest = "sha256:c47160d40af2a270d981685332eb72155b1cd7110bcaef39ee1e9bec73cc0161"
        index, = aws("ecr", "batch-get-image", "--repository-name", REPO,
                     "--image-ids", "imageDigest=" + digest)["images"]
        require(index["imageId"]["imageDigest"] == digest, "index digest mismatch")
        require(index["imageManifestMediaType"] in (
            "application/vnd.oci.image.index.v1+json",
            "application/vnd.docker.distribution.manifest.list.v2+json"),
            f"unexpected index media type: {index['imageManifestMediaType']}")
        manifest = json.loads(index["imageManifest"])
        descriptors = manifest["manifests"]
        runnable = [d for d in descriptors if d.get("platform") == {"architecture": "amd64", "os": "linux"}]
        require(len(runnable) == 1, "expected exactly one linux/amd64 image")
        child = runnable[0]
        for descriptor in descriptors:
            if descriptor is child:
                continue
            require(descriptor.get("platform") == {"architecture": "unknown", "os": "unknown"}
                    and descriptor.get("annotations", {}).get("vnd.docker.reference.type") == "attestation-manifest"
                    and descriptor.get("annotations", {}).get("vnd.docker.reference.digest") == child["digest"],
                    "unexpected additional manifest in index")
        image, = aws("ecr", "batch-get-image", "--repository-name", REPO,
                     "--image-ids", "imageDigest=" + child["digest"])["images"]
        require(image["imageId"]["imageDigest"] == child["digest"], "child digest mismatch")
        evidence = {"index": index, "child": image}
        if args.verify_manifest_id:
            prior = json.loads((OUT / "pushed-index-evidence.json").read_text(encoding="utf-8"))
            require(prior == evidence, "pinned remote index evidence changed")
            save("pushed-index-manifest-verification.json", evidence)
        else:
            save("pushed-index-evidence.json", evidence)
        print("Verified pinned index and single linux/amd64 image.", flush=True)
    else:
        save("production-before.json", before)
        print("Production baseline verified. Pushing exact tested image.", flush=True)
        auth = OUT / "docker-auth"
        auth.mkdir(exist_ok=False)
        password = subprocess.check_output(["aws", "ecr", "get-login-password", "--region", REGION])
        try:
            subprocess.run(["docker", "--config", str(auth), "login", "--username", "AWS",
                            "--password-stdin", REGISTRY], input=password, check=True)
            subprocess.run(["docker", "tag", TAG, DEST], check=True)
            subprocess.run(["docker", "--config", str(auth), "push", DEST], check=True)
        finally:
            del password
            subprocess.run(["docker", "--config", str(auth), "logout", REGISTRY], check=True)
        image, = aws("ecr", "batch-get-image", "--repository-name", REPO,
                     "--image-ids", "imageTag=walk-overlay-emergency-20261201")["images"]
    require(image["imageManifestMediaType"] in ("application/vnd.docker.distribution.manifest.v2+json",
                                                "application/vnd.oci.image.manifest.v1+json"), "unsupported image manifest")
    manifest = json.loads(image["imageManifest"])
    config_digest = manifest["config"]["digest"]
    if args.verify_manifest_id:
        # Docker's local ID may identify a manifest/index instead of config.
        # This is an explicit different identity proof, NOT a bypass: exact
        # digest equality binds every descriptor and the sole runnable image.
        identity = {"tested_id": build["image_id"], "index_digest": digest,
                    "runnable_digest": child["digest"], "config_digest": config_digest}
        print(json.dumps(identity, indent=2), flush=True)
        require(build["image_id"] in (digest, child["digest"]),
                f"tested local ID is neither the exact pinned index nor runnable manifest: {identity}")
        save("manifest-identity-proof.json", identity)
        print("Exact manifest identity verified.", flush=True)
    else:
        require(config_digest == build["image_id"],
                f"pushed image differs from tested image: config={config_digest}, tested={build['image_id']}")
    new = REGISTRY + "/" + REPO + "@" + image["imageId"]["imageDigest"]
    require(current() == old, "production changed during preparation")
    save("deployment-plan.json", {"old": old, "new": new, "queries": queries})
    print("Updating existing Lambda image only.", flush=True)
    update = aws("lambda", "update-function-code", "--function-name", REPO,
                 "--image-uri", new, "--revision-id", old["Revision"],
                 "--query", "{RevisionId:RevisionId}")
    save("update-response.json", update)
    subprocess.run(["aws", "lambda", "wait", "function-updated", "--function-name", REPO,
                    "--region", REGION], check=True)
    installed = current()
    require(installed["Image"] == new and installed["State"] == "Active" and installed["Update"] == "Successful",
            f"unexpected deployed state: {installed}")
    health(url)
    after = [request(url + "/route", q) for q in queries]
    save("production-after.json", after)
    require([projected(p) for p in before] == [probe.normalized(p) for p in after],
            "post-deploy mismatch; stop, inspect deployment-plan.json before any rollback")
    save("deployment-result.json", {"passed": True, "installed": installed})
    print("PASS: production route payload unchanged except mixed-route walking geometry.", flush=True)


if __name__ == "__main__":
    main()
