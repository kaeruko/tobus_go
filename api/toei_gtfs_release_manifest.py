"""Isolated materialized Toei release manifest. Does not publish or activate.

The production v2 contract is intentionally untouched. This module binds the
exact v3 files and the three planned API pins, and rejects mixed generations
before any artifact is deserialized. A staging manifest is not an approval.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from gtfs_state import sha256_file
from toei_gtfs_topology_v2 import GTFS_TOPOLOGY_SCHEMA_V2


SCHEMA = "toei-gtfs-native-release-draft/v1"
_SHA = re.compile(r"[0-9a-f]{64}")
ARTIFACTS = frozenset(("source_zip", "compiled_state", "rail_reference_graph",
                       "completed_graph", "legacy_alias_reference",
                       "editorial_bindings", "explore_snapshot"))


class NativeReleaseError(RuntimeError):
    pass


def _require(condition, message):
    if not condition:
        raise NativeReleaseError(message)


def _sha(value, label):
    _require(type(value) is str and _SHA.fullmatch(value) is not None,
             f"Invalid SHA-256: {label}")
    return value


def _keys(value, expected, label):
    _require(type(value) is dict and set(value) == set(expected),
             f"Unexpected fields: {label}")


def artifact_key(kind, sha, source_sha):
    _sha(sha, kind)
    _sha(source_sha, "source")
    if kind == "source_zip":
        return f"gtfs/toei/versions/{sha}.zip"
    if kind == "compiled_state":
        return f"gtfs/toei/compiled/v3/{source_sha}/{sha}.pkl.gz"
    if kind in ("rail_reference_graph", "completed_graph"):
        return f"deployments/prebuilt/{sha}/app_data.pkl"
    _require(kind in ARTIFACTS, f"Unknown release artifact {kind!r}")
    return f"gtfs/toei/native/{kind}/{sha}.json"


def canonical_bytes(manifest):
    return (json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def _object_pairs(pairs):
    obj = {}
    for key, value in pairs:
        _require(key not in obj, f"Duplicate manifest field: {key!r}")
        obj[key] = value
    return obj


@dataclass(frozen=True)
class NativeReleaseDraft:
    data: dict
    manifest_sha256: str

    def proposed_api_pins(self):
        # These are proposed, not live settings. The current runtime does not
        # accept the draft schema.
        return {
            "S3_PREBUILT_KEY": self.data["artifacts"]["completed_graph"]["key"],
            "S3_GTFS_STATE_KEY": f"gtfs/toei/manifests/{self.manifest_sha256}.json",
            "GTFS_DATA_VERSION": self.data["sha256"],
        }


def load_release_draft(payload, expected_manifest_sha256):
    _sha(expected_manifest_sha256, "manifest")
    _require(hashlib.sha256(payload).hexdigest() == expected_manifest_sha256,
             "Release manifest byte checksum mismatch")
    manifest = json.loads(payload.decode("utf-8"), object_pairs_hook=_object_pairs)
    _keys(manifest, ("schema", "sha256", "object_key", "compiled_state_schema_version",
                    "compiled_state_record_counts", "builder_revision", "builder_code_sha256", "bus_topology",
                    "artifacts", "publication"), "manifest")
    _require(canonical_bytes(manifest) == payload, "Noncanonical manifest bytes")
    _require(manifest["schema"] == SCHEMA, "Invalid release draft schema")
    source = _sha(manifest["sha256"], "source")
    _require(manifest["compiled_state_schema_version"] == 3
             and type(manifest["compiled_state_schema_version"]) is int,
             "Release requires compiled state v3")
    counts = manifest["compiled_state_record_counts"]
    _require(type(counts) is dict and counts and all(
        type(k) is str and type(v) is int and v >= 0 for k, v in counts.items()),
        "Invalid compiled state record counts")
    revision = manifest["builder_revision"]
    _require(type(revision) is str and re.fullmatch(r"[0-9a-f]{40}", revision) is not None,
             "Invalid reviewed base commit")
    _sha(manifest["builder_code_sha256"], "builder code diff")
    topology = manifest["bus_topology"]
    _keys(topology, ("schema", "mode", "base_graph_sha256"), "bus_topology")
    _require(topology["schema"] == GTFS_TOPOLOGY_SCHEMA_V2 and topology["mode"] == "materialized",
             "Release topology schema/mode mismatch")
    refs = manifest["artifacts"]
    _keys(refs, ARTIFACTS, "artifacts")
    for kind, ref in refs.items():
        _keys(ref, ("key", "sha256", "bytes"), kind)
        sha = _sha(ref["sha256"], kind)
        _require(type(ref["bytes"]) is int and ref["bytes"] > 0, f"Invalid artifact size: {kind}")
        _require(ref["key"] == artifact_key(kind, sha, source), f"Artifact key mismatch: {kind}")
    _require(refs["source_zip"]["sha256"] == source
             and manifest["object_key"] == refs["source_zip"]["key"],
             "Source ZIP pin mismatch")
    _require(topology["base_graph_sha256"] == refs["rail_reference_graph"]["sha256"],
             "Rail graph reference pin mismatch")
    publication = manifest["publication"]
    _keys(publication, ("status", "blockers"), "publication")
    _require(publication["status"] == "isolated_draft"
             and type(publication["blockers"]) is list
             and publication["blockers"]
             and all(type(x) is str and bool(x.strip()) for x in publication["blockers"])
             and len(set(publication["blockers"])) == len(publication["blockers"]),
             "Only an explicitly blocked isolated draft can be loaded")
    return NativeReleaseDraft(manifest, expected_manifest_sha256)


def create_release_draft(paths, *, record_counts, builder_revision, builder_code_sha256, blockers):
    _keys(paths, ARTIFACTS, "artifact paths")
    source_sha = sha256_file(str(paths["source_zip"]))
    refs = {}
    for kind, filename in paths.items():
        path = Path(filename)
        sha = sha256_file(str(path))
        refs[kind] = {"sha256": sha, "key": artifact_key(kind, sha, source_sha),
                      "bytes": path.stat().st_size}
    manifest = {"schema": SCHEMA, "sha256": source_sha,
                "object_key": refs["source_zip"]["key"],
                "compiled_state_schema_version": 3,
                "compiled_state_record_counts": record_counts,
                "builder_revision": builder_revision, "builder_code_sha256": builder_code_sha256,
                "bus_topology": {"schema": GTFS_TOPOLOGY_SCHEMA_V2, "mode": "materialized",
                                 "base_graph_sha256": refs["rail_reference_graph"]["sha256"]},
                "artifacts": refs,
                "publication": {"status": "isolated_draft", "blockers": list(blockers)}}
    payload = canonical_bytes(manifest)
    return load_release_draft(payload, hashlib.sha256(payload).hexdigest())


def verify_release_draft_files(draft, paths, proposed_pins):
    """Check every file and all three pins; no pickle deserialization here."""
    _require(type(draft) is NativeReleaseDraft, "Expected verified NativeReleaseDraft")
    # Revalidate even if the caller mutated the dict inside the dataclass.
    verified = load_release_draft(canonical_bytes(draft.data), draft.manifest_sha256)
    _keys(paths, ARTIFACTS, "artifact paths")
    _keys(proposed_pins, verified.proposed_api_pins(), "API pins")
    _require(proposed_pins == verified.proposed_api_pins(), "Proposed API pins mismatch")
    for kind in sorted(paths):
        path = Path(paths[kind])
        ref = verified.data["artifacts"][kind]
        _require(path.stat().st_size == ref["bytes"], f"Artifact size mismatch: {kind}")
        _require(sha256_file(str(path)) == ref["sha256"], f"Artifact checksum mismatch: {kind}")
    return verified
