# Engineering constraints and measurements

Constraints are design inputs, not a scorecard discovered after routing. For ordinary low-speed boards record applicable items only; for complex circuits add constraints from actual interfaces, power, mechanics and fabrication. Do not invent checks for absent functions.

## Derive constraints from sources

| Field | Content |
| --- | --- |
| Object | Reference, pad, net, actual path or region; enumerate pair/group members |
| Source | Manufacturer document section, interface specification, fab stackup/capability, calculation or approved requirement |
| Conditions | Voltage, current, edge rate, frequency, temperature, copper, dielectric and operating state |
| Target | Topology, allowed layers, reference, keepout, length/delay, clearance, current, assembly |
| Decision | Hard condition or preference; units, limit, design margin and scope |
| Evidence | Revision, method, worst value and location, raw report and status |

Identify hard conditions first. Missing sources remain unverified while reversible independent work continues. Typical values are not worst-case values and benchmark acceptance bands are not design margin. Make measurable requirements reusable without copying case-specific coordinates or thresholds.

## Measurement methods

| Object | Preferred evidence | Common mistake |
| --- | --- | --- |
| Proximity | Target copper-pad edge distance and actual path | Package-center distance |
| Conductor path | Connectivity graph of terminals, layers, vias and branches | Whole-net length |
| Paired signals | Section-wise copper-edge gap, same-layer interval, transitions and reference | Length alone |
| Reference plane | Filled polygon coverage of the entire trace width | GND label or centerline only |
| Current | Each serial bottleneck and actual parallel paths | Largest copper area |
| Thermal | Effective vias in thermal land, layer connections and connected copper area | All ground vias or zone outlines |
| Isolation | All layers and barrier; projection and creepage as applicable | Front view alone |

Record coverage and error when a tool offers only a conservative bound, sampling or bounding box. Missing geometry is not zero; unmeasured conditions are unverified. Reload actual copper after refilling. Where necessary use appropriate impedance, PI, SI, thermal or insulation tools; CAD geometry is not physical evidence of these properties.

## Repository tools

In a full repository checkout, `tools/critical_review.py` measures length, layer order and paired transitions read-only for explicitly selected simple two-terminal straight-segment differential chains, with caller-supplied sourced limits. It does not measure impedance, gap, plane coverage, copper corridor or complete electrical connectivity. Unsupported topology or missing geometry is unverified. With a standalone install, use KiCad's editor and native API to measure the applicable objects and retain original evidence.

Pass every applicable hard condition before advancing. Rank preferences only among feasible candidates; independent review cannot hide a fail with a total score.
