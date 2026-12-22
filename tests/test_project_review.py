"""Regression coverage for project-review failure reporting and real KiCad templates."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import project_review as review


class FailureReporting(unittest.TestCase):
    def test_stage_failure_does_not_stop_unrelated_stage(self):
        data = {"stages": {}}
        def fail():
            raise RuntimeError("closed board outline required")
        self.assertFalse(review.run_stage(data, "step", fail))
        self.assertFalse(review.run_stage(data, "dependent", lambda: self.fail(), ("step",)))
        self.assertTrue(review.run_stage(data, "independent", lambda: {"ok": True}))
        self.assertEqual(data["stages"]["dependent"]["status"], "skipped")
        self.assertEqual(data["stages"]["independent"]["status"], "completed")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            with patch("builtins.print"):
                self.assertEqual(review.finish(path, path / "unit.kicad_pro", data), 2)
            saved = json.loads((path / "review.json").read_text())
            self.assertEqual(saved["status"], "incomplete")
            self.assertFalse(saved["release_allowed"])
            self.assertEqual(saved["physical_validation"], "not_performed")
            self.assertIn("closed board outline", (path / "review.md").read_text())

    def test_source_fingerprint_includes_child_sheets(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "root.kicad_sch").write_text("root")
            (folder / "child").mkdir()
            child = folder / "child" / "sheet.kicad_sch"
            child.write_text("first")
            before = review.fingerprint(folder)
            child.write_text("second")
            after = review.fingerprint(folder)
            self.assertEqual(before["root.kicad_sch"], after["root.kicad_sch"])
            self.assertNotEqual(before["child/sheet.kicad_sch"], after["child/sheet.kicad_sch"])

    def test_empty_export_cannot_be_completed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "board.step"
            path.touch()
            with self.assertRaises(RuntimeError):
                review.require_artifact(path)


class RealTemplates(unittest.TestCase):
    @unittest.skipUnless(os.getenv("KICAD_REVIEW_TEMPLATE_ROOT") and shutil.which("kicad-cli"),
                         "set KICAD_REVIEW_TEMPLATE_ROOT to run actual CAD review")
    def test_review_templates(self):
        template_root = Path(os.environ["KICAD_REVIEW_TEMPLATE_ROOT"])
        for rel in ("Arduino_Uno/Arduino_Uno.kicad_pro", "STM32H7_DevEBox/DevEBox.kicad_pro"):
            with self.subTest(project=rel), tempfile.TemporaryDirectory() as tmp:
                src = template_root / rel
                self.assertTrue(src.is_file(), src)
                # Use separate input copy, avoiding any writes to installed samples.
                path = Path(tmp)
                inp = path / "project"
                shutil.copytree(src.parent, inp)
                out = path / "report"
                before = review.fingerprint(inp)
                proc = subprocess.run([sys.executable, str(ROOT / "tools/project_review.py"),
                                       str(inp / src.name), str(out)],
                                      capture_output=True, text=True, timeout=300)
                self.assertIn(proc.returncode, (0, 1, 2), proc.stderr)
                self.assertTrue((out / "review.md").is_file(), proc.stderr)
                data = json.loads((out / "review.json").read_text())
                for stage in ("erc", "baseline", "drc", "sheet", "bom", "copper_F", "copper_B"):
                    self.assertEqual(data["stages"][stage]["status"], "completed", data["stages"])
                self.assertFalse(data["release_allowed"])
                self.assertEqual(data["physical_validation"], "not_performed")
                self.assertEqual(before, review.fingerprint(inp))
                self.assertTrue(data["source_integrity"]["unchanged"])
                if data["stages"]["step"]["status"] == "failed":
                    self.assertEqual(data["status"], "incomplete")
                    self.assertEqual(proc.returncode, 2)
                    self.assertFalse((out / "board.step").exists())
                    if "unverified_artifact" in data["stages"]["step"]:
                        self.assertTrue((out / data["stages"]["step"]["unverified_artifact"]).is_file())
                else:
                    self.assertEqual(data["stages"]["step"]["status"], "completed")
                    self.assertGreater((out / "board.step").stat().st_size, 0)
                    self.assertIn(proc.returncode, (0, 1))
