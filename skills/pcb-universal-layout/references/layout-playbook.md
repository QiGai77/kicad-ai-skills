# Schematic & PCB Playbook

> Defaults and rules of thumb. Adjust them when the project calls for it; just note why.

## Step 0: Native schematic sections and review

1. **Draw the sections on the sheet**. For an MCU board, place input and regulation on the left, MCU and decoupling in the middle, clock/reset/boot near their pins and debug and expansion headers on the right. Adapt the blocks or split sheets as needed. Reserve space for headings and connections before placing parts. Use unfilled graphics for frames. Keep electrical wires for connections. Check the names and scopes of labels at both ends of cross-block nets.
2. **Zero Overlapping Text**:
   - Place `Reference` and `Value` cleanly to the side (`justify left` for vertical `R`/`C`) or cleanly above/below horizontal parts—avoid overlapping component bodies or wires.
   - **Hide `LCSC` / `MPN` properties on the schematic canvas** (`hide` effect) while keeping them in the schematic data and exporting them to `bom_lcsc.csv`.
   - **Hide `pin_names` and `pin_numbers` on all power symbols** (`power:GND`, `power:+3V3`, `power:+5V`, `power:PWR_FLAG`) so no vertical pin-name text clutters power arrows or ground triangles.
3. **Orthogonal Stepped Power Stubs & Clean ERC**:
   - Extend power pins (`VCC_3V3`, `VBUS_5V`, `GND`) with orthogonal stepped wires (`5.08–25.4 mm`) away from adjacent `global_label`s so power symbols always point UP (`+3V3`/`+5V`) or DOWN (`GND`) with zero collisions.
   - Trace the real supply first. Add `PWR_FLAG` to a verified passive-fed power net only when it lacks a `power_out` driver. Skip rails already driven by an LDO output. For undriven signals, check wiring and pin types.
   - Fill the title block, run ERC and export the actual project with `kicad-cli sch export svg -o review/ board.kicad_sch`. Zoom into each page to check frame clearances, headings, wires and crowded labels.

**KiCad 10 section example**. Insert these two graphic objects directly inside `(kicad_sch …)`, outside `(lib_symbols …)`. Coordinates are in mm. Adjust the bounds and heading and generate a fresh UUID for every new object.

```scheme
(rectangle (start 20 20) (end 85 65)
  (stroke (width 0.3) (type dash) (color 65 114 143 1))
  (fill (type none))
  (uuid "c63679cd-fd88-402d-a773-54f2884d480a"))
(text "POWER / 3V3" (at 24 25 0)
  (effects (font (size 1.75 1.75) (bold yes)) (justify left))
  (uuid "0181b524-beb4-452e-a699-d0bbca213d4e"))
```

---

## Step 1: Stackup, Assembly Strategy & Mechanical Lock-In

1. **Choose Layer Count by Complexity (Not Habit)**:
   - **2-Layer (`F.Cu` / `B.Cu`)**: Low-speed MCU boards, simple sensors, basic DC-DC, 2-pin/4-pin headers. Keep `B.Cu` as intact as possible for GND return; use `F.Cu` for main routing.
   - **4-Layer (`Sig - GND - PWR/GND - Sig`)**: Recommended when any of the following exists: 50Ω RF microstrip (ESP32/WiFi/BLE), high-speed USB/ETH/MIPI/SDIO/DDR impedance control, BGA (`<= 0.8 mm` pitch), dense mixed-signal, or high `di/dt` motor/power systems needing an unbroken L2 GND reference plane.
   - **Single-Side vs. Double-Side SMT Trade-off**: Default to **all SMD parts on `F.Cu`** to minimize SMT assembly cost and reflow complexity; only place secondary passives/connectors on `B.Cu` when enclosure geometry (e.g., front display + rear MCU/battery) requires it.
2. **Place Locked Mechanical Parts First**:
   - Mounting holes, board edge connectors (`USB-C`, `FPC`, `RJ45`, terminal blocks), buttons, rotary encoders, displays, heatsinks (power MOSFETs near edges), and RF antennas go down first and get locked to enclosure/mechanical clearances.
   - For breadboard-compatible modules: keep `2.54 mm` header pitch and standard `15.24 mm` (600 mil) or `17.78 mm` (700 mil) row spacing when space permits.
   - Use smooth rounded corners (`R >= 1.5–2.0 mm`) or clean mechanical cutouts (`Edge.Cuts`) rather than sharp 90° board corners.
3. **Define Design Rules Before Routing (JLCPCB / Standard 2L & 4L Baseline)**:
   - Min clearance: `>= 0.127 mm` (5 mil) for 0.5 mm pitch ICs (`>= 0.15–0.20 mm` elsewhere).
   - Track widths by role:
     - Signal / GPIO: `0.15–0.25 mm` (6–10 mil)
     - 3.3V / 5V local rail: `0.30–0.50 mm` (12–20 mil)
     - Main power bus / LDO / DC-DC input-output: `0.50–1.00 mm` (20–40 mil) or copper pour
     - High-current (> 3 A): polygon pour + solder mask opening (`F.Mask` window) or multi-layer parallel pours stitched with via arrays
   - Example via with a `0.60 mm` pad and a `0.30 mm` drill gives a nominal `(0.60 − 0.30) / 2 = 0.15 mm` annular ring. Verify against fab and project rules.

---

## Step 2: Topology-Driven Placement (Minimize Flylines & Crossings)

1. **Hub-and-Spoke Partitioning**:
   - Place the main controller (`MCU`/`SoC`/`FPGA`) near the center or at the hub of its peripheral banks.
   - Inspect each IC edge/bank (`USB`, `SPI/I2C`, `ADC`, `OSC`, `POWER`) and place matching peripherals directly outside that edge.
   - Choose IC rotation (`0°`, `90°`, `±45°`) solely to **straighten the highest-density flyline bundles** and minimize crossings.
2. **Placement Priorities**:
   1. **Connectors & Mechanical**: USB, headers, switches, mounting holes, antenna keepout zone.
   2. **Critical Loops & Sensitive Analog**:
      - Buck hot loop (input capacitor → high-side switch → low-side switch or diode → input capacitor ground)
      - Crystals (`8 MHz`, `32.768 kHz`) and load capacitors right next to `OSC_IN`/`OSC_OUT`
      - RF matching network & ESD/TVS diodes ("Protection First, Chip Second" — zero stub!)
   3. **Decoupling Capacitors**: **One `100 nF` per `VDD`/`VSS` pair**, placed within `1–3 mm` of the chip pins on the **same side** before routing any GPIO.
   4. **Pull-ups, LEDs, Test Points, Silkscreen Corridors**: Leave clear space beside pin headers and connectors for **per-pin silkscreen labels**.

---

### Compare placements and remove routing jitter

1. Fix mechanical constraints, then compare relative MCU rotations of 0°, 90°, 180° and 270°. Reject collisions and broken critical loops before comparing span, crossings and escape room. Two-pad estimates omit planes, multipoint buses and return paths.
2. Prefer horizontal, vertical and 45° segments. Inspect short alternating bends, reversals, acute turns and repeated layer changes. Check adjacent channels before moving parts or rerouting bundles. Preserve escapes, intentional tuning and pair spacing.
3. Trial only eligible GPIO on a copy. Compare endpoints, width, length, bends and vias. The repository's `board_review.py` can try local shortcuts. Discard new shorts, clearances, opens, parity issues and other new findings. If all candidates fail, retain the trace and identify the obstruction.
4. Inspect both exported copper and silk views at the edit and check the reference plane. Report before/after metrics, baseline findings and networks outside coverage.

### Trial-route placement candidates and reduce signal vias

1. **Lock constraints first.** Fix outline, holes, connector orientation, keepouts, stackup, net classes, and approved pin mapping. Do a 1:1 fit/access check when needed. Group power parts by current loop, reserve fine-pitch escapes, and order lanes by physical pad sequence. Confirm pin reassignment separately and keep schematic, PCB and firmware in sync.
2. **Compare real trial routes.** On copies, compare the baseline with two feasible poses, positions or corridor plans where possible; explain mechanical limits if fewer fit. Flyline crossings, length and congestion are screening metrics only. Use identical netlists, rules, stackups, locked copper, net scope and trial budgets. Protect power, crystals, differential pairs, sensitive feedback and references before comparing ordinary bundles. If no legal corridor exists, fix placement or the corridor before raising the via penalty.
3. **Replace only avoidable signal transitions.** Start with an ordinary same-layer connection that hops down and back, or a zigzag. Try a short direct/45° same-layer route, then replan the bundle. Do not delete both vias blindly if a branch or pad connects between them. Added length must fit the net budget and leave neighboring corridors usable. Never relax width, spacing or annular ring to improve the score. Protect necessary return/stitching, current-sharing, thermal, and escape vias.
4. **Gate, then rank.** Refill copper and verify connectivity, native DRC, schematic parity, return continuity, timing and current capacity. Reject new opens, shorts, spacing violations, parity differences or other new findings; do not hide findings with exclusions. Rank candidates that meet the same gates by `signal vias → in-scope length → bends/segments`. State the scope of partial trials and any pre-existing defects; never report a partial check as a clean full board.
5. **Record comparable evidence.** Log trial scope, unconnected and new DRC findings, whether parity actually ran, signal/return-stitching/power-thermal/unclassified vias, length, bends and rejection reasons. Count each physical via once; flag unknowns and protect multifunction vias. Existing `--try-net` only tidies short, same-layer, via-free chains. For via removal, reroute on a copy with an editor or capable router, then verify readback. Without a trial route, report a topology estimate only.

## Step 3: Priority-Ordered Routing (Channel & Bus Thinking)

Use the following routing order as a starting point. Revisit placement if channels become congested.

1. **Wave 1 — Critical Loops, Clocks & Differential Pairs**:
   - **Power Decoupling Rule**: Always route **Power Source → Decoupling Cap Pad → IC `VDD` Pin** (avoid branch to the IC before the cap).
   - **Crystals**: Short, symmetric traces on `F.Cu`, surrounded by a GND guard ring with stitching vias; **forbid any digital/power trace directly under the crystal on adjacent layers**.
   - **Differential Pairs (`D+/D-`, `TX+/TX-`, `RX+/RX-`, `CANH/CANL`)**: Keep tightly coupled, parallel, equal length, `45°` or curved corners, minimal layer transitions, continuous GND reference underneath.
2. **Wave 2 — Monotonic Bus Fanout**:
   - Treat parallel GPIO/data buses going to the same connector or memory IC as a **single ordered bundle**.
   - Assign parallel `x`/`y` routing channels monotonically so traces fan out cleanly on `F.Cu` without crossing.
   - Only swap layers when a physical pin order inversion actually exists—use a **single clean via pair** rather than weaving traces across the board.
3. **Wave 3 — Controlled Layer Transitions & Adaptive Workarounds**:
   - Low via count is a **result of clean topology**, not an arbitrary number target. Every signal via should have a clear reason (crossing an orthogonal bus or escaping a dense package).
   - **Keep the GND plane continuous**: do not run multiple long horizontal/vertical tracks across the middle of `B.Cu` (2L). Keep `B.Cu` jumps short and grouped so copper pour flows continuously around them.
   - **Break Deadlocks Elegantly (Engineer's Toolkit)**:
     1. **Placement-Aware Pin Swap (+ Back-Annotation)**: When a GPIO/data/header bundle twists excessively, reassign compatible MCU Alternate-Function (AF) pins or header order in schematic & PCB together rather than weaving 20 vias.
     2. **Pass Under Passive Pads**: Route a trapped signal neatly between the pads of a series resistor, ferrite bead, or decoupling cap when clearance permits.
     3. **`0 Ω` Jumper Bridge (Low-Current Only)**: On dense 2L boards, a well-labeled `0 Ω` (check the selected part’s current rating, maximum resistance and derating) resistor can jump a single stubborn crossing without slicing `B.Cu` GND—and doubles as a current-measurement or config-strapping point.
     4. **Accompanying GND Return Via**: When a high-speed or noisy signal changes between GND reference planes, drop a GND stitching via right beside the signal via.
   - Avoid placing vias directly inside SMD component pads unless using plugged/capped VIPPO process.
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
   - Enable **Teardrops** on fine-pitch pads (`0.5 mm` QFP/QFN), THT pads, and vias to prevent pad-to-trace neck fracture.
3. **Silkscreen ("Usable Without Reading the Schematic")**:
   - Label **every header/connector pin** individually (`3V3`, `GND`, `PA0`..`PB15`, `SCL`, `SDA`, `TX`, `RX`, `RST`).
   - Mark **Pin 1** (square pad + silkscreen dot/triangle), **diode/LED cathode bar**, **polarized cap `+`**, **connector orientation**, **`BOOT`/jumper state labels (`0`/`1`)**, and **board name + revision**.
   - Zero `silk_over_copper` and zero `silk_overlap`.
