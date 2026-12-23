# Inter-layer routing planner for ordinary signals (read-only)

`routing_plan.py` compares routing candidates, not production routes. Complete the power, critical clock, differential interface, electrical safety and stack-up design first. The tool cannot decide that these critical nets are suitable for ordinary routes. It neither writes nor deletes project files, and produces no Gerbers.

## Usage

Use the KiCad 10 Python interpreter (it must `import pcbnew`; on Linux this is usually the system Python, not a separate virtual environment). Prepare a PCB with a rectangular outline and completed placement, and a separate JSON constraints file. Select only ordinary signals without tracks, vias or copper fills. Confirm the actual net class, reference plane, width, clearance, via diameter, fabrication process and stack-up before entering constraints. The dimensions below are test values, not board design rules.

```json
{
  "grid_mm": 0.25,
  "states_per_order": 30000,
  "nets": [
    {
      "name": "/SIGNAL_A",
      "class": "ordinary_signal",
      "reference_review": "confirmed",
      "layers": ["F.Cu", "B.Cu"],
      "width_mm": 0.2,
      "clearance_mm": 0.2,
      "via_diameter_mm": 0.6,
      "max_vias": 2
    }
  ]
}
```

```bash
/usr/bin/python3 tools/routing_plan.py board.kicad_pcb routing.json > routing-candidates.json
/usr/bin/python3 -m unittest discover -s tests -p test_routing_plan.py -v
```

Each candidate's `paths` are ordered polylines of [x,y,layer name] in mm. Adjacent points sharing XY but on different layers denote a proposed through via. Multi-pad nets use a growing tree rather than independent pairwise routes. Compare the input, reverse and high-terminal-count-first orders (enumerate permutations for at most three nets). Rank by routed count, then cost, vias, bends and length. Reserve one gap using the larger declared clearance of both planned nets. Touching expanded boundaries are conservatively blocked. Only provisional paths can be ripped up and retried. At most 12 terminals per net, 8 explicitly selected nets, 100000 states per order and 250000 grid locations. A budget failure, off-grid terminal or absent path produces no partial path for that net.

## Acceptance boundary

- Only one closed rectangular outline without holes; irregular outlines, slots and edge cutouts stop. Footprint copper graphics, existing tracks/arcs, vias, pads and copper zones are conservative bounding-box obstructions, not exact copper geometry. Nets with existing copper are skipped rather than rerouted. Plane zone boxes may disallow all through-vias.
- Pad centers must land on the absolute coordinate grid. The model cannot evaluate fine-pitch escape, pad shape/neck-down, drill, impedance, BGA, length matching, differential coupling, power or RF loops. Do not apply ordinary through-via candidates to those critical nets.
- Reference planes and net-class limits are reviewed caller assertions, not independently verified by the tool. Evaluate space and electrical constraints, continuous return paths, reference changes, plane splits, via fabrication rules and mechanical constraints. Protect existing critical nets and return-path ground vias.
- Transfer candidate routes only into a **copy** (manually route in KiCad), refill zones, perform full-severity DRC and schematic parity, verify all connections, no new findings and fabrication feasibility, then check length, via count, return paths and electrical performance. Revert candidates that fail. `release_allowed` is always false; it cannot replace bench testing or fabrication. Exit 0 means all selected nets were planned in the model, 1 means some nets were skipped/unplanned, 2 means input/model unsupported; none is production release certification.


## Multi-factor search

The optional policy below works both standalone and in a placement trial. A* estimates remaining octile distance plus required transitions, relaxing large trees to their bounding rectangle. All retries share the order budget. On conflicts, record blocking owners, discard provisional routes, promote failed nets and discourage previous owners from reclaiming contested cells. Preserve the best attempt. Existing copper stays fixed.

```json
{"policy":{"bend":0.6,"via":12,"proximity":0.25,"congestion":3,"retries":2}}
```

Costs in grid pitches combine length, turn units (1/3/8 for 45°, 90° or sharper), vias and samples near obstacles or edges. History steers retries only. Weights range from 0 to 100 with via at least 1 and retries from 0 to 3. Retune after grid changes. near_steps does not certify crosstalk. Inspect attempts, states and unrouted. Use [dedicated escape planning](escape.md) for pairs and BGA.
