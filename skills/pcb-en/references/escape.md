# Coupled corridors and BGA breakout

Use [critical paths](critical-paths.md) to map mating view, balls, polarity, protection, series devices, termination, receiver, layer stack and returns. Source width, gap, drill, clearance and delay limits from the actual design. The numbers below are synthetic fixtures. Never adopt them as interface defaults.

1. Map reference cuts, forbidden crossings, transitions and stitching space. Project extra exclusions into reference_voids_mm as absolute [left,top,right,bottom] rectangles in mm on all layers. Confirm references before declaring confirmed. The tool checks the declaration only.
2. Reserve clocks, pairs, power, ground, decoupling and return corridors first. Allocate sectors by destination. Subtract annuli, side clearances and gaps from available channels. Probe inner rows and scarce exits early. Keep previously routed copper in the working copy between batches.
3. Never escape paired balls independently. Use transition for coordinated vias, then check antipads and reference stitching. Review stubs and return continuity. Use pair for aligned same-layer launches. Allocate DDR byte lanes with their strobes and verify package delay, topology and timing before tuning.
4. In standalone installs perform the checks on KiCad copies. With the repository use KiCad 10 Python with pcbnew and one configuration at a time. Both modes require a rectangular board, unrouted two-terminal nets and explicit SMD launches.

```bash
python tools/escape_plan.py board.kicad_pcb constraints.json > proposal.json
```

```json
{
  "mode":"pair", "source":"fixture only", "reference_review":"confirmed",
  "layer":"F.Cu", "pads":["P1.1","P2.1","N1.1","N2.1"],
  "width_mm":0.2, "clearance_mm":0.2, "max_gap_mm":0.8,
  "grid_mm":0.25, "reference_voids_mm":[], "states":20000
}
```

```json
{
  "mode":"bga", "source":"fixture only", "reference_review":"confirmed",
  "layer":"F.Cu", "exit_layer":"B.Cu", "pads":["U1.D4","U1.D5","U1.D6"],
  "width_mm":0.2, "clearance_mm":0.2, "pitch_mm":1,
  "via_mm":0.6, "drill_mm":0.3, "states":20000
}
```

- pair takes P start, P end, N start, N end with matching axis-aligned offsets. Synchronized A* advances monotonically, straight at both ends, allowing 45° detours. Translated centerlines have equal lengths. Diagonals require pitch divided by √2 to cover width plus clearance. clearance_mm applies to the minimum pair gap and external obstacles. max_gap_mm bounds corresponding edge gaps. Check launches, coupling, impedance and delay separately.
- bga handles up to 32 single-ended balls on one orthogonal array. It enumerates diagonal dogbones, through vias and straight exits on another layer. Search prioritizes scarce exits, preserves neighboring options and backtracks. Paths stop one pitch beyond the array. Finish routing and add returns separately. Zone boxes can block every via. Preserve real obstacles. Via-in-pad, microvias and arbitrary array rotation require separate methods.
- states bounds queue expansions or fanout choices from 1 to 100000. Exit 2 means unverified, including budget or model limits. Exit 0 gives a local proposal only. Rebuild in a copy, refill, review all layers, run native DRC, check opens and schematic parity. Verify [constraints](constraints.md) including returns, length, delay, plating, annuli and fabrication. Recheck all proposals jointly before combining them.

## Layer transitions and full arrays

transition searches a declared sequence with one or two synchronized through-via transitions. A common existing reference through via must be within range of both signal vias. The search reserves straight launches, barrel spacing and a minimum interval before the next transition. The layers list aligns with both paths. Repeated adjacent coordinates indicate a transition. After refill check the actual copper components and any transfer capacitor needed when references change. Zone boxes can block all proposals. Preserve real planes. Fixture only:

```json
{
  "mode":"transition", "source":"six-layer test geometry only",
  "reference_review":"confirmed", "stitch_net":"GND", "stitch_radius_mm":2,
  "pads":["P1.1","P2.1","N1.1","N2.1"], "layer":"F.Cu",
  "route_layers":["F.Cu","In2.Cu","F.Cu"], "via_mm":0.6, "drill_mm":0.3,
  "width_mm":0.2, "clearance_mm":0.2, "max_gap_mm":0.8,
  "grid_mm":0.25, "states":20000
}
```

For array use the bga configuration with mode array, all ball keys and exit_layers instead of exit_layer. Supports complete orthogonal grids of round pads with a distinct single-ended two-terminal signal per site. Reserve at least half the shorter dimension rounded up in signal layers, excluding supply and reference planes. Search row/column directions and four diagonal dogbones, allocating lanes by depth. Verify ball → via → elbow → exit. Receivers remain open. For mixed packages inventory existing escapes with packages in highspeed_review.py. Handle power, ground, pairs and unused sites separately.

## Refill and handoff

Use highspeed_review.py to retain a copy, source hashes, ERC/DRC, pin assertions and filled copper projections. Declare reference layer and net per signal layer. Locate each uncovered interval and distinguish antipads, cutouts and edges. Review nearby stitching after transitions and correct the reference mapping before changing routing. Copper under a centerline cannot certify impedance or inductance. Preserve open items, exclusions, missing functions and unresolved evidence.
