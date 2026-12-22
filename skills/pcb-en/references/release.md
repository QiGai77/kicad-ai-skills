# Fabrication, assembly and prototypes

Deliver the requested stage only. File generation does not authorize transmission, procurement or powering hardware.

## Before export

- Freeze revision, population variant, parts, process and origin. Confirm final synchronization, pours and [review](check.md). Mark outputs for review only if critical failures or required evidence remain outstanding.
- Inspect outline, cutouts, castellations, bevels, edge clearances, mask webs, paste windows, via-in-pad, annular rings, slot plating, via spans and lamination. Reconcile component, fabrication and assembly requirements.
- Confirm impedance, copper weights and thickness with the fabricator. Check rails, tooling holes, fiducials, panel ownership, depaneling stress, fixtures, probes, ground clips, programming and rework access.

## Export example

KiCad 10, conventional two-copper-layer board, default variant. Create empty `fab/` and `assembly/` in a project copy. Verify [options](https://docs.kicad.org/10.0/en/cli/cli.html). Include every internal layer in order for multilayer boards. Add separate F.Paste and B.Paste as required. Check non-default variant support and selection for each output.

```bash
kicad-cli pcb export gerbers --check-zones --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o fab/ board.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-separate-th -o fab/ board.kicad_pcb
kicad-cli sch export bom --exclude-dnp -o assembly/bom.csv board.kicad_sch
kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp -o assembly/pos.csv board.kicad_pcb
```

1. Reopen plots in an independent viewer. Check layer inventory, registration, known hole spacing, slots, pin 1, custom pads, plating, datum, units and orientation. Export success does not imply vendor acceptance.
2. Add verified manufacturer and supplier fields when absent in the default BOM. Expand by reference. Reconcile positions, assembly drawing, DNP, hand-fit and mechanical items. Check an asymmetric bottom part against the assembler's rotation and mirror convention. Avoid double mirroring.
3. Separate fab, assembly and internal review files. Record revision, variant, layer order, notes, file hashes, deviations and pending approvals. Package current artifacts only. Supply assembly models or a missing-parts list for housing and a pin map with mux and levels for firmware.

## Prototype plan

Report actual results only with suitable equipment, authorization and safe conditions. Mains, high voltage, batteries and high-energy systems require applicable standards, qualified personnel and specific test plans. This guidance does not authorize live operation.

| Stage | Inspect | Stop condition |
| --- | --- | --- |
| Unpowered | Orientation, bridges, wrong parts, harness and rail-to-ground behavior | Unexpected reading or possible short |
| First power | Controlled supply settings based on budget, input current, rail levels, sequence and temperature | Unexpected current, overvoltage, backfeed or rapid heating |
| Minimum system | Reset, clock, boot, debug and minimal firmware | Unstable startup, inspect supply and reset waveforms |
| Loads and ports | Load steps, concurrent peaks, orientations, errors, sleep and recovery | Limit exceeded or abnormal protection |

Log test points, reference, probe grounding restrictions, bandwidth, conditions, threshold source, readings and raw records. Keep design estimates, simulation, vendor feedback, bench results and certification separate.
