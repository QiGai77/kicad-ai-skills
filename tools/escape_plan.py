"""Read-only, local KiCad escape proposals. No impedance or release claim."""
import argparse
import heapq
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from routing_plan import MM, Obstacle, Rect, extract_board, mm, sha


def xy(point):
    return [v/MM for v in point]


def required(cfg, keys):
    if set(cfg) - {'reference_voids_mm'} != set(keys.split()):
        raise ValueError('expected exactly: ' + keys)


def clear(a, b, radius, bounds, boxes):
    return (bounds.expand(-radius).has(*a) and bounds.expand(-radius).has(*b)
            and not any(box.expand(radius).hit(a, b) for box in boxes))


def pair(start, end, offset, width, gap, high, step, free, budget, layers=None, change=None, spacing=0):
    """A* on synchronized, monotone lanes. No independent P/N shortcuts."""
    axis = 0 if offset[0] == 0 else 1
    cross = 1-axis
    pitch = abs(offset[cross])
    if offset[axis] or not width+gap <= pitch <= width+high:
        raise ValueError('unsupported pair orientation or gap')
    run = end[axis]-start[axis]
    if not run or run % step or (end[cross]-start[cross]) % step:
        raise ValueError('pair endpoints incompatible with grid')
    sign = 1 if run > 0 else -1
    # A slope-limited graph keeps any two opposite-lane points >= pitch/sqrt(2)
    # apart. Block diagonal steps entirely if this lower bound is insufficient.
    diagonal = pitch*pitch >= 2*(width+gap)**2
    stages = len(layers) if layers else 1
    initial = (start, 0, 0, 0)
    queue = [(0, 0, initial)]
    cost, parent = {initial: 0}, {}
    expanded = 0
    while queue:
        _, g, node = heapq.heappop(queue)
        if cost[node] != g:
            continue
        p, last, stage, cooldown = node
        expanded += 1
        if expanded > budget:
            raise ValueError('pair search budget exhausted')
        if p == end:
            if stage != stages-1:
                continue
            path, indices = [p], [stage]
            while node in parent:
                node = parent[node]
                path.append(node[0])
                indices.append(node[2])
            path.reverse()
            indices.reverse()
            other = [(x+offset[0], y+offset[1]) for x, y in path]
            length = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
            tilted = any(a[cross] != b[cross] for a, b in zip(path, path[1:]))
            result = dict(paths=[list(map(xy, line)) for line in (path, other)],
                        length_each_mm=length/MM, centerline_skew_mm=0, states=expanded,
                        gap_lower_bound_mm=(pitch/(math.sqrt(2) if tilted else 1)-width)/MM)
            if layers:
                result['layers'] = [layers[i] for i in indices]
                result['transitions'] = [dict(p=xy(path[i]), n=xy(other[i]),
                    stitch=xy(change(path[i], indices[i])), index=i)
                    for i in range(len(path)-1) if indices[i] != indices[i+1]]
            return result
        if stage+1 < stages and p != start and not last and not cooldown and change(p, stage):
            nxt = (p, 0, stage+1, spacing)
            price = g + 12
            if price < cost.get(nxt, math.inf):
                parent[nxt], cost[nxt] = node, price
                heapq.heappush(queue, (price+abs(end[axis]-p[axis])/step, price, nxt))
        for slope in (0, -1, 1):
            if slope and (cooldown or not diagonal or slope == -last or p == start):
                continue
            q = list(p)
            q[axis] += sign*step
            q[cross] += slope*step
            q = tuple(q)
            left = (end[axis]-q[axis])*sign
            delta = abs(end[cross]-q[cross])
            if left < delta or (left == 0 and slope):
                continue
            price = g + (math.sqrt(2) if slope else 1) + (slope != last)*0.8
            nxt = (q, slope, stage, max(0, cooldown-step))
            if price >= cost.get(nxt, math.inf) or not (free(p, q, offset, stage) if layers else free(p, q, offset)):
                continue
            parent[nxt], cost[nxt] = node, price
            bound = (left + delta*(math.sqrt(2)-1))/step
            heapq.heappush(queue, (price+bound, price, nxt))
    raise ValueError('no coupled path within monotone corridor model')


def assign(domains, compatible, budget):
    """Minimum remaining values, least constraining choice and forward checking."""
    visited = 0
    def solve(options):
        nonlocal visited
        if not options:
            return {}
        if not all(options.values()):
            return None
        key = min(options, key=lambda k: (len(options[k]), k))
        choices = []
        for candidate in options[key]:
            visited += 1
            if visited > budget:
                raise ValueError('fanout search budget exhausted')
            rest = {k: [v for v in values if compatible(candidate, v)]
                    for k, values in options.items() if k != key}
            if all(rest.values()):
                choices.append((-sum(map(len, rest.values())), candidate, rest))
        for _, candidate, rest in sorted(choices, key=lambda v: (v[0], v[1])):
            solution = solve(rest)
            if solution is not None:
                return {key: candidate, **solution}
        return None
    result = solve(domains)
    if result is None:
        raise ValueError('no compatible complete fanout')
    return result, visited


def point_distance(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    cx, cy = p[0]-a[0], p[1]-a[1]
    t = max(0, min(1, (cx*dx+cy*dy)/max(1, dx*dx+dy*dy)))
    return math.hypot(cx-t*dx, cy-t*dy)


def separated(a, b, c, d, gap):
    def side(p, q, r):
        return (q[0]-p[0])*(r[1]-p[1]) - (r[0]-p[0])*(q[1]-p[1])
    if side(a,b,c)*side(a,b,d) < 0 and side(c,d,a)*side(c,d,b) < 0:
        return False
    return min(point_distance(a,c,d), point_distance(b,c,d),
               point_distance(c,a,b), point_distance(d,a,b)) > gap


def fanout(selected, array, cfg, bounds, obstacles):
    pitch = mm(cfg['pitch_mm'])
    width, gap, via, drill = map(mm, (cfg['width_mm'], cfg['clearance_mm'],
                                      cfg['via_mm'], cfg['drill_mm']))
    if via <= drill or via < width or pitch % 2:
        raise ValueError('invalid via or pitch')
    half = pitch//2
    radius, ring = (width+1)//2, (via+1)//2
    front, back = cfg['layer'], cfg['exit_layer']
    xs, ys = zip(*array)
    if (len(set(array)) != len(array) or len(set(xs)) < 2 or len(set(ys)) < 2 or
            any((x-min(xs)) % pitch or (y-min(ys)) % pitch for x, y in array)):
        raise ValueError('check orthogonal ball grid and pitch')
    def disk_clear(a, v, margin, items):
        if not bounds.expand(-margin).has(*v) or not bounds.expand(-margin).has(*a):
            return False
        for obj in items:
            r = obj.box
            if obj.circular and r.x2-r.x1 == r.y2-r.y1:
                # Closest point on the segment to the circular pad center.
                center = ((r.x1+r.x2)/2, (r.y1+r.y2)/2)
                if point_distance(center, a, v) <= (r.x2-r.x1)/2 + margin:
                    return False
            elif r.expand(margin).hit(a, v):
                return False
        return True
    exits = [o.box for o in obstacles if back in o.layers]
    domains = {}
    for ref, (net, a) in selected.items():
        top = [o for o in obstacles if front in o.layers and not (o.pad and o.owner == net)]
        domains[ref] = []
        for dx in (-half, half):
            for dy in (-half, half):
                v = a[0]+dx, a[1]+dy
                if not (disk_clear(a, v, radius+gap, top) and
                        disk_clear(v, v, ring+gap, obstacles)):
                    continue
                for end in ((min(xs)-pitch, v[1]), (max(xs)+pitch, v[1]),
                            (v[0], min(ys)-pitch), (v[0], max(ys)+pitch)):
                    if clear(v, end, radius+gap, bounds, exits):
                        domains[ref].append((math.dist(v, end), a, v, end))
    # Compare dogbones, barrels and exit tracks on every shared layer.
    @lru_cache(maxsize=65536)
    def compatible(a, b):
        _, p, v, q = a
        _, r, w, s = b
        return (math.dist(v, w) > 2*ring+gap
                and all(point_distance(v, w, t) > ring+radius+gap for t in (r, s))
                and all(point_distance(w, v, t) > ring+radius+gap for t in (p, q))
                and separated(p, v, r, w, 2*radius+gap)
                and separated(v, q, w, s, 2*radius+gap))
    picked, states = assign(domains, compatible, cfg['states'])
    return dict(states=states, options={r: len(d) for r, d in domains.items()},
                escapes={r: dict(net=selected[r][0], ball=xy(a), via=xy(v), exit=xy(end))
                         for r, (_, a, v, end) in picked.items()})


def plan(path, cfg):
    import pcbnew as k
    common = 'mode source reference_review layer width_mm clearance_mm states pads'
    cross = cfg['mode'] == 'transition'
    paired = cfg['mode'] in ('pair', 'transition')
    if cross:
        common += ' route_layers via_mm drill_mm stitch_net stitch_radius_mm'
    if cfg['mode'] not in ('pair', 'transition', 'bga', 'array'):
        raise ValueError('select pair, transition, bga or array')
    full = cfg['mode'] == 'array'
    required(cfg, common + (' grid_mm max_gap_mm' if paired else
                            ' pitch_mm via_mm drill_mm ' + ('exit_layers' if full else 'exit_layer')))
    if not isinstance(cfg['source'], str) or not cfg['source'].strip() or cfg['reference_review'] != 'confirmed':
        raise ValueError('constraint source and reference review required')
    if type(cfg['states']) is not int or not 1 <= cfg['states'] <= 100000:
        raise ValueError('states must be 1..100000')
    keys = cfg['pads']
    if (not isinstance(keys, list) or not all(isinstance(r, str) for r in keys)
            or len(set(keys)) != len(keys) or (len(keys) != 4 if paired else not 1 <= len(keys) <= (1024 if full else 32))):
        raise ValueError('invalid or repeated pad identifiers')
    board = k.LoadBoard(str(path))
    if not board or any(list(f.Zones()) for f in board.GetFootprints()):
        raise ValueError('unsupported board or footprint zones')
    _, _, obs, bounds, copper = extract_board(board, {'nets': []})
    layer = cfg['layer']
    if layer not in copper or (not paired and not full and
            (cfg['exit_layer'] not in copper or cfg['exit_layer'] == layer)):
        raise ValueError('invalid layer assignment')
    route_layers = cfg.get('route_layers', [layer])
    if cross and (not isinstance(route_layers, list) or len(route_layers) not in (2, 3)
                  or route_layers[0] != layer or route_layers[-1] not in ('F.Cu', 'B.Cu')
                  or any(l not in copper for l in route_layers)
                  or any(a == b for a,b in zip(route_layers, route_layers[1:]))):
        raise ValueError('invalid transition layer sequence')
    voids = cfg.get('reference_voids_mm', [])
    if not isinstance(voids, list) or len(voids) > 256:
        raise ValueError('expected up to 256 projected reference voids')
    for rect in voids:
        if (not isinstance(rect, list) or len(rect) != 4 or
                any(type(v) not in (int, float) or not -2000 <= v <= 2000 for v in rect)):
            raise ValueError('invalid reference exclusion')
        x, y, u, v = (round(n*MM) for n in rect)
        if x >= u or y >= v:
            raise ValueError('empty reference exclusion')
        obs.append(Obstacle(Rect(x, y, u, v), frozenset(copper)))
    pads, counts, grid = {}, Counter(), {}
    for f in board.GetFootprints():
        ref = f.GetReference()
        if ref in grid:
            raise ValueError('duplicate footprint reference')
        grid[ref] = []
        for p in f.Pads():
            pos = p.GetPosition()
            a = (pos.x, pos.y)
            grid[ref].append(a)
            net = p.GetNetname()
            counts[net] += 1
            key = ref + '.' + p.GetNumber()
            if key in keys:
                if (key in pads or not net or p.GetAttribute() != k.PAD_ATTRIB_SMD
                        or board.GetLayerName(p.GetLayer()) != (route_layers[-1] if cross and keys.index(key)%2 else layer)):
                    raise ValueError('expected unique named SMD endpoints on launch layer')
                pads[key] = net, a
    if set(pads) != set(keys):
        raise ValueError('missing endpoint')
    nets = [pads[r][0] for r in keys]
    fixed = {t.GetNetname() for t in board.GetTracks()} | {z.GetNetname() for z in board.Zones()}
    if fixed.intersection(nets) or any(counts[n] != 2 for n in nets):
        raise ValueError('requires unrouted two-terminal nets')
    if not paired:
        if any(re.search(r"([+-]|_[PN])$|(^|[/_])(GND|VCC|VDD|VBUS|CLK|VSS)($|[/_0-9])", n, re.I)
               for n in nets):
            raise ValueError('BGA mode is for single-ended signal escapes only')
        refs = {r.rsplit('.', 1)[0] for r in keys}
        if len(refs) != 1 or len(set(nets)) != len(keys):
            raise ValueError('select distinct nets on one package')
        if full:
            from array_escape import breakout
            return breakout(pads, grid[refs.pop()], cfg, bounds, obs, copper)
        return fanout(pads, grid[refs.pop()], cfg, bounds, obs)
    if nets[0] != nets[1] or nets[2] != nets[3] or nets[0] == nets[2]:
        raise ValueError('expected P-start P-end N-start N-end')
    a, b, c, d = [pads[r][1] for r in keys]
    off = c[0]-a[0], c[1]-a[1]
    if off != (d[0]-b[0], d[1]-b[1]):
        raise ValueError('pair offsets or polarity differ')
    width, gap = mm(cfg['width_mm']), mm(cfg['clearance_mm'])
    if cross:
        via = mm(cfg['via_mm'])
        stitch = cfg['stitch_net']
        radius = mm(cfg['stitch_radius_mm'])
        if (not stitch or stitch in nets or via <= mm(cfg['drill_mm']) or via < width
                or math.hypot(*off) < via+gap
                or math.hypot(*off)/math.sqrt(2) < (via+width)/2+gap):
            raise ValueError('invalid via, reference or pair pitch')
        through = [(t.GetPosition().x, t.GetPosition().y) for t in board.GetTracks()
                   if isinstance(t, k.PCB_VIA) and t.GetNetname() == stitch
                   and t.GetViaType() == k.VIATYPE_THROUGH]
        if not through:
            raise ValueError('no reference through via')
        via_boxes = [o.box for o in obs]
        @lru_cache(maxsize=8192)
        def change(p, stage):
            q = p[0]+off[0], p[1]+off[1]
            if not all(clear(v, v, (via+1)//2+gap, bounds, via_boxes) for v in (p,q)):
                return None
            dist, candidate = min((max(math.dist(p, v), math.dist(q, v)), v) for v in through)
            return candidate if dist <= radius else None
    boxes_by_layer = [[[o.box for o in obs if l in o.layers and not (o.pad and o.owner == n)]
                       for n in (nets[0], nets[2])] for l in route_layers]
    def free(p, q, delta, stage=0):
        boxes = boxes_by_layer[stage]
        def shift(t):
            return t[0]+delta[0], t[1]+delta[1]
        margin = gap + (width+1)//2
        return (clear(p, q, margin, bounds, boxes[0])
                and clear(shift(p), shift(q), margin, bounds, boxes[1]))
    return pair(a, b, off, width, gap, mm(cfg['max_gap_mm']), mm(cfg['grid_mm']),
                free, cfg['states'], route_layers if cross else None,
                change if cross else None, via+gap+1 if cross else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('constraints', type=Path)
    args = parser.parse_args()
    report = dict(release_allowed=False, limits=['local geometry only', 'no native DRC or SI/PI',
                  'reference review declared by caller', 'BGA exits are open stubs, not routed nets'])
    try:
        if args.board.suffix != '.kicad_pcb' or args.constraints.stat().st_size > 1048576:
            raise ValueError('expected PCB and <=1 MiB JSON')
        before = [sha(p) for p in (args.board, args.constraints)]
        cfg = json.loads(args.constraints.read_text(encoding='utf8'))
        proposal = plan(args.board, cfg)
        if before != [sha(p) for p in (args.board, args.constraints)]:
            raise ValueError('inputs changed')
        report.update(status='proposal', hashes=before, constraints=cfg, proposal=proposal)
    except (TypeError, KeyError, ValueError, AttributeError, RuntimeError, ImportError, OSError, OverflowError) as exc:
        report.update(status='unverified', error=str(exc))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report['status'] == 'proposal' else 2


if __name__ == '__main__':
    raise SystemExit(main())
