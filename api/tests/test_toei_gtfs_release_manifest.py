import copy
import hashlib
import tempfile
import unittest
from pathlib import Path

from toei_gtfs_release_manifest import (
    ARTIFACTS, NativeReleaseError, canonical_bytes, create_release_draft,
    load_release_draft, verify_release_draft_files,
)


class NativeReleaseManifestTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.paths = {}
        for kind in ARTIFACTS:
            path = Path(root.name) / kind
            path.write_bytes(kind.encode("ascii"))
            self.paths[kind] = path
        self.draft = create_release_draft(
            self.paths, record_counts={"trips": 1, "stops": 2},
            builder_revision="a" * 40, builder_code_sha256="c" * 64, blockers=["rt_not_verified"])
        self.pins = self.draft.proposed_api_pins()

    def resign(self, value):
        data = canonical_bytes(value)
        return load_release_draft(data, hashlib.sha256(data).hexdigest())

    def test_valid_draft_and_same_zip_different_graph_generation(self):
        self.assertEqual(verify_release_draft_files(self.draft, self.paths, self.pins), self.draft)
        self.paths["completed_graph"].write_bytes(b"new graph")
        other = create_release_draft(self.paths, record_counts={"trips": 1, "stops": 2},
                                     builder_revision="a" * 40, builder_code_sha256="c" * 64, blockers=["rt_not_verified"])
        self.assertEqual(other.data["sha256"], self.draft.data["sha256"])
        self.assertNotEqual(other.manifest_sha256, self.draft.manifest_sha256)
        self.assertNotEqual(other.proposed_api_pins()["S3_PREBUILT_KEY"], self.pins["S3_PREBUILT_KEY"])
        with self.assertRaisesRegex(NativeReleaseError, "pins mismatch"):
            verify_release_draft_files(other, self.paths, self.pins)

    def test_file_tamper_even_same_length(self):
        path = self.paths["editorial_bindings"]
        path.write_bytes(b"x" * path.stat().st_size)
        with self.assertRaisesRegex(NativeReleaseError, "checksum mismatch: editorial_bindings"):
            verify_release_draft_files(self.draft, self.paths, self.pins)

    def test_each_pin_must_match(self):
        for key in self.pins:
            with self.subTest(key=key), self.assertRaisesRegex(NativeReleaseError, "pins mismatch"):
                verify_release_draft_files(self.draft, self.paths, {**self.pins, key: "unknown"})

    def test_invalid_modes_schema_and_artifacts(self):
        for change in ("schema", "mode", "compiled", "publication", "missing", "key", "base"):
            with self.subTest(change=change):
                manifest = copy.deepcopy(self.draft.data)
                if change == "schema":
                    manifest["schema"] = "v1"
                elif change == "mode":
                    manifest["bus_topology"]["mode"] = "dynamic"
                elif change == "compiled":
                    manifest["compiled_state_schema_version"] = 2
                elif change == "publication":
                    manifest["publication"]["status"] = "ready"
                elif change == "missing":
                    del manifest["artifacts"]["explore_snapshot"]
                elif change == "key":
                    manifest["artifacts"]["compiled_state"]["key"] = "other"
                else:
                    manifest["bus_topology"]["base_graph_sha256"] = "b" * 64
                with self.assertRaises(NativeReleaseError):
                    self.resign(manifest)

    def test_manifest_byte_change_and_duplicate_json_rejected(self):
        payload = canonical_bytes(self.draft.data)
        with self.assertRaisesRegex(NativeReleaseError, "checksum mismatch"):
            load_release_draft(payload + b" ", self.draft.manifest_sha256)
        duplicate = payload.replace(b'{"artifacts":', b'{"schema":"duplicate","artifacts":', 1)
        with self.assertRaisesRegex(NativeReleaseError, "Duplicate manifest"):
            load_release_draft(duplicate, hashlib.sha256(duplicate).hexdigest())
        self.draft.data["publication"]["blockers"].append("unreviewed")
        with self.assertRaisesRegex(NativeReleaseError, "checksum mismatch"):
            verify_release_draft_files(self.draft, self.paths, self.pins)
