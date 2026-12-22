# Design review

Run checks relevant to the task and inspect their outputs. Use a self-contained copy including sheets, project, rules and dependencies. Record tool version, source revision or digests, variant, commands, exit codes and diagnostics. Use fresh output directories.

## Standalone KiCad 10

In the project copy create an empty `review/` directory and substitute the actual name for `board`. Run commands individually after checking local `--help`. For a board alone omit `--schematic-parity` and report parity as unverified.

```bash
kicad-cli version
kicad-cli sch erc --format json --severity-all -o review/erc.json board.kicad_sch
kicad-cli sch export netlist --format kicadxml -o review/nets.xml board.kicad_sch
kicad-cli sch export pdf -o review/sheets.pdf board.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --format json --severity-all -o review/drc.json board.kicad_pcb
```

- Verify fresh files, source names, page count and structure. Preserve findings but mark affected claims unverified after a failed command, blank export, parse error or load diagnostic. Without `--exit-code-violations` a zero exit may include violations.
- Inspect ERC `sheets[].violations`. Separate DRC `violations`, `unconnected_items` and `schematic_parity`. Count errors, warnings and exclusions separately and list `ignored_checks`. Confirm the matching root schematic loaded successfully. An empty parity list is insufficient.
- Compare type, object, location, severity and exclusion state. A fixed issue and a new issue can cancel in totals. Review rule changes, missing parts and reduced scope.
- Inspect every sheet, then outline, copper, vias and references by layer. Check pin 1 and polarity against actual packages. Outer views omit internal planes. DRC does not prove load behavior, return quality or connector access.

## Full repository

Install `tools/requirements.txt` from the repository root. Use a self-contained project and a new output path outside it. Replace U1 with a real reference having connected pads.

```bash
python tools/project_review.py ./board/board.kicad_pro ./review --ref U1
```

Read `review.json` and the raw reports. Exit 0 means no findings in scope, 1 indicates findings, 2 an incomplete run. STEP contains the bare board only. F/B SVGs show outer copper, silk and edges. Filter private project copies before sharing. After trials inspect the actual board in `routes/` and record its digest. The sources field covers three original root files only.

With this repository's MCP check `ok`, then `parity_checked` for DRC, before `clean` and counts. Update pours first. Geometry preflight relies on supplied 2D bounds and cannot establish assembly fit.

## Simulation when needed

Start with a falsifiable question, such as whether MCU voltage falls below reset during a load step. Define probe, reference, conditions, time window and threshold source before choosing models.

| Analysis | Inputs and method | Verification |
| --- | --- | --- |
| Power and circuit | Check SPICE subcircuit pin order, validity, source impedance and load. Inspect DC operating point before startup, load-step or AC analysis | Preserve netlist, model revision and waves. Measure extrema and recovery in the defined window, vary step size and cross-check by hand |
| Signal and power integrity | Identify stackup, drivers, receivers, interconnect, vias, coupling and termination. Select impedance solver, IBIS or parasitic network as appropriate | Compare receiver margins, reflections, crosstalk, drop or target impedance. Distinguish ideal, extracted and measured behavior |
| Thermal and EMC | Identify loss sources, thermal paths, boundary conditions, ambient and cable coupling. Trace aggressor and victim loops | Report worst case, model sensitivity and suggested thermal, near-field or conducted checks. Simulation cannot certify compliance |

Report missing models, convergence failures and unswept corners. Document simplifications in static estimates. Label axes, units, cursor readings and simulated traces. [KiCad simulation](https://docs.kicad.org/10.0/en/eeschema/eeschema.html) · [IBIS introduction](https://www.ti.com/lit/an/snla046/snla046.pdf)

## Findings

| Status | Evidence |
| --- | --- |
| Pass | Correct object and revision, completed check and evidence meeting a defined requirement |
| Fail | Specific counterexample or exceeded limit, location and impact |
| Unverified | Missing input, limit, model, tool, interrupted check or stale evidence |
| Not applicable | Absent object or operating condition, with reason |

Illustrative entries:

| Object | Requirement | Observation | Decision |
| --- | --- | --- | --- |
| Rev B J1 / C4 | Drawing M2, plug gap ≥ 0.30 mm | Assembly section A measures 0.275 mm | Fail by 0.025 mm. Move C4, recheck tolerances and insertion |
| Rev B TX± | Continuous reference | No internal copper data | Unverified. Obtain pours and trace each segment |

Lead with damage, misconnection or assembly risks, then function and fabrication, then appearance. State scope, outstanding failures, missing evidence and retest steps. Invalidate affected checks when artifacts change.

Sources: [CLI](https://docs.kicad.org/10.0/en/cli/cli.html) · [Schematic](https://docs.kicad.org/10.0/en/eeschema/eeschema.html) · [Board](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html)

## Stage gates and independent review

- Retain candidates and [constraint evidence](constraints.md) at placement, critical routing, ordinary routing and refill. Repair the failing object first, then inspect affected neighbors, layers and returns. Preserve failed revisions rather than overwriting their reports.
- On the final native file compare reference–pad–net mappings, fixed coordinates/angles/sides, outline and holes, stackup, project rules and net classes. Identify even small import changes; an exact-lock contract is not satisfied by silently applying a tolerance.
- Obtain a second reviewer for consequential designs on the frozen revision, requiring counterexamples, worst values and evidence rather than just a score. Editing creates a new revision and hash; re-run affected and full-board checks. If independent review is unavailable, label self-review.
- Distinguish CAD completion, static engineering acceptance, manufacturing readiness and physical validation. Document existing findings individually with baseline and rationale; never exempt them by default. Failed or unverified applicable hard conditions block that stage. Keep blind tests, training on known cases and physical validation separate.
