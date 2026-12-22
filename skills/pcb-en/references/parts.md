# Parts, footprints and budgets

Resolve parts that constrain the whole board first. Start with processor package, connectors, power devices, crystals, antennas and height-limited modules.

Record reference, full manufacturer part number and suffix, datasheet revision and page, land pattern, availability and lookup date. Keep supplier IDs separate. Mark unconfirmed availability explicitly. Check substitutes for pinout, thresholds, power, reset state, timing, fit and software compatibility.

| Part | Inspect | Evidence |
| --- | --- | --- |
| IC | Cross-probe every physical pin through symbol, pad and net. Include hidden pins, power units, exposed pad, NC and reserved pins | Pin table, application circuit and package view. Distinguish optional, forbidden and required connections |
| Connector | Mating and solder views, pin 1, pegs, shield, stakes, overhang and travel | Mating drawing, cable direction and tolerances |
| Passives | Effective capacitance at bias and temperature, resistor voltage and pulse power, inductor saturation and heating | Specific series curves under peak, sustained and ambient conditions |
| Protection | Normal range, trip window, clamping, energy, recovery and downstream limits | Fault waveform and datasheet. List recommended conditions separately from absolute maxima |

For new footprints verify datums, pitch, dimensions, pad shapes, numbering, finished hole size, plating and slots. Inspect mask, paste, assembly drawing, silk, courtyard and model offset. Reload the project library and check at actual scale. Verify numbering independently of the render.

## Worst cases

- Calculate simultaneous output power. For switching supplies estimate `Iin ≈ Pout / (Vin × η)` using efficiency at that point, then check inrush and limiting. For an LDO estimate `P ≈ (Vin − Vout) × Iout + Vin × Iq`. Check headroom, startup, package and board cooling.
- Include connectors, fuses, switches, traces, vias and return resistance. Use `ΔV = I × ΣR` and `P = I²R` to locate bottlenecks. Check actual current sharing. State copper, ambient, airflow and thermal model source.
- Compare worst-case driver VOH/VOL with receiver VIH/VIL, maximum input, injection while off, pin mode and pull-up domain. Check sink current and rise time for open-drain buses. For STM32 check the specific pin and [AN4899](https://www.st.com/resource/en/application_note/an4899-guidelines-for-gpio-hardware-settings-and-lowpower-consumption-on-stm32-mcus-stmicroelectronics.pdf).
- Combine tolerances that can coexist. Cover nominal, boundary, fault and recovery states. Show calculation, units, margin, omitted effects and validation plan. Keep typical and guaranteed values distinct.

**Example** At 2 A and 80 mΩ maximum round-trip resistance, drop is 160 mV. A 4.90 V minimum source delivers only 4.74 V against a 4.75 V requirement. Resolve the 10 mV static deficit before validating transients.
