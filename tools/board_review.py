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
from math import floor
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
        net = names.get(key, str(key)) if isinstance(key, int) else key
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
                pad_net = names.get(value[0], str(value[0])) if len(value) == 1 and isinstance(value[0], int) else str(value[-1])
                if pad_net and pad_net != "0":
                    pads.append((ref, str(pad[1]), pad_net, center, offset))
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


# Layout estimates are read-only. Geometry checked here is a broad-phase model,
# not the KiCad connectivity engine or a substitute for candidate-copy DRC.
MAX_MST_PADS = 80
MAX_EDGES = 1000
SUPPLY_LIKE = re.compile(r"(^|[/_])(GND|AGND|DGND|PGND|VCC|VDD|VBUS|VSYS|VBAT|VSS)([/_0-9+.-]|$)", re.I)


def mst_edges(points):
    """Deterministic Euclidean minimum spanning tree: multi-terminal span proxy."""
    if len(points) < 2:
        return []
    remaining = set(range(1, len(points)))
    best = {i: (math.dist(points[0], points[i]), 0) for i in remaining}
    edges = []
    while remaining:
        i = min(remaining, key=lambda j: (*best[j], j))
        _, parent = best[i]
        edges.append((points[parent], points[i]))
        remaining.remove(i)
        for j in remaining:
            candidate = (math.dist(points[i], points[j]), i)
            if candidate < best[j]:
                best[j] = candidate
    return edges


def bbox(points):
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points))


def rect_points(box):
    x1, y1, x2, y2 = box
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def inside(a, b):
    return b[0] <= a[0] <= a[2] <= b[2] and b[1] <= a[1] <= a[3] <= b[3]


def footprint_ref(obj):
    return next((v[2] for v in children(obj, "property") if v[1] == "Reference"),
                next((v[2] for v in children(obj, "fp_text") if str(v[1]) == "reference"), "?"))


def geometry(text):
    """Read only straight/rectangular courtyard envelopes, never invent missing ones."""
    footprints, edges = {}, []
    for i, j in blocks(text):
        raw = text[i:j]
        if not re.match(r"\((footprint|gr_line|gr_rect|gr_arc|gr_circle|gr_poly|gr_curve)\s", raw):
            continue
        obj = loads(raw)
        kind = str(obj[0])
        layer = str(field(obj, "layer", [""])[0])
        if kind != "footprint":
            if layer == "Edge.Cuts":
                edges.append(obj)
            continue
        ref = footprint_ref(obj)
        at = field(obj, "at")
        if ref in footprints:
            raise ValueError(f"duplicate footprint reference: {ref}")
        courtyard = []
        unsupported = False
        side = layer[:1] if layer in ("F.Cu", "B.Cu") else "?"
        for item in obj[1:]:
            if not isinstance(item, list) or not item or str(item[0]) not in {
                "fp_rect", "fp_line", "fp_poly", "fp_arc", "fp_circle", "fp_curve"
            }:
                continue
            if field(item, "layer", [""])[0] != side + ".CrtYd":
                continue
            typ = str(item[0])
            if typ in ("fp_rect", "fp_line"):
                courtyard.extend(point(field(item, k)) for k in ("start", "end"))
            elif typ == "fp_poly":
                pts = children(item, "pts")
                if not pts:
                    unsupported = True
                else:
                    courtyard.extend(point(v[1:]) for v in children(pts[0], "xy"))
            else:
                unsupported = True
        # Flag locked parts, and record other geometry as unknown rather than pad-based guesses.
        box = bbox(courtyard) if len(courtyard) >= 2 and not unsupported else None
        footprints[ref] = dict(origin=point(at), angle=at[2] if len(at)>2 else 0,
                               local_box=box, side=side,
                               locked=bool(re.search(r"\(locked\s+yes\)|\slocked\b", raw)),
                               through_hole=any(str(p[2]) in ("thru_hole", "np_thru_hole")
                                                for p in children(obj, "pad")))
    board_box = None
    if len(edges) == 1 and str(edges[0][0]) == "gr_rect":
        board_box = bbox([point(field(edges[0], k)) for k in ("start", "end")])
    return footprints, board_box


def world_box(meta, delta=0, shift=(0,0)):
    if meta["local_box"] is None:
        return None
    return bbox([add(add(meta["origin"], shift), rotate(p, meta["angle"]+delta))
                 for p in rect_points(meta["local_box"])])


def geometry_trial(ref, angle, shift, metadata):
    if metadata is None:
        return dict(status="not_evaluated", blockers=[], unknown=["footprint geometry not supplied"])
    all_fp, board_box = metadata
    if ref not in all_fp:
        return dict(status="not_evaluated", blockers=[], unknown=["footprint not found"])
    target = all_fp[ref]
    blockers, unknown = [], []
    if (angle or shift != (0,0)) and target["locked"]:
        blockers.append("locked_footprint")
    box = world_box(target, angle, shift)
    if box is None:
        unknown.append("target courtyard unavailable or curved")
    if board_box is None:
        unknown.append("nonrectangular or missing board outline: exact edge check required")
    elif box is not None and not inside(box,board_box):
        blockers.append("courtyard_outside_rectangular_outline")
    for name, other in all_fp.items():
        if name == ref:
            continue
        if other["side"] != target["side"] and not (other["through_hole"] or target["through_hole"]):
            continue
        ob = world_box(other)
        if ob is None or box is None:
            if len(unknown)<30: unknown.append(f"unverified envelope: {name}")
        elif overlaps(box,ob):
            # AABB overlap may be conservative for angled/irregular courtyards.
            blockers.append(f"possible_courtyard_overlap:{name}")
    return dict(status="blocked_or_suspect" if blockers else "partial" if unknown else "broad_phase_clear",
                blockers=blockers,unknown=unknown,exact_geometry_verified=False,
                limitations=["AABB estimates only", "assembly height, connector travel, keepouts and copper not verified"])


def placement(pads, ref, angle, shift=(0,0), metadata=None):
    """Compare only nets touching target AND another footprint; retain coverage."""
    nets = defaultdict(list)
    for name, _, net, origin, offset in pads:
        if not net:
            continue
        p = add(add(origin, shift), rotate(offset, angle)) if name==ref else add(origin,offset)
        nets[net].append((name,p))
    touching = {net: entries for net,entries in nets.items()
                if any(r==ref for r,_ in entries) and any(r!=ref for r,_ in entries)}
    edges, skipped = [], []
    covered, supply, two_pad = [], [], 0
    for net,entries in sorted(touching.items()):
        if SUPPLY_LIKE.search(net):
            supply.append(net)
            continue
        if len(entries)>MAX_MST_PADS or len(edges)+len(entries)-1>MAX_EDGES:
            skipped.append(net)
            continue
        pts = [p for _,p in entries]
        tree = mst_edges(pts)
        edges.extend((net,a,b) for a,b in tree if a!=b)
        covered.append(net)
        two_pad += len(entries)==2
    crosses = sum(
        n!=m and cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0
        for (n,a,b),(m,c,d) in combinations(edges,2))
    # Corridor demand proxy: count tree segments whose bounding boxes hit each coarse grid square.
    # Use bounded samples along segment (not copper occupancy), separate from actual routing.
    grid = Counter()
    cell = 2*MM
    for _,a,b in edges:
        steps = min(256,max(1, math.ceil(max(abs(a[0]-b[0]),abs(a[1]-b[1])) / cell)))
        grid.update({(floor((a[0]+(b[0]-a[0])*i/steps)/cell),
                      floor((a[1]+(b[1]-a[1])*i/steps)/cell)) for i in range(steps+1)})
    geo=geometry_trial(ref,angle,shift,metadata)
    return dict(rotation_delta=angle,offset_mm=[v/MM for v in shift],
        two_pad_nets=two_pad, crossings=crosses if covered else None,
        span_mm=round(sum(math.dist(a,b) for _,a,b in edges)/MM, 3) if covered else None,
        peak_corridor_demand=max(grid.values(),default=0) if covered else None,
        relevant_nets=len(touching),evaluated_nets=len(covered),
        evaluated_net_names=covered,excluded_supply_like=supply,skipped_bounded=skipped,
        evidence="no_relevant_evidence" if not covered else "partial" if skipped or supply else "estimate",
        geometry=geo)


def placement_comparison(pads, ref, metadata, offsets):
    rotations=[placement(pads,ref,a,off,metadata) for off in offsets for a in (0,90,180,270)]
    candidates=[r for r in rotations if r["evaluated_nets"] and not r["geometry"]["blockers"]]
    values=lambda r:(r["crossings"],r["span_mm"],r["peak_corridor_demand"])
    if not candidates:
        status="insufficient_evidence" if not any(r["evaluated_nets"] for r in rotations) else "all_candidates_geometry_suspect"
        frontier=[]
    elif len(candidates)==1 and len(rotations)>1:
        status="only_one_broad_phase_candidate"
        frontier=[]
    elif len({values(r) for r in candidates})==1:
        status="no_discriminating_evidence"
        frontier=[]
    else:
        status="estimate_only"
        frontier=[i for i,r in enumerate(rotations) if r in candidates and not any(
            all(x<=y for x,y in zip(values(other),values(r))) and values(other)!=values(r)
            for other in candidates)]
    return rotations,dict(status=status,pareto_candidate_indices=frontier,
        release_allowed=False,method="target-relevant multi-terminal Euclidean MST, strict inter-net crossing, approximate 2mm corridor demand",
        limitations=["Not routed lengths or actual congestion", "supply-like nets excluded heuristically; inspect power and reference planes separately",
                     "No automatic placement or choice without fixed mechanical constraints and matched routing trials"])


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


def audit(text, ref, offsets=((0,0),)):
    pads, tracks, fixed = read_board(text)
    rotations, comparison = placement_comparison(pads, ref, geometry(text), offsets)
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
        rotations=rotations,
        placement_comparison=comparison,
        simple_routes=overview,
    )


TRIAL_SPECIAL = re.compile(r"(^|[/_+.-])(CLK|CLOCK|XTAL|OSC|RF|ANT|USB|DDR|PCIE|LVDS|HDMI|MIPI|ETH|SATA|CAN|SW|PHASE|VBUS|GND|AGND|PGND|VCC|VDD|VSS|VBAT|VSYS)([/_+.-]|[0-9]|$)|(_P|_N|\+|-)($|/)", re.I)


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
        if TRIAL_SPECIAL.search(net) or SUPPLY_LIKE.search(net):
            events.append(dict(net=net, status="excluded: suspected special net; human review required"))
            continue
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
    parser.add_argument("--offset", action="append", default=[], metavar="X_MM,Y_MM", help="read-only candidate translation relative to current footprint")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--cli", default="kicad-cli")
    args = parser.parse_args()
    board = args.board.resolve(strict=True)
    if board.suffix != ".kicad_pcb" or bool(args.output) != bool(args.try_net):
        parser.error("use a .kicad_pcb and pair --try-net with --output")
    offsets = [(0,0)]
    for value in args.offset:
        try:
            x,y=map(float,value.split(","))
            if not all(math.isfinite(v) and abs(v)<=1000 for v in (x,y)) or len(offsets)>=17: raise ValueError()
            offsets.append((round(x*MM),round(y*MM)))
        except ValueError:
            parser.error("--offset needs finite X_MM,Y_MM (up to 16 offsets, within +/-1000 mm)")
    report = audit(board.read_text(encoding="utf-8"), args.ref, offsets)
    if args.try_net:
        report["trials"] = trial(board, args.output, args.try_net, args.cli)
        report["after"] = audit(
            (args.output / board.name).read_text(encoding="utf-8"), args.ref, offsets
        )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
