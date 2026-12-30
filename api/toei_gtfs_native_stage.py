"""Explicit, blocked, non-production GTFS v3 weekly generation and staged boot.

No mutable state.json, Lambda configuration updates or production publication.
A stage manifest pins the blocked draft and the selected trial RT policy.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import base64
import hashlib
import json
import os
from pathlib import Path
import pickle
import tempfile

from gtfs_loader import GtfsRepository
from gtfs_state import (build_compiled_state_from_zip, load_compiled_state,
                        load_native_compiled_state_buffered, NATIVE_BUFFERED_STATE_MAX_BYTES, sha256_file)
from toei_gtfs_explore import NativeExploreSnapshot, build_native_explore_snapshot
from toei_gtfs_legacy_aliases import LegacyAliasReference, activate_legacy_aliases
from toei_gtfs_release_manifest import (
    ARTIFACTS, NativeReleaseError, _keys, _object_pairs, _require, _sha,
    artifact_key, canonical_bytes, create_release_draft, load_release_draft,
    verify_release_draft_files,
)
from toei_gtfs_realtime import CALENDAR_WINDOW_5_30
from toei_gtfs_topology_v2 import (
    _RAIL_MANAGER_FIELDS, build_direct_toei_bus_topology, extract_rail_base,
    validate_direct_toei_bus_topology,
)
from tokyo_static_compatibility import load_tokyo_prebuilt

MODE = "native-v3-staging"
SCHEMA = "toei-gtfs-native-stage/v1"
FAST_MODE = "native-v3-staging-fast"
FAST_SCHEMA = "toei-gtfs-native-stage/v2"
FAST_RUNTIME_ARTIFACTS = frozenset(("compiled_state", "completed_graph", "legacy_alias_reference",
                                    "editorial_bindings", "explore_snapshot"))


def _fast_contract():
    return {"archive_validation": "all-seven-verified-before-stage-marker",
            "runtime_artifacts": sorted(FAST_RUNTIME_ARTIFACTS),
            "compiled_reader": "bounded-gzip-buffer-v1",
            "compiled_uncompressed_max_bytes": NATIVE_BUFFERED_STATE_MAX_BYTES,
            "semantic_validation": "full-toei-v3"}


def _check_mode(mode):
    _require(mode in (MODE, FAST_MODE), "Explicit supported native staging mode is required")

PREFIX = "gtfs/toei/staging/manifests/"
REFERENCE_NAMES = {"rail_reference_graph", "legacy_alias_reference", "editorial_bindings"}
BLOCKERS = ("editorial_images_not_verified", "flutter_not_verified",
            "osm_walk_display_not_verified", "aws_nonproduction_not_verified",
            "production_publication_not_approved")


def _hash(payload):
    return hashlib.sha256(payload).hexdigest()


def _json(payload):
    return json.loads(payload.decode("utf-8"), object_pairs_hook=_object_pairs)


@dataclass(frozen=True)
class NativeStageManifest:
    draft: object
    sha256: str
    mode: str = MODE

    def pins(self):
        return {**self.draft.proposed_api_pins(),
                "S3_GTFS_STATE_KEY": PREFIX + self.sha256 + ".json"}

    def payload(self):
        _check_mode(self.mode)
        data = {"schema": SCHEMA if self.mode == MODE else FAST_SCHEMA, "mode": self.mode,
                "observation_policy": CALENDAR_WINDOW_5_30,
                "draft_sha256": self.draft.manifest_sha256, "draft": self.draft.data}
        if self.mode == FAST_MODE:
            data["runtime_contract"] = _fast_contract()
        return canonical_bytes(data)


def load_stage_manifest(payload, expected_sha, *, expected_mode=MODE):
    _check_mode(expected_mode)
    _sha(expected_sha, "stage manifest")
    _require(_hash(payload) == expected_sha, "Stage manifest checksum mismatch")
    data = _json(payload)
    fields = {"schema", "mode", "observation_policy", "draft_sha256", "draft"}
    if expected_mode == FAST_MODE:
        fields.add("runtime_contract")
    _keys(data, fields, "stage manifest")
    _require(canonical_bytes(data) == payload
             and data["schema"] == (SCHEMA if expected_mode == MODE else FAST_SCHEMA)
             and data["mode"] == expected_mode
             and data["observation_policy"] == CALENDAR_WINDOW_5_30,
             "Stage schema/mode/RT policy mismatch")
    if expected_mode == FAST_MODE:
        _require(canonical_bytes(data["runtime_contract"]) == canonical_bytes(_fast_contract()),
                 "Stage fast runtime contract mismatch")
    draft = load_release_draft(canonical_bytes(data["draft"]), data["draft_sha256"])
    return NativeStageManifest(draft, expected_sha, expected_mode)


def create_stage_manifest(draft, *, mode=MODE):
    payload = NativeStageManifest(draft, "", mode).payload()
    return load_stage_manifest(payload, _hash(payload), expected_mode=mode)


def staging_bucket(environ):
    _check_mode(environ.get("TOEI_GTFS_NATIVE_MODE"))
    bucket = environ.get("S3_GTFS_NATIVE_STAGING_BUCKET")
    production = environ.get("S3_BUCKET_NAME")
    _require(bool(bucket) and bool(production) and bucket != production,
             "Native staging requires a separate, explicitly named staging and production bucket")
    return bucket


def explore_payload(snapshot):
    return {"schema": "toei-gtfs-native-explore/v1", "source_sha256": snapshot.source_sha256,
            "stops": snapshot.stops, "routes": snapshot.routes,
            "reachable": {a: {b: sorted(routes) for b, routes in dests.items()}
                          for a, dests in snapshot.reachable.items()},
            "aliases": asdict(snapshot.aliases), "native_content": snapshot.native_content,
            "legacy_content": snapshot.legacy_content, "review": snapshot.review}


def _read_references(paths, base_sha):
    aliases = _json(Path(paths["legacy_alias_reference"]).read_bytes())
    editorial = _json(Path(paths["editorial_bindings"]).read_bytes())
    _require(aliases["graph_sha256"] == base_sha
             and editorial["legacy_graph_sha256"] == base_sha
             and aliases["reference_source_sha256"] == editorial["reference_source_sha256"],
             "Reference alias/editorial generation mismatch")
    _require(editorial["schema"] == "toei-explore-bindings/v1"
             and editorial["image_bytes_verified"] is False,
             "This stage accepts only the reviewed-format isolated editorial draft")
    return (LegacyAliasReference({k: tuple(v) for k, v in aliases["poles"].items()},
                                 {k: tuple(v) for k, v in aliases["routes"].items()}),
            editorial["bindings"])


def _input_pins(draft):
    refs = draft.data["artifacts"]
    return {"source_sha256": draft.data["sha256"],
            "compiled_sha256": refs["compiled_state"]["sha256"],
            "rail_reference_sha256": refs["rail_reference_graph"]["sha256"],
            "legacy_alias_sha256": refs["legacy_alias_reference"]["sha256"],
            "editorial_sha256": refs["editorial_bindings"]["sha256"],
            "builder_code_sha256": draft.data["builder_code_sha256"]}


def build_native_stage(source, references, output_dir, *, expected_source_sha,
                       reference_shas, builder_revision, builder_code_sha, mode=MODE):
    """Compile a fresh ZIP, build and independently validate a complete generation."""
    _check_mode(mode)
    _keys(references, REFERENCE_NAMES, "reference paths")
    _keys(reference_shas, REFERENCE_NAMES, "reference hashes")
    _sha(expected_source_sha, "source ZIP")
    _sha(builder_code_sha, "builder")
    for name in sorted(references):
        _require(sha256_file(str(references[name])) == _sha(reference_shas[name], name),
                 f"Reference checksum mismatch: {name}")
    _require(sha256_file(str(source)) == expected_source_sha, "Source ZIP checksum mismatch")
    aliases, bindings = _read_references(references, reference_shas["rail_reference_graph"])
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=False)
    compiled = out / "gtfs_state-v3.pkl.gz"
    artifact = build_compiled_state_from_zip(str(source), source_sha256=expected_source_sha,
                                            output_path=str(compiled), schema_version=3)
    repo = GtfsRepository("toei_bus", schema_version=3)
    # Exact same compiled artifact and all semantic checks; the fast stage
    # explicitly exercises the bounded reader before allowing publication.
    _require(sha256_file(str(compiled)) == artifact.sha256, "Compiled state checksum mismatch")
    reader = load_compiled_state if mode == MODE else load_native_compiled_state_buffered
    reader(repo, str(compiled), expected_source_sha256=expected_source_sha,
           expected_record_counts=artifact.record_counts)
    reference = load_tokyo_prebuilt(str(references["rail_reference_graph"]))
    base = extract_rail_base(reference["G"])
    rail_fields = {k: getattr(reference["TM"], k) for k in _RAIL_MANAGER_FIELDS
                   if hasattr(reference["TM"], k)}
    result = build_direct_toei_bus_topology(base, reference["TM"], repo)
    activate_legacy_aliases(aliases, repo, result.manager)
    snapshot = build_native_explore_snapshot(repo, result.manager, bindings, expected_source_sha)
    graph_path, explore_path = out / "app_data.pkl", out / "explore.json"
    inputs = {"source_sha256": expected_source_sha, "compiled_sha256": artifact.sha256,
              "rail_reference_sha256": reference_shas["rail_reference_graph"],
              "legacy_alias_sha256": reference_shas["legacy_alias_reference"],
              "editorial_sha256": reference_shas["editorial_bindings"],
              "builder_code_sha256": builder_code_sha}
    with graph_path.open("xb") as f:
        pickle.dump({"G": result.graph, "TM": result.manager, "SI": result.spatial_index,
                     "WALK_RAD": 300, "native_release_inputs": inputs}, f, protocol=5)
    explore_path.write_bytes(canonical_bytes(explore_payload(snapshot)))
    paths = {**references, "source_zip": Path(source), "compiled_state": compiled,
             "completed_graph": graph_path, "explore_snapshot": explore_path}
    draft = create_release_draft(paths, record_counts=artifact.record_counts,
                                 builder_revision=builder_revision,
                                 builder_code_sha256=builder_code_sha, blockers=BLOCKERS)
    verify_release_draft_files(draft, paths, draft.proposed_api_pins())
    _require(_input_pins(draft) == inputs, "Build generation pin mismatch")
    del result, snapshot, reference
    data = load_tokyo_prebuilt(str(graph_path))
    _require(data["native_release_inputs"] == inputs, "Completed graph input pins mismatch")
    counts = validate_direct_toei_bus_topology(base, data["G"], data["TM"], repo,
                                             spatial_index=data["SI"])
    _require(all(getattr(data["TM"], k) == v for k, v in rail_fields.items()),
             "Rail timetable changed in completed graph")
    previous = data["TM"].gtfs_bus_legacy_aliases
    _require(activate_legacy_aliases(aliases, repo, data["TM"]) == previous,
             "Completed graph aliases changed during reload")
    rebuilt = build_native_explore_snapshot(repo, data["TM"], bindings, expected_source_sha)
    _require(canonical_bytes(explore_payload(rebuilt)) == explore_path.read_bytes(),
             "Completed Explore does not match independently rebuilt snapshot")
    stage = create_stage_manifest(draft, mode=mode)
    (out / "manifest.json").write_bytes(stage.payload())
    return stage, paths, counts


def _read_verified(s3, bucket, key, path, sha, size=None):
    s3.download_file(bucket, key, str(path))
    if size is not None:
        _require(Path(path).stat().st_size == size, f"Artifact size mismatch: {key}")
    _require(sha256_file(str(path)) == sha, f"Artifact checksum mismatch: {key}")


def _put_immutable(s3, bucket, key, path, sha):
    """Existing content may be reused ONLY after exact byte verification.

    A concurrent put collision raises; no overwrite or automatic retry.
    """
    listing = s3.list_objects_v2(Bucket=bucket, Prefix=key, MaxKeys=1)
    exists = any(row["Key"] == key for row in listing.get("Contents", []))
    if exists:
        with tempfile.TemporaryDirectory(prefix="toei-stage-existing-") as tmp:
            _read_verified(s3, bucket, key, Path(tmp) / "existing", sha, Path(path).stat().st_size)
        return
    with Path(path).open("rb") as body:
        s3.put_object(Bucket=bucket, Key=key, Body=body, IfNoneMatch="*",
                      ChecksumSHA256=base64.b64encode(bytes.fromhex(sha)).decode("ascii"))
    # Verify storage bytes before a manifest can reference the artifact.
    with tempfile.TemporaryDirectory(prefix="toei-stage-written-") as tmp:
        _read_verified(s3, bucket, key, Path(tmp) / "written", sha, Path(path).stat().st_size)


def store_native_stage(s3, bucket, stage, paths, manifest_path):
    verified = load_stage_manifest(Path(manifest_path).read_bytes(), stage.sha256, expected_mode=stage.mode)
    verify_release_draft_files(verified.draft, paths, verified.draft.proposed_api_pins())
    for name in sorted(ARTIFACTS):
        ref = verified.draft.data["artifacts"][name]
        _put_immutable(s3, bucket, ref["key"], paths[name], ref["sha256"])
    # Immutable completion marker is last. No active pointer is ever written.
    _put_immutable(s3, bucket, verified.pins()["S3_GTFS_STATE_KEY"], manifest_path, verified.sha256)
    return verified.pins()


@dataclass(frozen=True)
class NativeStageAssets:
    stage: NativeStageManifest
    repository: GtfsRepository
    data: dict
    explore: NativeExploreSnapshot


def load_native_stage(s3, bucket, pins, directory, *, mode=MODE):
    """Verify the exact artifact set for the explicitly selected staging contract.

    v1 downloads all seven; v2 downloads only the five actually used at boot.
    The original ZIP/rail reference remain fully verified by the weekly builder
    and stored before the immutable marker. Neither is deserialized at boot.
    Both modes fully validate the compiled v3 payload and every loaded byte.
    """
    _check_mode(mode)
    _keys(pins, ("S3_GTFS_STATE_KEY", "S3_PREBUILT_KEY", "GTFS_DATA_VERSION"), "stage API pins")
    key = pins["S3_GTFS_STATE_KEY"]
    _require(type(key) is str and key.startswith(PREFIX) and key.endswith(".json"),
             "Stage manifest key is not immutable")
    sha = _sha(key[len(PREFIX):-5], "stage manifest key")
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=False)
    manifest_path = root / "manifest.json"
    _read_verified(s3, bucket, key, manifest_path, sha)
    stage = load_stage_manifest(manifest_path.read_bytes(), sha, expected_mode=mode)
    _require(pins == stage.pins(), "Stage API pins mismatch")
    return _load_verified_assets(s3, bucket, stage, root)


def _load_verified_assets(s3, bucket, stage, root):
    """Shared only after the calling contract has verified manifest and pins."""
    mode = stage.mode
    paths = {}
    runtime_names = ARTIFACTS if mode == MODE else FAST_RUNTIME_ARTIFACTS
    for name in sorted(runtime_names):
        ref = stage.draft.data["artifacts"][name]
        path = root / name
        _read_verified(s3, bucket, ref["key"], path, ref["sha256"], ref["bytes"])
        paths[name] = path
    # In fast mode _read_verified already checked size and SHA of each
    # runtime object against the fully validated, pinned canonical manifest.
    # There is no second hash pass over the same private temporary files.
    if mode == MODE:
        verify_release_draft_files(stage.draft, paths, stage.draft.proposed_api_pins())
    repo = GtfsRepository("toei_bus", schema_version=3)
    reader = load_compiled_state if mode == MODE else load_native_compiled_state_buffered
    reader(repo, str(paths["compiled_state"]), expected_source_sha256=stage.draft.data["sha256"],
           expected_record_counts=stage.draft.data["compiled_state_record_counts"])
    data = load_tokyo_prebuilt(str(paths["completed_graph"]))
    _require(data["native_release_inputs"] == _input_pins(stage.draft)
             and data["WALK_RAD"] == 300 and data["SI"] is not None,
             "Completed graph generation or spatial index mismatch")
    _require(data["G"].graph == {"toei_bus_topology_schema": stage.draft.data["bus_topology"]["schema"]},
             "Completed graph topology schema mismatch")
    manager = data["TM"]
    reference, _ = _read_references(paths, _input_pins(stage.draft)["rail_reference_sha256"])
    previous = manager.gtfs_bus_legacy_aliases
    _require(activate_legacy_aliases(reference, repo, manager) == previous,
             "Completed graph alias contract mismatch")
    raw = paths["explore_snapshot"].read_bytes()
    payload = _json(raw)
    _keys(payload, ("schema", "source_sha256", "stops", "routes", "reachable", "aliases",
                    "native_content", "legacy_content", "review"), "Explore snapshot")
    _require(canonical_bytes(payload) == raw
             and payload["schema"] == "toei-gtfs-native-explore/v1"
             and payload["source_sha256"] == stage.draft.data["sha256"]
             and canonical_bytes(payload["aliases"]) == canonical_bytes(asdict(previous)),
             "Explore snapshot generation mismatch")
    explore = NativeExploreSnapshot(payload["source_sha256"], payload["stops"], payload["routes"],
                                    {a: {b: set(rs) for b, rs in dests.items()}
                                     for a, dests in payload["reachable"].items()},
                                    previous, payload["native_content"], payload["legacy_content"],
                                    payload["review"])
    return NativeStageAssets(stage, repo, data, explore)
