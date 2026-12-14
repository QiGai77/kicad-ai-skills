"""Stdio MCP + CLI: kicad-cli ERC/DRC runner and a geometry preflight prototype.

Requires Python 3.11+ (hashlib.file_digest).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from quality_core import KINDS, MAX_CONFLICTS, REQUIRED, audit, fingerprint, local_path, read_json


def _objects(section: dict, key: str) -> list[dict]:
    values = section.get(key)
    if not isinstance(values, list) or any(not isinstance(v, dict) for v in values):
        raise ValueError(f"expected an array of objects in {key}")
    return values


def _summarize_report(kind: str, report: dict) -> dict:
    """Require all requested sections. Missing checks are not zero findings."""
    if "included_severities" in report:
        levels = report["included_severities"]
        if not isinstance(levels, list) or not all(
            level in levels for level in ("error", "warning", "exclusion")
        ):
            raise ValueError("report does not include all requested severities")

    if kind == "erc":
        sheets = _objects(report, "sheets")
        if not sheets:
            raise ValueError("ERC report has no sheets")
        sections = [("violations", sheet.get("path"), _objects(sheet, "violations"))
                    for sheet in sheets]
    else:
        sections = [(key, None, _objects(report, key))
                    for key in ("violations", "unconnected_items", "schematic_parity")]

    result = {"errors": 0, "excluded": 0, "sample": [], "clean": True}
    for key, sheet, entries in sections:
        summary = result.setdefault(key, {"count": 0, "by_severity": {}, "by_type": {}})
        for entry in entries:
            code, severity = entry.get("type"), entry.get("severity")
            if not isinstance(code, str) or not code or severity not in ("error", "warning", "exclusion"):
                raise ValueError(f"invalid finding in {key}")
            if not isinstance(entry.get("excluded", False), bool):
                raise ValueError(f"invalid exclusion flag in {key}")
            excluded = entry.get("excluded", False) or severity == "exclusion"
            items = _objects(entry, "items")
            result["clean"] = False
            result["errors"] += severity == "error" and not excluded
            result["excluded"] += excluded
            summary["count"] += 1
            for field, value in (("by_type", code), ("by_severity", severity)):
                counts = summary[field]
                counts[value] = counts.get(value, 0) + 1
            if len(result["sample"]) < 50:
                sample = {"section": key, "type": code, "severity": severity, "excluded": excluded,
                          "description": entry.get("description"),
                          "items": [i.get("description") for i in items[:4]]}
                if sheet is not None:
                    sample["sheet"] = sheet
                result["sample"].append(sample)

    if "ignored_checks" in report:
        checks = _objects(report, "ignored_checks")
        if any(not isinstance(check.get("key"), str) for check in checks):
            raise ValueError("invalid ignored check")
        result["ignored_checks"] = [check["key"] for check in checks]
    return result


def run_check(cli: str, root: Path, kind: str, rel: str, timeout: int = 300) -> dict:
    """Run a complete ERC/DRC or return a diagnostic, retaining partial counts if possible."""
    result = {"ok": False, "clean": False, "release_allowed": False}
    if kind == "drc":
        result["parity_checked"] = False
    try:
        root = root.resolve(strict=True)
        target = local_path(root, rel)
        result["file"] = target.relative_to(root).as_posix()
        suffix = {"erc": ".kicad_sch", "drc": ".kicad_pcb"}.get(kind)
        if not suffix or target.suffix.lower() != suffix:
            raise ValueError("expected .kicad_sch for ERC or .kicad_pcb for DRC")
        exe = shutil.which(cli)
        if not exe:
            raise ValueError(f"kicad-cli not found: {cli}")
        cmd = [exe, "sch" if kind == "erc" else "pcb", kind, "--format", "json", "--severity-all"]
        if kind == "drc":
            schematic = target.with_suffix(".kicad_sch")
            if schematic.exists() or schematic.is_symlink():
                local_path(root, str(schematic))
            cmd.append("--schematic-parity")

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.json"
            run = subprocess.run([*cmd, "-o", str(out), str(target)], capture_output=True,
                                 encoding="utf-8", errors="replace", timeout=timeout)
            result["returncode"] = run.returncode
            if run.returncode or not out.is_file() or run.stderr.strip():
                result.update(stderr=run.stderr[-2000:], stdout=run.stdout[-2000:])
            if run.returncode:
                raise ValueError(f"kicad-cli exited with code {run.returncode}")
            if not out.is_file():
                raise ValueError("kicad-cli did not produce a JSON report")
            # Only the caller-supplied geometry manifest has a 16 MiB limit.
            summary = _summarize_report(kind, read_json(out, max_bytes=None))

        # KiCad 10 can write an empty parity array and exit 0 even when netlist
        # loading failed. Preserve board findings without trusting a partial run.
        clean = summary.pop("clean")
        result.update(summary)
        if kind == "drc" and not schematic.is_file():
            raise ValueError(f"cannot verify schematic parity without {schematic.name}")
        if run.stderr.strip():
            raise ValueError("kicad-cli wrote diagnostics to stderr; verify check completeness")
        if kind == "drc":
            result["parity_checked"] = True
        result.update(ok=True, clean=clean)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        result["error"] = str(exc)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--cli", default=os.environ.get("KICAD_CLI", "kicad-cli"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--erc", metavar="SCHEMATIC", help="Run ERC under root and exit")
    mode.add_argument("--drc", metavar="BOARD", help="Run DRC with schematic parity under root and exit")
    mode.add_argument("--audit", help="Audit JSON under root and exit (0=geometry clear; 2=blocked)")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("root must be a directory")

    def audit_file(name: str) -> dict:
        try:
            result = audit(root, read_json(local_path(root, name)))
            result["release_allowed"] = False
            return result
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            return {"status": "BLOCKED", "geometry_clear": False,
                    "release_allowed": False, "errors": [str(exc)]}

    if any(value is not None for value in (args.erc, args.drc, args.audit)):
        # Pipes on Windows may otherwise use a legacy encoding for project paths.
        sys.stdout.reconfigure(encoding="utf-8")

    if args.erc is not None or args.drc is not None:
        kind = "erc" if args.erc is not None else "drc"
        result = run_check(args.cli, root, kind, getattr(args, kind))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if not result["ok"]:
            return 2
        return 0 if result["clean"] else 1

    if args.audit is not None:
        result = audit_file(args.audit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["geometry_clear"] else 2

    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("kicad-quality", instructions=(
        "KiCad ERC/DRC and conservative envelope preflight. Verify ok and DRC parity_checked. "
        "No native KiCad geometry extraction. "
        "Caller completeness assertions are not independently verified. "
        "No check grants manufacturing release."))

    @mcp.tool()
    def quality_doctor() -> dict[str, Any]:
        """Report project root, Python-side quality service and local KiCad CLI version."""
        exe = shutil.which(args.cli)
        if not exe:
            return {"root": str(root), "cli_available": False, "release_allowed": False}
        try:
            run = subprocess.run([exe, "version"], capture_output=True, encoding="utf-8", errors="replace",
                                 timeout=15, shell=False)
            return {"root": str(root), "cli_available": run.returncode == 0,
                    "cli": exe, "version": run.stdout.strip(), "release_allowed": False}
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"root": str(root), "cli_available": False, "error": str(exc), "release_allowed": False}

    @mcp.tool()
    def quality_requirements() -> dict[str, Any]:
        """Describe required coverage and the intentionally limited release authority."""
        return {"schema_version": 1, "units": "mm",
                "required_categories": {k: sorted(v) for k, v in REQUIRED.items()},
                "allowed_kinds": {k: sorted(v) for k, v in KINDS.items()},
                "max_conflicts": MAX_CONFLICTS,
                "geometry_source": "verified_conservative_envelopes",
                "bbox": "[xmin, ymin, xmax, ymax] in world mm, including rendered strokes",
                "release_allowed": False,
                "missing_release_stages": ["native geometry extraction and independent inventory",
                                           "review of ERC/DRC and netlist parity results", "final visual review",
                                           "3D mechanical review", "controlled export gateway"]}

    @mcp.tool()
    def quality_fingerprint(paths: list[str]) -> dict[str, Any]:
        """Hash existing input files inside the configured root; does not modify them."""
        try:
            return {"sources": fingerprint(root, paths)}
        except (OSError, ValueError, RuntimeError) as exc:
            return {"status": "BLOCKED", "error": str(exc)}

    @mcp.tool()
    def quality_audit_geometry(manifest_path: str) -> dict[str, Any]:
        """Detect collisions in supplied geometry JSON and reject stale/incomplete input.

        This tool does not extract KiCad geometry or prove the supplied inventory complete.
        It checks same-owner text, long-label bounds and per-sheet/per-side spaces.
        """
        return audit_file(manifest_path)

    @mcp.tool()
    def quality_run_erc(schematic_path: str) -> dict[str, Any]:
        """Check a .kicad_sch under root. Require ok before interpreting counts or clean."""
        return run_check(args.cli, root, "erc", schematic_path)

    @mcp.tool()
    def quality_run_drc(pcb_path: str) -> dict[str, Any]:
        """Check a .kicad_pcb under root. Require ok and parity_checked before trusting counts."""
        return run_check(args.cli, root, "drc", pcb_path)

    mcp.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
