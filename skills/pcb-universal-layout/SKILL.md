---
name: pcb-universal-layout
description: Design, revise, review, or debug schematics and PCBs in KiCad, EasyEDA Pro, or tscircuit.
---

# PCB design

The Chinese edition, `pcb-universal-layout-zh`, takes precedence if the two differ.

1. **Define the board.** Check power, interfaces, pin mapping, outline, mounting holes, and actual package sizes. For a new board, show functional zones and a dimensioned floorplan for approval. For revisions, work on a copy and capture a baseline. Review-only work leaves sources untouched.
2. **Schematic first.** Use native grouping frames or hierarchical sheets, then export and inspect each sheet. Verify parts, module pinouts, logic levels, and voltage ratings against source documents. Mark unknowns; resolve anything that changes wiring or packages before proceeding.
3. **Trial-route before minimizing signal vias.** Protect power, crystals, differential pairs and their returns; order ordinary bundles by pad sequence. Use the [placement trial process](references/layout-playbook.md). Gate on connectivity, DRC, parity and return integrity before comparing signal vias, length and bends. Protect essential return, current-sharing, thermal and escape vias.
4. **Verify and label the result.** Run ERC, refill copper, then run DRC with schematic parity. Check incomplete runs, unconnected items, warnings, exclusions, and ignored checks. Separately calculate worst-case input protection margins and check plug-in access and clearance on both sides. For fabrication, check Gerber, drill, BOM, and placement files. Report design-only, KiCad checks, fab DFM, and bench results separately.

In the full repo use `tools/project_review.py`. For standalone use, run `kicad-cli sch erc --severity-all` and `kicad-cli pcb drc --severity-all --schematic-parity`. With MCP, check `ok` and `parity_checked` before reading the counts.

## Guides by stage

- [Schematic](references/schematic.md) · sections, labels and sheet review
- [Placement](references/layout-playbook.md) · stackup, mechanical constraints and trials
- [Routing](references/routing.md) · critical nets, copper pours and silkscreen
- [Domain rules](references/domain-rules.md) · power, high-speed signals and RF
- [Troubleshooting](references/lessons-learned.md) · ERC, DRC and FieldLog-06

Record new findings in a project-local `lessons-pending.md` before adding approved lessons to the skill. Use `mcu-firmware`, `pcb-enclosure-blender`, or `hw-design-report` for those deliverables.
