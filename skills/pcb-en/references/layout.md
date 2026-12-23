# Stackup and placement

Reserve space for critical loops, routing and assembly access. Start with [project constraints](plan.md) and the relevant [domain rules](rules.md).

## Derive placement from the interfaces

Start with a reviewable floorplan showing datum, sides, fixed items, critical coordinates, escape directions, reserved shapes and the consequences of unknown dimensions. Iterate on copies.

1. **Freeze pin meaning and functions.** From the mating view verify pin 1, row order, mirroring, direction, power domains, polarity and protection. Map each requirement through symbol pin and physical pad to the intended net. Account for reset, boot, clocks, supply, bypass and protection parts. Reserve space for unresolved interfaces. Connectivity alone misses consistent pin swaps.
2. **Allocate the hardest corridors first.** Anchor fixed items. Sketch bundles from actual pad exits to destinations. Separate common ground from ordinary ratsnest analysis and restore its local return role. Prioritize single-exit groups, expensive transitions and narrow gaps. Measure each bottleneck after excluding pads, annuli, antipads and keepouts. A straight single-layer bundle needs at least the sum of widths, adjacent gaps and both edge margins. Budget bends, transitions and stitching separately.
3. **Move local loops together.** Group converters with input capacitors, drivers with bootstrap parts and transceivers with protection arrays. Vary neighboring positions together while holding the perimeter fixed. Try translation along the channel, rotation or exchange of functional blocks within mechanical and pin constraints. Preserve the approved pinout and mounting side.
4. **Probe the likely failure first.** Draw actual copper across the narrowest neck, then escape both ends of critical bundles with returns. Change one causal group per iteration. Retain baseline, scope, budget, failure location and residual risks. If improvements stall, expand to adjacent blocks, then identify any necessary mechanical or process change.

| Symptom | Placement response | Remeasure |
| --- | --- | --- |
| USB, HDMI or Ethernet pairs separate immediately | Align connector, protection and transceiver pad order. Reserve paired transitions and nearby reference stitching | Uncoupled runs at both ends, worst mismatch, layer sequence, via pairs, stubs and reference voids |
| Short component distance but long converter or gate path | Face supply and return pads toward matching pins. Give bootstrap, driver return and switch copper separate exits | Narrowest neck, outbound and return segments, transitions, sense tap and noise isolation |
| Wide feed but constricted return | Move neighbors out of the return. Expand copper and via-array space at both ends of connectors and shunts | Check both directions and justify parallel sharing. Missing copper, plating or thermal conditions leave capacity unverified |
| Crossings or router timeout | Check grid, rules and budget, then rotate the controller or move a blocker and retry bundles | Same net list, hotspots, signal vias, detour and failure cause. Exhausting a budget does not prove infeasibility |

With the repository use `tools/placement_search.py` on unrouted groups. Standalone installations can compare copies in KiCad. Derive limits for pad spans, minimum noise separation, loop perimeter and paired direct-distance difference from the project. Keep every hard limit independent. Follow [critical paths](critical-paths.md) on actual copper and references after screening. Exclude power, paired and RF networks from ordinary planning.

## Usable area

1. Set the outline, cutouts, holes, keepouts, connector overhang and height limits from mechanical drawings. Verify closed contours without duplicates, intersections or gaps. Check bottom orientation with an asymmetric feature.
2. Place and lock confirmed interfaces, hardware, controls and displays. Check swept volumes for plugs, tools, actuators, clips, solder tails and assembly. Record minimum gap and position. Use conservative envelopes from drawings for missing models and label assumptions.
3. Choose layers for edge rates, density, return paths, cooling and cost. On two layers reserve return corridors before routing the back. On four or more name the adjacent reference for each signal layer. Check bottom traces over split power planes. On six or more also review transitions, via spans and lamination with the fabricator.
4. Set global fabrication limits for the actual order. Scope local requirements to net classes or custom rules. Distinguish preferred widths from enforced minima. Test scope with one compliant and one violating sample in a disposable copy. See [Troubleshooting](fixes.md).

| Order | Place | Inspect |
| --- | --- | --- |
| Supply and protection | Draw current paths for each state. Group capacitors and switches around high-change loops | Outgoing and return paths, switch-node coupling and cooling |
| Processor and memory | Face the most constrained interface and reserve escape space | Pair breakout, antipads on inner planes and room for bypass parts |
| Clocks, bypass and analog | Follow specific device guidance. Compare complete pin-to-capacitor-to-return paths on either face | Loop size, aggressors, references and sense points |
| Other parts | Order pulls, LEDs, probes and markings by channel | Assembly sides, rework, probe access and visibility |

## Compare candidates

Keep the baseline. Try a meaningful change in orientation, position or routing channel and a second alternative where feasible. Fix outline, pinout, stackup, rules, locked copper, net scope and routing effort. Explain when mechanics leave only one option.

1. Reject interference, degraded loops and blocked escape options first. Two-pad airwire length and crossings only screen candidates. Verify assembly orientation and locks before physically rotating a component.
2. Trial-route identical critical paths and ordinary bundles on copies. Record coverage, opens, transitions, detours, return risks and new diagnostics. Without routing, label results as estimates.
3. Apply [routing checks](routing.md) and [same-revision review](check.md) before ranking by user preference. For via reduction compare replaceable signal vias, length and bends within the same scope. Separate return, power, thermal and unknown vias. Count a multipurpose hole once and list its functions.

| Example | Matched comparison | Decision |
| --- | --- | --- |
| A | 8 signal vias, continuous reference | Keep baseline |
| B | 6 vias, a transition crosses a split | Reject and locate the split |
| C | 7 vias, other checks equivalent | Select C if reducing vias is the priority |

These figures illustrate a choice. Local routing cannot establish whole-board completion.

## Placement optimization: resolve local connectivity before the whole board

- For each key footprint state whether it is fixed, movable, rotatable or may not change sides, and why. Exclude locked connectors from rotation optimization; preserve probe access. Use connectivity to choose adjacent functional blocks before coordinates.
- Build a multi-terminal tree lower-bound proxy; distinguish controller escape, buses, star power and serial chains. Do not reduce every network to a point-to-point path. Review high-speed, power and analog feedback under domain-specific constraints rather than a generic signal estimate.
- Compare **target-relevant net coverage, MST span, strict crossing count, corridor hotspots and courtyard envelopes** over the same candidate set and net names. No relevant networks or invariant metrics means no discriminating evidence: do not rank. Missing geometry or special nets not examined are not passes.
- For dense packages allocate escape lanes and layer transitions first; reserve space for power, ground and decoupling, then route bundles toward interfaces. When crossings concentrate, try neighboring orientation, legally swappable pins (check function and firmware), or lane assignment before adding vias. Avoid overlap between sensitive analog and switching/high-current areas.
- Draw bounded alternatives recording coordinates, angle, side, fixed anchors, key bundles and reserved transitions/return vias. A conceptual trial is geometry, not copper connectivity. Route actual alternative copies under identical rules and compare after copper refill, DRC and schematic parity.
- Courtyard AABBs are broad phase only: angled shapes, slots, irregular outlines, through-hole interference, enclosure heights and mating motion need real geometry or dimension drawings. One surviving candidate means one remained after prefiltering, not that it is globally optimal.

## Resolve local loops during placement

- Compare actual pad edges and breakout directions, not package-center distance. Allocate local capacitors by supply domain and pin/ball, checking coverage, repeated assignments and the complete supply-pin–capacitor–ground path. Reserve decoupling and escape space before placing ordinary parts.
- Order crystals, load capacitors, feedback, protection and sensing parts by physical path. Establish entry and exit; do not separate electrically adjacent pads for cosmetic grids. Proximity to protection does not prove the signal passes through its pad.
- Reserve differential, synchronous bus, power, isolation and thermal regions together. Allow real space for paired escape, transitions, reference bonds, wide-copper bottlenecks and thermal vias. Resolve conflict by moving adjacent blocks before hiding it with meanders, narrow traces or vias.
