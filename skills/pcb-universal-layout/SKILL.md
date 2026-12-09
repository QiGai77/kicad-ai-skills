---
name: pcb-universal-layout
description: KiCad schematic and 2/4-layer PCB design method (English). Use when designing, reviewing, reworking, or debugging a PCB in KiCad, EasyEDA Pro, or tscircuit: MCU core boards, DC-DC/PD power, ESP32/RF, USB/Ethernet/DDR high-speed boards, motor drivers, BMS, mixed-signal analog. For MCU firmware see mcu-firmware; for enclosures see pcb-enclosure-blender; for a write-up see hw-design-report.
---

# PCB Design Method

> The Chinese version (`pcb-universal-layout-zh`) is the primary text. This file mirrors it; if they disagree, follow the Chinese one.

This skill gives you **ways of thinking and rules of thumb**, not a template. Every board has its own constraints, budget and tools, so the numbers and the order below are defaults for when you have no better reason. If you can say why another approach fits better, take it and note the reason in the design log.

## How to think

- Start from **topology, signal flow, return paths and manufacturability**, then worry about coordinates.
- Your first floorplan, IC orientation and routing channels are a **first guess**. When a region starts needing detours, via clusters, or a sliced ground plane, step back and change the root cause: rotate the IC, move a peripheral to another edge, swap compatible pins and back-annotate, or go from 2 to 4 layers. Don't nudge local coordinates forever.
- A tidy, compact, low-via board is usually the **result** of a good floorplan, not something to force.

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
4. **Draw schematic and PCB**: see [layout-playbook.md](references/layout-playbook.md). Before special circuits (switching power, RF, high-speed pairs, BGA/DDR, high current, precision analog, ESD), skim the matching section of [domain-rules.md](references/domain-rules.md).
5. **Pre-fab checks** (next section).
6. **Optional next steps**: firmware via `mcu-firmware`, enclosure via `pcb-enclosure-blender`, course/project report via `hw-design-report`.

## Pre-fab checks

Get these clean before calling the board ready to order, since a tool can judge them objectively:

1. `kicad-cli sch erc` reports no errors.
2. `kicad-cli pcb drc --severity-all` reports no errors and no unconnected items; clear `isolated_copper` and `silk_over_copper` where you can, and explain any you keep.
3. Look at the 2D/3D renders yourself: decoupling goes source → cap → pin, the crystal area is clean, ground return isn't cut, silkscreen is readable.
4. Export Gerbers + drill + BOM/CPL and check layer alignment.

With the `kicad-quality` MCP configured, `quality_run_erc` / `quality_run_drc` return structured results.

## Lessons log (`references/lessons-learned.md`)

- No need to read it at the start; keep context lean.
- When you hit an ERC/DRC error, a QFN/BGA fan-out dead end, a KiCad Python/CLI failure, copper islands or silkscreen collisions, check it first: many issues have a known cause and fix.
- After solving something not yet recorded, write `Symptom → Cause → Fix` to `lessons-pending.md` in the **project folder**, not into the installed skill. The user merges it into `lessons-learned.md` once they trust it.
