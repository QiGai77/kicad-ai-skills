# Schematic design and review

[Schematic](schematic.md) · [Placement](layout-playbook.md) · [Routing](routing.md)

> Defaults and rules of thumb. Adjust them when the project calls for it; just note why.

## Step 0: Native schematic sections and review

1. **Draw the sections on the sheet**. For an MCU board, place input and regulation on the left, MCU and decoupling in the middle, clock/reset/boot near their pins and debug and expansion headers on the right. Adapt the blocks or split sheets as needed. Reserve space for headings and connections before placing parts. Use unfilled graphics for frames. Keep electrical wires for connections. Check the names and scopes of labels at both ends of cross-block nets.
2. **Zero Overlapping Text**:
   - Place `Reference` and `Value` cleanly to the side (`justify left` for vertical `R`/`C`) or cleanly above/below horizontal parts—avoid overlapping component bodies or wires.
   - **Hide `LCSC` / `MPN` properties on the schematic canvas** (`hide` effect) while keeping them in the schematic data and exporting them to `bom_lcsc.csv`.
   - **Hide `pin_names` and `pin_numbers` on all power symbols** (`power:GND`, `power:+3V3`, `power:+5V`, `power:PWR_FLAG`) so no vertical pin-name text clutters power arrows or ground triangles.
3. **Orthogonal Stepped Power Stubs & Clean ERC**:
   - Extend power pins (`VCC_3V3`, `VBUS_5V`, `GND`) with orthogonal stepped wires (`5.08–25.4 mm`) away from adjacent `global_label`s so power symbols always point UP (`+3V3`/`+5V`) or DOWN (`GND`) with zero collisions.
   - Trace the real supply first. Add `PWR_FLAG` to a verified passive-fed power net only when it lacks a `power_out` driver. Skip rails already driven by an LDO output. For undriven signals, check wiring and pin types.
   - Fill the title block, run ERC and export the actual project with `kicad-cli sch export svg -o review/ board.kicad_sch`. Zoom into each page to check frame clearances, headings, wires and crowded labels.

**KiCad 10 section example**. Insert these two graphic objects directly inside `(kicad_sch …)`, outside `(lib_symbols …)`. Coordinates are in mm. Adjust the bounds and heading and generate a fresh UUID for every new object.

```scheme
(rectangle (start 20 20) (end 85 65)
  (stroke (width 0.3) (type dash) (color 65 114 143 1))
  (fill (type none))
  (uuid "c63679cd-fd88-402d-a773-54f2884d480a"))
(text "POWER / 3V3" (at 24 25 0)
  (effects (font (size 1.75 1.75) (bold yes)) (justify left))
  (uuid "0181b524-beb4-452e-a699-d0bbca213d4e"))
```
