import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp" / "kicad-quality"))
from quality_core import MAX_CONFLICTS, REQUIRED, audit, fingerprint, read_json


class GeometryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "example.kicad_sch"
        self.source.touch()

    def manifest(self, domain="schematic", count=2):
        ids = [f"label-{i}" for i in range(count)]
        return {
            "schema_version": 1, "units": "mm", "clearance_mm": 0.1,
            "geometry_source": "verified_conservative_envelopes",
            "sources": fingerprint(self.root, [self.source.name]), "spaces": ["page"],
            "objects": [{"space": "page", "kind": "text", "id": name, "bbox": [0, 0, 1, 1]}
                        for name in ids],
            "coverage": {"page": {"domain": domain, "complete": True, "unknowns": [],
                                  "categories": sorted(REQUIRED[domain]),
                                  "expected_count": count, "expected_ids": ids}},
        }

    def test_closed_clearance_boundary_and_real_gap(self):
        for start, clear in [(1, False), (1.1, False), (1.100001, True)]:
            data = self.manifest()
            data["objects"][1]["bbox"] = [start, 0, 2, 1]
            result = audit(self.root, data)
            self.assertEqual(result["geometry_clear"], clear)
            self.assertFalse(result["release_allowed"])

    def test_kind_from_other_domain_is_not_silently_skipped(self):
        for domain, kind in [("pcb", "wire"), ("schematic", "mask")]:
            data = self.manifest(domain)
            data["objects"][0]["kind"] = kind
            result = audit(self.root, data)
            self.assertFalse(result["geometry_clear"])
            self.assertIn("kind", result["errors"][0])
            self.assertEqual(result["checked_pairs"], 0)

    def test_stale_source_blocks_before_collision_checks(self):
        data = self.manifest()
        self.source.write_text("modified", encoding="utf-8")
        result = audit(self.root, data)
        self.assertFalse(result["geometry_clear"])
        self.assertEqual(result["checked_pairs"], 0)
        self.assertTrue(result["errors"])

    def test_dense_input_stops_without_returning_unbounded_conflicts(self):
        result = audit(self.root, self.manifest(count=100))
        self.assertEqual(result["status"], "BLOCKED")
        self.assertTrue(result["conflicts_truncated"])
        self.assertEqual(len(result["conflicts"]), MAX_CONFLICTS)
        self.assertEqual(result["checked_pairs"], MAX_CONFLICTS + 1)

    def test_duplicate_json_key_is_rejected(self):
        self.source.write_text('{"objects": [], "objects": []}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_json(self.source)
