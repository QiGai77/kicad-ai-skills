# Critical path design methods

Start with [domain checks](rules.md) for device and interface sources, then select relevant sections below. These methods map circuit relationships to actual placement and copper. Write values and their sources in the [constraint record](constraints.md); do not copy distances, via counts, widths or layer counts from unrelated boards.

## Plan corridors before connecting airwires

Mark critical endpoints, required intermediate devices, branches, returns and allowed layer transitions in the floorplan. Fix mechanical anchors first, then compare local loops and bundle entry/exit directions. When loops overlap, references conflict or breakouts compete, reconsider placement and corridor allocation instead of solving each shortest path independently and joining the results with vias and meanders. Use generic autorouting for ordinary nets with reserved space; design critical structures with explicit paths and constraints.

## Clocks and decoupling

### Crystals and small-signal oscillators

Start from the actual XI/XO terminals and place the crystal and load capacitors according to device topology. Orient each capacitor toward its own connection node, considering actual branch and ground lengths rather than component-center distance. Route the complete local loop before other nets. Follow oscillator guidance on returns and keepouts, accounting for parasitics, startup margin and adjacent switching fields.

Measure individual load branches, ground connections to the reference conductor and adjacent copper. If a main route appears short but a load branch detours, turn or move the capacitor toward its actual connection side and reroute that branch rather than shortening the other leg.

### Local decoupling for fine-pitch packages

Do not treat decoupling as evenly distributed capacitors around the chip. Use the pin table to identify supply pins/balls requiring local capacitors by domain. Based on the recommended quantity and PDN target, assign capacitors to the pin groups they actually serve; look for omissions and excessive sharing. Orient capacitors and plan their escape before ordinary signals. Compare suitable backside placement, approved via processes and power layers when necessary.

Trace supply ball to capacitor terminals and return conductor, identifying shared necks and common-via inductance. Measure copper-pad edge distance and actual connection rather than package proximity. A nearby capacitor routed through another capacitor still merits rearrangement. Do not mandate one capacitor per ball or via-in-pad everywhere; group, count and process depend on the device.

## Analog and external protection

### Kelvin sensing and low-noise differential paths

Distinguish load-current terminals, true sense terminals and controlled voltage nodes. Sense at the prescribed locations without sharing copper whose load-current drop would cause error. Route input conductors in a paired corridor, minimizing local uncoupling, asymmetry and unequal noise exposure; position filters according to the actual amplifier input topology.

Trace each sense terminal to the amplifier, checking attachment, parallel intervals, spacing, return and both sides of filters. Equal overall lengths do not establish precision if the legs are far apart or tapped arbitrarily on a load-current trunk. Fix the sense point first, then the local loop, then length if needed.

### ESD, surge and protection networks

Use interface references to establish the correct protection, series resistor, filter and return order. For a clamp layout that requires routing through a pad, make the entrance physically pass through that pad before the protected area rather than connecting a distant shunt branch. Keep the clamp return short, low-inductance and consistent with the chassis/signal ground scheme; avoid coupling back into the protected path.

Trace every entrance-to-load path through the actual copper connectivity graph. For a required node, remove it in the graph and test downstream reachability for bypasses. A shunt TVS is not a series device; apply this test only where the specified geometry requires passage through its pad. Verify discharge path and actual entrance-to-clamp distance. Shared net names and zero DRC are not proof of protection.

## Power, current and heat

### Switching regulators

Draw currents in each switching state to identify the fastest-changing outgoing and return paths. Place bypass capacitors, switches, rectifying devices and return in relation to these loops. Preroute high-di/dt loops compactly; control switch-node copper area while accounting for current and heat rather than maximizing or minimizing area blindly. Take feedback from the prescribed regulated output node, place division and compensation appropriately, and avoid inductor and switching fields.

Measure the actual commutation-loop sections, switch-node copper area and power bottlenecks at named pads. Trace feedback to its true takeoff. If a branch near the inductor senses unwanted voltage drop, relocate the physical sense point before shortening the feedback trace.

### Power bridges and gate drives

For each driver channel arrange its output-to-gate and corresponding source/driver return as a local loop; place bootstrap, supply bypass and power paths according to the devices. Keep drive and return close without unintentionally including shared power-path impedance. Coordinate return and power corridors when placing, rather than routing from gate alone.

Inspect outgoing and real connected return, local reference connections, coupling to switching fields and driver supply loops. Where return uses poured copper, prove continuity and attachment; a drawn GND zone is not a verified return. Check ringing, Miller effects and switching loss as required by the devices; geometry is not electrical validation.

### Wide copper and high-current sharing

Map terminals, protection, power devices, shunts, return and layer transitions as series/parallel current paths. Reserve pad neck, thermal spoke, via group and connector space when designing broad trunks. Count a layer as a parallel path only if actually connected at both ends; assess transitions and sharing instead of directly adding theoretical maximum current for every layer.

Use actual filled geometry to locate bottlenecks along the entire path, recording worst section, position, copper thickness and attachment conditions. For irregular copper prove connected polygons or conservative continuous coverage rather than sampling the widest point. Check full return and terminal paths as well as voltage drop, temperature, fault current and assembly. Correct uncertain necks, transitions or placement before enlarging arbitrary copper areas.

### Exposed lands and heat spreading

Verify exposed-pad net and reference land structure; identify which vias can form effective heat paths. Where approved, place effective vias inside actual land copper and inspect solder wicking, fill, cap and paste windows. If via-in-pad is unavailable use a fabrication-approved alternative heat path. Do not maximize via count for its own sake.

Classify local thermal vias by drill position and actual land edges. Trace each via to target copper layers, including thermal spokes and disconnected copper. Count spreading area only where connected to the heat source; all GND vias, zone outlines and remote isolated copper are not evidence. Keep fabrication and thermal conditions pending if unknown.

### Isolation domains

Establish barriers and bridging components from insulation requirements, treating the barrier as a structural condition on every relevant layer. Isolated supply bypasses belong close to their corresponding terminals with loops contained in their domains. Inspect connectors, drills, hardware, under-component copper and slots; routing congestion is not permission to intrude.

When requirements concern cross-layer projections, measure spacing and overlap between actual copper in the two domains, including pads, vias and filled polygons. Independently verify three-dimensional clearance, creepage along surfaces and material assumptions. An empty strip on the front does not prove inner layers stay clear or establish withstand performance.

## Synchronous and differential high-speed channels

### DDR and synchronous multi-bit buses

Group signals from controller and memory guidance; establish separate topology and propagation budgets for data/strobes, command/address, clocks, termination and reference voltage. Let endpoint and pin order determine escape directions and reserve similar propagation conditions within a group. Treat differential clocks or strobes as paired structures. Complete group routing in planned corridors before compensating actual delay.

Account for package, layer velocity and vias; equal physical lengths on different layers are not equal time. Inspect worst pairs/groups, reference planes and local discontinuities. If tuning requires extensive tightly packed meanders, reconsider placement, corridor or layer choices. Swap signals or use another timing strategy only when the relevant interface permits it.

### Joint routing of differential channels

Start with a common corridor and plan paired breakout, section reference layers, gap and transition positions. A centerline offset can provide candidate geometry; resolve corners, pad escape and copper clearances afterward. Check actual via spans, relative positions and returns, not just count. Tuning and transitions must not sacrifice coupling.

Measure the complete source-to-load path by sections. When a net has branches, exclude unrelated total copper length. Compare section spacing, same-layer intervals, uncoupled sections, via spans and reference. Inspect foreign copper between legs, including otherwise useful ground vias. Equal length, via count and zero DRC do not individually establish a good pair. Actual stackup and channel models are still needed for impedance and delay.

### Ethernet: magnetics, branches and shielding

Treat the complete PHY–matching/protection–magnetics–connector channel as the design object. Reserve necessary center-tap and other branches according to actual topology. Place paired breakout and inline/shunt devices before terminations, grounds and shielding. Avoid unnecessary asymmetry; branch position, length and return depend on the reference circuit.

Measure paired escape, vias and each actual stub. Assess coupling/shielding at interlayer crossings from actual reference conductors, not just apparent separation in a 2D image. Check both sides of magnetics for reference and isolation and the prescribed shield connection; do not casually bridge with digital ground. Findings depend on PHY, cable and EMC conditions.

### HDMI, displays and multi-pair links

Before assigning layers, consider corridor width, interpair spacing, connector pins, protection arrays, inline parts and specified references for all pairs together. Break out and transition each pair together while reserving space between pairs; do not optimize one at the expense of the bus. Sum true sections across inline parts and distinguish intra-pair and inter-pair timing requirements.

After refill, overlay full trace width on its adjacent filled reference copper. If a route crosses a split, antipad chain or other void, prefer changes to the path, layer or reference geometry. A perpendicular crossing by both legs is not itself sufficient proof of a return. Fixed interface coordinates must remain fixed through import. Any justified exception is specific to that board.

### USB SuperSpeed, muxes and connector branches

Draw the actual channel sections from port through mux, AC coupling and protection to connector for both orientations and operating modes. Verify common and mode-specific sections separately; do not create arbitrary branches by treating them as an ordinary multi-terminal net. Plan multiple pairs, transitions and corridors together, considering USB 2 and other aggressors too.

Measure local breakout, skew, paired transitions and actual reference coverage section by section. After filling copper or adding ground vias, recheck the inner corridor: extra ground copper can alter coupling and impedance. Where intrusion occurs prefer moving it outside the pair while preserving required return, then retest adjacent signals and ground. Matched trunks alone do not verify short sections around a protection array.

## RF feed and matching

Select target impedance and transmission cross section from frequency, electrical length, actual stackup, materials and copper thickness; distinguish transmission sections, short connections and matching nodes. Arrange series devices along the main path and required shunt devices near their actual node with short ground. Follow part and antenna recommendations for coplanar ground, keepout, ground vias, test ports and transitions. Avoid unnecessary transitions and unjustified branches.

Inspect width, gap, corners, reference continuity, vias and matching topology per section. Short links may use a different cross section, justified by electrical length and parasitics. Review both legs of balanced paths; ordinary thin traces or a fixed width are not a verified impedance. Without appropriate EM models or measurement, report geometry and calculation status only.

## Use measurements during design

Measure pad and loop geometry after local placement; check topology, vias and reference after each critical bundle. Recheck neighbors after ordinary routing and refill. Prefer native copper polygons, layer-aware path graphs and pad geometry to guesses from renders. Record worst value, location, coverage and simplifying assumptions; retain unverified items when evidence is incomplete.

After autorouting or exchange-format import, check fixed coordinates, orientations, pad/net mappings, outline, stackup, keepouts and rules. Empty SES, missing imported routes, rounding and differing keepout semantics are tool problems, not reasons to change the original constraints.

Correct electrical and manufacturing issues before reducing ordinary-signal vias, detours and bends. Preserve the failed revision and repair identified during independent review, return to the earliest affected stage and retest. Actual engineering evidence matters more than an aggregate score; see [checks](check.md).
