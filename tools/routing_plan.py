"""Read-only, bounded multi-net routing feasibility planner for ordinary signals.

This is an obstacle-aware grid search, not an autorouter or a DRC authority.
No PCB file is written. Every path is provisional and requires native KiCad
DRC, connectivity, clearance, layer/reference and electrical review.
"""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import heapq
import hashlib
import re
import itertools
import json
import math
from dataclasses import dataclass
from pathlib import Path

MM = 1_000_000


@dataclass(frozen=True)
class Rect:
    x1: int
    y1: int
    x2: int
    y2: int

    def expand(self, margin):
        return Rect(self.x1-margin, self.y1-margin, self.x2+margin, self.y2+margin)

    def has(self, x, y):
        return self.x1 <= x <= self.x2 and self.y1 <= y <= self.y2

    def hit(self, a, b):
        """Slab clipping, including tangency: no diagonal corner-cutting."""
        lo, hi = 0., 1.
        for v, w, mn, mx in zip(a, b, (self.x1, self.y1), (self.x2, self.y2)):
            d = w-v
            if d == 0:
                if not mn <= v <= mx:
                    return False
                continue
            r, s = sorted(((mn-v)/d, (mx-v)/d))
            lo, hi = max(lo, r), min(hi, s)
            if lo > hi:
                return False
        return True


@dataclass(frozen=True)
class Obstacle:
    box: Rect
    layers: frozenset[str]
    owner: str | None = None
    pad: bool = False
    clearance: int = 0
    circular: bool = False


@dataclass(frozen=True)
class Terminal:
    ref: str
    xy: tuple[int, int]
    layers: frozenset[str]


@dataclass(frozen=True)
class Net:
    name: str
    terminals: tuple[Terminal, ...]
    width: int
    space: int
    via: int
    layers: tuple[str, ...]
    vias: int


class Budget:
    def __init__(self, count):
        self.left = count

    def spend(self):
        if self.left <= 0:
            return False
        self.left -= 1
        return True


DIRECTIONS = ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1))


@dataclass(frozen=True)
class Policy:
    # Costs expressed in grid pitches, not electrical measurements.
    bend: float = 0.6
    via: float = 12
    proximity: float = 0.25
    congestion: float = 3
    retries: int = 2


def policy(cfg):
    raw = cfg.get("policy", {})
    if not isinstance(raw, dict) or raw.keys() - Policy.__annotations__.keys():
        raise ValueError("unknown routing policy option")
    for key, value in raw.items():
        if key == "retries":
            if type(value) is not int or not 0 <= value <= 3:
                raise ValueError("retries must be an integer from 0 to 3")
        elif (type(value) not in (float, int) or not 0 <= value <= 100
              or (key == "via" and value < 1)):
            raise ValueError("routing costs must be 0..100, via at least 1")
    return Policy(**raw)


def turn_units(old, new):
    if old == -1 or old == new:
        return 0
    ax, ay = DIRECTIONS[old]
    bx, by = DIRECTIONS[new]
    dot = ax*bx + ay*by
    return 1 if dot > 0 else 3 if dot == 0 else 8


def lower_bound(tree, step, via):
    # Relax a large tree to its bounding rectangle. Both bounds ignore obstacles.
    xs, ys, layers = zip(*tree)
    left, right, top, bottom = min(xs), max(xs), min(ys), max(ys)
    layers = set(layers)
    def octile(dx, dy):
        return max(dx, dy) + (math.sqrt(2)-1)*min(dx, dy)
    @lru_cache(maxsize=32768)
    def estimate(x, y, layer):
        if len(tree) <= 16:
            return min(octile(abs(x-u), abs(y-v)) + (l != layer)*step*via
                       for u, v, l in tree)
        return (octile(max(left-x, x-right, 0), max(top-y, y-bottom, 0))
                + (layer not in layers)*step*via)
    return estimate


def route(net, obstacles, extent, copper, step, budget, weights=Policy(),
          history=None, conflicts=None, stats=None):
    """Grow a connected tree by routing the nearest unconnected terminal.

    State includes heading and via count; no crossing other-net reserved boxes.
    Terminates early on search budget. Failed nets reserve no copper.
    """
    margin = (net.width+1)//2 + net.space
    allowed = Rect(extent.x1+margin, extent.y1+margin,
                   extent.x2-margin, extent.y2-margin)
    via_margin = (net.via+1)//2 + net.space
    via_bounds = Rect(extent.x1+via_margin, extent.y1+via_margin,
                      extent.x2-via_margin, extent.y2-via_margin)
    history = history or {}
    planar = {layer: [(o.box.expand((net.width+1)//2 + max(net.space, o.clearance)),
                       o.owner if not o.pad else None)
                      for o in obstacles if layer in o.layers and
                      not (o.pad and o.owner == net.name)] for layer in net.layers}
    via_boxes = [o.box.expand((net.via+1)//2 + max(net.space, o.clearance))
                 for o in obstacles if o.layers.intersection(copper)]
    halos = {l: [r.expand(step) for r, _ in rects] for l, rects in planar.items()}

    @lru_cache(maxsize=65536)
    def blocked(a, b, l):
        if not allowed.has(*b):
            return True
        for rect, owner in planar[l]:
            if rect.hit(a, b):
                if owner and conflicts is not None:
                    conflicts[owner, b[0], b[1], l] += 1
                return True
        return False

    @lru_cache(maxsize=32768)
    def near(x, y, layer):
        return (min(x-allowed.x1, allowed.x2-x, y-allowed.y1, allowed.y2-y) <= step
                or any(box.has(x, y) for box in halos[layer]))

    bends = exposure = turn_cost = 0
    def states(t):
        x,y = t.xy
        return {(x,y,l) for l in net.layers if l in t.layers and not blocked((x,y),(x,y),l)}
    terminals = [states(t) for t in net.terminals]
    if any(not p for p in terminals):
        return None, 'terminal outside allowed grid or obstructed'
    if any(x % step or y % step for t in net.terminals for x,y in [t.xy]):
        return None, 'terminal off-grid; choose a finer compatible grid'
    # A terminal is plated/layer-connected only when the extractor says so.
    tree = set(terminals[0])
    paths, used = [], 0
    remaining = set(range(1,len(terminals)))
    while remaining:
        i = min(remaining, key=lambda j: (min(abs(a[0]-b[0])+abs(a[1]-b[1]) for a in terminals[j] for b in tree),j))
        targets = terminals[i]
        if targets & tree:
            tree |= targets
            remaining.remove(i)
            continue
        estimate = lower_bound(tree, step, weights.via)
        origins = sorted(targets)
        serial = itertools.count()
        queue, dist, previous = [], {}, {}
        for p in origins:
            key = (*p, -1, 0)
            dist[key] = 0.0
            heapq.heappush(queue,(estimate(*p),0.,next(serial),key))
        goal = None
        while queue:
            _,neg_cost,_,s = heapq.heappop(queue)
            cost = -neg_cost
            if cost != dist.get(s):
                continue
            if not budget.spend():
                return None,'search budget exhausted'
            x,y,l,d,v = s
            if s[:3] in tree:
                goal=s; break
            options=[]
            for j,(dx,dy) in enumerate(DIRECTIONS):
                p=(x+dx*step,y+dy*step)
                if not blocked((x,y),p,l):
                    pressure = history.get((*p, l), 0)
                    base = math.sqrt(2) if dx and dy else 1
                    penalty = (weights.bend*turn_units(d, j) + weights.proximity*near(*p, l)
                               + weights.congestion*pressure)
                    options.append(((*p, l, j, v), step*(base + penalty)))
            # Through vias reserve all copper layers, even reference planes.
            if used+v < net.vias and via_bounds.has(x,y) and not any(r.has(x,y) for r in via_boxes):
                for ll in net.layers:
                    if ll!=l and not blocked((x,y),(x,y),ll):
                        options.append(((x,y,ll,-1,v+1),weights.via*step))
            for n,weight in options:
                price=cost+weight
                if price < dist.get(n,math.inf):
                    dist[n]=price;previous[n]=s
                    heapq.heappush(queue,(price+estimate(*n[:3]),-price,next(serial),n))
        if goal is None:
            return None,'no path in conservative grid'
        used += goal[4]
        p=[]
        while True:
            p.append(goal[:3])
            if goal not in previous: break
            parent = previous[goal]
            if goal[3] != -1:
                turn = turn_units(parent[3], goal[3])
                turn_cost += turn
                bends += int(turn > 0)
                exposure += int(near(*goal[:3]))
            goal = parent
        tree.update(p);tree |= targets;paths.append(p);remaining.remove(i)
    if stats is not None:
        stats.update(bends=bends, turn_units=turn_cost, near_steps=exposure)
    return paths,None


def reservations(net, paths, copper):
    out=[]
    for path in paths:
        for a,b in zip(path,path[1:]):
            via=a[2]!=b[2]
            rad=math.ceil((net.via if via else net.width)/2)
            box=Rect(min(a[0],b[0])-rad,min(a[1],b[1])-rad,max(a[0],b[0])+rad,max(a[1],b[1])+rad)
            # One edge-to-edge gap, using the stricter of the two selected nets.
            out.append(Obstacle(box, frozenset(copper if via else [a[2]]), owner=net.name, clearance=net.space))
    return out


def attempt(order, obstacles, extent, copper, step, budget, weights, history):
    occupied = list(obstacles)
    solved, failed = [], []
    length = 0.
    vias = turns = bends = exposure = 0
    conflicts = Counter()
    for net in order:
        hits, stats = Counter(), {}
        paths, reason = route(net, occupied, extent, copper, step, budget, weights,
                              history.get(net.name), hits, stats)
        if reason:
            failed.append(dict(net=net.name, reason=reason))
            conflicts.update(hits)
            continue
        occupied.extend(reservations(net, paths, copper))
        length += sum(math.dist(a[:2], b[:2]) for p in paths for a, b in zip(p, p[1:]))
        vias += sum(a[2] != b[2] for p in paths for a, b in zip(p, p[1:]))
        bends += stats['bends']
        exposure += stats['near_steps']
        turns += stats['turn_units']
        solved.append(dict(net=net.name, **stats, paths=[
            [[x/MM, y/MM, layer] for x, y, layer in p] for p in paths]))
    # History steers exploration only. Compare final solutions on the same scale.
    cost = length/step + weights.via*vias + weights.bend*turns + weights.proximity*exposure
    return dict(order=tuple(n.name for n in order), routed=solved, unrouted=failed,
                length_mm=round(length/MM, 4), through_vias=vias, bends=bends,
                near_steps=exposure, cost_pitches=round(cost, 6)), conflicts


def rank(row):
    return (-len(row['routed']), row['cost_pitches'], row['through_vias'],
            row['bends'], row['length_mm'], row['order'])


def compare(nets, obstacles, extent, copper, step, budget_per_order, weights=Policy()):
    """Replan provisional copper only. All retries share the original order budget."""
    orderings = [list(nets), list(reversed(nets)),
                 sorted(nets, key=lambda n: (-len(n.terminals), -n.width, n.name))]
    if len(nets) <= 3:
        orderings.extend(map(list, itertools.permutations(nets)))
    seen, results = set(), []
    for order in orderings:
        names = tuple(n.name for n in order)
        if names in seen:
            continue
        seen.add(names)
        budget = Budget(budget_per_order)
        history, log, best = {}, [], None
        for _ in range(weights.retries + 1):
            row, conflicts = attempt(order, obstacles, extent, copper, step, budget,
                                     weights, history)
            log.append(dict(order=row['order'], solved=len(row['routed']),
                            conflict_cells=len(conflicts), remaining=budget.left))
            if best is None or rank(row) < rank(best):
                best = row
            if not conflicts or not budget.left:
                break
            # Discourage each blocking owner from reclaiming contested cells.
            for (owner, x, y, layer), _count in conflicts.most_common(1024):
                heat = history.setdefault(owner, Counter())
                for dx, dy in ((0, 0),) + DIRECTIONS:
                    cell = (x+dx*step, y+dy*step, layer)
                    heat[cell] = min(4, heat[cell]+1)
            failed = {item['net'] for item in row['unrouted']}
            order = sorted(order, key=lambda n: n.name not in failed)
        best.update(initial_order=names, attempts=log, states=budget_per_order-budget.left)
        results.append(best)
    return sorted(results, key=rank)


def validate_rectangle(lines):
    """Each boundary interval must be covered exactly once, including split sides."""
    axes = [list(t) for t in zip(*(p for line in lines for p in line))]
    limits = [(min(t), max(t)) for t in axes]
    sides = {(i, v): [] for i in (0, 1) for v in limits[i]}
    if len(sides) != 4:
        raise ValueError("degenerate outline")
    for a, b in lines:
        axis = 0 if a[0] == b[0] else 1
        key = (axis, a[axis])
        if a == b or a[axis] != b[axis] or key not in sides:
            raise ValueError("unsupported board outline")
        sides[key].append(sorted((a[1-axis], b[1-axis])))
    for (axis, _), spans in sides.items():
        cursor, end = limits[1-axis]
        for lo, hi in sorted(spans):
            if lo != cursor:
                raise ValueError("gap or overlap in board outline")
            cursor = hi
        if cursor != end:
            raise ValueError("incomplete board outline")


def extract(path, config):
    import pcbnew as k
    board=k.LoadBoard(str(path))
    if board is None: raise ValueError('KiCad could not load board')
    return extract_board(board, config)


def extract_board(board, config):
    """Accept in-memory placement trials without serializing or editing the input."""
    import pcbnew as k
    copper=[board.GetLayerName(l) for l in board.GetEnabledLayers().Seq() if k.IsCopperLayer(l)]
    # Board shape supported only as one exact axis-aligned rectangle.
    edges=[s for s in board.GetDrawings() if s.GetLayer()==k.Edge_Cuts]
    def xy(v): return (v.x,v.y)
    if len(edges)==1 and edges[0].GetShape()==k.SHAPE_T_RECT:
        a,b=xy(edges[0].GetStart()),xy(edges[0].GetEnd())
        points={a,b}
    elif len(edges)>=4 and all(s.GetShape()==k.SHAPE_T_SEGMENT for s in edges):
        lines=[(xy(s.GetStart()),xy(s.GetEnd())) for s in edges]
        points={p for pair in lines for p in pair}
        validate_rectangle(lines)
    else: raise ValueError('only one rectangular board without cutouts supported')
    extent=Rect(min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points))
    if extent.x1>=extent.x2 or extent.y1>=extent.y2: raise ValueError('invalid board outline')
    def bounds(obj):
        bb=obj.GetBoundingBox();a,b=xy(bb.GetOrigin()),xy(bb.GetEnd())
        return Rect(min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]))
    def layers(obj): return frozenset(board.GetLayerName(l) for l in obj.GetLayerSet().Seq() if k.IsCopperLayer(l))
    terminals={}; obstacles=[]; fixed=set()
    for fp in board.GetFootprints():
        for d in fp.GraphicalItems():
            if d.GetLayer()==k.Edge_Cuts: raise ValueError('footprint cutout unsupported')
            if d.IsOnCopperLayer(): obstacles.append(Obstacle(bounds(d),layers(d)))
        for pad in fp.Pads():
            net=pad.GetNetname();ls=layers(pad)
            gap=next((mm(r["clearance_mm"]) for r in config["nets"] if r["name"]==net),0)
            # NPTH, mechanical holes, and unspecified-layer pads reserve all layers.
            if pad.GetAttribute()==k.PAD_ATTRIB_NPTH or not ls:
                obstacles.append(Obstacle(bounds(pad),frozenset(copper)));continue
            obstacles.append(Obstacle(bounds(pad),ls,net,True,gap,pad.GetShape()==k.PAD_SHAPE_CIRCLE))
            if net:
                tls=ls if pad.GetAttribute()==k.PAD_ATTRIB_PTH else frozenset([board.GetLayerName(pad.GetLayer())])
                terminals.setdefault(net,[]).append(Terminal(fp.GetReference()+'.'+pad.GetNumber(),xy(pad.GetPosition()),tls))
    for t in board.GetTracks():
        fixed.add(t.GetNetname())
        obstacles.append(Obstacle(bounds(t),frozenset(copper) if isinstance(t,k.PCB_VIA) else layers(t)))
    for z in board.Zones():
        fixed.add(z.GetNetname());obstacles.append(Obstacle(bounds(z),layers(z) or frozenset(copper)))
    for d in board.GetDrawings():
        if d.IsOnCopperLayer(): obstacles.append(Obstacle(bounds(d),layers(d)))
    nets=[]; skipped=[]
    for r in config['nets']:
        name=r['name'];ls=tuple(r['layers'])
        if (r.get('class')!='ordinary_signal' or r.get('reference_review')!='confirmed'
                or name in fixed or not 2<=len(terminals.get(name,[]))<=12
                or re.search(r"(^|[/_+.-])(GND|AGND|PGND|DGND|VCC|VDD|VSS|VBUS|VBAT|VREF|CLK|XTAL|OSC|RF|ANT|USB|DDR|PCIE|LVDS|HDMI|MIPI|ETH|SATA|CAN|SW|PHASE)([/_+.-]|[0-9]|$)|(_P|_N|\+|-)($|/)", name, re.I)):

            skipped.append({'net':name,'reason':'special-net name, not confirmed ordinary signal, existing copper, or unsupported terminal count'});continue
        # Explicitly supplied constraints; cannot infer actual stack-up or netclass.
        if not ls or len(ls)!=len(set(ls)) or any(l not in copper for l in ls): raise ValueError('invalid routing layers')
        width,space,via=(mm(r[key]) for key in ('width_mm','clearance_mm','via_diameter_mm'))
        vias=r.get('max_vias',0)
        if type(vias)!=int or not 0<=vias<=4: raise ValueError('max_vias must be 0..4')
        nets.append(Net(name,tuple(terminals[name]),width,space,via,ls,vias))
    return nets,skipped,obstacles,extent,copper


def mm(value):
    if type(value) not in (float,int) or not math.isfinite(value) or not .01<=value<=10:
        raise ValueError('dimensions must be 0.01..10 mm')
    return round(value*MM)


def validate_config(cfg):
    if not isinstance(cfg,dict) or not isinstance(cfg.get('nets'),list) or not 1<=len(cfg['nets'])<=8:
        raise ValueError('1..8 unique explicitly approved nets required')
    policy(cfg)
    names=set()
    for r in cfg['nets']:
        if not isinstance(r,dict) or not isinstance(r.get('name'),str) or not r['name'] or r['name'] in names:
            raise ValueError('duplicate or invalid net name')
        names.add(r['name'])
        if not isinstance(r.get('layers'),list) or not r['layers'] or any(not isinstance(l,str) for l in r['layers']):
            raise ValueError('routing layers must be a list of layer names')
        if len(r['layers'])!=len(set(r['layers'])):
            raise ValueError('duplicate routing layer')
        for k in ('width_mm','clearance_mm','via_diameter_mm'):
            mm(r.get(k))
        if r['via_diameter_mm']<r['width_mm']:
            raise ValueError('via diameter smaller than trace width; check actual process')
        if type(r.get('max_vias',0))!=int or not 0<=r.get('max_vias',0)<=4:
            raise ValueError('max_vias must be 0..4')
    step=mm(cfg.get('grid_mm',.25));budget=cfg.get('states_per_order',30000)
    if type(budget)!=int or not 100<=budget<=100000:
        raise ValueError('states_per_order must be 100..100000')
    return step,budget


def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('board',type=Path);p.add_argument('constraints',type=Path)
    a=p.parse_args()
    evidence={}
    try:
        if a.board.suffix.lower()!='.kicad_pcb':
            raise ValueError('expected .kicad_pcb')
        if a.constraints.stat().st_size>1024*1024:
            raise ValueError('constraint input exceeds 1 MiB')
        source_hash=sha(a.board); constraint_hash=sha(a.constraints)
        evidence={'board_sha256':source_hash,'constraints_sha256':constraint_hash}
        cfg=json.loads(a.constraints.read_text(encoding='utf-8'))
        step,budget=validate_config(cfg)
        nets,skipped,obstacles,extent,copper=extract(a.board,cfg)
        if ((extent.x2-extent.x1)//step+1)*((extent.y2-extent.y1)//step+1)>250000:
            raise ValueError('board/grid exceeds bounded search extent')
        result=compare(nets,obstacles,extent,copper,step,budget,policy(cfg)) if nets else []
        evidence['source_unchanged']=source_hash==sha(a.board) and constraint_hash==sha(a.constraints)
        if not evidence['source_unchanged']:
            raise ValueError('input changed during planning; discard output')
        import pcbnew
        evidence.update(policy=vars(policy(cfg)), kicad_version=pcbnew.Version(), grid_mm=step/MM, states_per_order=budget)
    except (ImportError, ValueError, OSError, RuntimeError, AttributeError,TypeError,KeyError) as exc:
        print(json.dumps({'release_allowed':False,'status':'unsupported','error':str(exc),'evidence':evidence},ensure_ascii=False,indent=2))
        return 2
    print(json.dumps({'release_allowed':False,'status':'planning_only','evidence':evidence,'skipped':skipped,'orders':result,'limitations':['bounding-box obstacles (can overblock)','rectangular outline only','no copper edits or manufacturing/electrical certification','explicit constraints are caller-supplied, not verified against native netclasses','vias avoid all existing copper zone bounding boxes; via drill/actual stackup and pad escape unresolved','review return path and actual native DRC on a separate trial copy']},ensure_ascii=False,indent=2))
    return 0 if result and not result[0]['unrouted'] and not skipped else 1


if __name__=='__main__':
    raise SystemExit(main())
