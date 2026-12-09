"""Read-only stdio MCP + CLI: kicad-cli ERC/DRC runner and a geometry preflight prototype.

Requires Python 3.11+ (hashlib.file_digest).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from quality_core import REQUIRED, audit, fingerprint, local_path, read_json


def _summarize(items: list) -> dict:
    by_type, by_sev = {}, {}
    for v in items:
        t = v.get("type", "unknown"); sev = v.get("severity", "unknown")
        by_type[t] = by_type.get(t, 0) + 1
        by_sev[sev] = by_sev.get(sev, 0) + 1
    return {"count": len(items), "by_severity": by_sev, "by_type": by_type}


def run_check(cli: str, root: Path, kind: str, rel: str, timeout: int = 300) -> dict:
    """Run kicad-cli ERC/DRC with JSON output and return a compact summary."""
    import tempfile
    target = local_path(root, rel)
    exe = shutil.which(cli)
    if not exe:
        return {"ok": False, "error": f"kicad-cli not found: {cli}"}
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "report.json"
        if kind == "erc":
            cmd = [exe, "sch", "erc", "--format", "json", "--severity-all", "-o", str(out), str(target)]
        else:
            cmd = [exe, "pcb", "drc", "--format", "json", "--severity-all",
                   "--schematic-parity", "-o", str(out), str(target)]
        try:
            run = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"ok": False, "error": str(exc)}
        if not out.exists():
            return {"ok": False, "returncode": run.returncode,
                    "stderr": run.stderr[-2000:], "stdout": run.stdout[-2000:]}
        report = json.loads(out.read_text(encoding="utf-8"))
    if kind == "erc":
        items = [v for sheet in report.get("sheets", []) for v in sheet.get("violations", [])]
        result = {"violations": _summarize(items)}
    else:
        items = report.get("violations", [])
        result = {"violations": _summarize(items),
                  "unconnected_items": _summarize(report.get("unconnected_items", [])),
                  "schematic_parity": _summarize(report.get("schematic_parity", []))}
        items = items + report.get("unconnected_items", []) + report.get("schematic_parity", [])
    errors = sum(1 for v in items if v.get("severity") == "error")
    result.update({"ok": True, "file": target.relative_to(root).as_posix(),
                   "errors": errors, "clean": len(items) == 0,
                   "sample": [{"type": v.get("type"), "severity": v.get("severity"),
                               "description": v.get("description"),
                               "items": [i.get("description") for i in v.get("items", [])][:4]}
                              for v in items[:50]]})
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--cli", default=os.environ.get("KICAD_CLI", "kicad-cli"))
    parser.add_argument("--audit", help="Audit JSON under root and exit (0=geometry clear; 2=blocked)")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        parser.error("root must be a directory")

    def audit_file(name: str) -> dict:
        try:
            result = audit(root, read_json(local_path(root, name)))
            result["release_allowed"] = False
            return result
        except (OSError, ValueError, TypeError, KeyError) as exc:
            return {"status": "BLOCKED", "geometry_clear": False,
                    "release_allowed": False, "errors": [str(exc)]}

    if args.audit:
        result = audit_file(args.audit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["geometry_clear"] else 2

    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("kicad-quality", instructions=(
        "Read-only conservative envelope preflight. No native KiCad geometry extraction. "
        "Caller completeness assertions are not independently verified. "
        "Never interpret geometry_clear as manufacturing release."))

    @mcp.tool()
    def quality_doctor() -> dict:
        """Report project root, Python-side quality service and local KiCad CLI version."""
        exe = shutil.which(args.cli)
        if not exe:
            return {"root": str(root), "cli_available": False, "release_allowed": False}
        try:
            run = subprocess.run([exe, "version"], capture_output=True, text=True,
                                 timeout=15, shell=False)
            return {"root": str(root), "cli_available": run.returncode == 0,
                    "cli": exe, "version": run.stdout.strip(), "release_allowed": False}
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"root": str(root), "cli_available": False, "error": str(exc), "release_allowed": False}

    @mcp.tool()
    def quality_requirements() -> dict:
        """Describe required coverage and the intentionally limited release authority."""
        return {"schema_version": 1, "units": "mm",
                "required_categories": {k: sorted(v) for k, v in REQUIRED.items()},
                "geometry_source": "verified_conservative_envelopes",
                "bbox": "[xmin, ymin, xmax, ymax] in world mm, including rendered strokes",
                "release_allowed": False,
                "missing_release_stages": ["native geometry extraction and independent inventory",
                                           "ERC/DRC and netlist parity", "final visual review",
                                           "3D mechanical review", "controlled export gateway"]}

    @mcp.tool()
    def quality_fingerprint(paths: list[str]) -> dict:
        """Hash existing input files inside the configured root; does not modify them."""
        try:
            return {"sources": fingerprint(root, paths)}
        except (OSError, ValueError) as exc:
            return {"status": "BLOCKED", "error": str(exc)}

    @mcp.tool()
    def quality_audit_geometry(manifest_path: str) -> dict:
        """Detect collisions in supplied geometry JSON and reject stale/incomplete input.

        This tool does not extract KiCad geometry or prove the supplied inventory complete.
        It checks same-owner text, long-label bounds and per-sheet/per-side spaces.
        """
        return audit_file(manifest_path)

    @mcp.tool()
    def quality_run_erc(schematic_path: str) -> dict:
        """Run `kicad-cli sch erc --severity-all` on a .kicad_sch under root; returns counts by type/severity and up to 50 items."""
        try:
            return run_check(args.cli, root, "erc", schematic_path)
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    @mcp.tool()
    def quality_run_drc(pcb_path: str) -> dict:
        """Run `kicad-cli pcb drc --severity-all --schematic-parity` on a .kicad_pcb under root; returns violations, unconnected items and parity issues."""
        try:
            return run_check(args.cli, root, "drc", pcb_path)
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    mcp.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
