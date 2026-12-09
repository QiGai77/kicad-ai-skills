# Domain-Specific PCB Layout Rules Reference

Comprehensive rules distilled from 25+ Bilibili hardware tutorials (凡亿教育, 硬件十万个为什么, 阿杜带你学高速, 废土科学实验室, 嘉立创EDA专业版实战, KiCad实战) and OSHWHub verified open-source boards.

---

## 1. Switching Power Supplies (DC-DC Buck / Boost / LDO)
- **Hot Loop Minimization (Highest Priority)**:
  - In Buck converters, the high `di/dt` loop is **Input Cap (`CIN`) → High-Side Switch → Low-Side Diode/FET → `CIN` GND**. Keep `CIN` immediately adjacent to `VIN` and `PGND` pins on the same layer; minimize loop area to cut EMI.
  - **SW (Switch) Node**: Keep copper area as small as current-carrying capacity allows (never turn `SW` into a large antenna pour).
- **Feedback (`FB`) Protection**:
  - Place resistor divider (`R_top`, `R_bot`) right next to the IC `FB` pin so the high-impedance `FB` trace is tiny. Route `FB` away from `SW` node and inductor magnetic field; guard with GND if needed.
- **Ground Partitioning (`PGND` vs `AGND`)**:
  - Keep noisy power return (`CIN` GND, `COUT` GND, catch diode/FET GND) on a local `PGND` island/pour, joining `AGND` (IC analog/FB GND) at a single quiet point (usually the IC's thermal/GND pad or `COUT` GND).
- **LDOs**: Input/output caps right at `IN`/`OUT`/`GND` pins; use thermal vias under `SOT-223`/`DFN` tab if dissipating > 0.3 W.

## 2. USB Type-C PD Fast Charge & BMS / Battery Protection
- **Type-C Interface**:
  - Always place `5.1 kΩ` pull-downs on `CC1` and `CC2` separately to `GND` (device/sink) so PD chargers output 5 V reliably. Keep `CC1`/`CC2` traces short and away from `SW` noise.
  - Size `VBUS` for target PD profile (`20 V / 5 A` requires wide pours, `2 oz` copper or `F.Mask` solder-window + multi-via stitching).
- **Current Sense (Kelvin / 4-Wire Routing)**:
  - Route `CS+` / `CS-` from the **inner edges** of the shunt resistor pads as a tight differential pair directly to the BMS/charger IC—never tap off the high-current main bus.
- **Power MOSFET Thermal Design**:
  - Back-to-back charge/discharge MOSFETs need dual-side heavy copper pours stitched with via matrices (`0.3 mm` drill, `0.8–1.0 mm` pitch) for low `R_DS(on)` drop and heat spreading.

## 3. RF / Wi-Fi / BLE / ESP32 Boards
- **Antenna Keepout (Non-Negotiable)**:
  - Under and around a PCB meander/IFA antenna or module antenna overhang, **remove copper, traces, planes, and components on ALL layers** (`F.Cu`, `B.Cu`, `In1.Cu`, `In2.Cu`) per module datasheet keepout zone.
- **50 Ω Microstrip Feedline**:
  - Calculate exact `50 Ω` trace width for the stackup (typically ~`0.30–0.35 mm` on standard 4L `0.21 mm` prepreg, or coplanar waveguide on 2L). Keep the RF trace short, smooth (curved or `45°` chamfered), and un-stubbed.
- **Pi-Matching & Shielding Vias**:
  - Place Pi-matching components (`L`/`C`) tightly in-line along the RF path with minimal pad-to-trace discontinuity.
  - Surround the RF section with a **stitching via fence** ("via wall", spacing `1.5–3.0 mm` at 2.4 GHz, roughly λ/20 to λ/40 since λ ≈ 60 mm in FR4) tying top/bottom GND pours to L2 GND.

## 4. High-Speed Differential Pairs (USB 2.0/3.0, Ethernet, MIPI, HDMI)
- **Impedance & Spacing**:
  - `90 Ω` differential for USB, `100 Ω` differential for Ethernet/HDMI/LVDS/MIPI.
  - Follow **3W rule** (center-to-center spacing `>= 3×` trace width) between differential pairs and neighboring single-ended signals to prevent crosstalk.
- **Skew & Length Matching**:
  - Keep `D+`/`D-` tightly coupled and symmetrical; match intra-pair skew (e.g., `< 1.25 mm` for USB 2.0 HS, `< 0.5 mm` for MIPI/DDR) using smooth trombone/serpentine meanders placed **near the mismatch source** (not at the far end).
- **Reference Plane Continuity**:
  - Avoid routing high-speed differential pairs over a split in the GND/reference plane. If a layer change is unavoidable, place **GND return vias right beside the signal via pair**.

## 5. Multi-Layer BGA & DDR3/DDR4 Boards
- **Stackup**: Minimum 4 layers (`Sig1 - GND - PWR - Sig2`), preferably 6 layers (`Sig1 - GND - Sig3 - PWR - GND - Sig4`) for DDR3/DDR4.
- **BGA Escape (Dog-Bone Fanout)**:
  - Outer 2 rows escape on `F.Cu`; inner rows drop via dog-bone (`0.40–0.45 mm` pad / `0.20 mm` drill) to inner/bottom layers. Keep central `VDD`/`GND` grid stitched with via arrays.
- **DDR Topology & Matching**:
  - **Address/Command/Control (ADD/CMD/CTRL)**: Daisy-chain (`Fly-by`) topology with termination (`VTT`) at the far end; match lengths within group.
  - **Data (`DQ[0..7]` + `DQS` + `DM`)**: Byte-lane grouping; route all signals of one byte lane on the **same layer** with the **same via count**, matched to `DQS` (`±1–2 mm` or per SoC datasheet).

## 6. Motor Drivers, FOC & High-Current Boards
- **Power Stage Isolation**:
  - Physically separate the high-`di/dt` H-bridge / 3-phase inverter (`VM`, `GND`, phase outputs `U/V/W`) from the low-voltage MCU and current-sense op-amps.
- **Gate Drive Loops**:
  - Keep gate driver IC close to MOSFET gates; route `GH`/`GL` + gate-return (`SH`/`PGND`) tightly together to prevent parasitic turn-on ringing.
- **Current Carrying & Heat**:
  - For > 5 A traces: widen copper, duplicate on `F.Cu` + `B.Cu` with dense via arrays, and optionally expose solder mask (`F.Mask`/`B.Mask` strips) for manual tinning or copper busbars.

## 7. Precision Analog, ADC & Audio Amplifiers
- **Analog/Digital Partitioning**:
  - Separate noisy digital circuitry (clocks, PWM, switching regulators) from sensitive analog front-ends (`Op-Amps`, `VREF`, `ADC` inputs, mic/audio preamps).
- **Star Grounding / Quiet Ground**:
  - Avoid running high-current digital return currents across the analog ground area. Connect `AGND` and `DGND` cleanly under the ADC/codec or at a single star tie point (avoid careless ground splits that break return paths for signals crossing between zones).
- **Guard Rings & Shielding**:
  - Wrap high-impedance sensor/op-amp inputs with a driven guard ring or quiet `AGND` trace; place `VREF` decoupling caps directly at `VREF`/`AGND` pins.

## 8. Industrial Interfaces & ESD/EMI Protection (RS485, CAN, Ethernet)
- **"Protection First, Chip Second"**:
  - Signal path order from connector: **Connector → TVS / ESD Diode → Common-Mode Choke → Series Resistors / Caps → Transceiver IC**.
  - Avoid a long stub (`Stub`) to the TVS diode; the main trace must pass **directly across the TVS pad**.
- **Isolation & Creepage**:
  - For isolated RS485/CAN/AC mains: maintain required creepage/clearance (`>= 2.5–6 mm` depending on voltage/pollution degree), remove copper under optocouplers/digital isolators on all layers, and add milled slots (`Edge.Cuts`) if needed.
  - Tie `Chassis GND` (shield/PE) to `Signal GND` via `1 nF / 2 kV` Y-cap + `1 MΩ` bleeder or keep TVS return tightly coupled to `Chassis GND`.

## 9. OSHWHub Production Aesthetics, Thermal & Mechanical Craft
- **Enclosure & Mechanical Co-Design**:
  - Lock mounting holes, display/FPC height clearances, USB-C/button/encoder edge protrusions, and edge-mounted heatsink power MOSFETs before placing internal passives.
- **Thermal Pad & Via Matrix**:
  - Under QFN/DFN/PD-SoC exposed thermal pads (`SW3518S`, `ESP32`, motor drivers), place a regular grid of thermal vias (`0.3 mm` drill, `0.8–1.0 mm` pitch) to L2/bottom GND planes; keep paste mask segmented (e.g. 50–70% window-pane) to prevent solder floating.
- **Orderly Arrays & Silkscreen Craft**:
  - Align LEDs, buttons, and test headers in straight/symmetric arrays with functional silkscreen boundary boxes.
  - Minimum readable silkscreen: `>= 0.8 mm` height (prefer `1.0 mm`), `>= 0.14–0.15 mm` stroke width, uniform reading orientation, zero `silk_over_copper`.
  - When using exposed copper (`Mask` opening) or color silkscreen for logos/borders, pair exposed copper with ENIG (沉金) to prevent oxidation and verify it never bridges nets of different potentials.

## 10. OSHWHub Open-Source Case Studies & Real-World Pitfalls
Lessons distilled directly from verified OSHWHub boards and post-mortems:
- **Mechanical Keyboards & Multi-Module Devices (e.g., 瀚文 / Dial / RGB Matrix)**:
  - Use shift registers (`74HC165`) or clean Row/Col diode matrices to avoid sprawling MCU fanouts; widen `5 V` bus to `WS2812` RGB chains to prevent end-of-chain color shift/brownout.
- **E-Paper / Display Terminals**:
  - Keep booster high-voltage rails (`±15 V` charge pump inductor/diode/caps) tight around the display driver IC and far from analog/low-power `Iq` paths; watch pull-up leakage currents in sleep mode.
- **Logic Analyzers / Portable Instruments (`FX2LP` / `RP2040` / Oscilloscopes)**:
  - Match parallel/high-speed capture bus lengths (`Skew` control) and place input ESD/series-limiting networks right at the probe header before fanning into the IC.
- **Common Open-Source "Gotchas" to Audit Before Fabrication**:
  1. **Transient Peak Current**: Don't size an LDO by average current alone—`ESP32` Wi-Fi TX peaks hit `500–700 mA` and brown out `150 mA` (`XC6206`) LDOs; use `>= 500 mA` LDO + `10–22 µF` bulk MLCC right at `VDD`.
  2. **5V Tolerance (`FT`)**: Verify MCU pin `FT` ratings in the datasheet before connecting `5 V` sensors/OLEDs; add level shifters or series protection where non-`FT`.
  3. **USB Type-C `CC1`/`CC2`**: Always include separate `5.1 kΩ` pull-downs on `CC1` and `CC2` (sink), otherwise C-to-C PD cables deliver `0 V`.
  4. **Auto-Reset (`DTR`/`RTS`) Timing**: Keep standard reference transistor/resistor/cap values for `CH340`/`CP2102` auto-download circuits and preserve manual `BOOT`/`RST` buttons as fallback.
  5. **3D Collision & BOM Availability**: Check 3D height interference (headers vs. Type-C vs. battery connectors vs. enclosure walls) and verify LCSC stock before locking footprints.
