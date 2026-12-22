# Troubleshooting

Reproduce the smallest failure and record objects and original diagnostics. Change one factor and rerun the same case. Capture versions, counterexamples and verification in a project-local `lessons-pending.md` before promoting a lesson.

## Clearance persists after editing a net class

Use **Clearance Resolution** on the violating pair to inspect board minimum, net classes, custom rules and local overrides. A smaller net-class value cannot bypass the board minimum. Reroute or change breakout first. Correct a misconfigured rule only with an approved basis, then recheck other affected nets. [KiCad rules](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html)

**Reproduction** Two different nets use parallel 0.20 mm traces at 0.34 mm pitch. The edge gap is 0.14 mm. Count only the clearance violation here and track unrelated diagnostics separately.

| Board minimum mm | Default clearance mm | Violation |
| --- | --- | --- |
| 0.200 | 0.200 | Yes |
| 0.200 | 0.127 | Yes |
| 0.100 | 0.127 | No |
| 0.100 | 0.200 | Yes |

These settings isolate the cause. They provide no fabrication approval.

## Quick diagnosis

| Symptom | Inspect | Repair and retest |
| --- | --- | --- |
| `starved_thermal` | Zone connections, spoke count, gap and nearby traces | Make room for spokes, refill and check solderability. An extra ground via may leave spokes blocked |
| QFN breakout collision | Order, annular rings, nearest diagonal segment, mask web | Adjust rows, holes and escape. Measure copper, drill and mask separately. Reconsider process or package |
| `hole_to_hole` | Drill shape and layer span | For circles subtract both radii from pitch. For slots check nearest contours. Recheck rings and inner layers |
| Traces across via arrays | References, antipad chains and escape space | Reallocate corridors before changing layers. Recheck return and impedance |
| Overlap or missing frame | Visibility, hierarchy, first parser error | Fix fields or [graphics](schematic.md), reopen, export and compare nets |
| Undriven pin or `pin_to_pin` | Supply source, passive connector, duplicate driver and signal direction | Correct only evidenced wiring or declarations. Rerun ERC |
| Empty parity with missing schematic | Filename, path, standard error, fresh report | Retain DRC findings, mark parity unverified. Restore matching schematic and rerun |
| Mass net changes after substitution | Pin numbers, bottom view, units, UUIDs and instance paths | Compare update preview and endpoints. Roll back unexplained changes |

## FieldLog-06

**R04-D7-J9A voltage window.** J9's [TPS26600](https://www.ti.com/lit/ds/symlink/tps2660.pdf) used a 357 kΩ / 100 kΩ OVP divider with ±0.1% resistors. Typical rising trip is `1.19 × (1 + 357 / 100) ≈ 5.44 V`. Considering only the high threshold and resistor corners gives `1.225 × (1 + 357 × 1.001 / (100 × 0.999)) ≈ 5.61 V`, above the downstream [TPS2116](https://www.ti.com/lit/ds/symlink/tps2116.pdf) recommended 5.5 V ceiling. This does not bound transient peaks. Compare highest normal input, trip range, recovery and recommended limit. Account for leakage, drift, delay and surge. Change topology or downstream rating if the window is infeasible.

**R03 assembly.** The OLED obscured REC and the indicator. A bottom battery holder occupied mating space. Include modules, plugs, finger and tool access in [placement checks](layout.md). Record minimum gaps and obstruction locations. A bare-board render cannot establish fit.
