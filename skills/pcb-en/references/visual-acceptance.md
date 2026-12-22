# Visual acceptance of schematics and PCB artwork

Visual quality does not replace electrical checks. Prioritize correctness, readability, assembly, and reviewability; consistent styling never overrides power loops, return paths, thermal/mechanical requirements, or controlled signal constraints.

## Set explicit targets

| Object | Suggested starting target | Evidence |
| --- | --- | --- |
| Schematic blocks | Organize by function and power flow; consistent heading hierarchy, legible power and ground | Actual full-sheet PDF and cropped/zoomed detail |
| Net labels, pins, refs | No important text obscured by labels, wires or symbols; labels electrically attached | PDF candidates, manual inspection and exported XML netlist |
| Sheet density | Enough whitespace between functions; retain completeness | PDF density grid for finding crowded regions, not an absolute pass threshold |
| PCB silk | Start at 1.0 mm height and 0.15 mm stroke; adjust to the process; identify polarity, pin 1, interfaces and test points | Actual front/back manufacturing artwork and assembly review |
| Part orientations | Prefer readable and consistent directions for like parts when feasible; respect routing, assembly, thermal and mechanical needs | Distribution, assembly views, justified exceptions |
| Traces | Ordinary digital traces often use straight and 45° sections; check unnecessary bends, tiny segments, and serpentines | Net/coordinate evidence; apply separate signal rules for length matching, differential, impedance and RF |

## Measured checks

```bash
python tools/sheet_review.py ./board.kicad_sch ./sheet-review --min-font-pt 4
python tools/visual_review.py ./board.kicad_pcb --min-height 1.0 --min-stroke 0.15
```

The sheet report includes word overlap and requested frame candidates, PDF font size below 4 pt, text within 3 mm of the edge, apparent out-of-page text, and crowded areas of a 12×8 grid. The PDF font-size threshold is a review prompt, not the schematic source font height or printing requirement. Border/title-block text and small pin numbers may be intentional. Missing extractable text indicates limited coverage, not a passing sheet.

The PCB report measures visible native text by side, size, approximate same-side text AABB/pad mask AABB conflicts, missing visible silk refs, part and reference orientation distributions, non-orthogonal/non-45° straight segments and segments shorter than 0.15 mm. Preserve full 360° orientation; opposite text directions are not equivalent. Thresholds are review targets, not manufacturing limits. Rotated or irregular bounding boxes can over-report; mask expansion, clipping, silk under components, silk shapes, enclosures, creepage, copper and return paths need additional DRC/artwork/manual review. Arcs and vias are not counted as straight trace lengths. No visible silk means no silk quality conclusion.

## Acceptance and re-review

1. Retain original exported PDFs, real front/back PCB silk and copper images, and useful 100% crops and actual CAD-derived assembly views. Never present a concept render as a production artifact.
2. Identify each candidate by page or layer/ref/net/coordinates, then classify as corrected, justified exception, unresolved/blocking, or not covered. Rerun netlist parity, ERC, DRC and relevant functional constraints after edits. Do not change connectivity or sacrifice the return path only for appearance.
3. Request independent review of uncertain cases. Missing images, unextractable text or absent 3D models are incomplete evidence; candidate counts do not map directly to a 95-point rating and never authorize manufacturing release.
