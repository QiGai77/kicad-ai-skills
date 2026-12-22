# Stackup and placement

Reserve space for critical loops, routing and assembly access. Start with [project constraints](plan.md) and the relevant [domain rules](rules.md).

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
