"""Run skill handoffs on a protected KiCad project copy; retain incomplete reports."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from board_review import audit, trial

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mcp" / "kicad-quality"))
from server import _summarize_report

FAILURES = (OSError, RuntimeError, ValueError, TypeError, KeyError, subprocess.SubprocessError)


def command(*cmd):
    proc = subprocess.run(
        cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=300
    )
    if proc.returncode or proc.stderr.strip():
        raise RuntimeError(f"{cmd}: {proc.stderr or proc.stdout}")
    return proc.stdout


def hash_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(folder):
    """Hash all files (including sub-sheets and project-local libraries), not VCS state."""
    result = {}
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if ".git" in rel.parts:
            continue
        if path.is_symlink():
            raise ValueError(f"project contains a symlink: {rel}")
        if path.is_file():
            result[rel.as_posix()] = hash_file(path)
    return result


def require_artifact(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"missing or empty artifact: {path.name}")
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": hash_file(path)}


def run_stage(data, name, fn, requires=()):
    stages = data["stages"]
    blocked = [dep for dep in requires if stages[dep]["status"] != "completed"]
    if blocked:
        stages[name] = {"status": "skipped", "reason": "blocked by " + ", ".join(blocked)}
        return False
    try:
        result = fn()
        if result is not None:
            data[name] = result
        stages[name] = {"status": "completed"}
        return True
    except FAILURES as exc:
        stages[name] = {"status": "failed", "reason": str(exc)}
        return False


def finish(out, src, data):
    """A complete run can still contain findings; missing evidence never counts as clean."""
    stages = data["stages"]
    incomplete = any(s["status"] != "completed" for s in stages.values())
    findings = not data.get("erc", {}).get("clean", False) or not data.get("drc", {}).get("clean", False)
    findings |= any(
        not p.get("words") or p.get("possible_overlaps") or p.get("frame_hits")
        for p in data.get("sheet", {}).get("pages", [])
    )
    data["status"] = "incomplete" if incomplete else "findings" if findings else "checks_clear"
    data["release_allowed"] = False
    data["physical_validation"] = "not_performed"
    (out / "review.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    lines = [
        "# KiCad review", "", f"KiCad {data.get('kicad', 'unavailable')} · {src.name}",
        "", f"Status: **{data['status']}**; production release: **not granted**.",
        "", "| Stage | Status | Reason |", "|---|---|---|",
    ]
    for label, record in stages.items():
        reason = record.get("reason", "").replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {label} | {record['status']} | {reason[:500]} |")
    lines += ["", "| Check | Entries | Active errors | Unconnected | Parity entries |",
              "|---|---:|---:|---:|---:|"]
    for label in ("erc", "baseline", "drc"):
        s = data.get(label)
        if not s:
            lines.append(f"| {label} | unavailable | — | — | — |")
            continue
        lines.append(
            f"| {label} | {s['violations']['count']} | {s['errors']} | "
            f"{s.get('unconnected_items', {}).get('count', '—')} | "
            f"{s.get('schematic_parity', {}).get('count', '—')} |"
        )
    lines += [
        "",
        "Inspect available schematic PNGs and copper SVGs. A failed STEP export is not evidence of mechanical fit.",
        "Pin levels, BOM sourcing, assembly fit and hardware behavior require separate verification.",
        "Source hashes refer to the original directory before and after the run; source files are never used for export or routing.",
        "See review.json for stage diagnostics, file hashes, trace trials and suspected text overlaps.",
    ]
    (out / "review.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 2 if incomplete else int(bool(findings))


def review(src, out, cli="kicad-cli", ref="U1", frames=None, try_nets=()):
    original = fingerprint(src.parent)
    sources = [src, src.with_suffix(".kicad_sch"), src.with_suffix(".kicad_pcb")]
    data = dict(release_allowed=False, sources={p.name: hash_file(p) for p in sources},
                source_tree_before=original, stages={})
    out.mkdir(parents=True)
    run_stage(data, "kicad", lambda: command(cli, "version").strip())
    run_stage(data, "copy", lambda: shutil.copytree(
        src.parent, out / "input", ignore=shutil.ignore_patterns(".git", "*.kicad_prl")
    ) and None)
    sch = out / "input" / sources[1].name

    def sheet_review():
        result = json.loads(command(
            sys.executable, Path(__file__).with_name("sheet_review.py"), sch,
            out / "sheet", "--cli", cli, *(["--frames", frames] if frames else [])
        ))
        if not result.get("pages"):
            raise RuntimeError("sheet report contains no pages")
        return result

    run_stage(data, "sheet", sheet_review, ("copy", "kicad"))
    # Without requested frames, independent PCB checks continue if sheet export fails.
    if frames and data["stages"]["sheet"]["status"] == "completed":
        sch = out / "sheet" / "candidate" / sch.name
    board = sch.with_suffix(".kicad_pcb")

    def check(kind, target, label):
        flags = ["--schematic-parity", "--refill-zones"] if kind == "drc" else []
        path = out / (label + ".json")
        command(cli, "pcb" if flags else "sch", kind, "--format", "json", "--severity-all",
                *flags, "-o", path, target)
        require_artifact(path)
        return _summarize_report(kind, json.loads(path.read_bytes()))

    deps = ("copy", "kicad")
    if frames:
        deps += ("sheet",)
    run_stage(data, "erc", lambda: check("erc", sch, "erc"), deps)
    run_stage(data, "before", lambda: audit(board.read_text(encoding="utf-8"), ref), deps)
    run_stage(data, "baseline", lambda: check("drc", board, "baseline"), deps)
    if try_nets:
        def route():
            result = trial(board, out / "routes", try_nets, cli)
            require_artifact(out / "routes" / board.name)
            return result
        if run_stage(data, "trials", route, ("baseline", "before")):
            board = out / "routes" / board.name
        deps += ("trials",)
    run_stage(data, "after", lambda: audit(board.read_text(encoding="utf-8"), ref), deps)
    run_stage(data, "drc", lambda: check("drc", board, "drc"), deps)
    def export(path, *args):
        command(*args)
        return require_artifact(path)
    run_stage(data, "bom", lambda: export(out / "bom.csv", cli, "sch", "export",
                                         "bom", "--exclude-dnp", "-o", out / "bom.csv", sch),
              ("copy", "kicad") + (("sheet",) if frames else ()))
    for side in ("F", "B"):
        path = out / (side + ".svg")
        run_stage(data, "copper_" + side, lambda: export(
            path, cli, "pcb", "export", "svg", "--mode-single", "--page-size-mode", "2",
            "--exclude-drawing-sheet", "--check-zones", "--layers",
            f"{side}.Cu,{side}.Silkscreen,Edge.Cuts", "-o", path, board
        ), deps)
    step = out / "board.step"
    if not run_stage(data, "step", lambda: export(
        step, cli, "pcb", "export", "step", "--board-only", "-o", step, board
    ), deps) and step.exists():
        # Some KiCad versions write a STEP even when the board outline is invalid.
        # Preserve the diagnostic output, but never present it as a usable STEP.
        partial = step.with_suffix(".step.unverified")
        step.replace(partial)
        data["stages"]["step"]["unverified_artifact"] = partial.name

    def verify_sources():
        final = fingerprint(src.parent)
        data["source_tree_after"] = final
        changed = sorted(k for k in original.keys() | final.keys() if original.get(k) != final.get(k))
        data["source_changes"] = changed
        if changed:
            raise RuntimeError("source tree changed during review: " + ", ".join(changed[:20]))
        return {"unchanged": True, "files": len(final)}

    run_stage(data, "source_integrity", verify_sources)
    return finish(out, src, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--frames", type=Path)
    parser.add_argument("--ref", default="U1")
    parser.add_argument("--try-net", action="append", default=[])
    parser.add_argument("--cli", default="kicad-cli")
    args = parser.parse_args()
    out, src = args.out.resolve(), args.project.resolve(strict=True)
    if src.suffix != ".kicad_pro" or out.is_relative_to(src.parent) or out.exists():
        parser.error("choose a .kicad_pro and a new directory outside its folder")
    if any(p.is_symlink() for p in src.parent.rglob("*")):
        parser.error("use a self-contained project without symlinks")
    return review(src, out, args.cli, args.ref, args.frames, args.try_net)


if __name__ == "__main__":
    # KiCad processes share an instance lock by default. Isolate this review.
    with tempfile.TemporaryDirectory() as scratch:
        os.environ.update(TMPDIR=scratch, TMP=scratch, TEMP=scratch)
        try:
            sys.exit(main())
        except FAILURES as exc:
            print(f"Review incomplete: {exc}", file=sys.stderr)
            sys.exit(2)
