# PCB & Schematic Lessons Learned (Error-Only Reference)

> **How to use**: no need to read this at the start. Check it when you hit ERC/DRC errors, API failures or a routing dead end. After solving a new issue, write `Symptom → Cause → Fix` to `lessons-pending.md` in the project folder first; merge it here once confirmed.

---

## 1. KiCad 10 Python (`pcbnew`) & CLI Gotchas

### 1.1 `clearance` DRC failing at `0.2000 mm` even when `SetClearance(mm(0.127))` was set
- **Symptom**: `kicad-cli pcb drc` reports `[clearance]: 间距违规 (间距 0.2000 mm; 实际 0.14xx mm)` on 0.40 mm / 0.50 mm pitch QFN/QFP pads, ignoring board-level clearance.
- **Root Cause**: KiCad 10's `Default` netclass starts with `200000 nm` (`0.200 mm`) clearance, overriding `ds.m_TrackClearance`.
- **Exact Fix**: Explicitly set the `Default` netclass clearance in `pcbnew`:
  ```python
  ds = board.GetDesignSettings()
  ds.m_NetSettings.GetDefaultNetclass().SetClearance(mm(0.127))
  ```

### 1.2 `kicad-cli pcb drc` reports `starved_thermal` on SMD GND pads near wide tracks
- **Symptom**: `starved_thermal` warning/error on a decoupling or bulk cap GND pad (`F.Cu`) even when surrounded by a GND zone.
- **Root Cause**: A nearby `VBUS`/`VCC` track or via leaves only 1 spoke room for the thermal relief gap (`0.14 mm`) and spoke width (`0.22 mm`).
- **Exact Fix**: Keep neighboring power tracks `>= 0.65 mm` away from the GND pad edge, and/or drop a dedicated GND stitching via right next to the GND pad (`In1.Cu` / `B.Cu` return).

---

## 2. Fine-Pitch QFN / QFP Fanout (`0.40 mm` / `0.50 mm` pitch)

### 2.1 `tracks_crossing`, `clearance`, or `solder_mask_bridge` right outside QFN-56 (`0.40 mm` pitch) pads
- **Symptom**: Fanout tracks from adjacent `0.40 mm` pads collide with each other or with adjacent fanout vias (`0.50 / 0.30 mm`).
- **Root Cause**:
  1. Non-monotonic Y-order of fanout vias (e.g., routing upper pins to lower vias or vice versa) forces `F.Cu` tracks to cross.
  2. Bending too steeply right next to the pad (`dx < 0.9 * dy`) shrinks perpendicular center-to-center spacing below `track_width + 0.127 mm`.
- **Exact Fix**:
  1. Keep fanout vias in **strict monotonic order** matching the IC pad order.
  2. Use a **3-column staggered via grid** (`dx >= 1.00 mm` between columns, `dy = 0.55–0.60 mm` between consecutive vias) so `hole_to_hole >= 0.45 mm` and every track clears every neighbor via (`0.55 - 0.25 - 0.065 = 0.235 mm >= 0.127 mm`).
  3. Exit pads horizontally (`~0.40 mm`) before angling at `<= 45°` with `0.13 mm` track width.

### 2.2 `hole_to_hole` warning (`< 0.4500 mm`) between adjacent `0.30 mm` drill vias
- **Symptom**: `[hole_to_hole]: 钻孔太靠近其他孔 (最小 0.4500 mm; 实际 0.37–0.41 mm)`.
- **Root Cause**: Center-to-center distance between two `0.30 mm` drill vias is `< 0.75 mm` (`0.75 - 0.30 = 0.45 mm`).
- **Exact Fix**: Enforce `sqrt(dx^2 + dy^2) >= 0.80 mm` between any two vias (gives `>= 0.50 mm` drill-to-drill).

---

## 3. Multi-Layer Routing (`4-Layer: F.Cu / In1.Cu GND / In2.Cu / B.Cu`)

### 3.1 `tracks_crossing` or `shorting_items` between vertical trunks and horizontal fanouts
- **Symptom**: Orthogonal Manhattan traces on `B.Cu` or `In2.Cu` intersect long bus trunks or QFN thermal EPAD GND vias.
- **Root Cause**: Putting both X-escapes and Y-trunks on the same layer (`B.Cu`), or routing under a QFN EPAD (`3×3` GND via array) at the same Y as the EPAD via row.
- **Exact Fix**:
  1. Split outer signal trunks cleanly across **`B.Cu` and `In2.Cu`** with `>= 0.47 mm` lane pitch (`0.15 mm` track + `0.25 mm` via radius + `0.07 mm` margin).
  2. Avoid routing under a QFN EPAD through its GND via rows; cross in the clear gap above/below the via array (or route outside the EPAD).
  3. Keep `In1.Cu` as an **unbroken solid `GND` plane** (except inside the `ALL 4L` RF antenna keepout).

---

## 4. Schematic & ERC (`kicad-cli sch erc`)

### 4.1 Vertical pin-name text (`+3V3`, `GND`, `PWR_FLAG`) cluttering power symbols
- **Symptom**: Power symbols show vertical overlapping pin numbers/names (`1`, `GND`, `+3V3`).
- **Root Cause**: `power:*` library symbol definitions had `pin_names` and `pin_numbers` visible.
- **Exact Fix**: Set `(pin_numbers hide)` and `(pin_names (offset 0) hide)` on all `power:*` symbols, and hide `LCSC` / `MPN` property text on the schematic canvas while keeping them in the data for BOM export.

### 4.2 Undriven power inputs or `pin_to_pin` after adding a flag
- **Diagnose** the real supply by highlighting the net. Passive connector pins do not declare a supply. Filters may separate nets. For ordinary `pin_not_driven` findings, also check broken connections and signal direction.
- **Fix** by connecting [`PWR_FLAG`](https://docs.kicad.org/10.0/en/eeschema/eeschema.html#pwr_flag) only to a verified supply net lacking a power output. The flag is a power output itself. Remove redundant flags on rails driven by an LDO's `power_out` pin and rerun ERC.

### 4.3 Generated schematics fail to load or lack section frames
- **Diagnose** the first invalid field using the CLI line and column. Balanced parentheses alone cannot validate the file. Omit `justify` for centered text instead of writing `(justify center)`.
- **Fix** by placing the graphic and title at sheet level as in the [section example](layout-playbook.md). KiCad 10.0.8 accepts both top-level `rectangle` and closed `polyline` objects. Run ERC to check loading and export SVG to confirm visibility.

### 4.4 Empty parity list when DRC skipped the comparison
- **Symptom**. With the matching schematic missing, KiCad 10.0.8 can return exit code 0, an empty `schematic_parity` and a diagnostic on stderr.
- **Fix**. Check that the matching root schematic in the board directory loads and is fully annotated. Rerun with `--schematic-parity`. If it fails, retain board findings and mark parity as unverified.

## 5. FieldLog-06: Power margin, assembly interference, and release status

- **The OVP check used only typical values.** R04-D7-J9A uses a TPS26600 and a 357 kΩ / 100 kΩ divider (0.1% resistors) at J9. With `Vtrip = Vref × (1 + Rtop/Rbottom)`, the nominal trip is about 5.44 V; the 1.225 V comparator maximum and resistor tolerances alone give about 5.61 V, above the downstream TPS2116 recommended 5.5 V operating limit. Its 6.0 V absolute maximum is not an operating target. The 5.61 V result does not bound transients and excludes OVP pin leakage and other effects.
- **Check the voltage window before choosing resistors.** Record the highest normal input, min/max cutoff and restart thresholds, and the downstream recommended and absolute limits. Include comparator limits, resistor tolerance and drift, pin leakage, and loaded voltage drop. Check hot-plug surges and protection delay separately. A TVS's working standoff voltage is not its clamping voltage; check the clamp at the expected surge current. If there is no usable design window, change the protection topology or use a downstream IC with adequate headroom. See the [TPS26600](https://www.ti.com/lit/ds/symlink/tps2660.pdf) and [TPS2116](https://www.ti.com/lit/ds/symlink/tps2116.pdf) datasheets.
- **Clear DRC did not leave room to use the controls.** The R03 plug-in OLED covered the REC button and status LEDs. The bottom battery holder encroached on through-hole connector space. Check actual module overhang, room to press buttons or remove cards, pin protrusion, and soldering/tool access on the opposite side. Substitute dimensioned envelopes when models are missing.
- **Review critical routes separately from DRC.** Check the buck hot loop, VREF+ bypass path, and USB return continuity at layer changes. Record routed lengths, via counts, nearby ground returns, and bypass-to-pin distances. Use the fab's confirmed stackup for impedance, and keep vias needed for signal return paths.
- **Keep release stages separate.** Record design-only, KiCad-checked, fab DFM-reviewed, and bench-validated independently. Report counts, ignored checks, exclusions, and whether parity ran. Do not claim skipped checks passed or arrange fabrication or bench tests when the user asked for design only. Label the revision of each schematic, BOM, report, and render.
