"""Prepare an exact local release image and ODbL network distribution assets.

Do not push, publish, modify AWS or stop existing containers. Preserve the
current search implementation, emergency protection and legacy display DB.
"""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from check_frozen_station_trial import OUTPUT, MAPPING, NETWORK, MAPPING_SHA, NETWORK_SHA
from check_remaining_station_anchors import ROOT, FOLDER, require

BASE = "toeigo-walk-overlay-emergency:20261201"
BASE_DIGEST = "sha256:2dc402491c66b13bcd20b6ac06e36e437c7a04e4acdc197a087cf8ae75d2ddd2"
BASE_INDEX = "sha256:c47160d40af2a270d981685332eb72155b1cd7110bcaef39ee1e9bec73cc0161"
BASE_CONFIG = "sha256:d2dfe6c1da62a307533df2a966c20cd5f1accc1dca854dac38cf5a16cfbd64e4"
LEGACY_SHA = "747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d"
IMAGE = "toeigo-osm-426-release-local:20261202"
OUT = OUTPUT / "release-preparation-2026-12-02"
RELEASE_TAG = "osm-walk-display-data-2026-12-02"
URL = "https://github.com/kaeruko/tobus_go/releases/tag/" + RELEASE_TAG
OVERLAY = ("app/route_endpoint.py", "app/display_walk_routes.py",
           "display_walk_geometry.py", "display_walk_facilities.py",
           "tokyo_route_geometry.py", "tokyo_route_engine.py")
PRODUCT = "3634a32b9a0c79035c6982a88119f9982c613545"


def cmd(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True, encoding="utf-8").strip()


def git_blob(revision, path):
    return subprocess.check_output(["git", "show", revision + ":" + path], cwd=ROOT)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    require(not OUT.exists(), f"output exists: {OUT}")
    require(cmd("git", "branch", "--show-current") == "main", "main required")
    head = cmd("git", "rev-parse", "HEAD")
    require(head == cmd("git", "ls-remote", "origin", "refs/heads/main").split()[0],
            "main not synchronized")
    subprocess.run(["git", "diff", "--exit-code", "HEAD", "--",
                    *["api/" + p for p in OVERLAY]], cwd=ROOT, check=True)
    for path in OVERLAY:
        require(git_blob(head, "api/" + path) == git_blob(PRODUCT, "api/" + path),
                f"release overlay changed: {path}")
    require(sha(NETWORK) == NETWORK_SHA and sha(MAPPING) == MAPPING_SHA, "frozen data mismatch")
    with gzip.open(NETWORK, "rt", encoding="utf-8") as f:
        raw = json.load(f)
    require(set(raw) == {"schema", "bounds", "source", "tiles", "facilities"}
            and raw["schema"] == "display_walk_geometry/v5", "unexpected artifact schema")
    groups = raw["facilities"]["groups"]
    candidate = json.loads(MAPPING.read_bytes())
    require(len(groups) == 426 and len(candidate["mapping"]) == 245
            and candidate["trial_network_sha256"] == NETWORK_SHA
            and candidate["production_mapping_approved"] is False
            and set(candidate["mapping"].values()) <= {g["id"] for g in groups},
            "release data mismatch")
    source = raw["source"]
    require(all(source[k] for k in ("source_url", "source_date", "sha256")), "missing source provenance")
    manifest = dict(schema="osm_display_artifact_manifest/v1",
        artifact=dict(filename="network.json.gz", bytes=NETWORK.stat().st_size,
                      sha256=NETWORK_SHA, format=raw["schema"]),
        source=source, bounds=raw["bounds"],
        license=dict(spdx="ODbL-1.0", attribution="© OpenStreetMap contributors",
                     attribution_url="https://www.openstreetmap.org/copyright",
                     license_url="https://opendatacommons.org/licenses/odbl/1-0/",
                     derivative_database=True, public_distribution_url=URL),
        builder=dict(git_revision="297cec1cac4533f31466f7b0899169a7d916c8d4",
                     command="api/benchmarks/osm_facility_batch_2026_11_30/freeze_remaining_station_trial.py",
                     parent_network_sha256="916ec00092fb085a7ef0018c07d4b8503194899b390b17c6062960da698bcba9"),
        facility_groups=426, entrance_records=1492, unique_entrance_nodes=1490,
        contains_transit_graph=False)
    del raw, groups
    require(cmd("aws", "sts", "get-caller-identity", "--query", "Account",
                "--output", "text") == "314267685786", "wrong AWS account")
    current = cmd("aws", "lambda", "get-function", "--function-name", "toeigo-api",
                  "--region", "us-west-2", "--query", "Code.ResolvedImageUri", "--output", "text")
    require(current == "314267685786.dkr.ecr.us-west-2.amazonaws.com/toeigo-api@" + BASE_DIGEST,
            "production image changed")
    image, = json.loads(cmd("docker", "image", "inspect", BASE))
    require(image["Id"] in (BASE_DIGEST, BASE_INDEX, BASE_CONFIG)
            and image["Architecture"] == "amd64" and image["Os"] == "linux",
            "local emergency image identity mismatch")
    env = dict(x.split("=", 1) for x in image["Config"]["Env"])
    legacy_path = env["OSM_DISPLAY_NETWORK_PATH"]
    require(env["OSM_DISPLAY_NETWORK_SHA256"] == LEGACY_SHA
            and env["TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY"] == "1"
            and "OSM_STATION_IDENTITY_CANDIDATE" not in env
            and "OSM_STATION_IDENTITY_RELEASE" not in env
            and "TOKYO_FEW_TRANSFERS_ARRIVAL_SLACK_MIN" not in env,
            "unexpected base release configuration")
    require(legacy_path.startswith("/opt/osm-display/") and not any(c.isspace() for c in legacy_path),
            "unexpected legacy path")
    installed = cmd("docker", "run", "--rm", "--pull=never", "--network=none",
                    "--entrypoint", "/var/lang/bin/python", BASE, "-c",
                    "import hashlib,sys; print(hashlib.file_digest(open(sys.argv[1],'rb'),'sha256').hexdigest())",
                    legacy_path)
    require(installed == LEGACY_SHA, "legacy network bytes differ")
    require(IMAGE not in cmd("docker", "image", "ls", "--format", "{{.Repository}}:{{.Tag}}").splitlines(),
            "candidate image tag already exists")
    OUT.mkdir()
    public = OUT / "public"
    public.mkdir()
    shutil.copyfile(NETWORK, public / "network.json.gz")
    require(sha(public / "network.json.gz") == NETWORK_SHA, "public data copy mismatch")
    save(public / "artifact-manifest.json", manifest)
    notice = (
        "© OpenStreetMap contributors\n"
        "https://www.openstreetmap.org/copyright\n"
        "This derived walking database is offered under the Open Database License 1.0.\n"
        "https://opendatacommons.org/licenses/odbl/1-0/\n"
        f"Source: {source['source_url']}\nDate: {source['source_date']}\n"
        f"Source SHA256: {source['sha256']}\n"
        f"Derived database SHA256: {NETWORK_SHA}\n"
        "Processing: pedestrian graph and reviewed station entrances, exact OSM node anchors; "
        "426 facility views, 1490 distinct entrance nodes. Two Shinjuku entrances are shared "
        "between explicit views. No indoor paths are inferred.\n"
        "Builder: https://github.com/kaeruko/tobus_go/tree/297cec1cac4533f31466f7b0899169a7d916c8d4/api/benchmarks/osm_facility_batch_2026_11_30\n"
        f"Download: {URL}\n"
    )
    (public / "OSM-DATA-NOTICE.txt").write_text(notice, encoding="utf-8")
    names = ("network.json.gz", "artifact-manifest.json", "OSM-DATA-NOTICE.txt")
    (public / "SHA256SUMS.txt").write_text(
        "".join(f"{sha(public / name)}  {name}\n" for name in names), encoding="ascii")
    context = OUT / "context"
    context.mkdir()
    for path in OVERLAY:
        target = context / "code" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git_blob(PRODUCT, "api/" + path))
    data = context / "data"
    data.mkdir()
    for name in (*names, "SHA256SUMS.txt"):
        shutil.copyfile(public / name, data / name)
    shutil.copyfile(MAPPING, data / "station-identity.json")
    require(sha(data / "station-identity.json") == MAPPING_SHA, "private mapping copy mismatch")
    new_path = "/opt/osm-display-426/network.json.gz"
    (context / "Dockerfile").write_text(
        f"FROM {BASE}\nCOPY code/ /var/task/\nCOPY data/ /opt/osm-display-426/\n"
        f"ENV OSM_DISPLAY_LEGACY_NETWORK_PATH={legacy_path}\n"
        f"ENV OSM_DISPLAY_LEGACY_NETWORK_SHA256={LEGACY_SHA}\n"
        f"ENV OSM_DISPLAY_NETWORK_PATH={new_path}\n"
        f"ENV OSM_DISPLAY_NETWORK_SHA256={NETWORK_SHA}\n"
        "ENV OSM_STATION_IDENTITY_RELEASE=/opt/osm-display-426/station-identity.json\n"
        "ENV TOKYO_TEMP_HIDE_WALK_MAP_GEOMETRY=1\n", encoding="utf-8")
    require(cmd("docker", "image", "inspect", BASE, "--format", "{{.Id}}") == image["Id"],
            "local base image changed")
    with (OUT / "build.log").open("xb") as log:
        subprocess.run(["docker", "build", "--pull=false", "--network=none",
                        "--platform=linux/amd64", "-t", IMAGE, str(context)],
                       cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    built, = json.loads(cmd("docker", "image", "inspect", IMAGE))
    layers = image["RootFS"]["Layers"]
    require(built["RootFS"]["Layers"][:len(layers)] == layers
            and len(built["RootFS"]["Layers"]) == len(layers) + 2,
            "unexpected image layer changes")
    files = {"/var/task/" + p: sha(context / "code" / p) for p in OVERLAY}
    files.update({new_path: NETWORK_SHA, legacy_path: LEGACY_SHA,
                  "/opt/osm-display-426/station-identity.json": MAPPING_SHA})
    check = (
        "import hashlib,json,sys; "
        "print(json.dumps({p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() for p in sys.argv[1:]}))"
    )
    actual = json.loads(cmd("docker", "run", "--rm", "--pull=never", "--network=none",
                            "--entrypoint", "/var/lang/bin/python", IMAGE, "-c", check, *files))
    require(actual == files, "built image file checksum mismatch")
    count = cmd("docker", "run", "--rm", "--pull=never", "--network=none",
                "--entrypoint", "/var/lang/bin/python", IMAGE, "-c",
                "import sys; sys.path.insert(0,'/var/task'); import tokyo_route_geometry as g; print(len(g._STATION_MAP))")
    require(count == "245", "release loader failed")
    result = dict(status="PASS", source_commit=head, product_commit=PRODUCT,
                  base_image=current, base_id=image["Id"], image=IMAGE,
                  image_id=built["Id"], network_sha256=NETWORK_SHA, mapping_sha256=MAPPING_SHA,
                  legacy_sha256=LEGACY_SHA, public_assets=str(public), release_tag=RELEASE_TAG,
                  production_changed=False, data_published=False)
    save(OUT / "prepare-result.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
