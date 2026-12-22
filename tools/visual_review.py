"""Read-only PCB silkscreen and route visual preflight using KiCad native pcbnew.

Run with the Python interpreter that can import pcbnew. Results are review
candidates, not geometric clearance checks or manufacturing approval.
"""
import argparse
import json
import math
from collections import Counter
from pathlib import Path

MM = 1_000_000


def overlap(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(
        0, min(a[3], b[3]) - max(a[1], b[1])
    )


def overlapping_pairs(items):
    """Sweep same-layer AABBs. Never compare front to back."""
    for layer in sorted({v["layer"] for v in items}):
        active = []
        for v in sorted((v for v in items if v["layer"] == layer),
                        key=lambda v: v["box_mm"][0]):
            box = v["box_mm"]
            active = [a for a in active if a["box_mm"][2] > box[0]]
            for a in active:
                area = overlap(box, a["box_mm"])
                if area > 0:
                    yield a, v, area
            active.append(v)


def box_mm(box):
    return [round(v / MM, 5) for v in
            (box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom())]


def board_review(board, pcb, min_height=1.0, min_stroke=0.15):
    if not all(math.isfinite(x) and x > 0 for x in (min_height, min_stroke)):
        raise ValueError("review thresholds must be positive finite mm")
    silk = {pcb.F_SilkS: "F.Silkscreen", pcb.B_SilkS: "B.Silkscreen"}
    text_items, pads, footprints = [], [], []
    omitted_text_types = Counter()

    def collect(item, owner, is_reference=False):
        if item.GetLayer() not in silk:
            return
        # Text boxes include their border and need a separate exact check.
        if not isinstance(item, pcb.PCB_TEXT):
            if "TEXT" in type(item).__name__:
                omitted_text_types[type(item).__name__] += 1
            return
        if hasattr(item, "IsVisible") and not item.IsVisible():
            return
        label = item.GetShownText(True) if hasattr(item, "GetShownText") else item.GetText()
        if not label.strip():
            return
        size = item.GetTextSize()
        text_items.append({
            "layer": silk[item.GetLayer()], "owner": owner, "text": label,
            "reference": is_reference,
            "height_mm": round(size.y / MM, 5), "stroke_mm": round(item.GetTextThickness() / MM, 5),
            "angle_deg": round(item.GetTextAngleDegrees() % 360, 3),
            "mirrored": bool(item.IsMirrored()) if hasattr(item, "IsMirrored") else None,
            "box_mm": box_mm(item.GetBoundingBox()),
        })

    for f in board.GetFootprints():
        ref = f.GetReference()
        start = len(text_items)
        for field in f.GetFields():
            collect(field, ref, field.GetName() == "Reference")
        for drawing in f.GraphicalItems():
            collect(drawing, ref)
        footprints.append({
            "ref": ref, "layer": board.GetLayerName(f.GetLayer()),
            "angle_deg": round(f.GetOrientationDegrees() % 360, 3),
            "visible_silk_reference": any(v["reference"] for v in text_items[start:]),
        })
        for pad in f.Pads():
            if hasattr(pad, "IsOnLayer"):
                for mask, layer in [(pcb.F_Mask, "F.Silkscreen"), (pcb.B_Mask, "B.Silkscreen")]:
                    if pad.IsOnLayer(mask):
                        pads.append({"layer": layer, "owner": ref, "pad": str(pad.GetNumber()),
                                     "box_mm": box_mm(pad.GetBoundingBox())})
    for drawing in board.GetDrawings():
        collect(drawing, "(board)")
    text_hits = []
    for a, b, area in overlapping_pairs(text_items):
        text_hits.append({"a": a, "b": b, "overlap_mm2": round(area, 5)})
    pad_hits = []
    for a, b, area in overlapping_pairs(text_items + pads):
        if ("text" in a) == ("text" in b):
            continue
        t, p = (a, b) if "text" in a else (b, a)
        pad_hits.append({"text": t, "pad": p, "overlap_mm2": round(area, 5)})
    min_text = [v for v in text_items if
                v["height_mm"] < min_height or v["stroke_mm"] < min_stroke]
    ref_angles = Counter((v["layer"], v["angle_deg"]) for v in text_items if v["reference"])
    component_angles = Counter((f["layer"], f["angle_deg"]) for f in footprints)
    non_octilinear, tiny_segments, net_lengths = [], [], Counter()
    counts = Counter()
    for t in board.GetTracks():
        if isinstance(t, pcb.PCB_VIA):
            counts["via"] += 1
            continue
        if isinstance(t, pcb.PCB_ARC):
            counts["arc"] += 1
            continue
        if not isinstance(t, pcb.PCB_TRACK):
            counts["other"] += 1
            continue
        counts["straight"] += 1
        a, b = t.GetStart(), t.GetEnd()
        dx, dy = abs(a.x - b.x), abs(a.y - b.y)
        length = math.hypot(dx, dy) / MM
        net_lengths[t.GetNetname()] += length
        detail = {"net": t.GetNetname(), "layer": board.GetLayerName(t.GetLayer()),
                  "start_mm": [round(a.x / MM, 5), round(a.y / MM, 5)],
                  "end_mm": [round(b.x / MM, 5), round(b.y / MM, 5)],
                  "length_mm": round(length, 5)}
        if min(dx, dy) > 1000 and abs(dx - dy) > 1000:
            non_octilinear.append(detail)
        if length < 0.15:
            tiny_segments.append(detail)
    def hist(c):
        return [{"layer": a, "angle_deg": b, "count": n} for (a, b), n in sorted(c.items())]
    return {
        "release_allowed": False, "measurement": "native KiCad geometry, AABB candidates",
        "review_thresholds_mm": {"text_height": min_height, "stroke": min_stroke,
                                 "short_segment": 0.15, "direction_tolerance": 0.001},
        "coverage": {"visible_silk_text": len(text_items), "mask_pad_side_boxes": len(pads),
                     "footprints": len(footprints), "omitted_text_types": dict(omitted_text_types),
                     "text_status": "measured" if text_items else "no visible text; inspect exports"},
        "silk": {"small_text": min_text, "possible_text_overlaps": text_hits,
                 "possible_text_over_mask_pad": pad_hits,
                 "no_visible_silk_reference": [f["ref"] for f in footprints if not f["visible_silk_reference"]],
                 "reference_orientations_360": hist(ref_angles)},
        "components": {"orientation_distribution_360": hist(component_angles)},
        "routes": {"object_counts": dict(counts), "straight_length_mm_by_net": {k: round(v, 5) for k, v in sorted(net_lengths.items())},
                   "non_octilinear_straight_candidates": non_octilinear,
                   "short_straight_candidates": tiny_segments},
        "limitations": [
            "Bounding boxes may over-report rotated text/pads and omit actual mask expansion.",
            "Hidden refs can be intentional; reference orientation varies with placement and side.",
            "No exact silk polygon, shape, courtyard, clipping, 3D enclosure or SI assessment.",
            "Arcs, via lengths and layer transitions not included in straight length; off-angle and short traces may be intentional.",
            "Inspect front/back exported artwork and manufacturing DRC; thresholds are review targets, not fab DFM limits.",
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("board", type=Path)
    p.add_argument("--min-height", type=float, default=1.0)
    p.add_argument("--min-stroke", type=float, default=0.15)
    args = p.parse_args()
    try:
        import pcbnew
        if args.board.suffix != ".kicad_pcb":
            raise ValueError("expected .kicad_pcb")
        board = pcbnew.LoadBoard(str(args.board.resolve(strict=True)))
        report = board_review(board, pcbnew, args.min_height, args.min_stroke)
    except (ImportError, OSError, ValueError, RuntimeError) as err:
        print(json.dumps({"release_allowed": False, "status": "blocked", "error": str(err)}))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
