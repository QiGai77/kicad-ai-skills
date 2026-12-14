"""Read KiCad boards and evaluate local 45-degree route alternatives in a copy."""

import argparse
import heapq
import json
import math
import re
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from sexpdata import loads

MM = 1_000_000  # integer nanometres
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|\(|\)')


def blocks(text):
    """Only yield top-level children. Never round-trip unrelated KiCad syntax."""
    depth = 0
    for tok in TOKEN.finditer(text):
        if tok[0] == "(":
            if depth == 1:
                start = tok.start()
            depth += 1
        elif tok[0] == ")":
            depth -= 1
            if depth == 1:
                yield start, tok.end()
    if depth or not text.lstrip().startswith("(kicad_pcb"):
        raise ValueError("unbalanced or unsupported board")


def children(obj, key):
    return [v for v in obj if isinstance(v, list) and str(v[0]) == key]


def field(obj, key, default=()):
    return next((v[1:] for v in children(obj, key)), default)


def point(values):
    return tuple(round(v * MM) for v in values[:2])


def rotate(p, angle):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return (round(p[0] * c + p[1] * s), round(p[1] * c - p[0] * s))


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def read_board(text):
    names, pads, tracks, fixed = {}, [], [], set()
    for i, j in blocks(text):
        raw = text[i:j]
        if not re.match(r"\((net|footprint|segment|arc|via)\s", raw):
            continue
        obj = loads(raw)
        kind = str(obj[0])
        if kind == "net":
            if len(obj) >= 3:
                names[obj[1]] = obj[2]
            continue
        key = field(obj, "net", [""])[0]
        net = names[key] if isinstance(key, int) else key
        if kind == "footprint":
            ref = next(
                (v[2] for v in children(obj, "property") if v[1] == "Reference"), None
            )
            if ref is None:
                ref = next(
                    (
                        v[2]
                        for v in children(obj, "fp_text")
                        if str(v[1]) == "reference"
                    ),
                    "?",
                )
            at = field(obj, "at")
            center = point(at)
            for pad in children(obj, "pad"):
                value = field(pad, "net")
                if not value or not value[-1]:
                    continue
                offset = rotate(point(field(pad, "at")), at[2] if len(at) > 2 else 0)
                pads.append((ref, str(pad[1]), value[-1], center, offset))
        elif kind == "segment":
            tracks.append(
                (
                    net,
                    field(obj, "layer")[0],
                    field(obj, "width")[0],
                    point(field(obj, "start")),
                    point(field(obj, "end")),
                    i,
                    j,
                )
            )
            if re.search(r"\(locked\s+yes\)|\slocked\b", raw):
                fixed.add(net)
        else:
            fixed.add(net)
    return pads, tracks, fixed


def cross(a, b, c):
    x, y = sub(b, a)
    u, v = sub(c, a)
    return x * v - y * u


def placement(pads, ref, angle):
    """Compare straight flying lines of two-pad nets, before routing."""
    nets = defaultdict(list)
    for name, _, net, origin, offset in pads:
        nets[net].append(add(origin, rotate(offset, angle) if name == ref else offset))
    edges = [v for v in nets.values() if len(v) == 2]
    crosses = sum(
        cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0
        for (a, b), (c, d) in combinations(edges, 2)
    )
    return dict(
        rotation_delta=angle,
        two_pad_nets=len(edges),
        crossings=crosses,
        span_mm=round(sum(math.dist(a, b) for a, b in edges) / MM, 3),
    )


def direction(a, b):
    x, y = sub(b, a)
    if (not x and not y) or (x and y and abs(x) != abs(y)):
        return None
    return ((x > 0) - (x < 0), (y > 0) - (y < 0))


def length(path):
    return sum(math.dist(a, b) for a, b in zip(path, path[1:]))


def corners(path):
    dirs = [direction(a, b) for a, b in zip(path, path[1:])]
    return sum(a != b for a, b in zip(dirs, dirs[1:]))


def chain(rows):
    """Order a simple, uniform trace. Branches, loops and width changes are out."""
    if len({r[:3] for r in rows}) != 1:
        return []
    adj = defaultdict(list)
    for _, _, _, a, b, *_ in rows:
        adj[a].append(b)
        adj[b].append(a)
    ends = sorted(p for p in adj if len(adj[p]) == 1)
    if len(ends) != 2 or max(map(len, adj.values())) > 2:
        return []
    path = [ends[0]]
    while path[-1] != ends[1]:
        path.append(next(q for q in adj[path[-1]] if len(path) == 1 or q != path[-2]))
    return path if len(path) == len(rows) + 1 else []


def simplify(points):
    result = []
    for p in points:
        if len(result) >= 2 and direction(result[-2], result[-1]) == direction(
            result[-1], p
        ):
            result.pop()
        result.append(p)
    return result


def links(path, i):
    """Forward edges between existing anchors, with at most one new 45° bend."""
    yield i + 1, (path[i + 1],)
    if i == 0 and math.dist(*path[:2]) > MM / 4:
        return
    for j in range(i + 2, len(path)):
        if j == len(path) - 1 and math.dist(*path[-2:]) > MM / 4:
            continue
        a, b = path[i], path[j]
        dx, dy = sub(b, a)
        n = min(abs(dx), abs(dy))
        step = (n if dx > 0 else -n, n if dy > 0 else -n)
        for pivot in {add(a, step), sub(b, step)}:
            if pivot in (a, b):
                yield j, (b,)
                break
            yield j, (pivot, b)


def alternatives(path, limit=8):
    """Bounded A* over trace anchors. KiCad subsequently checks each candidate.

    Keep multiple paths to the same anchor because clearance is unknown here.
    Costs are nanometres with a 0.5 mm preference per eliminated turn.
    """
    if not 3 <= len(path) <= 100:
        return []
    if any(direction(a, b) is None for a, b in zip(path, path[1:])):
        return []
    maximum, bends = length(path) + 1, corners(path)
    queue = [(0, 0, (path[0],))]
    seen, result = set(), []
    for _ in range(1500):
        if not queue or len(result) == limit:
            break
        _, i, points = heapq.heappop(queue)
        if (i, points) in seen:
            continue
        seen.add((i, points))
        if i == len(path) - 1:
            result.append(list(points))
            continue
        for j, edge in links(path, i):
            pts = tuple(simplify(points + edge))
            dirs = [direction(x, y) for x, y in zip(pts, pts[1:])]
            if None in dirs or any(
                x * u + y * v <= 0 for (x, y), (u, v) in zip(dirs, dirs[1:])
            ):
                continue
            estimate = length(pts) + math.dist(pts[-1], path[-1])
            if estimate <= maximum and corners(pts) < bends:
                heapq.heappush(queue, (estimate + corners(pts) * MM / 2, j, pts))
    return result


def replace(text, rows, path):
    """Keep unchanged segments byte-for-byte, including their UUIDs."""
    edges = {frozenset(r[3:5]): r[5:] for r in rows}
    new = []
    for a, b in zip(path, path[1:]):
        if edges.pop(frozenset((a, b)), None) is None:
            new.append((a, b))
    if len(new) > len(edges):
        raise ValueError("shortcut requires more segments")
    edits = []
    for index, (i, j) in enumerate(edges.values()):
        raw = ""
        if index < len(new):
            raw = text[i:j]
            for key, (x, y) in zip(("start", "end"), new[index]):
                raw, count = re.subn(
                    r"\(" + key + r"\s+[^()]+\)",
                    f"({key} {x / MM:.6f} {y / MM:.6f})",
                    raw,
                )
                if count != 1:
                    raise ValueError("unexpected segment format")
        edits.append((i, j, raw))
    for i, j, raw in sorted(edits, reverse=True):
        text = text[:i] + raw + text[j:]
    return text


def drc(board, cli):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "report.json"
        proc = subprocess.run(
            [
                cli,
                "pcb",
                "drc",
                "--refill-zones",
                "--severity-all",
                "--schematic-parity",
                "--format",
                "json",
                "-o",
                str(out),
                str(board),
            ],
            capture_output=True,
            timeout=180,
        )
        if proc.returncode or proc.stderr.strip():
            raise RuntimeError((proc.stderr or proc.stdout).decode("utf-8", "replace"))
        report = json.loads(out.read_bytes())
    if report.get("included_severities") is not None and not {
        "error",
        "warning",
        "exclusion",
    } <= set(report["included_severities"]):
        raise ValueError("incomplete DRC severity coverage")
    return Counter(
        (
            section,
            v["severity"],
            v["type"],
            v.get("excluded", False),
            v["description"],
            tuple(sorted(i["uuid"] for i in v["items"])),
        )
        for section in ("violations", "unconnected_items", "schematic_parity")
        for v in report[section]
    )


def audit(text, ref):
    pads, tracks, fixed = read_board(text)
    if not any(p[0] == ref for p in pads):
        raise ValueError(f"no connected pads on {ref}")
    groups = defaultdict(list)
    for row in tracks:
        groups[row[0]].append(row)
    overview = []
    for net, rows in sorted(groups.items()):
        path = chain(rows)
        if not path or net in fixed:
            continue
        lengths = [math.dist(a, b) / MM for a, b in zip(path, path[1:])]
        overview.append(
            dict(
                net=net,
                bends=corners(path),
                mm=round(sum(lengths), 4),
                short_inner=sum(d < 0.25 for d in lengths[1:-1]),
            )
        )
    return dict(
        release_allowed=False,
        footprints_with_nets=len({p[0] for p in pads}),
        segments=len(tracks),
        vias=len(re.findall(r"\(via\s", text)),
        straight_track_mm=round(sum(math.dist(t[3], t[4]) for t in tracks) / MM, 4),
        rotations=[placement(pads, ref, a) for a in (0, 90, 180, 270)],
        simple_routes=overview,
    )


def trial(board, output, nets, cli):
    if (
        not board.with_suffix(".kicad_sch").is_file()
        or not board.with_suffix(".kicad_pro").is_file()
    ):
        raise ValueError("matching root schematic and project required")
    if output.resolve().is_relative_to(board.parent.resolve()):
        raise ValueError("choose a new directory outside the project")
    text = board.read_text(encoding="utf-8")
    if re.search(r"\((group|generator_object|tuning_pattern)\s", text):
        raise ValueError("grouped traces are not supported")
    if any(p.is_symlink() for p in board.parent.rglob("*")):
        raise ValueError("use a self-contained project without symlinks")
    shutil.copytree(
        board.parent,
        output,
        ignore=shutil.ignore_patterns(".git", "*.kicad_prl", "*.lck"),
    )
    dest = output / board.name
    baseline = drc(dest, cli)
    events = []
    for net in nets:
        pads, tracks, fixed = read_board(text)
        rows = [t for t in tracks if t[0] == net]
        path = chain(rows)
        terminals = [add(p[3], p[4]) for p in pads if p[2] == net]
        if (
            not path
            or not net
            or net in fixed
            or len(terminals) != 2
            or any(
                min(math.dist(end, p) for p in terminals) > 5
                for end in (path[0], path[-1])
            )
        ):
            events.append(dict(net=net, status="unsupported topology"))
            continue
        options = alternatives(path)
        event = dict(net=net, status="rejected by DRC" if options else "no shortcut")
        for pts in options:
            candidate = replace(text, rows, pts)
            try:
                dest.write_text(candidate, encoding="utf-8")
                after = drc(dest, cli)
                if after - baseline:
                    event.setdefault("blocked_by", []).append(
                        sorted({v[2] for v in after - baseline})
                    )
                    continue
                event.update(
                    status="candidate",
                    bends=[corners(path), corners(pts)],
                    saved_mm=round((length(path) - length(pts)) / MM, 5),
                )
                text, baseline = candidate, after
                break
            finally:
                dest.write_text(text, encoding="utf-8")
        events.append(event)
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("--ref", default="U1")
    parser.add_argument("--try-net", action="append", default=[])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--cli", default="kicad-cli")
    args = parser.parse_args()
    board = args.board.resolve(strict=True)
    if board.suffix != ".kicad_pcb" or bool(args.output) != bool(args.try_net):
        parser.error("use a .kicad_pcb and pair --try-net with --output")
    report = audit(board.read_text(encoding="utf-8"), args.ref)
    if args.try_net:
        report["trials"] = trial(board, args.output, args.try_net, args.cli)
        report["after"] = audit(
            (args.output / board.name).read_text(encoding="utf-8"), args.ref
        )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
