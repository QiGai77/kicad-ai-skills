# Stackup and placement

[Schematic](schematic.md) · [Placement](layout-playbook.md) · [Routing](routing.md)

> Defaults and rules of thumb. Adjust them when the project calls for it; just note why.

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
