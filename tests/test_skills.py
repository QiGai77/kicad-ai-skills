"""Check skill discovery and exercise the published drawing example in KiCad."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
SERVER = ROOT / "mcp" / "kicad-quality" / "server.py"
CLI = shutil.which(os.environ.get("KICAD_CLI", "kicad-cli"))


def frame(skill):
    path = SKILLS / skill / "references" / "layout-playbook.md"
    return path.read_text(encoding="utf-8").split("```scheme\n", 1)[1].split("```", 1)[0]


class SkillTests(unittest.TestCase):
    def test_metadata_and_local_links(self):
        for directory in SKILLS.iterdir():
            if not directory.is_dir():
                continue
            with self.subTest(skill=directory.name):
                text = (directory / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\n"))
                meta = yaml.safe_load(text.split("---\n", 2)[1])
                self.assertEqual(meta["name"], directory.name)
                self.assertTrue(meta["description"].strip())
                for doc in directory.rglob("*.md"):
                    for link in re.findall(r'\]\(([^)#]+)', doc.read_text(encoding="utf-8")):
                        if "://" not in link:
                            self.assertTrue((doc.parent / link).is_file(), (doc, link))

    def test_both_editions_show_the_same_native_objects(self):
        self.assertEqual(frame("pcb-universal-layout-zh"), frame("pcb-universal-layout"))


@unittest.skipUnless(CLI, "kicad-cli not installed")
class NativeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sch = self.root / "样例 A.kicad_sch"
        self.sch.write_text(f'''(kicad_sch (version 20250114) (generator "example")
            (uuid "21e09673-cdd2-4f68-8939-8daf7be92100") (paper "A4") (lib_symbols)
            {frame("pcb-universal-layout-zh")}
            (sheet_instances (path "/" (page "1"))))''', encoding="utf-8")

    def check(self, mode, target, code):
        run = subprocess.run([sys.executable, str(SERVER), "--root", str(self.root),
                              "--cli", CLI, mode, target.name], capture_output=True,
                             env={**os.environ, "PYTHONIOENCODING": "ascii"},
                             encoding="utf-8", timeout=60)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return json.loads(run.stdout)

    def test_native_section_passes_erc_and_is_visible_in_svg(self):
        self.assertTrue(self.check("--erc", self.sch, 0)["clean"])
        subprocess.run([CLI, "sch", "export", "svg", "-o", str(self.root), str(self.sch)],
                       check=True, capture_output=True, timeout=60)
        svg = next(self.root.glob("*.svg")).read_text(encoding="utf-8")
        self.assertIn("POWER / 3V3", svg)
        self.assertIn("#41728F", svg.upper())
        self.assertIn("stroke-dasharray", svg)

    def test_parity_with_and_without_the_schematic(self):
        board = self.sch.with_suffix(".kicad_pcb")
        board.write_text('''(kicad_pcb (version 20241229) (generator "example")
            (general (thickness 1.6)) (paper "A4")
            (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (25 "Edge.Cuts" user))
            (gr_rect (start 10 10) (end 60 50) (stroke (width 0.05) (type default))
                (fill no) (layer "Edge.Cuts")))''', encoding="utf-8")
        board_text = board.read_text(encoding="utf-8")
        complete = self.check("--drc", board, 0)
        self.assertTrue(complete["clean"] and complete["parity_checked"])
        self.assertEqual(board.read_text(encoding="utf-8"), board_text)
        board.write_text(board_text.replace("gr_rect", "gr_line").replace("(fill no)", ""),
                         encoding="utf-8")
        findings = self.check("--drc", board, 1)
        self.assertTrue(findings["ok"])
        self.assertIn("invalid_outline", findings["violations"]["by_type"])
        board.write_text(board_text, encoding="utf-8")
        self.sch.unlink()
        incomplete = self.check("--drc", board, 2)
        self.assertFalse(incomplete["ok"])
        self.assertFalse(incomplete["parity_checked"])
        self.assertFalse(incomplete["clean"])
