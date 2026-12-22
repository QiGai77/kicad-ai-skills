"""Read-only geometric checks for explicitly selected simple differential chains.

The endpoint graph models straight, center-connected tracks and through-vias.
It is deliberately not a copper-connectivity, return-plane or impedance solver.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path

MM = 1_000_000


class Unsupported(ValueError):
    """Geometry outside the supported measurement model."""


def point(obj):
    return int(obj.x), int(obj.y)


def pad_node(board, pad):
    layers = [layer for layer in board.GetEnabledLayers().CuStack() if pad.IsOnLayer(layer)]
    if len(layers) != 1:
        raise Unsupported("terminal must occupy one copper layer")
    return point(pad.GetPosition()), layers[0]


def chain(board, pcb, name):
    pads = [p for f in board.GetFootprints() for p in f.Pads()
            if p.GetNetname() == name]
    if len(pads) != 2 or any(p.GetAttribute() != pcb.PAD_ATTRIB_SMD for p in pads):
        raise Unsupported("need exactly two SMD terminal pads")
    if any(z.GetNetname() == name and not z.GetIsRuleArea() for z in board.Zones()):
        raise Unsupported("net has zones; endpoint graph cannot model copper branches")
    terminals = [pad_node(board, p) for p in pads]
    if terminals[0] == terminals[1]:
        raise Unsupported("coincident terminal geometry")
    edges = defaultdict(list)
    vias = {}
    tracks = []
    def edge(a, b, kind, data):
        if a == b:
            raise Unsupported("zero-length edge")
        edges[a].append((b, kind, data))
        edges[b].append((a, kind, data))
    for t in board.GetTracks():
        if t.GetNetname() != name:
            continue
        if isinstance(t, pcb.PCB_VIA):
            pos = point(t.GetPosition())
            if t.GetViaType() != pcb.VIATYPE_THROUGH or pos in vias:
                raise Unsupported("only distinct through-vias supported")
            vias[pos] = t
        elif type(t) is pcb.PCB_TRACK:
            a, b = (point(t.GetStart()), t.GetLayer()), (point(t.GetEnd()), t.GetLayer())
            tracks.append((a, b))
            edge(a, b, "trace", math.dist(a[0], b[0]) / MM)
        else:
            raise Unsupported("arc or unsupported track")
    # Contacts in the interior of a centerline require a different model.
    # Do not silently miss a T-junction, pad or via on an unsplit segment.
    points = set(edges) | set(terminals)
    for pos in vias:
        points.update((pos, layer) for layer in board.GetEnabledLayers().CuStack())
    for a, b in tracks:
        (ax, ay), layer = a
        bx, by = b[0]
        for q, qlayer in points:
            if qlayer != layer or q == a[0] or q == b[0]:
                continue
            x, y = q
            if ((bx-ax)*(y-ay) == (by-ay)*(x-ax)
                    and min(ax,bx) <= x <= max(ax,bx)
                    and min(ay,by) <= y <= max(ay,by)):
                raise Unsupported("unsplit centerline junction")
    for pos, via in vias.items():
        nodes = [n for n in edges if n[0] == pos and via.IsOnLayer(n[1])]
        if len(nodes) != 2:
            raise Unsupported("via must connect two distinct used trace layers")
        edge(nodes[0], nodes[1], "via", pos)
    if any(len(edges[n]) != (1 if n in terminals else 2) for n in edges):
        raise Unsupported("branch, disconnected or ambiguous centerline")
    if any(len(edges[t]) != 1 for t in terminals):
        raise Unsupported("terminal not joined at pad center")
    # Stable orientation is supplied explicitly by the caller below.
    return terminals, edges


def measure(board, pcb, name, start_ref, start_pad):
    terminals, edges = chain(board, pcb, name)
    starts = [p for f in board.GetFootprints() if f.GetReference() == start_ref
              for p in f.Pads() if str(p.GetNumber()) == start_pad and p.GetNetname() == name]
    if len(starts) != 1:
        raise Unsupported("start pad not unique or not on selected net")
    start = pad_node(board, starts[0])
    if start not in terminals:
        raise Unsupported("start is not a terminal")
    goal = next(n for n in terminals if n != start)
    at, prev = start, None
    visited, layers, transitions, length = set(), [board.GetLayerName(start[1])], [], 0.0
    while at != goal:
        if at in visited:
            raise Unsupported("cycle")
        visited.add(at)
        choices = [e for e in edges[at] if e[0] != prev]
        if len(choices) != 1:
            raise Unsupported("path not unique")
        other, kind, data = choices[0]
        if kind == "trace":
            length += data
        else:
            layer = board.GetLayerName(other[1])
            transitions.append({"from": layers[-1], "to": layer,
                                "xy_mm": [v / MM for v in data]})
            layers.append(layer)
        prev, at = at, other
    visited.add(goal)
    if visited != set(edges):
        raise Unsupported("additional disconnected geometry")
    return {"length_mm": length, "layers": layers, "transitions": transitions}


def finite_limit(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError("limits must be finite nonnegative numbers")
    return value


def review(board, pcb, config):
    rows = []
    pairs = config["pairs"]
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("pairs must be a nonempty list")
    for pair in pairs:
        source = pair["source"]
        if not isinstance(source, str) or not source.strip():
            raise ValueError("each pair needs a constraint source")
        members = pair["members"]
        if len(members) != 2 or len({m["net"] for m in members}) != 2:
            raise ValueError("exactly two distinct explicit nets required")
        skew_limit = finite_limit(pair["max_skew_mm"])
        via_limit = finite_limit(pair["max_transition_offset_mm"])
        row = {"members": members, "source": source, "limits": {
            "max_skew_mm": skew_limit, "max_transition_offset_mm": via_limit}}
        try:
            a,b = [measure(board,pcb,m["net"],m["start_ref"],str(m["start_pad"])) for m in members]
        except Unsupported as exc:
            row.update(status="UNVERIFIED", reason=str(exc))
        else:
            skew = abs(a["length_mm"] - b["length_mm"])
            same = a["layers"] == b["layers"]
            offsets = ([math.dist(x["xy_mm"],y["xy_mm"]) for x,y in
                        zip(a["transitions"],b["transitions"])] if same else None)
            checks = {"skew": skew <= skew_limit, "layer_sequence": same,
                      "transition_offset": offsets is not None and all(v <= via_limit for v in offsets)}
            row.update(status="PASS" if all(checks.values()) else "FAIL",
                       checks=checks, measurements=[a,b], skew_mm=skew,
                       transition_offsets_mm=offsets)
        rows.append(row)
    return {"pairs": rows, "scope": "straight-track endpoint graph metrics only",
            "not_checked": ["actual copper connectivity", "spacing/coupling", "reference planes",
                            "impedance/delay", "foreign copper", "manufacturing"],
            "release_allowed": False}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    try:
        import pcbnew
        before = {str(p): digest(p) for p in (args.board,args.config)}
        board = pcbnew.LoadBoard(str(args.board))
        report = review(board,pcbnew,json.loads(args.config.read_text(encoding="utf-8")))
        after = {str(p): digest(p) for p in (args.board,args.config)}
        report["source_sha256"] = before
        report["inputs_unchanged"] = before == after
        code = 2 if before != after or any(r["status"]=="UNVERIFIED" for r in report["pairs"]) else (
            1 if any(r["status"]=="FAIL" for r in report["pairs"]) else 0)
    except (ImportError, OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        report = {"error": str(exc), "status":"UNVERIFIED", "release_allowed":False}
        code = 2
    print(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
