"""Run a pinned PrimePCB task in Docker or audit a trusted verifier output."""

import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp" / "kicad-quality"))
from quality_core import digest, local_path, read_json

REV = "cb2c8957df4c0ec544ab89e6b0f87fecd841a1a4"
METHODS = {
    "Builds": "native_parse check_design_integrity check_native_manufacturing_drc check_physical_connectivity check_schematic_parity",
    "Works": "check_netlist_assertions run_layout_spice_cases",
    "Fits": "mechanical_checks",
    "Craft": "pin_path sensitive_exposure local_copper_loop routing_witness return_reference power_branch board_organization functional_flow",
}
PILLAR = {m: p for p, methods in METHODS.items() for m in methods.split()}
CODES = {"PASS": 0, "FAIL": 1, "BLOCKED": 2, "EVALUATOR_ERROR": 2}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def context(repo, task):
    require(re.fullmatch(r"[0-9]{4}", task), "Expected a four-digit task")
    # Do not build from working tree edits, untracked files or the solution.
    return subprocess.check_output(
        [
            "git",
            "--no-replace-objects",
            "-C",
            str(repo),
            "archive",
            "--format=tar",
            f"{REV}:tasks/{task}/tests",
        ]
    )


def run(image_context, board, logs):
    logs.mkdir(parents=True)
    image = logs / "image.id"
    subprocess.run(
        ["docker", "build", "--iidfile", str(image), "-"],
        input=image_context,
        check=True,
        stdout=sys.stderr,
    )
    cmd = [
        "docker",
        "run",
        "--rm",
        "--network=none",
        "--mount",
        f"type=bind,src={board},dst=/app/design.kicad_pcb,readonly",
        "--mount",
        f"type=bind,src={logs},dst=/logs/verifier",
        image.read_text().strip(),
        "bash",
        "/tests/test.sh",
    ]
    # Upstream exits zero for both a scored PASS and a scored FAIL.
    proc = subprocess.run(cmd, stdout=sys.stderr)
    if proc.returncode != 0:
        raise RuntimeError(f"Verifier exited {proc.returncode}, see {logs}")


def aggregate(rows):
    # Match rule_registry.aggregate_submission_rules at REV.
    states = {row["status"] for row in rows}
    if not rows or states - {"PASS", "FAIL", "BLOCKED"}:
        return "EVALUATOR_ERROR"
    if any(
        r["status"] == "BLOCKED"
        and not r.get("reason", "").startswith("DEPENDENCY_NOT_PASSED")
        for r in rows
    ):
        return "BLOCKED"
    if "FAIL" in states:
        return "FAIL"
    return "BLOCKED" if "BLOCKED" in states else "PASS"


def check_rules(report, contract, validate):
    rules = report["rules"]
    expected = {r["id"]: r for r in contract["rules"] if r["phase"] == "submission"}
    require(
        report["contract"] == contract["version"]
        and isinstance(rules, dict)
        and set(rules) == set(expected),
        "Unexpected contract or incomplete rule set",
    )
    groups = {p: [] for p in METHODS}
    for key, rule in expected.items():
        row = rules[key]
        require(
            row["rule_id"] == key
            and row["rule_version"] == rule["version"]
            and all(row[k] == rule[k] for k in ("phase", "method", "severity"))
            and row["status"] in CODES,
            f"Invalid rule {key}",
        )
        groups[PILLAR[row["method"]]].append(row)
        if row["status"] in ("PASS", "FAIL"):
            require(
                isinstance(row["evidence"], list) and row["evidence"],
                f"No evidence for {key}",
            )
            for path in row["evidence"]:
                validate(path)
    require(all(groups.values()), "Missing pillar")
    status = aggregate(list(rules.values()))
    score = {"PASS": 1, "FAIL": 0}.get(status)
    require(
        report["status"] == status
        and report["score"] == score
        and type(report["score"]) is type(score),
        "Inconsistent verdict",
    )
    return dict(
        status=status,
        score=score,
        pillars={
            p: dict(Counter(r["status"] for r in rows)) for p, rows in groups.items()
        },
        findings=[
            {
                k: r.get(k)
                for k in ("rule_id", "status", "reason", "measurements", "evidence")
            }
            for r in rules.values()
            if r["status"] in ("FAIL", "EVALUATOR_ERROR")
        ],
    )


def audit(logs, board, archive):
    report = read_json(logs / "report.json")
    run_id = report["run_id"]
    require(re.fullmatch(r"[0-9]{8}T[0-9]{6}-[0-9a-f]{12}", run_id), "Invalid run ID")
    root = (logs / "runs" / run_id).resolve(strict=True)
    require(root.is_relative_to(logs.resolve()), "Invalid run directory")
    completion = read_json(local_path(root, "completion.json"))
    require(completion["complete"] is True, "Incomplete evaluation")

    @lru_cache(maxsize=None)
    def validate(name):
        path = local_path(root, name)
        require(
            digest(path) == completion["artifacts"][name]["sha256"],
            f"Changed evidence: {name}",
        )
        return path

    require(read_json(validate("report.json")) == report, "Conflicting reports")
    manifest = read_json(validate("manifest.json"))
    sha = digest(board)
    require(
        manifest["kind"] == "submission"
        and manifest["run_id"] == run_id
        and manifest["inputs"]["candidate"]["sha256"] == sha,
        "Wrong board or run",
    )
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        spec = files.extractfile("spec.json").read()
        require(
            hashlib.sha256(spec).hexdigest() == manifest["inputs"]["spec"]["sha256"],
            "Wrong task spec",
        )
        modules = {n for n in files.getnames() if "/" not in n and n.endswith(".py")}
        require(
            set(manifest["verifier_code"]) == modules, "Incomplete verifier manifest"
        )
        require("spec.json" in manifest["trusted_inputs"], "Missing trusted inputs")
        for name, expected in {
            **manifest["trusted_inputs"],
            **manifest["verifier_code"],
        }.items():
            require(
                hashlib.sha256(files.extractfile(name).read()).hexdigest() == expected,
                f"Different verifier or input: {name}",
            )
    summary = check_rules(report, json.loads(spec)["pcb"]["engineering"], validate)
    return dict(
        summary,
        revision=REV,
        board_sha256=sha,
        run_id=run_id,
        evidence_root=str(root),
        release_allowed=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("task")
    parser.add_argument("board", type=Path)
    parser.add_argument("logs", type=Path)
    parser.add_argument(
        "--import-only", action="store_true", help="Read existing verifier logs"
    )
    args = parser.parse_args()
    try:
        archive = context(args.repo, args.task)
        board = args.board.resolve(strict=True)
        logs = args.logs.resolve()
        if not args.import_only:
            run(archive, board, logs)
        result = audit(logs, board, archive)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RuntimeError,
        subprocess.SubprocessError,
        tarfile.TarError,
    ) as exc:
        result = dict(
            status="EVALUATOR_ERROR", score=None, error=str(exc), release_allowed=False
        )
    print(json.dumps(dict(result, task=args.task), indent=2, allow_nan=False))
    return CODES[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
