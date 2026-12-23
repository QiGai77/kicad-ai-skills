"""Project native track centerlines onto KiCad filled polygons, including holes."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from routing_plan import MM, sha


def xy(p):
    return p.x/MM, p.y/MM


def copper(board, layer, net):
    from shapely import Polygon, union_all
    def ring(chain):
        return [xy(chain.CPoint(i)) for i in range(chain.PointCount())]
    out = []
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != net or not z.IsOnLayer(layer):
            continue
        if not z.HasFilledPolysForLayer(layer):
            raise ValueError('missing filled polygons on ' + board.GetLayerName(layer))
        polys = z.GetFilledPolysList(layer)
        for i in range(polys.OutlineCount()):
            if z.IsIsland(layer, i):
                continue
            raw = Polygon(ring(polys.COutline(i)),
                          [ring(polys.CHole(i, h)) for h in range(polys.HoleCount(i))])
            # KiCad also stores holes as zero-width bridges in a fractured outline.
            fixed = raw if raw.is_valid else raw.buffer(0)
            if not math.isclose(fixed.area, raw.area, rel_tol=1e-7, abs_tol=1e-7):
                raise ValueError('ambiguous self-intersecting zone')
            if not fixed.is_empty:
                out.append(fixed)
    if not out:
        raise ValueError(f'no usable filled copper: {board.GetLayerName(layer)} {net}')
    return union_all(out)


def gaps(lines, plane):
    from shapely import MultiLineString, get_parts
    traces = MultiLineString(lines)
    missing = traces.difference(plane)
    pieces = [l for l in get_parts(missing) if l.length > 1e-7]
    return dict(center_mm=round(traces.length, 6), uncovered_mm=round(missing.length, 6),
                gaps=[dict(mm=round(l.length, 6), start=l.coords[0], end=l.coords[-1])
                      for l in pieces])


def arc_points(t):
    a, b, mid, c = [xy(p) for p in (t.GetStart(), t.GetEnd(), t.GetMid(), t.GetCenter())]
    radius = math.dist(a, c)
    if radius <= 0 or a == b:
        raise ValueError('ambiguous arc')
    def angle(p):
        return math.atan2(p[1]-c[1], p[0]-c[0])
    start = angle(a)
    sweep = (angle(b)-start) % math.tau
    if (angle(mid)-start) % math.tau > sweep:
        sweep -= math.tau
    # Limit chord sagitta to 0.001 mm (ignoring source coordinate rounding).
    count = max(2, math.ceil(abs(sweep)*math.sqrt(radius/.008)))
    angles = [start+sweep*i/count for i in range(1,count)]
    return [a]+[(c[0]+radius*math.cos(r),c[1]+radius*math.sin(r)) for r in angles]+[b]


def review(board, cfg):
    import pcbnew as k
    from shapely import Point, prepare, get_parts
    layers = {board.GetLayerName(l): l for l in board.GetEnabledLayers().CuStack()}
    names = cfg['nets']
    limit = cfg['stitch_radius_mm']
    if (not isinstance(names, list) or not names or not all(isinstance(n, str) and n for n in names)
            or len(set(names)) != len(names) or type(limit) not in (int, float)
            or not 0 < limit <= 100 or not str(cfg['source']).strip()):
        raise ValueError('supply distinct nets, a source and a positive review radius')
    refs = cfg['references']
    cache, parts = {}, {}
    for name, (plane, net) in refs.items():
        if name not in layers or plane not in layers or name == plane or not net:
            raise ValueError('invalid signal/reference mapping')
        key = plane, net
        if key not in cache:
            cache[key] = copper(board, layers[plane], net)
            parts[key] = list(get_parts(cache[key]))
            for polygon in parts[key]:
                prepare(polygon)
    lines, vias, issues = defaultdict(list), defaultdict(list), defaultdict(list)
    junctions = defaultdict(set)
    for t in board.GetTracks():
        n = t.GetNetname()
        if isinstance(t, k.PCB_VIA):
            vias[n].append(t)
        elif n in names:
            if isinstance(t, k.PCB_ARC):
                points = arc_points(t)
            elif type(t) is k.PCB_TRACK:
                points = [xy(t.GetStart()), xy(t.GetEnd())]
            else:
                issues[n].append('unsupported arc or track')
                continue
            layer = board.GetLayerName(t.GetLayer())
            a, b = points[0], points[-1]
            lines[n, layer].append(points)
            for pt in (a, b):
                junctions[n, pt].add(layer)

    def transition(signal, item):
        p = xy(item.GetPosition())
        used = sorted(junctions[signal, p])
        row = dict(xy_mm=p, signal_layers=used, status='unverified')
        if len(used) != 2 or any(l not in refs for l in used):
            return row
        keys = [tuple(refs[l]) for l in used]
        if keys[0][1] != keys[1][1]:
            return dict(row, reason='different reference nets, check transfer capacitor')
        # Identify the local copper component at the nearest edge of the antipad.
        local = [min(parts[key], key=Point(p).distance) for key in keys]
        if any(poly.distance(Point(p)) > limit for poly in local):
            return dict(row, reason='no nearby reference copper')
        if keys[0] == keys[1] and local[0] is local[1]:
            return dict(row, status='same_component')
        candidates = []
        for via in vias[keys[0][1]]:
            q = xy(via.GetPosition())
            if math.dist(p, q) > limit:
                continue
            if all(via.IsOnLayer(layers[key[0]]) and poly.contains(Point(q))
                   for key, poly in zip(keys, local)):
                candidates.append((math.dist(p, q), q))
        if not candidates:
            return dict(row, status='no_local_stitch')
        distance, point = min(candidates)
        return dict(row, status='stitch_candidate', stitch_mm=point, distance_mm=distance)

    results = {}
    for n in names:
        projections = {}
        for (net, layer), segments in lines.items():
            if n != net:
                continue
            if layer not in refs:
                issues[n].append('unmapped layer: '+layer)
                continue
            projections[layer] = gaps(segments, cache[tuple(refs[layer])])
        if not projections:
            issues[n].append('no mapped segments')
        results[n] = dict(layers=projections, issues=issues[n],
                          transitions=[transition(n, v) for v in vias[n]])
    return dict(results=results, references=refs, source=cfg['source'], stitch_radius_mm=limit,
                release_allowed=False, limits=['saved filled zones only, refill working copy first', 'arcs approximated with <=1 micron sagitta',
                'centerline gaps include antipads, pads and track copper not counted',
                'component proximity cannot prove HF continuity, impedance or current distribution'])


def main():
    import pcbnew as k
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('config', type=Path)
    args = parser.parse_args()
    try:
        before = [sha(args.board), sha(args.config)]
        report = review(k.LoadBoard(str(args.board)), json.loads(args.config.read_text()))
        if before != [sha(args.board), sha(args.config)]:
            raise ValueError('source changed')
        report.update(hashes=before, kicad=k.Version())
        print(json.dumps(report, indent=2))
        return int(any(r['issues'] or any(m['gaps'] for m in r['layers'].values()) or
                       any(t['status'] in ('unverified','no_local_stitch') for t in r['transitions'])
                       for r in report['results'].values()))
    except (ValueError, KeyError, AttributeError, OSError, TypeError, RuntimeError, ImportError) as e:
        print(json.dumps(dict(error=str(e), release_allowed=False)))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
