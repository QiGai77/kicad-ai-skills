"""Install tools/requirements.txt to exercise the optional workflow."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
AVAILABLE = all(importlib.util.find_spec(n) for n in ("sexpdata", "pymupdf"))
if AVAILABLE:
    import board_review as board
    import sheet_review as sheet

# Two short terminal stubs and an unnecessary offset in the middle.
PATH = [(0, 0), (100000, 0), (1100000, 1000000), (3100000, 1000000), (4100000, 2000000)]


def example():
    lines = [
        '(kicad_pcb (net 1 "GPIO")',
        '(footprint "Q" (at 0 0 90) (property "Reference" "U1") '
        '(pad "1" smd rect (at 0 0) (net 1 "GPIO")))',
        '(footprint "J" (at 4.1 2) (property "Reference" "J1") '
        '(pad "1" smd rect (at 0 0) (net 1 "GPIO")))',
    ]
    for i, (a, b) in enumerate(zip(PATH, PATH[1:])):
        lines.append(
            f"(segment (start {a[0] / 1e6} {a[1] / 1e6}) (end {b[0] / 1e6} {b[1] / 1e6}) "
            f'(width 0.2) (layer "F.Cu") (net 1) (uuid "id-{i}"))'
        )
    return "\n".join(lines) + ")"


@unittest.skipUnless(AVAILABLE, "optional workflow dependencies missing")
class WorkflowTests(unittest.TestCase):
    def test_shortcuts_keep_endpoints_and_never_add_length(self):
        candidates = board.alternatives(PATH)
        self.assertTrue(candidates)
        for pts in candidates:
            self.assertEqual(pts[:: len(pts) - 1], [PATH[0], PATH[-1]])
            self.assertLess(board.corners(pts), board.corners(PATH))
            self.assertLessEqual(board.length(pts), board.length(PATH) + 1)
            self.assertTrue(all(board.direction(a, b) for a, b in zip(pts, pts[1:])))

    def test_unchanged_objects_and_shuffled_segments(self):
        original = example()
        pads, tracks, _ = board.read_board(original)
        path = board.chain(tracks[::-1])
        self.assertEqual(path, PATH)
        pts = board.alternatives(path)[0]
        changed = board.replace(original, tracks, pts)
        new_pads, new_tracks, _ = board.read_board(changed)
        self.assertEqual(new_pads, pads)
        self.assertEqual(board.chain(new_tracks), pts)

    def test_exclusions(self):
        text = example().replace("(segment", "(segment (locked yes)", 1)
        _, rows, fixed = board.read_board(text)
        self.assertIn("GPIO", fixed)
        self.assertFalse(board.chain(rows + [rows[1]]))
        self.assertFalse(board.chain([(*rows[0][:2], 0.3, *rows[0][3:]), *rows[1:]]))
        self.assertFalse(board.alternatives([(0, 0), (1, 2), (2, 3)]))

    def test_new_finding_rolls_back_copy(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "src"
            src.mkdir()
            pcb = src / "test.kicad_pcb"
            pcb.write_text(example(), encoding="utf-8")
            for suffix in (".kicad_pro", ".kicad_sch"):
                pcb.with_suffix(suffix).touch()
            out = Path(d) / "out"

            def check(path, cli):
                if path.read_text(encoding="utf-8") == example():
                    return board.Counter()
                return board.Counter({("violations", "error", "shorting_items"): 1})

            with patch.object(board, "drc", side_effect=check):
                results = board.trial(pcb, out, ["GPIO"], "kicad-cli")
            self.assertEqual(results[0]["status"], "rejected by DRC")
            self.assertEqual(pcb.read_bytes(), (out / pcb.name).read_bytes())
            self.assertEqual(pcb.read_text(encoding="utf-8"), example())

    def test_frame_intersection(self):
        with self.assertRaises(ValueError):
            sheet.frames("(kicad_sch)", [["A", 0, 0, 50, 50], ["B", 40, 0, 80, 60]])
        words = [(10, 20, 20, 25, "VBAT")]
        self.assertTrue(list(sheet.frame_hits(words, [["A", 5, 0, 20, 20]])))

    def test_rotation_and_crossings(self):
        self.assertEqual(board.rotate((1000, 0), 90), (0, -1000))
        pads = [
            ("U1", "1", "A", (0, 0), (0, 0)),
            ("J", "1", "A", (5, 5), (0, 0)),
            ("U1", "2", "B", (0, 0), (0, 5)),
            ("J", "2", "B", (5, 0), (0, 0)),
        ]
        self.assertEqual(board.placement(pads, "U1", 0)["crossings"], 1)

    @unittest.skipUnless(shutil.which("kicad-cli"), "KiCad not installed")
    def test_native_overlapping_titles(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "input"
            source.mkdir()
            sch = source / "test.kicad_sch"
            text = sheet.frames(
                '(kicad_sch (version 20250114) (generator "test") '
                '(uuid "21e09673-cdd2-4f68-8939-8daf7be92100") (paper "A4") '
                '(lib_symbols) (sheet_instances (path "/" (page "1"))))',
                [["POWER", 20, 20, 80, 70]],
            )
            sch.write_text(
                sheet.frames(text, [["CLOCK", 20, 20, 80, 70]]), encoding="utf-8"
            )
            out = subprocess.check_output(
                [
                    sys.executable,
                    ROOT / "tools/sheet_review.py",
                    sch,
                    Path(d) / "report",
                ]
            )
            hits = json.loads(out)["pages"][0]["possible_overlaps"]
            self.assertTrue(
                any(set(x["words"]) == {"POWER", "CLOCK"} for x in hits), hits
            )


@unittest.skipUnless(
    os.environ.get("BLUEPILL_REVIEW"), "optional pinned project benchmark"
)
class BluePillTests(unittest.TestCase):
    def test_benchmark(self):
        report = json.loads(Path(os.environ["BLUEPILL_REVIEW"]).read_bytes())
        self.assertEqual(
            report["sources"]["stm32-bluepill.kicad_pcb"],
            "0c9e79a6374fe31334b6579ad87a1573201a15957e63b1ce85a365a3e6332d5c",
        )
        self.assertEqual(report["sheet"]["pins"], 155)
        self.assertFalse(report["sheet"]["pages"][0]["frame_hits"])
        self.assertEqual(report["erc"]["errors"], 0)
        self.assertEqual(report["drc"]["unconnected_items"]["count"], 0)
        self.assertEqual(report["drc"]["schematic_parity"]["count"], 6)
        self.assertEqual(report["drc"]["violations"], report["baseline"]["violations"])
        self.assertGreater(report["drc"]["errors"], 0)
        self.assertFalse(report["release_allowed"])
        self.assertEqual(report["after"]["vias"], report["before"]["vias"])
        results = {e["net"]: e for e in report["trials"]}
        for net in ["/PA10", "/PB14"]:
            self.assertEqual(results[net]["bends"], [3, 2])
        self.assertEqual(results["/PB0"]["status"], "rejected by DRC")
