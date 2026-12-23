"""Full rectangular single-ended arrays. Escape to perimeter, never to receivers."""
from collections import defaultdict
import math

from routing_plan import MM, mm


def breakout(pads, array, cfg, bounds, obstacles, copper):
    from escape_plan import xy, clear, separated
    layers = cfg['exit_layers']
    if (not isinstance(layers, list) or not layers or len(layers) != len(set(layers))
            or any(l not in copper or l == cfg['layer'] for l in layers)):
        raise ValueError('distinct non-launch signal layers required')
    pitch, via, drill, width, gap = [mm(cfg[k]) for k in
        ('pitch_mm', 'via_mm', 'drill_mm', 'width_mm', 'clearance_mm')]
    xs, ys = [sorted(set(values)) for values in zip(*array)]
    if (len(array) != len(pads) or len(set(array)) != len(xs)*len(ys)
            or len(array) != len(xs)*len(ys) or min(len(xs), len(ys)) < 2
            or any(v-u != pitch for seq in (xs, ys) for u, v in zip(seq, seq[1:]))):
        raise ValueError('array mode requires every site of a complete orthogonal grid')
    rad, ring = (width+1)//2, (via+1)//2
    if (via <= drill or via < width or pitch % 2 or pitch//2 <= ring+gap+rad
            or len(layers)*2 < min(len(xs), len(ys))):
        raise ValueError('insufficient half-pitch channel or signal layers')
    own = {net for net, _ in pads.values()}
    front = [o.box for o in obstacles if cfg['layer'] in o.layers and not (o.pad and o.owner in own)]
    selected = {pt: key for key, (_, pt) in pads.items()}
    # All selected pads must be circular. Reject an ambiguous bounding geometry.
    launches = {}
    for o in obstacles:
        box = o.box
        pos = ((box.x1+box.x2)//2, (box.y1+box.y2)//2)
        if o.pad and o.owner in own and pos in selected:
            if not o.circular or box.x2-box.x1 != box.y2-box.y1:
                raise ValueError('round ball pads required')
            launches[pos] = (box.x2-box.x1)/2
    if len(launches) != len(array):
        raise ValueError('incomplete ball geometry')
    # Common diagonal translation preserves ordering. Closest other ball is
    # pitch/sqrt(2) away from a launch segment or from its via.
    if pitch/math.sqrt(2) <= max(launches.values())+ring+gap:
        raise ValueError('via to ball clearance')
    blocks = [o.box for o in obstacles if not (o.pad and o.owner in own and
              ((o.box.x1+o.box.x2)//2, (o.box.y1+o.box.y2)//2) in launches)]
    exits = {l: [o.box for o in obstacles if l in o.layers] for l in layers}
    states = 0
    for axis in sorted((0, 1), key=lambda i: len((xs, ys)[i])):
        rows = (xs, ys)[axis]
        if len(rows) > len(layers)*2:
            continue
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            paths = {}
            occupied = defaultdict(list)
            for pt in sorted(array, key=lambda p: (abs(2*p[axis]-rows[0]-rows[-1]), p)):
                states += 1
                if states > cfg['states']:
                    raise ValueError('array budget exhausted')
                via_pt = pt[0]+sx*pitch//2, pt[1]+sy*pitch//2
                if not (clear(pt, via_pt, rad+gap, bounds, front)
                        and clear(via_pt, via_pt, ring+gap, bounds, blocks)):
                    break
                i = rows.index(pt[axis])
                sign = -1 if 2*i < len(rows) else 1
                elbow = list(pt)
                elbow[axis] = via_pt[axis]+sign*pitch//2
                end = list(elbow)
                end[axis] = (rows[0] if sign < 0 else rows[-1])+sign*2*pitch
                elbow, end = tuple(elbow), tuple(end)
                segments = [(via_pt, elbow), (elbow, end)]
                # The lane is halfway between adjacent via columns. Its first
                # diagonal is on the corner of one via cell, away from other barrels.
                depth = min(i, len(rows)-1-i)
                for l in layers[depth:] + layers[:depth]:
                    if not all(clear(a, b, rad+gap, bounds, exits[l]) for a, b in segments):
                        continue
                    if any(not separated(a, b, c, d, 2*rad+gap) for a, b in segments
                           for c, d in occupied[l]):
                        continue
                    key = selected[pt]
                    paths[key] = dict(net=pads[key][0], ball=xy(pt), via=xy(via_pt),
                                      elbow=xy(elbow), exit=xy(end), layer=l)
                    occupied[l].extend(segments)
                    break
                else:
                    break
            if len(paths) == len(array):
                return dict(escapes=paths, states=states, axis='XY'[axis],
                            per_layer={l: len(v)//2 for l,v in occupied.items()},
                            through_vias=len(paths), channel_margin_mm=(pitch//2-ring-gap-rad)/MM)
    raise ValueError('no complete striped escape; change layers, fanout or process')
