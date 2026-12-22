"""Run the skill handoffs on a self-contained KiCad project copy."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from acceptance import project_gate
from board_review import audit, trial

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mcp" / "kicad-quality"))
from server import _summarize_report


def command(*cmd):
    proc = subprocess.run(
        cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=300
    )
    if proc.returncode or proc.stderr.strip():
        raise RuntimeError(f"{cmd}: {proc.stderr or proc.stdout}")
    return proc.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--frames", type=Path)
    parser.add_argument("--ref", default="U1")
    parser.add_argument("--try-net", action="append", default=[])
    parser.add_argument("--cli", default="kicad-cli")
    parser.add_argument(
        "--acceptance",
        type=Path,
        help="Require project acceptance checks from a JSON plan",
    )
    args = parser.parse_args()
    cli, out, src = args.cli, args.out.resolve(), args.project.resolve(strict=True)
    if src.suffix != ".kicad_pro" or out.is_relative_to(src.parent):
        parser.error("choose a .kicad_pro and a new directory outside its folder")
    if any(p.is_symlink() for p in src.parent.rglob("*")):
        parser.error("use a self-contained project without symlinks")
    sources = [src, src.with_suffix(".kicad_sch"), src.with_suffix(".kicad_pcb")]
    data = dict(
        release_allowed=False,
        kicad=command(cli, "version").strip(),
        sources={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
    )
    out.mkdir(parents=True)
    shutil.copytree(
        src.parent, out / "input", ignore=shutil.ignore_patterns(".git", "*.kicad_prl")
    )
    sch = out / "input" / sources[1].name
    options = ["--frames", args.frames] if args.frames else []
    data["sheet"] = json.loads(
        command(
            sys.executable,
            Path(__file__).with_name("sheet_review.py"),
            sch,
            out / "sheet",
            "--cli",
            cli,
            *options,
        )
    )
    if args.frames:
        sch = out / "sheet" / "candidate" / sch.name
    board = sch.with_suffix(".kicad_pcb")

    def check(kind, target, label):
        flags = ["--schematic-parity", "--refill-zones"] if kind == "drc" else []
        path = out / (label + ".json")
        command(
            cli,
            "pcb" if flags else "sch",
            kind,
            "--format",
            "json",
            "--severity-all",
            *flags,
            "-o",
            path,
            target,
        )
        return _summarize_report(kind, json.loads(path.read_bytes()))

    data["erc"] = check("erc", sch, "erc")
    data["before"] = audit(board.read_text(encoding="utf-8"), args.ref)
    data["baseline"] = check("drc", board, "baseline")
    if args.try_net:
        data["trials"] = trial(board, out / "routes", args.try_net, cli)
        board = out / "routes" / board.name
    data["after"] = audit(board.read_text(encoding="utf-8"), args.ref)
    data["drc"] = check("drc", board, "drc")
    command(cli, "sch", "export", "bom", "--exclude-dnp", "-o", out / "bom.csv", sch)
    for side in ("F", "B"):
        command(
            cli,
            "pcb",
            "export",
            "svg",
            "--mode-single",
            "--page-size-mode",
            "2",
            "--exclude-drawing-sheet",
            "--check-zones",
            "--layers",
            f"{side}.Cu,{side}.Silkscreen,Edge.Cuts",
            "-o",
            out / (side + ".svg"),
            board,
        )
    command(
        cli, "pcb", "export", "step", "--board-only", "-o", out / "board.step", board
    )
    try:
        gate = project_gate(data, board, args.acceptance)
    except (KeyError, TypeError, AttributeError, ValueError, OSError) as exc:
        gate = dict(
            scope="project",
            status="EVALUATOR_ERROR",
            error=str(exc),
            checks=[],
            release_allowed=False,
        )
    data["acceptance"] = gate
    (out / "review.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    lines = [
        "# KiCad review",
        "",
        f"KiCad {data['kicad']} · {src.name}",
        "",
        "| Check | Entries | Active errors | Unconnected | Parity entries |",
        "|---|---:|---:|---:|---:|",
    ]
    for label in ("erc", "baseline", "drc"):
        s = data[label]
        lines.append(
            f"| {label} | {s['violations']['count']} | {s['errors']} | "
            f"{s.get('unconnected_items', {}).get('count', '—')} | "
            f"{s.get('schematic_parity', {}).get('count', '—')} |"
        )
    lines += ["", f"Project acceptance: {gate['status']} (details in review.json)"]
    for pillar in ("Builds", "Works", "Fits", "Craft"):
        rows = [r["status"] for r in gate["checks"] if r["pillar"] == pillar]
        if rows:
            lines.append(
                f"- {pillar}: {rows.count('PASS')} passed, {rows.count('FAIL')} failed, {rows.count('BLOCKED')} blocked"
            )
    lines += [
        "",
        "Review each sheet PNG and both copper SVGs. STEP contains the bare board only.",
        "Pin levels, BOM sourcing, assembly fit and hardware behavior require separate verification.",
        "See review.json for file hashes, trace trials and suspected text overlaps.",
    ]
    (out / "review.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if gate["status"] == "EVALUATOR_ERROR" or (
        args.acceptance and gate["status"] == "BLOCKED"
    ):
        return 2
    return int(
        (args.acceptance is not None and gate["status"] == "FAIL")
        or not data["erc"]["clean"]
        or not data["drc"]["clean"]
        or any(
            not page["words"] or page["possible_overlaps"] or page["frame_hits"]
            for page in data["sheet"]["pages"]
        )
    )


if __name__ == "__main__":
    # KiCad processes share an instance lock by default. Isolate this review.
    with tempfile.TemporaryDirectory() as scratch:
        os.environ.update(TMPDIR=scratch, TMP=scratch, TEMP=scratch)
        try:
            sys.exit(main())
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            print(f"Review incomplete: {exc}", file=sys.stderr)
            sys.exit(2)
