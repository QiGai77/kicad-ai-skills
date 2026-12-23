"""Read-only joint footprint search. All measurements are pre-route proxies."""
import argparse
import itertools
import json
import math
from pathlib import Path

import routing_plan as planner
from routing_plan import MM, Rect


def number(v):
    if type(v) not in (int, float) or not math.isfinite(v) or abs(v) > 2000:
        raise ValueError("expected a finite board coordinate or dimension in mm")
    return v


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or set(required) - obj.keys() or obj.keys() - set(required) - set(optional):
        raise ValueError(f"expected {required}, optional {optional}")


def validate(cfg):
    fields(cfg, ['moves', 'checks', 'source'], ['reserve_mm', 'trial'])
    if not isinstance(cfg['source'], str) or not cfg['source'].strip():
        raise ValueError("missing constraint source")
    moves = cfg['moves']
    if not isinstance(moves, dict) or not 1 <= len(moves) <= 8:
        raise ValueError("select 1..8 unlocked parts")
    options = {}
    for ref, choices in sorted(moves.items()):
        if not isinstance(choices, list) or not choices:
            raise ValueError("missing move list")
        options[ref] = [(0, 0, 0)]
        for dx, dy, angle in choices:
            if type(angle) is not int or angle not in (0, 90, 180, 270):
                raise ValueError("quarter turns only")
            pose = (round(number(dx)*MM), round(number(dy)*MM), angle)
            if pose in options[ref]:
                raise ValueError("duplicate pose or explicit baseline")
            options[ref].append(pose)
    count = math.prod(map(len, options.values()))
    if count > 128:
        raise ValueError("split the search into local groups of <=128 poses")
    if not isinstance(cfg['checks'], list) or not 1 <= len(cfg['checks']) <= 64:
        raise ValueError("provide 1..64 sourced constraints")
    for c in cfg['checks']:
        fields(c, ['kind', 'pads', 'limit_mm'])
        n = {'span': 2, 'separation': 2, 'pair_delta': 4, 'loop': None}[c['kind']]
        pads = c['pads']
        if (not isinstance(pads, list) or not all(isinstance(p, str) for p in pads)
                or len(set(pads)) != len(pads) or (len(pads) != n if n else not 3 <= len(pads) <= 16)
                or number(c['limit_mm']) < 0):
            raise ValueError("invalid pad list or limit")
    if not isinstance(cfg.get('reserve_mm', []), list):
        raise ValueError("expected reserved rectangles")
    for x, y, u, v in cfg.get('reserve_mm', []):
        if not (number(x) < number(u) and number(y) < number(v)):
            raise ValueError("invalid reserved rectangle")
    if 'trial' in cfg:
        fields(cfg['trial'], ['nets'], ['grid_mm', 'states_per_order', 'policy'])
        _, budget = planner.validate_config(cfg['trial'])
        if count * budget * 6 > 6000000:
            raise ValueError("reduce trial budget or pose count")
    return options


def measure(check, points):
    p = [points[key] for key in check['pads']]
    kind = check['kind']
    if kind == 'loop':
        value = sum(math.dist(a, b) for a, b in zip(p, p[1:] + p[:1]))
    elif kind == 'pair_delta':
        value = abs(math.dist(*p[:2]) - math.dist(*p[2:]))
    else:
        value = math.dist(*p)
    limit = check['limit_mm'] * MM
    margin = value - limit if kind == 'separation' else limit - value
    return dict(**check, estimate_mm=round(value/MM, 6), margin_mm=round(margin/MM, 6),
                within_proxy=margin >= 0)


def envelope(fp):
    box = fp.GetBoundingBox(False, False)
    a, b = box.GetOrigin(), box.GetEnd()
    if a.x >= b.x or a.y >= b.y:
        raise ValueError("empty footprint envelope: " + fp.GetReference())
    return Rect(a.x, a.y, b.x, b.y)


def overlaps(a, b):
    return a.x1 < b.x2 and b.x1 < a.x2 and a.y1 < b.y2 and b.y1 < a.y2


def evaluate(board, parts, pose, cfg):
    boxes = {ref: envelope(fp) for ref, fp in parts.items()}
    reserve = [Rect(*(round(v*MM) for v in r)) for r in cfg.get('reserve_mm', [])]
    trial = cfg.get('trial', {'nets': []})
    nets, skipped, obstacles, bounds, copper = planner.extract_board(board, trial)
    issues = set()
    for ref in pose:
        box = boxes[ref]
        if not (bounds.has(box.x1, box.y1) and bounds.has(box.x2, box.y2)):
            issues.add('edge:' + ref)
        for other, ob in boxes.items():
            if other != ref and overlaps(box, ob):
                issues.add('overlap:' + '/'.join(sorted([ref, other])))
        for i, rect in enumerate(reserve):
            if overlaps(box, rect):
                issues.add(f'reserve:{ref}:{i}')
    points = {}
    for ref, fp in parts.items():
        for pad in fp.Pads():
            key = ref + '.' + pad.GetNumber()
            p = pad.GetPosition()
            points[key] = None if key in points else (p.x, p.y)
    checks = cfg['checks']
    for c in checks:
        for key in c['pads']:
            if points.get(key) is None:
                raise ValueError('missing or ambiguous pad: ' + key)
    metrics = [measure(c, points) for c in checks]
    for i, m in enumerate(metrics):
        if not m['within_proxy']:
            issues.add(f'constraint:{i}')
    result = dict(moves={r: [x/MM, y/MM, a] for r, (x, y, a) in pose.items()},
                  checks=metrics, blockers=sorted(issues))
    if issues or 'trial' not in cfg:
        return result
    if skipped:
        raise ValueError(f"trial coverage incomplete: {skipped}")
    step, budget = planner.validate_config(trial)
    if ((bounds.x2-bounds.x1)//step+1)*((bounds.y2-bounds.y1)//step+1) > 250000:
        raise ValueError("trial grid too large")
    obstacles.extend(planner.Obstacle(r, frozenset(copper)) for r in reserve)
    best = planner.compare(nets, obstacles, bounds, copper, step, budget, planner.policy(trial))[0]
    result['trial'] = best
    if best['unrouted']:
        result['blockers'].append('incomplete_trial')
    return result


def frontier(rows):
    def costs(row):
        values = [-m['margin_mm'] for m in row['checks']]
        if 'trial' in row:
            values.extend(row['trial'][k] for k in ('through_vias', 'length_mm', 'bends', 'near_steps'))
        return values
    feasible = {i: costs(r) for i, r in enumerate(rows) if not r['blockers']}
    if not feasible:
        return 'none_feasible', []
    if len(feasible) == 1:
        return 'single_survivor', list(feasible)
    if len(set(map(tuple, feasible.values()))) == 1:
        return 'tie', []
    return 'tradeoffs', [i for i, v in feasible.items() if not any(
        v != w and all(a <= b for a, b in zip(w, v)) for w in feasible.values())]


def search(path, cfg):
    import pcbnew as k
    choices = validate(cfg)
    before = planner.sha(path)
    board = k.LoadBoard(str(path))
    if board is None:
        raise ValueError("cannot load board")
    parts = {f.GetReference(): f for f in board.GetFootprints()}
    if len(parts) != len(list(board.GetFootprints())):
        raise ValueError("duplicate reference")
    if any(z.GetIsRuleArea() for z in board.Zones()):
        raise ValueError("native rule areas require manual review")
    if any(list(f.Zones()) for f in parts.values()):
        raise ValueError("footprint zones require manual review")
    routed = {t.GetNetname() for t in board.GetTracks() if t.GetNetname()}
    origins = {}
    for ref in choices:
        f = parts[ref]
        if f.IsLocked() or f.GetParentGroup() or any(p.IsLocked() for p in f.Pads()):
            raise ValueError('locked or grouped: ' + ref)
        if any(p.GetNetname() in routed for p in f.Pads()):
            raise ValueError("use an unrouted copy for " + ref)
        origins[ref] = (f.GetPosition().x, f.GetPosition().y, f.GetOrientationDegrees())
    rows = []
    for combo in itertools.product(*choices.values()):
        # Start each pose from the original to avoid cumulative coordinate rounding.
        if rows:
            board = k.LoadBoard(str(path))
            parts = {f.GetReference(): f for f in board.GetFootprints()}
        pose = dict(zip(choices, combo))
        for ref, (dx, dy, angle) in pose.items():
            f = parts[ref]
            px, py, base = origins[ref]
            x, y = px + dx, py + dy
            if max(abs(x), abs(y)) > 2000*MM:
                raise ValueError('position outside supported bounds')
            f.SetOrientationDegrees(base + angle)
            f.SetPosition(k.VECTOR2I(x, y))
        rows.append(evaluate(board, parts, pose, cfg))
    if planner.sha(path) != before:
        raise ValueError("input changed during search")
    status, indices = frontier(rows)
    return dict(status=status, baseline=0, pareto_indices=indices, candidates=rows,
                source=cfg['source'], board_sha256=before, kicad=k.Version(),
                source_unchanged=True, release_allowed=False,
                limitations=['pad centers and projected footprint boxes only', 'existing copper never follows moves',
                             'no native DRC, pin mapping, current, return path or impedance validation'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('constraints', type=Path)
    args = parser.parse_args()
    try:
        if args.board.suffix != '.kicad_pcb' or args.constraints.stat().st_size > 1048576:
            raise ValueError("expected PCB and <=1 MiB config")
        digest = planner.sha(args.constraints)
        report = search(args.board, json.loads(args.constraints.read_text(encoding='utf-8')))
        if planner.sha(args.constraints) != digest:
            raise ValueError("constraints changed")
        report['constraints_sha256'] = digest
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return int(report['status'] == 'none_feasible')
    except (ImportError, KeyError, AttributeError, ValueError, TypeError, RuntimeError, OSError, OverflowError) as exc:
        print(json.dumps(dict(status='unsupported', error=str(exc), release_allowed=False)))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
