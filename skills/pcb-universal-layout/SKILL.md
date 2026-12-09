---
name: pcb-universal-layout
description: Universal PCB layout, routing, copper pour, silkscreen, and DFM methodology distilled from 25+ hardware engineering tutorials and OSHWHub production boards. Use whenever designing, reviewing, refactoring, or debugging any 2-layer or 4-layer PCB (MCU core boards, DC-DC/PD power supplies, ESP32/RF boards, USB/ETH/DDR high-speed boards, motor drivers, BMS, or mixed-signal analog boards) in KiCad, EasyEDA Pro, or tscircuit.
---

# Universal PCB Layout & Routing Methodology

Design every PCB by **topology, signal flow, return path, and manufacturability** rather than memorizing fixed board templates.

**Core Mindset — Plan Clearly, Never Be Trapped by Your Own Plan**:
- Your initial floorplan, IC rotation (`0°`/`90°`/`±45°`), and routing channel table are a **starting hypothesis**, not a prison.
- Whenever a local region forces ugly detours, dense via clusters, or a sliced GND plane, **step back and refactor the root cause** (rotate the IC, move a peripheral to another edge, swap compatible MCU/FPGA pins + back-annotate, or switch 2L → 4L) instead of patching local coordinates endlessly.

Before routing domain-specific circuits (switching power, RF antennas, high-speed differentials, BGA/DDR, high-current motor drives, precision analog, ESD protection), read [domain-rules.md](references/domain-rules.md) for the exact circuit-type rules and OSHWHub case studies.

## Standard 5-Stage Engineering Workflow

Follow this strict sequence for every new board—**never guess ambiguous specs or skip verification**:
0. **Stage 0: Grill & Clarify Requirements First (Never Guess!)**
   - Before selecting parts or drawing, briefly grill/confirm ambiguous hardware specs with the user:
     - **Motors & Actuators**: Plain 2-pin DC motors vs. **6-pin Hall-encoder motors (with A/B quadrature feedback + encoder power)** vs. servos/steppers?
     - **External Sensors & Modules**: Channel count, analog vs. digital output, `3.3V` vs. `5V` logic/supply, display (`I2C OLED` / `SPI TFT`), wireless module, battery (`2S/3S LiPo` vs. `USB 5V`)?
     - **Mechanical & Deliverables**: Target board dimensions, chassis mounting hole pitch, and whether a Blender 3D enclosure is needed?
1. **Stage 1: LCSC + Datasheet + External Module Verification**
   - **On-board ICs & Passives**: Verify official MPNs and LCSC C-codes (prefer JLCPCB Basic parts), output `bom_lcsc.csv`, and audit datasheets pin-by-pin (power pins, `5V`-tolerant `FT` ratings, **exact physical package & courtyard dimensions**).
   - **External Motors / Sensors / Modules**: Verify pinout order, supply voltage, and connector type (`XH2.54` / `PH2.0` / 2.54 mm header) directly from **Taobao / vendor product listings / module silkscreen photos** (e.g. 6-pin Hall-encoder motor `M+ / M- / VCC / GND / A / B`).
2. **Stage 2: Design Plan & Exact-Scale Concept Diagrams (SVG/PNG) — User Confirmation**
   - Draw `sch_layout_concept.svg/.png` (functional zones, signal flow, power rails).
   - Draw `pcb_layout_concept.svg/.png` **to true millimeter scale** matching actual board outline and real component footprints (never rough placeholder boxes), complete with **dimension callouts** (board W×H, mounting hole pitch, edge clearances, key IC/connector sizes).
   - **Wait for User Confirmation**: Present the **Design Plan + verified specs (BOM, pin mapping, external module pinouts, package dimensions) + concept PNGs** to the user, and **only proceed to Stage 3 (KiCad schematic & PCB) after the user confirms**.
3. **Stage 3: KiCad 10 Schematic & Low-Via PCB**
   - Generate clean, zero-overlap `.kicad_sch` (`0` ERC errors) and low-via `.kicad_pcb` (`0` DRC violations, `0` unconnected items), plus `fab/` Gerbers + Drill and 2D/3D renders.
4. **Stage 4: Blender 4.5 Enclosure (On Demand) & LaTeX Project Design Report (Final Deliverable)**
   - **Blender 4.5 Enclosure (On Demand)**: When an enclosure is requested, model `.blend` + `.stl` + Cycles renders aligned to exact KiCad PCB coordinates and cutouts.
   - **Course / Project Design Report (LaTeX preferred, `.docx` fallback)**: After all checks pass, write a structured design report (prefer `report.tex` + compiled `report.pdf`; if no LaTeX toolchain is installed locally, generate a clean formatted `report.docx`) covering system architecture, LCSC BOM selection, schematic/circuit analysis, PCB stackup & routing, ERC/DRC results, and embedded 2D/3D renders.

## Error-Driven Lesson Log (`references/lessons-learned.md`)

- **Do NOT read before starting a design** — keep initial context lean and clean.
- **Read ONLY when an error occurs**: whenever you hit a schematic ERC error, PCB DRC violation, QFN/BGA fanout deadlock, KiCad Python/CLI failure, copper pour starvation, or silkscreen collision, immediately read [lessons-learned.md](references/lessons-learned.md) first to check for a known root cause and 1-shot fix.
- **Write back after resolving a new error**: once you fix a non-trivial bug or tool quirk that is not yet recorded, append a concise entry (`Symptom → Root Cause → Exact Fix`) to [lessons-learned.md](references/lessons-learned.md) so future runs solve it immediately without repeating the trial-and-error loop.

---

## Step 0: Open-Source Schematic Craft (OSHWHub / ST Reference Standard)

Every schematic MUST be clean, readable, and free of visual clutter before PCB layout begins:
1. **Functional Zone Partitioning**: Group circuits into dashed colored bounding boxes (`Power & LDO`, `Clocks / Reset / Boot`, `MCU Core`, `Debug & UI`, `Expansion Connectors`) with bold section titles and concise engineering notes (e.g., decoupling placement, crystal load caps, boot mode).
2. **Zero Overlapping Text**:
   - Place `Reference` and `Value` cleanly to the side (`justify left` for vertical `R`/`C`) or cleanly above/below horizontal parts—never overlapping component bodies or wires.
   - **Hide `LCSC` / `MPN` properties on the schematic canvas** (`hide` effect) while keeping them in the schematic data and exporting them to `bom_lcsc.csv`.
   - **Hide `pin_names` and `pin_numbers` on all power symbols** (`power:GND`, `power:+3V3`, `power:+5V`, `power:PWR_FLAG`) so no vertical pin-name text clutters power arrows or ground triangles.
3. **Orthogonal Stepped Power Stubs & Clean ERC**:
   - Extend power pins (`VCC_3V3`, `VBUS_5V`, `GND`) with orthogonal stepped wires (`5.08–25.4 mm`) away from adjacent `global_label`s so power symbols always point strictly UP (`+3V3`/`+5V`) or DOWN (`GND`) with zero collisions.
   - Place `PWR_FLAG` on a dedicated clean ERC flag rail rather than jamming it onto connector pins.
   - Size the Title Block (`title`, `rev`, `comment 1`) so all text fits inside the sheet border, and verify `kicad-cli sch erc` reports **0 errors** + visually inspect the exported schematic PNG.

---

## Step 1: Stackup, Assembly Strategy & Mechanical Lock-In

1. **Choose Layer Count by Complexity (Not Habit)**:
   - **2-Layer (`F.Cu` / `B.Cu`)**: Low-speed MCU boards, simple sensors, basic DC-DC, 2-pin/4-pin headers. Keep `B.Cu` as intact as possible for GND return; use `F.Cu` for main routing.
   - **4-Layer (`Sig - GND - PWR/GND - Sig`)**: Mandatory when any of the following exists: 50Ω RF microstrip (ESP32/WiFi/BLE), high-speed USB/ETH/MIPI/SDIO/DDR impedance control, BGA (`<= 0.8 mm` pitch), dense mixed-signal, or high `di/dt` motor/power systems needing an unbroken L2 GND reference plane.
   - **Single-Side vs. Double-Side SMT Trade-off**: Default to **all SMD parts on `F.Cu`** to minimize SMT assembly cost and reflow complexity; only place secondary passives/connectors on `B.Cu` when enclosure geometry (e.g., front display + rear MCU/battery) strictly requires it.
2. **Place Locked Mechanical Parts First**:
   - Mounting holes, board edge connectors (`USB-C`, `FPC`, `RJ45`, terminal blocks), buttons, rotary encoders, displays, heatsinks (power MOSFETs near edges), and RF antennas go down first and get locked to enclosure/mechanical clearances.
   - For breadboard-compatible modules: keep `2.54 mm` header pitch and standard `15.24 mm` (600 mil) or `17.78 mm` (700 mil) row spacing whenever board area permits.
   - Use smooth rounded corners (`R >= 1.5–2.0 mm`) or clean mechanical cutouts (`Edge.Cuts`) rather than sharp 90° board corners.
3. **Define Design Rules Before Routing (JLCPCB / Standard 2L & 4L Baseline)**:
   - Min clearance: `>= 0.127 mm` (5 mil) for 0.5 mm pitch ICs (`>= 0.15–0.20 mm` elsewhere).
   - Track widths by role:
     - Signal / GPIO: `0.15–0.25 mm` (6–10 mil)
     - 3.3V / 5V local rail: `0.30–0.50 mm` (12–20 mil)
     - Main power bus / LDO / DC-DC input-output: `0.50–1.00 mm` (20–40 mil) or copper pour
     - High-current (> 3 A): polygon pour + solder mask opening (`F.Mask` window) or multi-layer parallel pours stitched with via arrays
   - Standard via: `0.50–0.60 mm` outer / `0.25–0.30 mm` drill (`>= 0.127 mm` annular ring).

---

## Step 2: Topology-Driven Placement (Minimize Flylines & Crossings)

1. **Hub-and-Spoke Partitioning**:
   - Place the main controller (`MCU`/`SoC`/`FPGA`) near the center or at the hub of its peripheral banks.
   - Inspect each IC edge/bank (`USB`, `SPI/I2C`, `ADC`, `OSC`, `POWER`) and place matching peripherals directly outside that edge.
   - Choose IC rotation (`0°`, `90°`, `±45°`) solely to **straighten the highest-density flyline bundles** and minimize crossings.
2. **Placement Priority Order (Strict)**:
   1. **Connectors & Mechanical**: USB, headers, switches, mounting holes, antenna keepout zone.
   2. **Critical Loops & Sensitive Analog**:
      - Switching power hot loops (`VIN` cap → `SW` IC/MOSFET → inductor → `PGND` cap)
      - Crystals (`8 MHz`, `32.768 kHz`) and load capacitors right next to `OSC_IN`/`OSC_OUT`
      - RF matching network & ESD/TVS diodes ("Protection First, Chip Second" — zero stub!)
   3. **Decoupling Capacitors**: **One `100 nF` per `VDD`/`VSS` pair**, placed within `1–3 mm` of the chip pins on the **same side** before routing any GPIO.
   4. **Pull-ups, LEDs, Test Points, Silkscreen Corridors**: Leave clear space beside pin headers and connectors for **per-pin silkscreen labels**.

---

## Step 3: Priority-Ordered Routing (Channel & Bus Thinking)

Never route "wherever space is left" and never drop vias impulsively. Route in 4 strict waves:

1. **Wave 1 — Critical Loops, Clocks & Differential Pairs**:
   - **Power Decoupling Rule**: Always route **Power Source → Decoupling Cap Pad → IC `VDD` Pin** (never branch to the IC before the cap).
   - **Crystals**: Short, symmetric traces on `F.Cu`, surrounded by a GND guard ring with stitching vias; **forbid any digital/power trace directly under the crystal on adjacent layers**.
   - **Differential Pairs (`D+/D-`, `TX/RX`, `CANH/L`)**: Keep tightly coupled, parallel, equal length, `45°` or curved corners, minimal layer transitions, continuous GND reference underneath.
2. **Wave 2 — Monotonic Bus Fanout**:
   - Treat parallel GPIO/data buses going to the same connector or memory IC as a **single ordered bundle**.
   - Assign parallel `x`/`y` routing channels monotonically so traces fan out cleanly on `F.Cu` without crossing.
   - Only swap layers when a physical pin order inversion actually exists—use a **single clean via pair** rather than weaving traces across the board.
3. **Wave 3 — Controlled Layer Transitions & Adaptive Workarounds**:
   - Low via count is a **result of clean topology**, not an arbitrary number target. Every signal via must have a clear reason (crossing an orthogonal bus or escaping a dense package).
   - **Never slice the GND plane in half**: do not run multiple long horizontal/vertical tracks across the middle of `B.Cu` (2L). Keep `B.Cu` jumps short and grouped so copper pour flows continuously around them.
   - **Break Deadlocks Elegantly (Engineer's Toolkit)**:
     1. **Placement-Aware Pin Swap (+ Back-Annotation)**: When a GPIO/data/header bundle twists excessively, reassign compatible MCU Alternate-Function (AF) pins or header order in schematic & PCB together rather than weaving 20 vias.
     2. **Pass Under Passive Pads**: Route a trapped signal neatly between the pads of a series resistor, ferrite bead, or decoupling cap when clearance permits.
     3. **`0 Ω` Jumper Bridge (Low-Current Only)**: On dense 2L boards, a well-labeled `0 Ω` (`0402` <= 1 A, `0603` <= 2 A) resistor can jump a single stubborn crossing without slicing `B.Cu` GND—and doubles as a current-measurement or config-strapping point.
     4. **Accompanying GND Return Via**: Whenever a high-speed or noisy signal MUST change reference layers, drop a GND stitching via right beside the signal via.
   - Never place vias directly inside SMD component pads unless using plugged/capped VIPPO process.
4. **Wave 4 — Power Trunk & Return Stitching**:
   - Connect power trunks with wide traces/pours; add GND stitching vias near decoupling cap GND pads, IC `VSS` pads, and board edges to tie `F.Cu` and `B.Cu` (or internal L2 GND) into a low-impedance plane.

---

## Step 4: Copper Pour, Teardrops & Silkscreen Craft

1. **Copper Pour (`GND`)**:
   - On 2-layer boards, pour `GND` on **both `F.Cu` and `B.Cu`** (unless a specific high-voltage creepage or RF antenna keepout forbids copper).
   - On 4-layer boards, keep **L2 solid `GND`** unbroken.
   - Use **Thermal Relief** spokes for THT/component pads (prevents cold solder joints); use **Direct Connect** for stitching vias.
   - **Eliminate all `isolated_copper` (dead copper)** and narrow copper slivers by adding stitching vias or adjusting keepout/clearance.
2. **Teardrops & Corners**:
   - Use `45°` miters or smooth arcs everywhere (zero `90°` or acute acid traps).
   - Enable **Teardrops** on fine-pitch pads (`0.5 mm` QFP/QFN), THT pads, and vias to prevent pad-traceneck fracture.
3. **Silkscreen ("Usable Without Reading the Schematic")**:
   - Label **every header/connector pin** individually (`3V3`, `GND`, `PA0`..`PB15`, `SCL`, `SDA`, `TX`, `RX`, `RST`).
   - Mark **Pin 1** (square pad + silkscreen dot/triangle), **diode/LED cathode bar**, **polarized cap `+`**, **connector orientation**, **`BOOT`/jumper state labels (`0`/`1`)**, and **board name + revision**.
   - Zero `silk_over_copper` and zero `silk_overlap`.

---

## Step 5: Mandatory Verification Gate

Never declare a board ready for fabrication until **all 4 gates pass**:
1. **Schematic ERC**: `0` errors (check power flags, no floating inputs, net label spelling).
2. **Full DRC (`--severity-all`)**:
   - `0` errors (`shorting_items`, `clearance`, `tracks_crossing`, `hole_clearance`, `starved_thermal`, `unconnected_items`).
   - `0` `isolated_copper` dead islands and `0` `silk_over_copper` warnings.
3. **Visual 2D & 3D Inspection**:
   - Verify decoupling cap order ("source → cap → pin"), crystal guard/keepout, unbroken GND return path, clear per-pin silkscreen, and balanced visual density.
4. **Manufacturing Package**: Export Gerbers (`F.Cu`, `B.Cu`, internal layers, `Mask`, `SilkS`, `Edge.Cuts`) + Excellon Drill + BOM/CPL and inspect Gerber layer alignment.
5. **Project Design Report (LaTeX / `.docx` fallback)**: Compile `report.tex` → `report.pdf` (or generate `report.docx` if no LaTeX environment is available) documenting system design, LCSC BOM, pin mapping, ERC/DRC verification results, and schematic/2D/3D PCB figures.
