# Routing, copper pours and silkscreen

[Schematic](schematic.md) · [Placement](layout-playbook.md) · [Routing](routing.md)

> Defaults and rules of thumb. Adjust them when the project calls for it; just note why.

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
