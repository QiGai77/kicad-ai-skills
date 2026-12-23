# Schematic capture

Read [Parts](parts.md) first. Trace inputs, outputs, power and faults per block. For new designs validate power and critical interfaces before duplicating channels.

## Capture and inspection

1. Organize sheets by power and signal flow. Show interfaces, domains, revision and destinations. Check ports by instance path for repeated sheets. Distinguish local, global and hierarchical labels.
2. Check physical pin numbers, supplies, grounds, exposed pads, unused units, reserved pins, reset and mode pins. Mark only pins that may be left open as unconnected.
3. Use wires and junctions for electrical connections. Use graphics for frames. Highlight doubtful intersections and check pin endpoints. Expand buses and check indices, polarity, merged names and unintended joins between repeated channels.
4. Keep references, values, direction and necessary notes legible. Store long part numbers as fields and select them explicitly for export. Mark startup defaults, addresses and mutually exclusive options. Inspect each PDF or SVG page for clipping, overlaps and print readability.

| Circuit | Ask | Evidence |
| --- | --- | --- |
| Power | Where can energy enter, including reverse paths and powered-off ports? | Trace every load back to its source, enables, protection and recovery |
| Controller | Do reset, boot, clocks, programming or debugging compete? | Compare reset and runtime modes, pulls and firmware map |
| Ports | Are direction, thresholds, termination, addresses, wiring and reference compatible? | Pin-to-net table in mating view, including harness |
| Sensing | Which side is sensed? What happens under faults? | Feedback, reference, Kelvin connections and protection paths |

For undriven power inputs trace the physical source first. Consider [PWR_FLAG](https://docs.kicad.org/10.0/en/eeschema/eeschema.html#pwr_flag) only for a genuinely supplied net lacking a declared power output, such as passive connector power. Check duplicate drivers before adding flags. Check signal direction and continuity separately.

## Synchronize the board

After annotation, part selection, DNP and footprint mapping, run [ERC and netlist export](check.md). Update PCB from schematic. Preview additions, deletions, replacements, relinking and net changes. Unexpected mass recreation calls for checking UUIDs, sheet paths and reannotation. Inspect mechanical parts, locks and board-only items individually.

For graphics-only edits compare sheet instance, reference, pin, net and electrical type before and after. Accept only intended functional changes. Reload and export before checking PCB parity.

## KiCad 10 frame example

Insert these objects at the schematic root outside `lib_symbols`. Coordinates are in mm. Adapt bounds to available space and assign a fresh UUID per object. Preserve unknown fields with an editor or parser. Reload and inspect the export.

```scheme
(rectangle (start 20 20) (end 85 65)
  (stroke (width 0.3) (type dash) (color 65 114 143 1))
  (fill (type none))
  (uuid "c63679cd-fd88-402d-a773-54f2884d480a"))
(text "POWER / 3V3" (at 24 25 0)
  (effects (font (size 1.75 1.75) (bold yes)) (justify left))
  (uuid "0181b524-beb4-452e-a699-d0bbca213d4e"))
```

## Freeze functional checks before drawing

For each required function record its source, values, supply and return, clocks, enables, reset, pin mapping, both sides of series parts and fault state. Distinguish functions inside modules from circuitry required on this board. Flag omissions. Try a negative case by swapping expected P/N in a test manifest while preserving the source.

With the repository, highspeed_review.py reads functions entries containing source, parts (reference to value) and nets (net name to a list of reference.pin keys). Compare XML and PCB against independent expectations and inspect global pin differences. Report uncovered requirements. Expectations derived from an existing board test regression only. Missing requirements cannot be inferred from agreement. Verify firmware, timing, startup, protection thresholds and functional behavior separately.
