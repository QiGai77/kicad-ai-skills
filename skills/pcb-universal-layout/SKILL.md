---
name: pcb-universal-layout
description: >-
  KiCad schematic and 2/4-layer PCB design method (English). Use when designing, reviewing, reworking, or debugging a PCB in KiCad, EasyEDA Pro, or tscircuit:
  MCU core boards, DC-DC/PD power, ESP32/RF, USB/Ethernet/DDR high-speed boards, motor drivers, BMS, mixed-signal analog. For MCU firmware see mcu-firmware; for enclosures see pcb-enclosure-blender; for a write-up see hw-design-report.
---

# PCB Design Method

> The Chinese version (`pcb-universal-layout-zh`) is the primary text. This file mirrors it; if they disagree, follow the Chinese one.

This skill gives you **ways of thinking and rules of thumb**, not a template. Every board has its own constraints, budget and tools, so the numbers and the order below are defaults for when you have no better reason. If you can say why another approach fits better, take it and note the reason in the design log.

## How to think

- Start from **topology, signal flow, return paths and manufacturability**, then worry about coordinates.
- Your first floorplan, IC orientation and routing channels are a **first guess**. When a region starts needing detours, via clusters, or a sliced ground plane, step back and change the root cause: rotate the IC, move a peripheral to another edge, swap compatible pins and back-annotate, or go from 2 to 4 layers. Don't nudge local coordinates forever.
- A tidy, compact, low-via board is usually the **result** of a good floorplan, not something to force.

## Choose the entry point

- **New board**. Establish interfaces, dimensions, supply and pin map. Show a scaled floorplan for approval. Finish and preview the schematic before PCB work. Stop there for schematic-only requests.
- **Edit or review**. Work on a copy. Record versions, baseline ERC, refilled DRC, parity and open connections. Preserve unrelated placement and routing. Keep reviews read-only.
- **Incomplete evidence**. Separate verified facts, inferences and unknowns. Use local libraries and data sheets offline. Flag missing part numbers, stock or module pinouts. Pause if an unknown changes wiring or footprint selection.
- **Tools**. In the complete repo use `tools/project_review.py` per README. Standalone installations can use the CLI commands below. Explicitly report checks that were unavailable or outside tool coverage.

## Rough flow

This order saves the most rework, but merge or skip steps to fit the job (tweaking one part on a known reference board doesn't need a full interview).

1. **Clarify requirements**: ask the user about anything easy to confuse instead of guessing. Common traps:
   - Plain 2-wire DC motor, 6-wire Hall-encoder motor (`M+ / M- / VCC / GND / A / B`), servo or stepper?
   - Sensor channel count, digital or analog, 3.3 V or 5 V; I2C OLED or SPI TFT; 2S/3S LiPo or USB-C 5 V?
   - Fixed board size or mounting-hole pitch? Enclosure or report needed?
2. **Verify parts and external modules**:
   - On-board ICs and passives: confirm MPNs and LCSC C-codes (JLCPCB Basic parts are cheaper), build `bom_lcsc.csv`, check pinout, 5 V tolerance (`FT`) and real package size against the datasheet.
   - External motors/sensors/modules: confirm wire order, supply voltage and connector (`XH2.54` / `PH2.0` / 2.54 mm header) from the Taobao listing, vendor docs or a photo of the module's silkscreen.
3. **Propose and show the user**:
   - Sketch the schematic zones (blocks, signal flow, power rails) and a PCB floorplan, ideally to true mm scale with board size, hole pitch, key connectors and part outlines, so the user can see at a glance whether it fits.
   - Share the plan, verified data (BOM, pin map, module pinouts, package sizes) and sketches, and **wait for the user's go-ahead before drawing in KiCad**. This is the one step most worth pausing on.
4. **Carry the functional blocks into the native schematic before PCB layout**. For a new design, draw editable frames and headings in `.kicad_sch` for the agreed blocks (e.g. power, MCU, clocks and reset, debug, expansion). Keep existing divisions or hierarchical sheets and preserve unrelated layout on local edits. Export each page and review component grouping, cross-block net names and annotations. See [layout-playbook.md](references/layout-playbook.md) for a working KiCad example. Before switching power, RF, high-speed pairs, BGA/DDR, high current, precision analog or ESD work, check the relevant section of [domain-rules.md](references/domain-rules.md).
5. **Pre-fab checks** (next section).
6. **Optional next steps**: firmware via `mcu-firmware`, enclosure via `pcb-enclosure-blender`, course/project report via `hw-design-report`.

## Pre-fab checks

Report checks actually run, results and gaps for the requested deliverables. A schematic-only job needs no PCB or fabrication files.

1. Run `kicad-cli sch erc --severity-all` on the root schematic and resolve errors. Review each exported PDF or SVG page for collisions between frames, titles, references, values and wires.
2. Refill zones and run `kicad-cli pcb drc --severity-all --schematic-parity`. Verify that parity ran. Resolve errors, unconnected items and schematic/PCB differences. Review warnings and exclusions and justify any retained.
3. Inspect both sides and 3D views for decoupling loops, the crystal area, return paths, connector orientation and legible silkscreen. Identify missing models.
4. For fabrication output, check Gerber and drill alignment and reconcile the BOM with placement data.
5. **Check electrical margins and assembly clearance separately.** For external power, check worst-case normal input, UVLO/OVP, downstream voltage ratings and surge limits. For plug-in parts, check both board sides and access to buttons and connectors. See the [FieldLog-06 review](references/lessons-learned.md#5-fieldlog-06-power-margin-assembly-interference-and-release-status). Report design, KiCad, fab DFM, and bench validation as separate stages.

With `kicad-quality`, use `quality_run_erc` / `quality_run_drc`. Check `ok` and DRC's `parity_checked` before interpreting counts. Explain failed or skipped checks. Review visuals even when `clean=true`.

## Lessons log (`references/lessons-learned.md`)

- No need to read it at the start; keep context lean.
- When you hit an ERC/DRC error, a QFN/BGA fan-out dead end, a KiCad Python/CLI failure, copper islands or silkscreen collisions, check it first: many issues have a known cause and fix.
- After solving something not yet recorded, write `Symptom → Cause → Fix` to `lessons-pending.md` in the **project folder**, not into the installed skill. The user merges it into `lessons-learned.md` once they trust it.
