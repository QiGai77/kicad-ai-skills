# Scope and constraints

Read existing project data before asking for information. State reversible assumptions and keep working. Ask only when missing information materially changes a decision.

| Input | Useful for | Still needed |
| --- | --- | --- |
| Brief, sketch or screenshot | Interfaces and visible connections | Hidden nets, dimensions, layers, rules and exact parts |
| Schematic or PDF | Power paths, logic and ports | Source or netlist to confirm connectivity across labels |
| PCB alone | Visible geometry, footprints and copper | Project constraints, schematic parity and assembly heights |
| Gerbers, drill and positions | Registration and fabrication geometry | Native nets, design intent and rated loads |
| Complete project | Baseline, candidate edits and comparisons | Confirm external libraries, variant, fabrication stackup and test evidence |

## New board

1. For every port record direction, mating view, maximum rate, cable, power role and hot-plug behavior. Include powered-off, programming, charging and reverse-power states.
2. Draw the power tree. List input ranges, peak and continuous load, concurrency, sequencing, protection, acceptable drop and heat flow. Identify shared sources and mutually exclusive switches.
3. Sketch outline, origin, viewing side, holes, edge connectors, keepouts, heights on both faces and insertion axes in mm. Include displays, headers, plug-in boards and housing. Mark provisional dimensions.
4. Compare stackup, lead time, copper weight, gaps, finished holes, annular rings, mask webs, finish, panelization and assembly sides against the actual quote. Reserve corridors while stackup is pending. Leave impedance-controlled geometry provisional.
5. Create matching `.kicad_pro`, root `.kicad_sch` and `.kicad_pcb` files. Pin libraries, sheet templates, units, net classes and custom rules. Use the native editor or a validated generator. Save, reopen, export the netlist and synchronize one representative block before scaling up.

## Editing native files

- Find the source of truth. For generated boards edit the generator or its inputs, rebuild separately and compare. Avoid changes that regeneration would erase.
- Prefer CLI for checks and exports. For edits use the native editor, a verified interface or a parser preserving unknown fields. Check version, capabilities, units and active board. Use one writer per file. [KiCad interface notes](https://dev-docs.kicad.org/en/apis-and-binding/pcbnew/)
- Locate stable object IDs, then confirm references, footprints, nets and locks. Handle local coordinates, parent rotation and bottom mirroring. Preserve existing UUIDs and assign new ones for additions. Avoid global string replacements.
- Preview targets and counts. Trial a small edit on a copy. Reopen independently and compare counts, positions and endpoints. Repeat runs should yield the same design or explicitly reject reapplication. Keep error logs and recover from the last verified copy.

## Record decisions

Use the project notes or handoff. These are examples for a hypothetical board.

| Object | Requirement and source | Method | Decision |
| --- | --- | --- | --- |
| J1 | Drawing B specifies center 12.0 ± 0.1 mm from left | Measure from the same datum | Check mating center, which may differ from footprint origin |
| USB_TX | Controller defines target, stackup pending | Check per-layer impedance table and tolerances | Reserve corridor, defer width |
| LEDs | User prefers equal pitch | Compare centers with housing windows | Preserve plug and probe access first |

## Revisions

- Record revision or digests including sheets, rules, library tables and relevant models. Inspect locks, tuned traces and manual edits. Run [baseline checks](check.md).
- Define permitted references, nets, dimensions and expected deltas. Silkscreen work should preserve the netlist. A connector change also affects pad numbering, mating part, housing, cable and firmware.
- Change one cause at a time. Compare pin-to-net mappings, parts, dimensions and raw diagnostics. Discard a candidate with unexplained differences while preserving the original.
- Check each board separately, then map board A pins through the harness to board B. Include reversal, partial insertion, one side unpowered and ground reference.
