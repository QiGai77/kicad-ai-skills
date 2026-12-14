"""Exercise the MCP and standalone check runner without requiring KiCad."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp" / "kicad-quality"))
from server import run_check

EMPTY_DRC = {"violations": [], "unconnected_items": [], "schematic_parity": []}
ERROR = {"severity": "error", "type": "clearance", "description": "Too close", "items": []}


class CheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.board = "主板 A.kicad_pcb"
        self.schematic = "主板 A.kicad_sch"
        for path in (self.board, self.schematic):
            (self.root / path).touch()

    def check(self, report, *, kind="drc", code=0, stderr=""):
        def run(cmd, **kwargs):
            self.assertIn("--severity-all", cmd)
            self.assertEqual("--schematic-parity" in cmd, kind == "drc")
            self.assertNotIn("--save-board", cmd)
            if report is not None:
                text = report if isinstance(report, str) else json.dumps(report)
                Path(cmd[cmd.index("-o") + 1]).write_text(text, encoding="utf-8")
            return subprocess.CompletedProcess(cmd, code, "output", stderr)

        path = self.board if kind == "drc" else self.schematic
        with patch("server.subprocess.run", side_effect=run):
            result = run_check(sys.executable, self.root, kind, path)
        self.assertFalse(result["release_allowed"])
        return result

    def test_all_drc_sections_counted_even_beyond_sample(self):
        report = {"violations": [ERROR] * 50, "unconnected_items": [ERROR],
                  "schematic_parity": [dict(ERROR, severity="warning")]}
        result = self.check(report)
        self.assertTrue(result["ok"] and result["parity_checked"])
        self.assertFalse(result["clean"])
        self.assertEqual(result["errors"], 51)
        self.assertEqual(result["unconnected_items"]["count"], 1)
        self.assertEqual(result["schematic_parity"]["by_severity"], {"warning": 1})
        self.assertEqual(len(result["sample"]), 50)

    def test_multisheet_erc_with_exclusion(self):
        result = self.check({"sheets": [
            {"path": "/", "violations": [dict(ERROR, excluded=True)]},
            {"path": "/power", "violations": [ERROR]},
        ], "ignored_checks": [{"key": "four_way_junction"}]}, kind="erc")
        self.assertTrue(result["ok"])
        self.assertFalse(result["clean"])
        self.assertEqual(result["violations"]["count"], 2)
        self.assertEqual((result["errors"], result["excluded"]), (1, 1))
        self.assertTrue(result["sample"][0]["excluded"])
        self.assertEqual(result["sample"][1]["sheet"], "/power")
        self.assertEqual(result["ignored_checks"], ["four_way_junction"])

    def test_diagnostics_block_partial_result_without_matching_message_text(self):
        result = self.check(dict(EMPTY_DRC, unconnected_items=[ERROR]), stderr="无法获取网表")
        self.assertFalse(result["ok"])
        self.assertFalse(result["parity_checked"])
        self.assertFalse(result["clean"])
        self.assertEqual(result["unconnected_items"]["count"], 1)
        self.assertIn("网表", result["stderr"])

    def test_missing_schematic_even_if_cli_is_silent(self):
        (self.root / self.schematic).unlink()
        result = self.check(EMPTY_DRC)
        self.assertFalse(result["ok"])
        self.assertFalse(result["clean"])
        self.assertFalse(result["parity_checked"])

    def test_nonzero_exit_overrides_report(self):
        result = self.check(EMPTY_DRC, code=3)
        self.assertFalse(result["ok"])
        self.assertFalse(result["clean"])
        self.assertEqual(result["returncode"], 3)

    def test_broken_or_incomplete_reports(self):
        for kind, reports in [
            ("drc", [None, "{", "[]", '{"violations":[],"violations":[]}', {},
                     {"violations": [], "unconnected_items": []},
                     dict(EMPTY_DRC, schematic_parity=None), dict(EMPTY_DRC, violations=[{}]),
                     dict(EMPTY_DRC, included_severities=["error"])]),
            ("erc", [{}, {"sheets": []}, {"sheets": [{}]}, {"sheets": [None]},
                     {"sheets": [{"violations": [dict(ERROR, items=[None])]}]}]),
        ]:
            for report in reports:
                with self.subTest(kind=kind, report=report):
                    result = self.check(report, kind=kind)
                    self.assertFalse(result["ok"])
                    self.assertFalse(result["clean"])
                    self.assertTrue(result["error"])

    def test_timeout_and_invalid_inputs(self):
        with patch("server.subprocess.run", side_effect=subprocess.TimeoutExpired("ki", 1)) as run:
            for path in (self.board, "../missing.kicad_sch", self.schematic):
                result = run_check(sys.executable, self.root, "erc", path)
                self.assertFalse(result["ok"])
                self.assertFalse(result["clean"])
            run.assert_called_once()
