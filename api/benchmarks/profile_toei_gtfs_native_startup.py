"""Profile one isolated native stage load; run each mode in a fresh process."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks.verify_toei_gtfs_native_stage import LocalS3, peak_rss_kib
import gtfs_state
import toei_gtfs_input
import toei_gtfs_native_stage as native
from tokyo_time_bounds import prepare_static_time_index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--s3-root", required=True, type=Path)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--mode", required=True, choices=(native.MODE, native.FAST_MODE))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    s3 = LocalS3(args.s3_root)
    path = s3.path(args.bucket, native.PREFIX + args.manifest_sha256 + ".json")
    stage = native.load_stage_manifest(path.read_bytes(), args.manifest_sha256, expected_mode=args.mode)
    metrics = {}

    def timed(name, fn):
        def inner(*a, **kw):
            started = time.perf_counter()
            try:
                return fn(*a, **kw)
            finally:
                metrics.setdefault(name, []).append(time.perf_counter() - started)
        return inner

    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="toei-profile-") as tmp, ExitStack() as stack:
        for module, attribute, label in (
            (native, "_read_verified", "download_and_verify"),
            (native, "verify_release_draft_files", "repeat_hash"),
            (native, "load_compiled_state", "compiled_streaming_total"),
            (native, "load_native_compiled_state_buffered", "compiled_buffered_total"),
            (toei_gtfs_input, "validate_toei_payload", "semantic_validation"),
            (gtfs_state, "_boarding_metadata", "boarding_copy"),
            (native, "load_tokyo_prebuilt", "pickle_graph"),
            (native, "activate_legacy_aliases", "alias_validation"),
        ):
            stack.enter_context(patch.object(module, attribute, timed(label, getattr(module, attribute))))
        assets = native.load_native_stage(s3, args.bucket, stage.pins(), Path(tmp) / "assets", mode=args.mode)
        index = timed("static_time_index", prepare_static_time_index)(assets.data["TM"], assets.repository)
    metrics["total"] = [time.perf_counter() - started]
    result = {
        "mode": args.mode, "manifest_sha256": stage.sha256, "source_sha256": stage.draft.data["sha256"],
        "compiled_sha256": stage.draft.data["artifacts"]["compiled_state"]["sha256"],
        "seconds": {name: sum(values) for name, values in metrics.items()},
        "calls": {name: len(values) for name, values in metrics.items()},
        "downloads": s3.reads, "download_bytes": sum(row[2] for row in s3.reads),
        "peak_rss_kib": peak_rss_kib(),
        "index": index,
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
