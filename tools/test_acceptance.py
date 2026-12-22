"""Run with python -m unittest discover -s tools."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import primepcb as pcb
from acceptance import project_gate


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.board = Path(tmp.name) / "design.kicad_pcb"
        self.board.write_bytes(b"board")
        self.plan = self.board.with_name("plan.json")
        self.samples = self.board.with_name("samples.json")
        self.review = {name: {"clean": True} for name in ("erc", "drc")}
        self.rules = {
            "gain": dict(domain="spice", min=9, max=11, unit="V/V"),
            "gap": dict(domain="assembly", min=0.3, unit="mm"),
            "changes": dict(domain="return_path", max=0, unit="count"),
        }
        for rule in self.rules.values():
            rule["file"] = self.samples.name
        self.plan.write_text(json.dumps(dict(checks=self.rules)))

    def gate(self, gap=0.3, unit="mm"):
        data = dict(
            board_sha256=pcb.digest(self.board),
            measurements={
                "gain": dict(value=10, unit="V/V"),
                "gap": dict(value=gap, unit=unit),
                "changes": dict(value=0, unit="count"),
            },
        )
        self.samples.write_text(json.dumps(data))
        return project_gate(self.review, self.board, self.plan)

    def test_boundary_and_shortfall(self):
        self.assertEqual(self.gate()["status"], "PASS")
        self.assertFalse(self.gate()["release_allowed"])
        self.assertEqual(self.gate(0.275)["status"], "FAIL")
        self.review["drc"]["clean"] = False
        self.assertEqual(self.gate()["status"], "FAIL")

    def test_unknown_and_stale(self):
        for plan in (None, self.plan):
            self.assertEqual(
                project_gate(self.review, self.board, plan)["status"], "BLOCKED"
            )
        self.gate()
        self.board.write_bytes(b"rerouted")
        self.assertEqual(
            project_gate(self.review, self.board, self.plan)["status"], "BLOCKED"
        )

    def test_bad_measurements(self):
        for value, unit in [(True, "mm"), (float("nan"), "mm"), (1, "in")]:
            with self.assertRaises(ValueError):
                self.gate(value, unit)


class Benchmark(unittest.TestCase):
    def test_dependency_and_error_precedence(self):
        rows = [
            dict(status="FAIL"),
            dict(status="BLOCKED", reason="DEPENDENCY_NOT_PASSED"),
        ]
        self.assertEqual(pcb.aggregate(rows), "FAIL")
        rows.append(dict(status="BLOCKED"))
        self.assertEqual(pcb.aggregate(rows), "BLOCKED")
        rows.append(dict(status="EVALUATOR_ERROR"))
        self.assertEqual(pcb.aggregate(rows), "EVALUATOR_ERROR")

    def test_rule_coverage(self):
        rules = [
            dict(
                id=k,
                phase="submission",
                version="1",
                severity="hard",
                method=m.split()[0],
            )
            for k, m in pcb.METHODS.items()
        ]
        contract = dict(version="v", rules=rules)
        rows = {
            r["id"]: dict(
                r, rule_id=r["id"], rule_version="1", status="PASS", evidence=["log"]
            )
            for r in rules
        }
        report = dict(contract="v", rules=rows, status="PASS", score=1)
        self.assertEqual(
            pcb.check_rules(report, contract, lambda _: None)["status"], "PASS"
        )
        rows["Fits"]["status"] = "FAIL"
        with self.assertRaises(ValueError):
            pcb.check_rules(report, contract, lambda _: None)
        del rows["Fits"]
        with self.assertRaises(ValueError):
            pcb.check_rules(report, contract, lambda _: None)

    @unittest.skipUnless(
        os.getenv("PRIMEPCB_REPO"), "set PRIMEPCB_REPO for integration"
    )
    def test_upstream_rejection(self):
        repo = Path(os.environ["PRIMEPCB_REPO"]).resolve()
        tests = repo / "tasks/0001/tests"
        archive = pcb.context(repo, "0001")
        with tempfile.TemporaryDirectory() as tmp:
            board = Path(tmp) / "bad.kicad_pcb"
            board.write_bytes(b"(bad board)")
            logs = Path(tmp) / "logs"
            subprocess.run(
                [
                    sys.executable,
                    str(tests / "verify.py"),
                    "--spec",
                    str(tests / "spec.json"),
                    "--input",
                    str(board),
                    "--logs",
                    str(logs),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            result = pcb.audit(logs, board, archive)
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["pillars"]["Builds"], {"FAIL": 1, "BLOCKED": 4})
            board.write_bytes(b"different")
            with self.assertRaises(ValueError):
                pcb.audit(logs, board, archive)
            board.write_bytes(b"(bad board)")
            (Path(result["evidence_root"]) / "native/invalid.json").write_bytes(
                b"changed"
            )
            with self.assertRaises(ValueError):
                pcb.audit(logs, board, archive)
