# Engineering review regression / 工程复核回归

This is a repeatable CAD-tool regression, not a fabricated-board or from-zero design benchmark. The source cases are the KiCad distribution's expansion-board templates:

- Arduino Uno Shield (Caleb Reister 2021, Jonathan Iapicco 2015). It models shield outline, connectors and mounting holes, not Arduino Uno's microcontroller circuit.
- STM32H7xx DevEBox (TiZed 2022, CC0, as stated in the installed template's meta/info.html). It models an expansion interface, not the complete MCU board.

Use KiCad 10.0.8 and the locally installed template package. Verify its exact input hashes with review.json. No sample design files are republished in this repository. Source: [KiCad official templates repository](https://gitlab.com/kicad/libraries/kicad-templates). Use the locally installed release or a compatible pinned package; inspect its license before redistributing. The regression itself is independent of network access.

Run in a writable user environment after installing the tool requirements:

```bash
python -m pip install -r tools/requirements.txt
KICAD_REVIEW_TEMPLATE_ROOT=/usr/share/kicad/template python -m unittest discover -s tests -p test_project_review.py -v
```

For installations on another OS, set the environment variable to the installed template root. Without it, real CAD cases are explicitly skipped. In a read-only Linux home, set XDG_CACHE_HOME, XDG_DATA_HOME and XDG_CONFIG_HOME to writable directories before invoking KiCad.

## Observed reference run (KiCad 10.0.8)

| Case | ERC total findings / active errors | DRC violations / unconnected / parity | STEP | Review outcome |
|---|---|---|---|---|
| Arduino Uno Shield | 39 / 4 | 6 / 4 / 4 | completed | findings (exit 1) |
| STM32H7 DevEBox | 118 / 5 | 11 / 10 / 0 | malformed outline warning, failed stage | incomplete (exit 2) |

Both cases yielded schematic PDF/PNG, BOM, front/back copper SVGs, ERC/DRC raw JSON and final review.md / review.json; source hashes remained unchanged. A failed STEP artifact is explicitly unverified, even if KiCad happens to write a file. Counts are not recommendations to change the template or to waive any finding; schematic parity entries are reported independently. Runtime and diagnostics can vary by library/version.

Reference input fingerprints (SHA256, project / schematic / PCB):

| Case | Project | Schematic | PCB |
|---|---|---|---|
| Uno | 83406dbcd35d18ec8b5867e9fbdcdf68253fcba006786813512c4228c8ae4b84 | 8b09a3b09e216278f78728a0d5a147fe33164fa311ed15d749ad76bac5a9aa67 | 502523f84c64aa5c696c83eb414b535f1934bc9b433db0791aa426067f0ea563 |
| DevEBox | bcd20e8b8964aa02e3555066f0388451c000527447b49802434c33a3d3b26431 | a9e04a75b1162872f00baf5084df101040f22492df3714be3a53ee7bc6e02776 | ca148be05a80d91b813ddb9733566c3d070722772a9bb1b1c595b3743cd229ad |

## Evidence levels and next checks

1. Unit regression: test logic, failure paths, missing evidence and source hashes.
2. CAD regression: use known revision fixtures; record input hashes, tool version, return code, raw findings, report artifacts and visual review. For a route improvement, retain the unchanged baseline and compare under identical rules, with no new diagnostics or regressions.
3. Engineering review: independent reviewer checks requirements, datasheets, power timing, tolerances, signal/power integrity, EMC, component/assembly constraints, and verifies each hard gate. Aesthetic scores cannot cancel a critical violation.
4. Fabrication and physical validation: retain actual fab DFM feedback, assembly records, measured rails, bring-up tests and relevant operating limits. Record unavailable steps as pending (not zero errors). A CAD-only result never warrants a production release claim.

For the two reference templates, no board was manufactured or measured and no complete from-scratch design was demonstrated. Multi-model repeatability and all benchmark scenarios remain unverified.

## Additional routed reference: PIC Programmer

The complete KiCad demonstration [PIC Programmer, pinned source](https://github.com/KiCad/kicad-source-mirror/tree/58e3bec736b27868f2d94d16b1cac7c483b67a41/demos/pic_programmer) was reviewed with KiCad 10.0.8 using the original unmodified input, target U2. All 13 reporting stages completed: 44 ERC findings (0 active errors), 41 DRC findings (0 active errors), 0 unconnected, 0 schematic parity, STEP completed, exit code 1 because findings remain. Full original-directory fingerprints matched.

On U2, eight target-related ordinary nets were evaluated; the 0° and 270° candidate MST spans were approximately 375.396 mm and 421.896 mm. The two intermediate rotations triggered broad-phase geometry warnings. These are proxy measures of a fixed mature board, not actual new copper or certification that one orientation is optimal. The original Arduino J1 case now returns insufficient evidence (the only relevant network was supply-like), rather than a tie presented as a meaningful score.

The native planner test also materializes a route in a **synthetic two-pad test PCB copy only**, then runs KiCad DRC on that copy: its unconnected count drops to zero, no active DRC errors remain, and the input hash is unchanged. This is a simple same-layer automated check with no schematic, no electrical or physical acceptance claim. Separate fixture tests exercise branch topology, two-via detours, via budget, obstacle and failed-search cases. The planner itself remains read-only.

## Constraint-first update (2026-12-22)

Added an explicit constraint ledger and stage-level measurements to both language editions. The simple-pair reader exercises only native straight-track endpoint geometry: matched chains, deliberate skew, mismatched layers despite equal length, matched and unmatched transitions, excessive offset, unsupported branching, missing source and unchanged inputs. All 9 new tests passed. The complete suite ran 38 tests with KiCad 10.0.8, native pcbnew, PyMuPDF and both installed project templates enabled: 38 passed, zero skipped. This verifies the tool and guide regression, not independent design quality on unseen boards.

No benchmark solutions or task-specific dimensions are embedded in the skill. Actual electrical, thermal and manufacturing criteria still require project-specific sources and evidence.

## Joint placement regression

Use [ANAVI TB6612](https://github.com/AnaviTechnology/anavi-tb6612/tree/3e12c15ee733341233bc517981a958e2762468d9) at that revision. Set KICAD_ANAVI_BOARD to the absolute path of anavi-tb6612.kicad_pcb. With KiCad Python and sexpdata installed run:

```bash
python -m unittest discover -s tests -p test_placement_search.py -v
```

The test checks the pinned hash, drops top-level segments, vias, arcs and zones **only in a temporary fixture**, then compares 16 combinations using [motor-placement.json](motor-placement.json). On KiCad 10.0.8 candidate 10 shifts C3 and C4 by (0, −2) mm. The U1.20 → C4.1 → C4.2 → U1.18 → U1.20 center perimeter changes from 22.511448 to 18.636478 mm. U1.20 to C3.1 changes from 6.613540 to 4.646386 mm. The original input bytes were unchanged. These illustrative bounds test search behavior only. No power routing, board improvement, thermal result or electrical compliance is inferred.

A separate native two-part synthetic fixture compares the same ordinary signal at four poses. Planned lengths were 6, 4, 4 and 2 mm. A shorter off-grid pose was rejected. Two 0.20 mm parallel lines 0.50 mm apart on center route in either order with 0.20 mm clearance. Raising one clearance to 0.35 mm blocks coexistence in both orders.

## Routing comparison and six-layer fixtures

Compare the previous planner with the current implementation on the same 20 deterministic single-layer grids. Run from repository root in a POSIX shell with the prior commit available. Both versions use the same four two-terminal nets per grid, two obstacles, pad boxes, grid and 1000 states per initial order. Retries share that budget.

```bash
tmp=$(mktemp -d)
git show 499a65654ef3433595b6fdb5cdb026a782ede35e:tools/routing_plan.py > "$tmp/baseline_router.py"
PYTHONPATH="$tmp" python tests/test_routing_comparison.py baseline_router
/usr/bin/python3 -m unittest discover -s tests -p test_escape_plan.py -v
```

The previous planner and new planner with retries disabled each completed 10/20 grids and 69/80 nets. With retries, 14/20 grids and 73/80 nets completed. Seeds 6, 7, 8 and 12 gained one net each. Six cases remain incomplete. These are synthetic, abstract grid tests and do not establish production board success rates.

KiCad 10.0.8 tests generate temporary six-layer boards without filled reference planes. See [native fixtures](test_escape_plan.py). Set KICAD_BGA_LIB to Package_BGA.pretty if needed. The pair detours around foreign copper on F.Cu, both paths connected, zero native DRC errors. A projected full-width reference cut blocks the candidate. The 1 mm pitch BGA-100 fixture selects twelve inner signals using 0.20 mm traces, 0.60 mm vias and 0.30 mm drills. The twelve dogbones and B.Cu escapes have zero native DRC errors in the violations list and **twelve outstanding connections**. An oversized 0.80 mm via fails the same geometry screen. No full BGA route, impedance, timing, fabrication or electrical sign-off is implied.

## Multilayer validation

See the [pinned project results, limitations and native fixture replay](highspeed/README.md) for both real-board audits, the paired transitions and full-array breakout tests.
