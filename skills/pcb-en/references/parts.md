# Part selection and trade-offs

Start with choices that constrain the entire board, including power architecture, processor package, interfaces, antennas and height-limited modules. For a single substitution follow only the affected references and dependencies. Read the [design inputs](plan.md) and current BOM first. Preserve locked parts and pin assignments.

## Circuit planning

**Recognize intent without a keyword.** “I want a line-following car”, “How should I power this board?” and “Help me choose a motor driver” all qualify. For review, troubleshooting or theory alone, stay with that task.

1. **Start with a short idea.** Read the conversation and supplied materials. Sum up the goal in one sentence, suggest an initial approach and ask only the most consequential question. Do not require a specification or BOM.
2. **Ask in everyday terms.** Ask about use, parts on hand or observable behavior. Explain a recommendation and its trade-off. Offer two common options when helpful and accept other answers. Look up facts available from photos, markings, project files or datasheets.
3. **Adapt to each reply.** Keep confirmed constraints. If the user is unsure, rephrase, ask for an accessible clue or compare provisional options under explicit assumptions. Leave missing critical ratings open and defer final part choices.
4. **Deliver as soon as possible.** For a whole board, give a functional block diagram, power paths and interfaces, then key parts, costs and checks. Limit substitutions or subsystem requests to the affected scope. If asked for an immediate plan, skip questions and state assumptions. Leave project files untouched for plan-only requests.

**Optional preferences** can arrive at any point. Default to one question per turn and favor lower redesign risk among feasible options.

| Setting | Behavior |
| --- | --- |
| Scope | Whole board, subsystem or part. Preserve fixed modules, interfaces and boundaries |
| Pace | One question, up to N per round or all independent questions together. At a total question limit provide a provisional decision |
| Trade-offs | Separate mandatory, preferred and acceptable. Rank cost, size, idle power, lead time, assembly and engineering effort in the user's order |
| Sourcing | Quantity, currency, per-board or batch budget, inclusion of fabrication and assembly, supplier, date and approved alternatives |
| Output | Recommendation, comparison, BOM or continuation into design. Explain if there is no suitable alternate |

### Each round

1. **Find facts first.** Inspect project files, parts, datasheets and supplier listings. Track confirmed decisions, sources, provisional assumptions and open decisions. Mark unavailable live pricing unknown. A preferred supplier does not establish stock.
2. **Follow dependencies.** Prioritize decisions that eliminate architectures. Source and load drive power topology, roles and rates drive controllers, mechanics and assembly constrain packages, then compare sourcing. Adapt to the project. Defer anything dependent on an unanswered question.
3. **Wait for a reply.** Never infer consent. If the user wants several questions at once, number independent questions. Clarify only material ambiguity.
4. **Update the plan.** Record decisions and effects. Skip resolved or irrelevant questions. If an upstream choice changes, reopen affected branches only. Revisit power, pins, packages, cost and validation. Present incompatible requirements and the smallest viable adjustments before relaxing anything.
5. **Close the interview.** Deliver the comparison when no remaining question changes feasibility or ranking. On a stop, skip or question cap, deliver provisional results. Distinguish architecture chosen, part verified and ready for capture. Stop at selection if that was the request. If approval before drawing was agreed, wait for it before editing.

### Example · USB hub

> You asked for “100 W charging” on a four-port USB 3 hub. To reuse a 100 W adapter, I recommend treating 100 W as the total input budget. The hub itself, downstream devices and conversion losses reduce the power available to the host. A sustained 100 W to the host would require a higher input budget or a separate supply. Shall we use 100 W total input?

If accepted, ask for required simultaneous downstream power next. If full host power is required, settle whether upstream power can change first. Defer power component commitments until the budget closes. See [domain rules](rules.md).

## Selection brief

Summarize confirmed requirements and material assumptions. Screen hard limits before comparing candidates under identical quantities, operating points, currency and cost scope. List unresolved hard limits separately. A weighted score cannot compensate for a failed requirement. Give a supported primary choice per critical function and a credible alternate when available.

| Function / ref | Primary and evidence | Alternate and impact | Sourcing and checks |
| --- | --- | --- | --- |
| One row per function | Full MPN, package, key margins and datasheet page | Full MPN, drop-in, board change, firmware change or unverified | Quantity, supplier ID, unit cost, date, gaps and next action |

Give known per-board subtotal, unpriced items and batch estimate. State inclusion of support components, PCB, assembly and shipping. Partial prices cannot establish budget compliance. Explain the trade-off and what would reverse the recommendation. Update power tree, pin map, footprints, constraints and open issues before [capture](schematic.md).

## Part and substitution checks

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


Consult the relevant [Circuit patterns and reference designs](circuit-patterns.md) and check applicability against the actual part and datasheet.
