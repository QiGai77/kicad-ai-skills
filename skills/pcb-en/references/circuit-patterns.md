# Circuit design patterns

Use these as review and selection patterns for civilian electronics and educational boards, not ready-made schematics. Validate the exact device suffix, package, revision and operating conditions. The calculations are first-order budgets, not substitutes for manufacturer calculations, routing constraints or measurement.

## 1. Select and adapt references

Start with manufacturer datasheets, pin tables, recommended operating limits, example circuits, application notes, errata and evaluation boards. Then search [JLC Open Hardware Plaza](https://oshwhub.com/) and open-hardware repositories. Compare supply, loading, connector role, speed and manufacturing approach before adopting a design. Stars, renders or zero DRC findings are not evidence of suitability.

Record the URL, fixed revision, license, files inspected, specific references/nets/values and unverified items. Keep evidence levels separate:

- **Discovery/description:** project description, author statement or BOM only; do not claim native design review.
- **Native files:** actual schematic, PCB or Gerber revision inspected, with concrete net/pad/constraint observations; suitability still needs review.
- **Physical evidence:** reproducible conditions, instruments, raw readings and reports establish measurements for that project only. Revalidate new designs.

Check licenses before copying any file; distinguish reference, adaptation and original work. Do not redistribute drawings, assets or trademarks without checking permission. An existing reference may contain errors or assumptions valid only for its own component revision.

For each functional block provide:
- Exact part/pin/package mapping; supply, logic levels, direction and unpowered state of each port.
- Electrical budget: voltage extremes, temperature, tolerances, peak current, thermal and transient constraints, calculations and assumptions.
- Layout budget: critical loops, component and pad locations, plane continuity, routing channels, copper/via limits and thermal paths.
- Test points, safe bring-up sequence, expected readings and stop conditions. Mark untested items as such; never upgrade a calculation, simulation or DRC result to physical validation.

## 2. STM32 minimum system

- Verify actual VDD/VSS, VDDA/VSSA, VREF, regulator/VCAP pins if present, boot and reset for the selected SKU and package. Use the device-specific decoupling network; do not copy an F4 VCAP arrangement indiscriminately to F1/H7.
- Cross-check alternate functions, pin assignments, clock and reset against datasheet and firmware resource table; check DMA/timer/interrupt sharing. Provide accessible SWDIO/SWCLK/GND/target reference and NRST as needed. Do not blindly tie power from the target and debugger together.
- Approximate symmetric crystal load capacitors as `C1=C2≈2(CL−Cstray)`; confirm actual ESR, drive, stray capacitance, oscillator requirements and startup. Keep crystal connections local, away from switch nodes. Verify minimum rail at MCU under tolerance, wiring loss and transients, not just absolute maximum ratings.
- Place MCU, individual supply bypass capacitors and crystal first, then connectors based on actual pin escape. Maintain continuous nearby ground and avoid a shared distant decoupling return.
- Bring up using current limiting; check rail and reset readings, SWD chip ID, firmware loading, cold startup, clock and each peripheral (including ADC reference).

Primary source: [ST AN4488, specifically the STM32F4 hardware guide](https://www.st.com/resource/en/application_note/an4488-getting-started-with-stm32f4xxxx-mcu-hardware-development-stmicroelectronics.pdf). Select the correct guide for any other family.

## 3. USB-C (ordinary USB 2.0 data/power)

- Specify DFP/UFP/DRP, source/sink, speed and power. Type-C shape does not imply PD. A fixed 5V sink receptacle implements separate Rd on CC1 and CC2, nominal 5.1 kΩ, or an appropriate controller; never short CC pins. Map both orientations' USB2 D+/D− pins to the correct matches and check physical connector pad numbering. PD, SuperSpeed and dual-role designs require their own architecture/specifications.
- Current draw must respect actual detected source capability and USB operating conditions. For USB plus external power, document backfeed prevention, source selection, hot-plug, current limits and unpowered states. Do not attach VBUS directly to 3.3V IO. Keep ESD protection and its return close to the port; respect its capacitance at the chosen data rate.
- Use actual stack-up and manufacturer impedance calculation. USB2 high-speed nominal differential impedance is 90 Ω; account for speed and allowed tolerance. Keep stubs short, escape symmetric and reference plane continuous; review return transitions when changing layers. Do not route data in a power-only port.
- Test both orientations, C-C and applicable A-C cables, hot plug, multiple power states, load and temperature. Data ports require enumeration, data integrity and applicable compliance checks.

Primary sources: [USB-IF Type-C R2.5 specification](https://usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-25), [TI TUSB320](https://www.ti.com/product/TUSB320).

## 4. Single-cell lithium-ion charging and power path

- Verify the **cell** chemistry, termination voltage, capacity, rated charge current, temperature limits and protection. 4.2V lithium-ion is not interchangeable with higher-voltage cells or LiFePO4. A protected pack still needs correct polarity, applicable protection and a secure connector. Prefer qualified protected batteries and established charging modules for novice builds.
- Charging, pack protection and system power-path management differ. Directly paralleling a load on BAT can interfere with charge termination. For simultaneous charge and operation choose a device with documented power-path behavior, e.g. BQ24074, and apply its exact mode, input-limit, sensing and thermistor requirements. A charger alone is not a complete battery management system.
- Estimate linear charger dissipation as `P≈(VIN−VBAT)·ICHG` and budget system output separately. `TJ≈TA+P·θJA` is only an estimate; PCB copper and airflow affect actual thermal behavior. Charge current is bounded by cell capability, supply limits and thermal budget, not merely the IC maximum.
- Give input/battery/system supply distinct nets and place decoupling locally; thermal pad and paste pattern must meet device and assembly guidance. Route cell sense and NTC away from heat/noise.
- Validate with current limiting, safe dummy loads/battery simulation first; actual cell tests require appropriate supervision, temperature and fault protection. Check transitions, charge termination and temperatures. Do not directly short an unprotected cell as a test.

Primary sources: [TI BQ24074](https://www.ti.com/product/BQ24074), [BQ24074EVM](https://www.ti.com/tool/BQ24074EVM).

## 5. Brushed motors for classroom robots or desktop mechanisms

- Obtain motor voltage, running and stall current (manufacturer data or controlled measurement), encoder logic, maximum supply voltage and braking requirements. Approximate `Istall≈VM/Rwinding` and account for winding temperature and driver drop. Don't size from no-load current or treat transient peak driver ratings as continuous ratings.
- TB6612FNG is one candidate, not a default. Check its individual logic and motor supply, input/STBY state at reset or disconnected controller, truth table, protection and regenerative-energy handling. Leads, motor and decoupling can create overshoot/noise.
- Place local supply bypass, short and adequately sized power/return paths, and keep encoder/control paths away from power loops. Check terminal and wiring ratings; do not sacrifice return current or thermal performance to reduce vias.
- Start at low power with mechanical hazards removed, current limiting and appropriate load. Check stopped state, direction, stop behavior, supply droop and sustained thermal behavior.

Primary source: [Toshiba TB6612FNG datasheet](https://toshiba.semicon-storage.com/info/TB6612FNG_datasheet_en_20141001.pdf?did=10660).

## 6. Buck converters

- Specify VIN range/transient, output tolerance and load steps, efficiency, idle current, switching frequency, temperature. Check minimum on/off times and dropout. Select exact device and compensation/power-stage architecture.
- Ideal CCM estimates: `D≈VOUT/VIN`, `ΔIL≈(VIN−VOUT)D/(L·fsw)`, `IL,pk≈IOUT,max+ΔIL/2`. For 12→5 V, 1 A, 500 kHz and 0.3 A target ripple, ideal L≈19.4 µH; this is not a production part selection. Check VIN extremes, tolerances, current limit, inductor saturation, temperature and compensation. First-order ripple `ΔV≈ΔIL/(8·fsw·Ceff)+ΔIL·ESR`; use effective capacitance under bias/temperature and separately evaluate load steps and control dynamics.
- Place input capacitor and high-di/dt loop, catch diode/synchronous switches, inductor and output capacitor before feedback. Keep switching node compact consistent with current/thermal requirements, away from ADC/clock and feedback. Use actual manufacturing copper and via geometry.
- Measure extremes, startup, overload, load steps, efficiency, ripple and temperature. Use appropriate short probe grounding for ripple; validate EMC and loop stability as required separately.

Primary sources: [TI SLVA477 buck power-stage calculation](https://www.ti.com/lit/an/slva477b/slva477b.pdf), [BUCK-CONVCALC](https://www.ti.com/tool/BUCK-CONVCALC).

## 7. Op-amp and ADC analog front end

- Start from sensor impedance, signal amplitude/common-mode/bandwidth, ADC reference, supply and error target. Verify common-mode and output swing under actual load and temperature; rail-to-rail does not mean zero headroom. Budget bias-current and offset effects, gain, noise, reference errors, ADC linearity and protection leakage.
- Ideal noninverting gain `1+Rf/Rg`, first-order cutoff `1/(2πRC)`, ADC LSB `FSpan/2^N`. For first-order full-scale step settling within half LSB, `t≥(N+1)ln2·R·C`. A true SAR input has a switch, sampling capacitor, charge kickback and amplifier stability constraints; use actual datasheet/model and test. Delta-sigma conversion/filter settling differs, and PGA full-scale is not an absolute pin limit.
- Check protection capacitance/leakage, reference bypass and continuous analog return. Place sensitive inputs/reference away from switching loops; consider differential or Kelvin connections where justified. Don't split ground automatically based on AGND/DGND labels.
- Validate zero/mid/full scale, noise, sample rate, channel switching, drift and reference changes; test ENOB/SNR, distortion and antialias effects where relevant. Nominal resolution does not establish accuracy.

Primary sources: [TI SBAA531 SAR input model](https://www.ti.com/document-viewer/lit/html/SBAA531), [ADS1115](https://www.ti.com/product/ADS1115) (delta-sigma example).

## 8. Reference evidence

Native board revisions inspected on 2026-12-22 (EAGLE XML board/signals or KiCad pad/net data). No design files copied; not DRC-tested or physically verified. These observations identify review targets and do not establish the reference as error-free.

| Pinned source and file | Observed data and review lesson |
| --- | --- |
| [Adafruit STM32F405 Feather](https://github.com/adafruit/Adafruit-Feather-STM32F405-Express-PCB/tree/f10cfb45e79fb9163b55f375cafa664dbac05268), `Adafruit Feather STM32F405 Express.brd` | VCAP1 joins U$3.31/C9.1, VCAP2 joins U$3.47/C12.1, neither has vias. Inspect localized supply connections; do not copy capacitor requirements to other models. |
| [SparkFun USB-C Breakout](https://github.com/sparkfun/USB-C-Breakout/tree/c37b0849e0db8a6f9a3df06f9301f303fe85cd8f), `Hardware/USB-C-Breakout.brd` | CC1 and CC2 independently join R4 and R1 (5.1k), with opposite ends grounded. Check both orientations; not a PD design. |
| [Adafruit BQ24074](https://github.com/adafruit/Adafruit-BQ24074-PCB/tree/844404b10e1a87820ee9cb9024d85f67f4bc4bfd), `Adafruit_BQ24074.brd` | USB input VUSB differs from internal VBUS, connected via D2; SYSOUT is on OUT separately from BATT. Review power-path separation. |
| [ANAVI TB6612](https://github.com/AnaviTechnology/anavi-tb6612/tree/3e12c15ee733341233bc517981a958e2762468d9), `anavi-tb6612.kicad_pcb` | C1/C2 and C3/C4 pairs are 10µF/0.1µF on motor and logic supply networks respectively. Confirm actual ground and return path in new designs. CC BY-SA 4.0; observations only. |
| [SparkFun MOSFET Power Switch & Buck](https://github.com/sparkfun/SparkFun_MOSFET_Power_Switch_and_Buck_Regulator_Low-Side/tree/667aa8e33875d053f18dd420d01669afdfa07208), `Hardware/*.brd` | LMR14203, 15µH inductor and D4; 3.3V joins L1.P$2 and output C12/C15. Examine loop/placement partitioning; not a synchronous buck template. |
| [Adafruit ADS1X15](https://github.com/adafruit/ADS1X15-Breakout-Board-PCBs/tree/5aa7dbfdd92692a7751740b0f622606c2ff9ca55), `Adafruit_ADS1115_16Bit_I2C_ADC.brd` | ADS1115, FB1/FB2 and two 1µF capacitors. Examine its filtering/ground connections; ferrites are not guaranteed to improve a different analog return. |

JLC Open Hardware Plaza candidates (**indexed description only**, direct page access was unavailable; not native-file or physical validation):
- [STM32F103 minimum system, lennone](https://oshwhub.com/lennone/stm32-minimum-system-board): author describes CH340, ST-Link, OLED and linear regulator.
- [STM32F103C8T6 with DAPLink](https://oshwhub.com/jing-zhong-bao-guo/STM32F103CXT6zui-xiao-ji-tong): author describes Type-C programming and virtual serial port.
- [Single-cell 3.7V charger](https://oshwhub.com/hujs/zi-zhi-bat-charger): author reports charge-completion voltages; verify exact SKU, cell and measurement data.
- [TB6612 DC motor/servo board](https://oshwhub.com/lbl123/tb6612-dian-ji-qu-dong-gai): project category and BOM discoverable; power, protection and return paths not inspected.

Compare at least two relevant projects/evaluation boards for each new design; document why a candidate is not a fit instead of forcing reuse.
