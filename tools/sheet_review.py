"""Visual review of actual KiCad output. Text boxes are approximate, not sign-off."""

import argparse
import csv
import json
import math
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

import pymupdf as fitz


def frames(text, sections):
    """Insert graphics only. Rectangles are supplied in schematic mm."""
    if not text.lstrip().startswith("(kicad_sch") or not text.rstrip().endswith(")"):
        raise ValueError("expected a KiCad schematic")
    objects, boxes = [], []
    for title, x, y, right, bottom in sections:
        if not title.strip() or not all(
            math.isfinite(v) for v in (x, y, right, bottom)
        ):
            raise ValueError("invalid title or coordinate")
        if right - x < 10 or bottom - y < 10:
            raise ValueError("frame too small")
        for a, b, c, d in boxes:
            if x < c and right > a and y < d and bottom > b:
                raise ValueError("overlapping frames")
        boxes.append((x, y, right, bottom))
        points = " ".join(
            f"(xy {a} {b})"
            for a, b in [(x, y), (right, y), (right, bottom), (x, bottom), (x, y)]
        )
        objects.append(
            f"(polyline (pts {points}) (stroke (width 0.3) (type dash) "
            f'(color 65 114 143 1)) (fill (type none)) (uuid "{uuid.uuid4()}"))'
        )
        objects.append(
            f"(text {json.dumps(title, ensure_ascii=False)} (at {x + 3} {y + 3.5} 0) "
            f"(effects (font (size 1.6 1.6) (bold yes)) (justify left)) "
            f'(uuid "{uuid.uuid4()}"))'
        )
    return text.rstrip()[:-1] + "\n" + "\n".join(objects) + "\n)\n"


def collisions(words):
    """Sweep each sheet separately. Ignore small overlaps of font margins."""
    active = []
    for word in sorted(words, key=lambda w: w[0]):
        box = fitz.Rect(word[:4])
        active = [v for v in active if v[2] > word[0]]
        for other in active:
            prev = fitz.Rect(other[:4])
            area = min(box.get_area(), prev.get_area())
            if area and (box & prev).get_area() / area >= 0.35:
                yield dict(
                    words=[word[4], other[4]],
                    xy_mm=[round(n * 25.4 / 72, 2) for n in word[:2]],
                )
        active.append(word)


def frame_hits(words, sections):
    for title, a, b, c, d in sections:
        for word in words:
            x, y, r, t = (v * 25.4 / 72 for v in word[:4])
            vertical = (x < a < r or x < c < r) and y < d and t > b
            horizontal = (y < b < t or y < d < t) and x < c and r > a
            if vertical or horizontal:
                yield dict(frame=title, word=word[4], xy_mm=[round(x, 2), round(y, 2)])


def netlist(cli, sch, tmp):
    dest = tmp / "nets.xml"
    subprocess.run(
        [
            cli,
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadxml",
            "-o",
            str(dest),
            str(sch),
        ],
        check=True,
        capture_output=True,
        timeout=120,
    )
    root = ET.parse(dest)
    return sorted(
        (
            node.attrib["ref"],
            node.attrib["pin"],
            node.get("pinfunction", ""),
            net.attrib["name"],
            node.get("pintype", ""),
        )
        for net in root.findall("nets/net")
        for node in net.findall("node")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--frames", type=Path, help="JSON list of [title, x, y, right, bottom]"
    )
    parser.add_argument("--cli", default="kicad-cli")
    args = parser.parse_args()
    out, sch = args.out.resolve(), args.sheet.resolve(strict=True)
    if sch.suffix != ".kicad_sch" or out.is_relative_to(sch.parent):
        parser.error("use a root .kicad_sch and a new folder outside the project")
    sections = json.loads(args.frames.read_bytes()) if args.frames else []
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        pins = netlist(args.cli, sch, tmp)
        if args.frames:
            import shutil

            if any(p.is_symlink() for p in sch.parent.rglob("*")):
                raise ValueError("use a self-contained project without symlinks")
            shutil.copytree(
                sch.parent,
                out / "candidate",
                ignore=shutil.ignore_patterns(".git", "*.kicad_prl"),
            )
            sch = out / "candidate" / sch.name
            sch.write_text(
                frames(
                    sch.read_text(encoding="utf-8"),
                    sections,
                ),
                encoding="utf-8",
            )
            if netlist(args.cli, sch, tmp) != pins:
                raise RuntimeError("netlist changed, discard candidate")
    with (out / "pinmap.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(["ref", "pin", "function", "net", "electrical_type"])
        writer.writerows(pins)
    pdf = out / "schematic.pdf"
    subprocess.run(
        [args.cli, "sch", "export", "pdf", "-o", str(pdf), str(sch)],
        check=True,
        timeout=120,
        capture_output=True,
    )
    pages = []
    with fitz.open(pdf) as doc:
        for page in doc:
            words = page.get_text("words")
            unique = list(dict.fromkeys(tuple(w[:5]) for w in words))
            hits = list(collisions(unique))
            pages.append(
                dict(
                    page=page.number + 1,
                    words=len(unique),
                    duplicate_boxes=len(words) - len(unique),
                    possible_overlaps=hits,
                    frame_hits=list(frame_hits(unique, sections))
                    if page.number == 0
                    else [],
                )
            )
            page.get_pixmap(dpi=144).save(out / f"page-{page.number + 1}.png")
    print(
        json.dumps(dict(release_allowed=False, pins=len(pins), pages=pages), indent=2)
    )


if __name__ == "__main__":
    main()
