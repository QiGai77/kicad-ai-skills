"""Read-only stdio MCP + CLI for the KiCad quality preflight prototype."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from quality_core import REQUIRED, audit, fingerprint, local_path, read_json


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

    mcp.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
