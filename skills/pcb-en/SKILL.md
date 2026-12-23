---
name: pcb-en
description: Use for circuit planning even when the user only describes what they want to build. Guide them one question at a time when needed. Covers part selection, sourcing trade-offs and PCB work in English, from designing KiCad boards and selecting parts through schematic capture, placement, routing, via reduction, ERC/DRC diagnosis and fabrication review. For screenshots, PDFs or Gerbers, limit conclusions to visible evidence. Route firmware-only, enclosure-only and report-only tasks to firmware, case and report.
---

# PCB design and review

Identify the requested outcome first. Read only the relevant guides. For existing designs, inspect local constraints and preserve uncommitted work. The Chinese edition is the reference if the two differ.

| Task | Start here | Deliver |
| --- | --- | --- |
| New design | [Plan](references/plan.md) → [Parts](references/parts.md) · [Circuit patterns](references/circuit-patterns.md) | Power tree, pin map, dimensioned floorplan and native project |
| Initial idea, circuit plan or part choice | [Circuit planning](references/parts.md) | Guide from intended use to a block diagram, power, interfaces, parts and costs within scope |
| Circuit or wiring change | [Schematic](references/schematic.md) | Editable sheets, visual review, netlist delta and ERC |
| Placement, rerouting or fewer vias | [Placement](references/layout.md) → [Routing](references/routing.md) · [Ordinary-net planner](references/routing-planner.md) | Pin map, channel budgets, joint poses and matched trials |
| High speed, pairs or BGA | [Coupled routing and escapes](references/escape.md) | Layer references, via conflicts, paired paths and open endpoints |
| Power, high speed, RF or unusual fabrication | Read the [domain rules](references/rules.md) → [critical path design methods](references/critical-paths.md) for applicable circuits | Critical paths, budgets, sources and gaps |
| Review or troubleshooting | [Checks](references/check.md) → [Cases](references/fixes.md) · [Visual acceptance](references/visual-acceptance.md) | Risks in priority order, evidence, reproduction and retest |
| Fabrication, assembly or bring-up | [Release](references/release.md) | Consistent files, manufacturing status and test plan |

## Decisions

1. Identify project roots, revision, variant, units and tools. Separate mating boards. Work on a temporary copy for review-only tasks.
2. **Requirements** include component ratings, applicable safety requirements, approved interfaces, mechanical limits and selected processes. If they conflict, show the values, sources and options. Pause the affected decision and continue independent work.
3. **Conditional guidance** applies after checking part suffix, package, supply mode, stackup and operating conditions. Use **preferences** such as via count, single-sided assembly and alignment to rank feasible designs. Treat **examples** as records of a specific diagnosis.
4. For new boards show functional blocks and a dimensioned sketch before drawing, respecting agreed approval points. Capture a baseline before revisions. Check authorization before changing pin assignments, interfaces, outline or protection. Never hide diagnostics, weaken constraints or falsify pin types to obtain a clean report.
5. Record candidate coverage, failure causes and unknowns from the first comparison. Separate routing proxies, native connectivity, manufacturer DFM and physical measurements. Do not rank invariant placement estimates; ordinary-net planning never replaces specialized high-speed, power or RF review.
6. Build sourced [engineering constraints](references/constraints.md) for critical nets before placement and use critical paths to determine placement, escape and return. Measure during candidate routing, not only after connectivity is complete. Satisfy loop, topology, reference and manufacturing conditions before reducing vias or polishing appearance.
7. Recheck final artifacts. Explain the impact of missing models, tools and interrupted checks. Deliver completed work separately from outstanding verification.

Lead with the most consequential issue or result. For each important claim, identify the object, requirement and source, observation, evidence and next action. Use **pass / fail / unverified / not applicable**. Explain exclusions and existing defects.

With the full repository use `tools/project_review.py`. A standalone install can follow the CLI instructions in [Checks](references/check.md). For another EDA system use its native checks and exports. Verify conversions before making KiCad compatibility claims.
