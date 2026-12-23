"""Cross-check a design-intent manifest against KiCad XML and physical pad nets."""
import xml.etree.ElementTree as ET
from collections import defaultdict


def check(board, xml, contract):
    root = ET.parse(xml)
    sch, pcb = defaultdict(set), defaultdict(set)
    values = {c.get('ref'): c.findtext('value') for c in root.findall('components/comp')}
    actual, graphics = {}, []
    normalized = 0
    for n in root.findall('nets/net'):
        for node in n.findall('node'):
            sch[node.get('ref')+'.'+node.get('pin')].add(n.get('name'))
    for f in board.GetFootprints():
        ref = f.GetReference()
        if ref not in values and not any(p.GetNumber() for p in f.Pads()):
            graphics.append(ref)
            continue
        if ref in actual:
            raise ValueError('ambiguous physical reference: ' + ref)
        actual[ref] = f.GetValue()
        for p in f.Pads():
            if p.GetNumber():
                raw = p.GetNetname()
                name = raw.replace('{slash}', '/') if raw.startswith(('Net-(', 'unconnected-(')) else raw
                normalized += int(raw != name)
                pcb[ref+'.'+p.GetNumber()].add(name)
    report = {}
    if not contract or not isinstance(contract, dict):
        raise ValueError('missing function list')
    for title, spec in contract.items():
        if (not title.strip() or not spec['source'].strip() or not spec['parts']
                or not spec['nets'] or set(spec) != {'source','parts','nets'}):
            raise ValueError('incomplete manifest')
        findings, checked = [], set()
        for ref, value in spec['parts'].items():
            if not value or values.get(ref) != value or actual.get(ref) != value:
                findings.append(dict(ref=ref, expected=value, sch=values.get(ref), pcb=actual.get(ref)))
        for net, pins in spec['nets'].items():
            if not net or not isinstance(pins, list) or not pins or len(set(pins)) != len(pins):
                raise ValueError('empty or duplicate pins')
            for pin in pins:
                if pin in checked or pin.rsplit('.', 1)[0] not in spec['parts']:
                    raise ValueError('reused pin or missing part: '+pin)
                checked.add(pin)
                if sch.get(pin) != {net} or pcb.get(pin) != {net}:
                    findings.append(dict(pin=pin, expected=net, sch=sorted(sch.get(pin, set())),
                                         pcb=sorted(pcb.get(pin, set()))))
        if {p.rsplit('.', 1)[0] for p in checked} != set(spec['parts']):
            raise ValueError('each functional part requires a pin assertion')
        report[title] = dict(source=spec['source'], pins=len(checked), findings=findings)
    mismatch = [dict(pin=key, sch=sorted(expected), pcb=sorted(pcb.get(key, set())))
                for key, expected in sch.items() if key.split('.')[0] in actual and pcb.get(key) != expected]
    return dict(functions=report, ignored_unpinned=graphics, normalized_slashes=normalized, mapped_symbol_pins=sum(k.split('.')[0] in actual for k in sch),
                mismatches=mismatch, schematic_only=sorted(set(values)-set(actual)),
                board_only=sorted(set(actual)-set(values)),
                limits='Explicit part and pin assertions only. No functional simulation or approval.')


def package_escape(board, ref):
    """Classify first escape on an existing mixed-net package by exact endpoints."""
    import pcbnew as k
    from collections import Counter
    def coord(p):
        return p.x, p.y
    f = board.FindFootprintByReference(ref)
    if not f:
        raise ValueError('missing package '+ref)
    pads = list(f.Pads())
    xs, ys = zip(*(coord(p.GetPosition()) for p in pads))
    limits = min(xs), min(ys), max(xs), max(ys)
    links, vias = defaultdict(set), set()
    for t in board.GetTracks():
        net = t.GetNetname()
        if isinstance(t, k.PCB_VIA):
            vias.add((net, coord(t.GetPosition())))
        else:
            a, b = coord(t.GetStart()), coord(t.GetEnd())
            links[net, t.GetLayer(), a].add(b)
            links[net, t.GetLayer(), b].add(a)
    result = {}
    for pad in pads:
        net, pin, layer = pad.GetNetname(), pad.GetNumber(), pad.GetLayer()
        if not pin or pin in result:
            raise ValueError('ambiguous ball map')
        start = coord(pad.GetPosition())
        visited, pending = {start}, [start]
        kind = 'unresolved'
        if not net or net.startswith('unconnected-('):
            kind = 'unassigned_or_nc'
            pending.clear()
        for pt in pending:
            if (net, pt) in vias:
                kind = 'via'
                break
            if not (limits[0] <= pt[0] <= limits[2] and limits[1] <= pt[1] <= limits[3]):
                kind = 'surface'
                break
            for nxt in sorted(links[net, layer, pt] - visited):
                visited.add(nxt)
                pending.append(nxt)
        result[pin] = dict(net=net, first=kind)
    return dict(balls=result, counts=dict(Counter(v['first'] for v in result.values())),
                scope='Exact trace endpoints to first via or outside ball centers. Zones, pad contact, interior taps and receivers not resolved.')
