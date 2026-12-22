"""Run with python -m unittest discover -s tests -v. No network required."""

import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
ZH, EN = (SKILLS / lang / "references" for lang in ("pcb-zh", "pcb-en"))
CLI = shutil.which("kicad-cli")
TEMPLATE = os.getenv("KICAD_UNO_TEMPLATE")


def read(path):
    return path.read_text(encoding="utf-8")


def code(path):
    return re.findall(r"^```\w*\n(.*?)^```", read(path), re.M | re.S)


class Guides(unittest.TestCase):
    def test_entrypoints(self):
        names = {"pcb-zh", "pcb-en", "firmware", "case", "report"}
        self.assertEqual({p.parent.name for p in SKILLS.glob("*/SKILL.md")}, names)
        for name in names:
            content = read(SKILLS / name / "SKILL.md")
            self.assertTrue(content.startswith(f"---\nname: {name}\ndescription: "))
            self.assertIn("\n---\n", content[4:])

    def test_links_and_standalone_install(self):
        for path in ROOT.rglob("*.md"):
            if any(p.startswith(".") for p in path.relative_to(ROOT).parts):
                continue
            body = read(path)
            self.assertEqual(body.count("```") % 2, 0, path)
            for link in re.findall(r'(?:\]\(|href=")([^)"]+)', body):
                if "://" in link:
                    continue
                target = (path.parent / link.split("#")[0]).resolve()
                self.assertTrue(target.exists(), (path, link))
                if path.is_relative_to(SKILLS):
                    folder = SKILLS / path.relative_to(SKILLS).parts[0]
                    self.assertTrue(target.is_relative_to(folder), (path, link))

    def test_reference_parity(self):
        self.assertEqual(
            {f.name for f in ZH.glob("*.md")}, {f.name for f in EN.glob("*.md")}
        )
        for page in ZH.glob("*.md"):
            other = EN / page.name
            self.assertEqual(code(page), code(other), page.name)
            self.assertEqual(
                set(re.findall(r"https://[^)]+", read(page))),
                set(re.findall(r"https://[^)]+", read(other))),
                page.name,
            )
            for base in (ZH, EN):
                self.assertIn(
                    f"(references/{page.name})", read(base.parent / "SKILL.md")
                )

    def test_selection_entry_and_workflow(self):
        readme = read(ROOT / "README.md")
        self.assertIn("## 设计电路方案", readme)
        self.assertIn("一次问一个关键问题", readme)
        for base, title, guidance in (
            (ZH, "设计电路方案", "按意图开始"),
            (EN, "Circuit planning", "Recognize intent"),
        ):
            entry = read(base.parent / "SKILL.md")
            self.assertIn(title.lower(), entry.split("---")[1].lower())
            self.assertIn(f"[{title}](references/parts.md)", entry)
            parts = read(base / "parts.md")
            self.assertIn(f"## {title}", parts)
            self.assertIn(guidance, parts)
        self.assertIn("](assets/workflow.svg)", readme)
        svg = ET.parse(ROOT / "assets/workflow.svg").getroot()
        ns = "{http://www.w3.org/2000/svg}"
        self.assertEqual(svg.tag, ns + "svg")
        self.assertTrue(svg.findtext(ns + "title"))
        self.assertTrue(svg.findtext(ns + "desc"))
        self.assertIn("方案对比", "".join(svg.itertext()))
        self.assertIn('href="assets/workflow.excalidraw"', readme)
        scene = json.loads(read(ROOT / "assets/workflow.excalidraw"))
        self.assertEqual(scene["type"], "excalidraw")
        elements = [e for e in scene["elements"] if not e["isDeleted"]]
        labels = [e for e in elements if e["type"] == "text"]
        self.assertCountEqual(
            [e["text"] for e in labels], [n.text for n in svg.iter(ns + "text")]
        )
        boxes = {e["id"] for e in elements if e["type"] == "rectangle"}
        self.assertEqual(len(boxes), 8)
        self.assertCountEqual(
            boxes, [e["containerId"] for e in labels if e.get("containerId")]
        )
        arrows = [e for e in elements if e["type"] == "arrow"]
        self.assertEqual(len(arrows), 8)
        for arrow in arrows:
            for end in ("startBinding", "endBinding"):
                self.assertIn(arrow[end]["elementId"], boxes)
        for node in svg.iter():
            self.assertNotIn(
                node.tag, [ns + "script", ns + "foreignObject", ns + "image"]
            )

    def test_example_math(self):
        self.assertAlmostEqual(
            1.225 * (1 + 357 * 1.001 / (100 * 0.999)), 5.61, places=2
        )
        self.assertAlmostEqual(4.90 - 2 * 0.080, 4.74)
        self.assertAlmostEqual(20 * 5 * 0.95 - 5, 90)
        for base in (ZH, EN):
            for page, result in (
                ("fixes", "5.61 V"),
                ("parts", "4.74 V"),
                ("rules", "90 W"),
            ):
                self.assertIn(result, read(base / f"{page}.md"))


BOARD = """(kicad_pcb (version 20240108) (generator "pcbnew")
 (general (thickness 1.6))
 (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (44 "Edge.Cuts" user))
 (setup (pad_to_mask_clearance 0))
 (net 0 "")(net 1 "A")(net 2 "B")
 (gr_rect (start 0 0)(end 20 20)(stroke(width 0.05)(type default))(fill none)(layer "Edge.Cuts"))
 (segment (start 5 5)(end 15 5)(width 0.2)(layer "F.Cu")(net 1))
 (segment (start 5 5.34)(end 15 5.34)(width 0.2)(layer "F.Cu")(net 2)))"""


@unittest.skipUnless(CLI, "KiCad CLI required")
class KiCad(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        # Native KiCad instances use a shared system-temp lock otherwise.
        env = patch.dict(os.environ, {key: str(self.base) for key in ("TMPDIR", "TMP", "TEMP")})
        env.start()
        self.addCleanup(env.stop)
        self.board = self.base / "board.kicad_pcb"
        self.board.write_text(BOARD, encoding="utf-8")

    def cli(self, *args):
        run = subprocess.run(
            [CLI, *args],
            cwd=self.base,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse(run.stderr.strip(), run.stderr)

    def test_clearance_precedence(self):
        for minimum, default, expected in (
            (0.2, 0.2, True),
            (0.2, 0.127, True),
            (0.1, 0.127, False),
            (0.1, 0.2, True),
        ):
            with self.subTest(minimum=minimum, default=default):
                data = {
                    "board": {"design_settings": {"rules": {"min_clearance": minimum}}},
                    "net_settings": {
                        "classes": [{"name": "Default", "clearance": default}],
                        "meta": {"version": 4},
                    },
                }
                self.board.with_suffix(".kicad_pro").write_text(
                    json.dumps(data), encoding="utf-8"
                )
                report = self.base / f"clearance-{minimum}-{default}.json"
                self.cli(
                    "pcb", "drc", "--format", "json", "-o", report.name, self.board.name
                )
                rows = json.loads(read(report))["violations"]
                self.assertEqual(
                    any(row["type"] == "clearance" for row in rows), expected
                )
                self.assertTrue(any(row["type"] == "track_dangling" for row in rows))

    def test_missing_schematic_is_not_a_pass(self):
        cmd = [
            sys.executable,
            str(ROOT / "mcp/kicad-quality/server.py"),
            "--root",
            str(self.base),
            "--drc",
            self.board.name,
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        result = json.loads(proc.stdout)
        for field in ("ok", "clean", "parity_checked", "release_allowed"):
            self.assertIs(result[field], False)

    @unittest.skipUnless(
        TEMPLATE, "Set KICAD_UNO_TEMPLATE to KiCad's Arduino_Uno folder"
    )
    def test_documented_commands(self):
        # Use an explicit allowlist, never run arbitrary shell snippets from Markdown.
        checks = """kicad-cli version
kicad-cli sch erc --format json --severity-all -o review/erc.json board.kicad_sch
kicad-cli sch export netlist --format kicadxml -o review/nets.xml board.kicad_sch
kicad-cli sch export pdf -o review/sheets.pdf board.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --format json --severity-all -o review/drc.json board.kicad_pcb"""
        exports = """kicad-cli pcb export gerbers --check-zones --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o fab/ board.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-separate-th -o fab/ board.kicad_pcb
kicad-cli sch export bom --exclude-dnp -o assembly/bom.csv board.kicad_sch
kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp -o assembly/pos.csv board.kicad_pcb"""
        for page, commands in (("check", checks), ("release", exports)):
            self.assertEqual(code(ZH / f"{page}.md")[0].strip(), commands)
        for suffix in ("kicad_pcb", "kicad_sch", "kicad_pro"):
            shutil.copyfile(
                Path(TEMPLATE) / f"Arduino_Uno.{suffix}", self.base / f"board.{suffix}"
            )
        for directory in ("review", "assembly", "fab"):
            (self.base / directory).mkdir()
        for line in (checks + "\n" + exports).splitlines():
            self.cli(*line.split()[1:])
        review = self.base / "review"
        self.assertTrue(json.loads(read(review / "erc.json"))["sheets"])
        drc = json.loads(read(review / "drc.json"))
        self.assertIn("schematic_parity", drc)
        self.assertTrue(ET.parse(review / "nets.xml").findall(".//comp"))
        self.assertTrue((review / "sheets.pdf").read_bytes().startswith(b"%PDF"))
        for file in ("assembly/bom.csv", "assembly/pos.csv"):
            self.assertIn("J1", read(self.base / file))
        self.assertGreaterEqual(len(list((self.base / "fab").glob("*.drl"))), 1)
        job = next((self.base / "fab").glob("*.gbrjob"))
        layers = json.loads(read(job))["FilesAttributes"]
        self.assertCountEqual(
            [row["FileFunction"] for row in layers],
            [
                "Copper,L1,Top",
                "Copper,L2,Bot",
                "SolderMask,Top",
                "SolderMask,Bot",
                "Legend,Top",
                "Legend,Bot",
                "Profile",
            ],
        )
        with (self.base / "assembly/bom.csv").open(encoding="utf-8-sig") as bom:
            refs = {row["Refs"] for row in csv.DictReader(bom)}
        with (self.base / "assembly/pos.csv").open(encoding="utf-8-sig") as pos:
            self.assertEqual(refs, {row["Ref"] for row in csv.DictReader(pos)})
        for layer in layers:
            self.assertGreater((self.base / "fab" / layer["Path"]).stat().st_size, 0)

    @unittest.skipUnless(
        TEMPLATE, "Set KICAD_UNO_TEMPLATE to KiCad's Arduino_Uno folder"
    )
    def test_schematic_frame_preserves_connectivity(self):
        source = Path(TEMPLATE) / "Arduino_Uno.kicad_sch"
        sheet = self.base / "board.kicad_sch"
        shutil.copyfile(source, sheet)

        def netlist(suffix):
            self.cli(
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadxml",
                "-o",
                suffix,
                sheet.name,
            )
            nets = ET.parse(self.base / suffix).findall("./nets/net")
            return sorted(
                (net.get("name"), node.get("ref"), node.get("pin"), node.get("pintype"))
                for net in nets
                for node in net.findall("node")
            )

        before = netlist("before.xml")
        self.assertTrue(before)
        original = read(sheet).rstrip()
        self.assertTrue(original.endswith(")"))
        frame = code(ZH / "schematic.md")[0]
        self.assertNotIn("POWER / 3V3", original)
        sheet.write_text(original[:-1] + frame + ")", encoding="utf-8")
        self.assertEqual(before, netlist("after.xml"))
        self.cli("sch", "export", "svg", "-o", "plots/", sheet.name)
        drawings = list((self.base / "plots").glob("*.svg"))
        self.assertTrue(any("POWER / 3V3" in read(p) for p in drawings))

    def test_mcp_retains_open_tracks_and_parity(self):
        self.board.with_suffix(".kicad_sch").write_text(
            '(kicad_sch (version 20250114) (generator "eeschema") '
            '(uuid "0a254b7e-0d01-4599-b131-a3614a56b534") (paper "A4") (lib_symbols))',
            encoding="utf-8",
        )
        cmd = [
            sys.executable,
            str(ROOT / "mcp/kicad-quality/server.py"),
            "--root",
            str(self.base),
            "--drc",
            self.board.name,
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"] and data["parity_checked"])
        self.assertFalse(data["clean"] or data["release_allowed"])
        self.assertEqual(data["violations"]["by_type"]["track_dangling"], 2)
