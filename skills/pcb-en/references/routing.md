# Routing and return paths

For each critical net list source, loads, edge rate or frequency, layers and references, impedance or timing budget, permitted transitions and governing source. Trace unknown nets to endpoints before assigning a class.

## Route in order

1. Prove escape and power access in dense regions first. Connect power loops, decoupling, clocks and constrained interfaces before parallel buses and ordinary signals. Resolve competing corridors in [placement](layout.md).
2. Derive pair targets, tolerances, spacing and skew from interface guidance. Locate asymmetry at pads, vias, connectors and inline components. Measure end to end across series parts. Remove avoidable asymmetry before tuning propagation delay. Avoid dense meanders for visual symmetry.
3. Order bus channels by endpoints. Try moving or rotating parts, changing breakout and rerouting a bundle before switching layers. Obtain authorization for pin swaps after checking electrical equivalence, startup state, firmware and external mapping. Jumpers require schematic, BOM and rating checks.
4. Inspect trunks, necks, plane openings, current sharing, thermal spokes and drop at the load. Choose direct or thermal connections for current, heat and assembly. Confirm via-in-pad, fill and cap processes with fabrication and assembly vendors.

## Trace the return

- Refill zones and overlay each critical segment with its actual reference layer. Look for slots, splits, antipad chains, islands and narrow bridges. Record layer, coordinates and screenshot or geometry evidence. A GND label alone proves no continuity.
- At each transition identify the reference on either side. For two planes on the same ground net locate a nearby bond and estimate the detour. For different nets consider rerouting first, then design the AC return using the power network and device guidance. Never short distinct references.
- Include cable and connector return pins. Mark segments with missing copper data unverified. Geometry alone cannot establish impedance, eye margin or measured performance.

## Via reduction and cleanup

Identify endpoints, branches, series elements, layers, via purposes and locks on a permitted ordinary bundle. Prefer short out-and-back layer excursions, fragmented bends and detours as candidates. Try direct or 45° paths on one layer while retaining escape, tuning and return structures. Check intermediate branches and pads before removing a via pair.

The repository's `tools/board_review.py --try-net` handles specified short two-pad single-layer chains only. It cannot reduce vias automatically. Manually exclude power, clock, differential, tuned and controlled-impedance nets. Use the editor or a topology-aware tool for layer changes.

## Finish

Check zone priority, islands, slivers, mask webs, thermal connections and antenna or isolation keepouts by net and layer. Check clearances again after teardrops or copper changes. Inspect orientation, polarity, pin 1, jumpers, test labels, version, bottom readability and obstruction after assembly.

[Compare](check.md) identical net scopes after every change. Reject new opens, shorts, violations, parity differences, timing overruns or worse return paths. Investigate new warnings. Preserve baseline issues and list uncovered regions.

## Bundle negotiation and bounded rollback

Separate power/return, source termination, differential pairs, synchronous buses and ordinary multi-terminal signals by topology. Lock or design special nets independently rather than sending every net into a generic router. Allocate bundle corridors and layers first, verify the adjoining reference and transition return, then route by critical-constraint priority.

For ordinary nets, compare bounded grid/tree searches in different net orders, reserving trace width, clearance, transition and via envelopes. Keep grid, region, rules and budget fixed; report coverage, unresolved endpoints, failure reason, vias, length and congestion. Distinguish exhaustion or model limits from actual rules; a timeout does not prove unroutability.

When a bundle blocks, identify competing nets, movable noncritical copper and placement changes. Roll back only explicitly authorized ordinary nets, preserve fixed critical copper and the baseline, try another order and recheck. Never automatically alter critical length matching, differential coupling, reference planes, power loops or via technology. Paths are candidates only; import on a copy and verify all unconnected items, schematic parity, refill and domain metrics. No new diagnostics is not fabrication approval.

## Verify critical nets segment by segment

- Measure conductor path length between named terminal pads, not total net length. Sum individual sections across series devices on different nets and report shunt branches separately. Inspect branches, dangling ends and alternate paths. When a protection topology requires passage through a particular pad, remove that node in the connectivity graph and test whether downstream remains reachable. A shunt TVS is not a series device; its required geometric passage depends on the protection topology.
- Route a differential pair together through a common corridor. For each section check same-layer coupling, actual copper-edge gap, local uncoupled length, matching transition spans/positions and foreign copper in the corridor, including ground vias. Coordinate breakout and transitions before delay tuning. Equal total length or via count does not prove matching.
- Overlay the full critical trace width and any board-specific margin on actual filled reference copper. Inspect intersections, voids and their positions; centerline sampling cannot prove coverage of unsampled regions. Check the real return at each transition.
- For power and thermal paths inspect end-to-end bottlenecks, spokes, via groups, terminals and connections at both ends of each parallel layer. Estimate using actual copper thickness, conditions and process; local broad copper does not establish full-path capacity. Count only thermal copper connected to the target land and effective thermal vias.
- Run exchange-format autorouting only on a separate copy. Check for empty DSN/SES results, missing nets, coordinate rounding and different keepout semantics. Fix exchange issues in the temporary copy; preserve original native constraints, locked anchors and net mappings. Run the complete [review](check.md) again.
