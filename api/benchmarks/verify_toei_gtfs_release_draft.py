"""Build and reload a *blocked* materialized draft using pinned local inputs."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import gc
import json
from pathlib import Path
import pickle
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gtfs_loader import GtfsRepository
from gtfs_state import _record_counts, load_compiled_state, sha256_file
from tokyo_static_compatibility import load_tokyo_prebuilt
from toei_gtfs_topology_v2 import (
    build_direct_toei_bus_topology, extract_rail_base, validate_direct_toei_bus_topology,
    _RAIL_MANAGER_FIELDS,
)
from toei_gtfs_legacy_aliases import LegacyAliasReference, activate_legacy_aliases
from toei_gtfs_explore import build_native_explore_snapshot
from toei_gtfs_release_manifest import (
    canonical_bytes, create_release_draft, load_release_draft, verify_release_draft_files,
)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def explore_payload(snapshot):
    return {
        "schema": "toei-gtfs-native-explore/v1",
        "source_sha256": snapshot.source_sha256,
        "stops": snapshot.stops, "routes": snapshot.routes,
        "reachable": {a: {b: sorted(routes) for b, routes in dests.items()}
                      for a, dests in snapshot.reachable.items()},
        "aliases": asdict(snapshot.aliases),
        "native_content": snapshot.native_content,
        "legacy_content": snapshot.legacy_content,
        "review": snapshot.review,
    }


def write_json(path, content):
    path.write_bytes(canonical_bytes(content))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "compiled", "legacy", "aliases", "editorial", "builder-code"):
        p.add_argument("--" + name, required=True, type=Path)
        p.add_argument("--" + name + "-sha256", required=True)
    p.add_argument("--builder-revision", required=True)
    p.add_argument("--output-dir", required=True, type=Path)
    a = p.parse_args()
    for name in ("source", "compiled", "legacy", "aliases", "editorial", "builder_code"):
        require(sha256_file(str(getattr(a, name))) == getattr(a, name + "_sha256"), name + " checksum mismatch")
    a.output_dir.mkdir(parents=True, exist_ok=False)
    alias_json = json.loads(a.aliases.read_text(encoding="utf-8"))
    editorial = json.loads(a.editorial.read_text(encoding="utf-8"))
    require(alias_json["graph_sha256"] == a.legacy_sha256
            and editorial["legacy_graph_sha256"] == a.legacy_sha256
            and alias_json["reference_source_sha256"] == editorial["reference_source_sha256"],
            "Reference and editorial generation mismatch")
    require(editorial["schema"] == "toei-explore-bindings/v1"
            and editorial["image_bytes_verified"] is False, "Expected prior isolated editorial draft")
    aliases = LegacyAliasReference(
        {k: tuple(v) for k, v in alias_json["poles"].items()},
        {k: tuple(v) for k, v in alias_json["routes"].items()})
    repo = GtfsRepository("toei_bus", schema_version=3)
    load_compiled_state(repo, str(a.compiled), expected_source_sha256=a.source_sha256)
    reference = load_tokyo_prebuilt(str(a.legacy))
    base = extract_rail_base(reference["G"])
    rail_fields = {name: getattr(reference["TM"], name) for name in _RAIL_MANAGER_FIELDS
                   if hasattr(reference["TM"], name)}
    started = perf_counter()
    outcome = build_direct_toei_bus_topology(base, reference["TM"], repo)
    activate_legacy_aliases(aliases, repo, outcome.manager)
    snapshot = build_native_explore_snapshot(repo, outcome.manager, editorial["bindings"], a.source_sha256)
    graph_file = a.output_dir / "app_data.pkl"
    explore_file = a.output_dir / "explore.json"
    inputs = {"source_sha256": a.source_sha256, "compiled_sha256": a.compiled_sha256,
              "rail_reference_sha256": a.legacy_sha256, "legacy_alias_sha256": a.aliases_sha256,
              "editorial_sha256": a.editorial_sha256, "builder_code_sha256": a.builder_code_sha256}
    with graph_file.open("xb") as f:
        pickle.dump({"G": outcome.graph, "TM": outcome.manager, "SI": outcome.spatial_index,
                     "WALK_RAD": 300, "native_release_inputs": inputs}, f, protocol=5)
    write_json(explore_file, explore_payload(snapshot))
    build_s = perf_counter() - started
    paths = {"source_zip": a.source, "compiled_state": a.compiled,
             "rail_reference_graph": a.legacy, "completed_graph": graph_file,
             "legacy_alias_reference": a.aliases, "editorial_bindings": a.editorial,
             "explore_snapshot": explore_file}
    draft = create_release_draft(paths, record_counts=_record_counts(vars(repo)),
                                 builder_revision=a.builder_revision,
                                 builder_code_sha256=a.builder_code_sha256,
                                 blockers=["actual_gtfs_rt_policy_not_activated", "editorial_images_not_verified",
                                           "flutter_not_verified", "osm_walk_display_not_verified",
                                           "aws_nonproduction_not_verified", "publication_runtime_not_integrated"])
    manifest_file = a.output_dir / "manifest.json"
    manifest_file.write_bytes(canonical_bytes(draft.data))
    del outcome, snapshot, reference
    gc.collect()
    verified = load_release_draft(manifest_file.read_bytes(), draft.manifest_sha256)
    verify_release_draft_files(verified, paths, draft.proposed_api_pins())
    # Only after verifying ALL content hashes, re-open the materialized graph.
    started = perf_counter()
    data = load_tokyo_prebuilt(str(graph_file))
    load_s = perf_counter() - started
    require(data["native_release_inputs"] == inputs, "Materialized graph input generation mismatch")
    counts = validate_direct_toei_bus_topology(base, data["G"], data["TM"], repo,
                                             spatial_index=data["SI"])
    require(all(getattr(data["TM"], name) == value for name, value in rail_fields.items()),
            "Materialized railway timetable differs from pinned reference")
    previous_aliases = data["TM"].gtfs_bus_legacy_aliases
    reactivated = activate_legacy_aliases(aliases, repo, data["TM"])
    require(previous_aliases == reactivated, "Materialized legacy aliases differ from frozen reference")
    again = build_native_explore_snapshot(repo, data["TM"], editorial["bindings"], a.source_sha256)
    require(explore_file.read_bytes() == canonical_bytes(explore_payload(again)),
            "Materialized Explore differs from independently rebuilt snapshot")
    report = {"status": "isolated_draft_only", "manifest_sha256": draft.manifest_sha256,
              "proposed_api_pins_not_applied": draft.proposed_api_pins(), "artifact_hashes_verified": len(paths),
              "graph_counts_after_reload": counts, "rail_timetable_equal": True,
              "explore_bytes_equal": True, "materialized_graph_bytes": graph_file.stat().st_size,
              "explore_snapshot_bytes": explore_file.stat().st_size,
              "build_seconds": build_s, "pickle_load_seconds": load_s,
              "publication_blockers": draft.data["publication"]["blockers"]}
    write_json(a.output_dir / "report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
