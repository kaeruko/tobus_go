"""Build and compare a one-file overlay of the exact running production image.
No AWS mutations, no ECR push, no new OSM data, no store release.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "api/benchmarks/osm_existing_lambda_2026_11_30"))
import probe

BASE = "314267685786.dkr.ecr.us-west-2.amazonaws.com/toeigo-api@sha256:b06cbb0ac58618fbd664147abc995d8eddbbad775d026a9ec84cf6d841279a46"
SOURCE = "4a3fa860c6c570f4a6e4d8c6741da1ab0d28f954"
PATH = "api/app/route_endpoint.py"
TAG = "toeigo-walk-overlay-emergency:20261201"
OUT = ROOT / ".automation/tokyo-walk-overlay-emergency-2026-12-01"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def cmd(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True, encoding="utf-8").strip()


def main():
    require(cmd("git", "branch", "--show-current") == "main", "main required")
    source = subprocess.check_output(["git", "show", f"{SOURCE}:{PATH}"], cwd=ROOT)
    changed = subprocess.check_output(["git", "show", f"HEAD:{PATH}"], cwd=ROOT)
    require(changed != source, "endpoint patch missing")
    require("TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY" in changed.decode(), "emergency flag missing")
    image = json.loads(cmd("docker", "image", "inspect", BASE))[0]
    require(BASE in image["RepoDigests"], "base production digest not verified")
    require(image["Architecture"] == "amd64" and image["Os"] == "linux", "wrong base architecture")
    installed = cmd("docker", "run", "--rm", "--pull=never", "--network=none",
                    "--entrypoint", "/var/lang/bin/python", BASE, "-c",
                    "import hashlib; from pathlib import Path; print(hashlib.sha256(Path('/var/task/app/route_endpoint.py').read_bytes()).hexdigest())")
    # The exact running image was audited after the initial SHA mismatch:
    # all 193 lines use CRLF, whereas the Git blob uses LF. Pin the actual
    # image bytes and independently verify their exact CRLF representation.
    expected_installed = "f03a765082d35aa608dac5b7bd90942a79303a10c5d402ec45ded1ff7fedb3c7"
    require(source.count(b"\n") == 193 and b"\r" not in source,
            "unexpected Git baseline newline format")
    require(hashlib.sha256(source.replace(b"\n", b"\r\n")).hexdigest() == expected_installed,
            "Git baseline does not reproduce the audited production bytes")
    require(installed == expected_installed,
            f"production endpoint SHA mismatch: {installed}, expected {expected_installed}")
    OUT.mkdir(exist_ok=False)
    context = OUT / "context"
    context.mkdir()
    (context / "route_endpoint.py").write_bytes(changed)
    (context / "Dockerfile").write_text(
        f"FROM {BASE}\nCOPY route_endpoint.py /var/task/app/route_endpoint.py\n"
        "ENV TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY=1\n", encoding="utf-8")
    subprocess.run(["docker", "build", "--pull=false", "--network=none",
                    "--tag", TAG, str(context)], cwd=ROOT, check=True)
    candidate = json.loads(cmd("docker", "image", "inspect", TAG))[0]
    require(candidate["RootFS"]["Layers"][:-1] == image["RootFS"]["Layers"],
            "image changed more than one filesystem layer")
    (OUT / "build.json").write_text(json.dumps({
        "base": BASE, "base_id": image["Id"], "image_id": candidate["Id"],
        "endpoint_sha256": hashlib.sha256(changed).hexdigest(),
        "git_head": cmd("git", "rev-parse", "HEAD"),
    }, indent=2), encoding="utf-8")
    # Reuse the fixed read-only production graph/GTFS HTTP harness.
    # The old harness stops and removes only its own transient test containers.
    # Explicit date and queries: no realtime, no production traffic.
    probe.QUERIES = [dict(q, target_date_str="2026-12-02") for q in probe.QUERIES]
    probe.QUERIES += [dict(alat=35.675124, alon=139.752749,
                           blat=35.6810221, blon=139.76889409999998,
                           pref="fewTransfers", start_time="08:11",
                           target_date_str="2026-12-02",
                           transport_scope=["toei_bus", "toei_subway"])]
    before = probe.trial("before", BASE, False, output_dir=OUT)
    after = probe.trial("after", TAG, False, output_dir=OUT)
    removed = 0
    for b, a in zip(before["search_before"], after["search_before"], strict=True):
        expected = probe.normalized(b["body"])
        for c in expected["candidates"]:
            geometry = c.get("route_geometry")
            if geometry is not None and any(s["kind"] in ("bus", "rail") for s in geometry):
                keep = [s for s in geometry if s["kind"] != "walk"]
                removed += len(geometry) - len(keep)
                c["route_geometry"] = keep
        require(expected == probe.normalized(a["body"]), "non-walk payload changed")
    require(removed > 0, "no mixed walking geometry tested")
    result = {"passed": True, "image_id": candidate["Id"],
              "removed_walk_segments": removed, "queries": probe.QUERIES,
              "before_ms": [x["ms"] for x in before["search_before"]],
              "after_ms": [x["ms"] for x in after["search_before"]],
              "before_memory": before["after"], "after_memory": after["after"]}
    (OUT / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
