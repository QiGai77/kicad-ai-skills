# Domain checks

Select only circuits present. Start with the actual part revision, suffix, package and quoted stackup. These sources illustrate methods. Identify assumptions that do not transfer between devices. Put limits, conditions and citations in the [decision record](plan.md).

## Power and protection

**Buck, boost and LDO** Draw paths in each switching state and identify current changes. In a buck minimize the commutation loop between input bypass and switches. Re-evaluate the output-side loop in a boost. Control switch-node coupling and route feedback from the prescribed sense point away from switching fields. Follow device guidance for AGND and PGND. For LDOs check effective output capacitance, ESR, dropout, reverse current and heat. Deliver annotated loops, worst load and margin. [TI AN-2155](https://www.ti.com/lit/an/snva638a/snva638a.pdf)

**Batteries and charging** Confirm chemistry, series and parallel counts, cell charge and discharge limits, temperature range and protection responsibility. Map charging, loaded operation, removal, undervoltage, reversal, overload and sensor faults. Inspect charge regulation, independent protection and power-path switching separately. Leave safety conclusions open without cell data and protection ratings. [TI charging considerations](https://www.ti.com/lit/ml/slyp818/slyp818.pdf)

**Motors and bridges** Trace commutation, gate drive, sensing and regenerative energy separately. Check dead time, default off state, faults, MOSFET safe operating area and bus energy absorption. Use specified shunt sense pads and verify amplifier common-mode range. Mark bottlenecks, loss and thermal test points. [TI SLVAF66](https://www.ti.com/lit/an/slvaf66/slvaf66.pdf)

## Controllers, clocks and local buses

- Check every supply, regulator capacitor, reference, exposed pad, clock, reset, strap and debug pin by package. Verify oscillator load and startup margin with actual models. Follow required keepouts and ground treatment. Retain a programming recovery path. [RP2040 example](https://datasheets.raspberrypi.com/rp2040/hardware_design_with_rp2040.pdf)
- For I²C inventory all parallel pull-ups and supply domains. For a simple RC bus estimate the lower resistance bound from `(Vpullup − VOLmax) / IOL` and the upper bound from `tr,max / (0.8473 × Cbus)` for a 30% to 70% rise. Include worst conditions and tolerances. If bounds conflict, reduce capacitance or rate or reconsider segmentation. [TI SLVA689A](https://www.ti.com/lit/an/slva689a/slva689a.pdf)
- For SPI, UART, SDIO, displays and capture buses check levels, direction, chip selection, startup contention and setup/hold. Check keyboard ghosting and diode orientation, RGB end drop and reset, e-paper boost and sleep leakage. Provide a pin map, timing margins and test points.

## USB and high-speed paths

**Type-C, PD and hubs** Separate power role, data role and insertion orientation. Check integrated CC terminations, dead-battery behavior, VCONN, VBUS switching, overload and reverse flow. Trace USB 2 and SuperSpeed lanes in both orientations through muxes, transmitters, receivers and coupling capacitors. For each port record advertisement or contract, cable capability, loss, system load and shared budget. Distinguish charging and data ports. [TI CC selection](https://www.ti.com/lit/an/sdaa284/sdaa284.pdf) · [STUSB4500](https://www.st.com/resource/en/datasheet/stusb4500.pdf)

Example with a 20 V × 5 A input contract, 95% assumed conversion efficiency and 5 W internal load after conversion: 90 W total remains. Promising 100 W to the host plus loaded ports exceeds that budget. Define behavior for renegotiation, disconnects and faults.

**USB, Ethernet, HDMI, MIPI and PCIe** Extract impedance, tolerance, skew, loss, coupling and termination from the PHY and protocol revision. Check Ethernet magnetics, shield and isolation. Include connectors, protection, via stubs, branches, reference planes and aggressors. [Trace each return](routing.md). Use the actual stackup, channel models, eye diagrams or measurements as required. Fixed spacing alone cannot validate crosstalk. [TI interface guidelines](https://www.ti.com/lit/an/spraar7j/spraar7j.pdf)

**BGA, FPGA and DDR** Allocate bank voltages, differential pins, clock and configuration resources. Trial the tightest corner with pad, via, antipad and channel constraints. Use the controller guide for topology, termination, VREF, swapping and training. Check DQ against DQS per byte, clock against command/address separately, with package delay and layer velocity. Report budgets and worst deviation per group. [TI AM64x/AM243x example](https://www.ti.com/lit/an/spracu1a/spracu1a.pdf)

## Analog, RF and external ports

- **ADCs, sensors and audio** Derive protection, bias, source impedance, settling, filtering and reference decoupling from amplitude, bandwidth, noise and accuracy budgets. Locate switching returns relative to analog circuits. Follow device grounding guidance before splitting planes. [ADI MT-031](https://www.analog.com/media/en/training-seminars/tutorials/MT-031.pdf)
- **Radio** Distinguish PCB, module and external antennas. Use the exact installation drawing for keepouts on every layer, edge position and housing clearance. Check feed geometry, reference, matching and test port. Validate matching and performance with the battery, display, cables and housing fitted. [ESP32-S3 guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html)
- **CAN, RS-485, cables and ESD** Determine termination, bias, branches, isolation and common-mode range from topology. Trace discharge from connector through protection to return. Check clamp, capacitance, parasitics and bypass paths. Follow the actual transceiver reference for filter and protection order.
- **Isolation and high voltage** Identify product standard, insulation class, working and impulse voltages, pollution degree, material group and altitude. Evaluate creepage and clearance separately across layers, slots, hardware, shields and bridging parts. Escalate missing conditions to qualified review. [TI insulation guidance](https://www.ti.com/lit/ml/slup421/slup421.pdf)

## Thermal and special processes

Confirm the electrical net of each exposed QFN/DFN pad. Match thermal vias, fill and paste windows to thermal needs, solder loss and process capability. Record ambient, load, measurement point and steady state. [TI QFN/SON assembly](https://www.ti.com/lit/an/slua271c/slua271c.pdf)

For HDI, flex and rigid-flex get fabricator approval of materials, via spans, lamination, bend radius, dynamic life and stiffeners. Mark bends and transitions. Check trace direction, copper balance, stress concentrations, joint locations and vias. Label provisional designs pending process review.

## Commonly missed domain checks

| Circuit | What to establish from actual geometry |
| --- | --- |
| Clock | Measure each load and ground branch separately; apply device guidance on keepouts, loading and parasitics, not whole-net length. |
| BGA decoupling | Check supply pins/balls, domains, capacitor allocation and local loops; assess shared paths/vias while preserving escape and ground. |
| Kelvin/ADC | Sense at the specified sense pad or controlled node independently of load current; make filters and returns symmetric as the topology requires. |
| Buck/Boost/gate drive | Identify commutating and gate-drive outgoing/return loops by switching state; control switch-node area and verify actual feedback, bootstrap and bypass wiring. |
| High speed and DDR | Review complete channels, byte groups and timing including layer velocity and transitions; inspect coupling, foreign copper, reference and return. |
| RF and matching | Distinguish transmission lines, short links, series parts and shunt branches; derive cross section from actual stackup and check vias, ground and antenna clearance. |
| Isolation | Use applicable insulation requirements to check all layers, holes, barriers, under-component copper and required interlayer projections; planar spacing is not creepage. |
| QFN and thermal | Identify valid vias in the thermal land, actual connections to target layers and spreading copper; no release without required fill, stencil and temperature checks. |
| Power trunks | Inspect true minimum copper section across the entire path, parallel-layer attachment at both ends and transition sharing; static estimates are not thermal verification. |

These identify what to inspect, not universal distances, widths, via counts or temperature rise. Obtain values from the [constraint record](constraints.md). Do not transfer case-specific thresholds to unrelated parts, interfaces or fabricators.
