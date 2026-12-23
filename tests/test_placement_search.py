import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import placement_search as ps
from routing_plan import MM, Net, Rect, Terminal, compare

try:
    import pcbnew as k
except ImportError:
    k = None

CONFIG = {
    'source': 'synthetic fixture only',
    'moves': {'R1': [[2, 0, 0]], 'R2': [[-2, 0, 0]]},
    'checks': [{'kind': 'span', 'pads': ['R1.1', 'R2.1'], 'limit_mm': 7}],
    'trial': {'grid_mm': .5, 'states_per_order': 3000, 'nets': [
        {'name': 'SIGNAL', 'class': 'ordinary_signal', 'reference_review': 'confirmed',
         'layers': ['F.Cu'], 'width_mm': .2, 'clearance_mm': .2, 'via_diameter_mm': .6}]}
}


class Geometry(unittest.TestCase):
    def test_gap_once_but_stricter_side_wins(self):
        layers = ('F.Cu',)
        def line(name, y, gap):
            pins = tuple(Terminal(str(x), (x, y), frozenset(layers)) for x in (1000, 4000))
            return Net(name, pins, 200, gap, 600, layers, 0)
        for gap, count in [(200, 2), (350, 1)]:
            rows = compare([line('a', 1000, 200), line('b', 1500, gap)], [],
                           Rect(0, 0, 5000, 2500), layers, 250, 30000)
            self.assertEqual([len(row['routed']) for row in rows], [count, count])

    def test_loop_pair_and_separation(self):
        pts = dict(zip('abcd', [(0, 0), (3*MM, 0), (3*MM, 4*MM), (MM, 4*MM)]))
        for kind, keys, limit, expected in [('loop', 'abc', 11, -1),
                                            ('pair_delta', 'abcd', 1, 0),
                                            ('separation', 'ab', 4, -1)]:
            m = ps.measure(dict(kind=kind, pads=list(keys), limit_mm=limit), pts)
            self.assertEqual(m['margin_mm'], expected)
            self.assertEqual(m['within_proxy'], expected >= 0)

    def test_bad_constraints(self):
        for change in [dict(source=' '), dict(moves={'R1': [[0, 0, 0]]}),
                       dict(moves={str(i): [[1, 0, 0]] for i in range(8)}),
                       dict(moves={'R1': [[float('nan'), 0, 90]]}), dict(typo=True)]:
            with self.assertRaises(ValueError):
                ps.validate({**CONFIG, **change})

    def test_equal_or_blocked(self):
        a = dict(checks=[dict(margin_mm=2)], blockers=[])
        b = dict(checks=[dict(margin_mm=10)], blockers=['edge'])
        self.assertEqual(ps.frontier([a, a, b]), ('tie', []))
        self.assertEqual(ps.frontier([b]), ('none_feasible', []))


@unittest.skipUnless(k, 'KiCad native Python required')
class Native(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'trial.kicad_pcb'
        b = k.BOARD()
        edge = k.PCB_SHAPE(b)
        edge.SetShape(k.SHAPE_T_RECT)
        edge.SetStart(k.VECTOR2I(0, 0))
        edge.SetEnd(k.VECTOR2I(10*MM, 10*MM))
        edge.SetLayer(k.Edge_Cuts)
        b.Add(edge)
        n = k.NETINFO_ITEM(b, 'SIGNAL')
        b.Add(n)
        for ref, x in [('R1', 2), ('R2', 8)]:
            f = k.FOOTPRINT(b)
            f.SetReference(ref)
            f.SetPosition(k.VECTOR2I(x*MM, 5*MM))
            b.Add(f)
            p = k.PAD(f)
            p.SetNumber('1')
            p.SetAttribute(k.PAD_ATTRIB_SMD)
            p.SetLayer(k.F_Cu)
            p.SetLayerSet(p.SMDMask())
            p.SetSize(k.VECTOR2I(MM//2, MM//2))
            p.SetPosition(f.GetPosition())
            p.SetNet(n)
            f.Add(p)
        k.SaveBoard(str(self.path), b)
        self.cfg = copy.deepcopy(CONFIG)

    def test_combination_and_trial(self):
        src = self.path.read_bytes()
        result = ps.search(self.path, self.cfg)
        self.assertEqual(result['pareto_indices'], [3])
        self.assertEqual([r['trial']['length_mm'] for r in result['candidates']], [6, 4, 4, 2])
        self.assertFalse(result['release_allowed'])
        self.assertEqual(self.path.read_bytes(), src)

    def test_reserve_collision_edge_and_limits(self):
        self.cfg.pop('trial')
        self.cfg['moves'] = {'R1': [[2, 0, 90], [6, 0, 0], [-3, 0, 0]]}
        self.cfg['reserve_mm'] = [[3, 4, 5, 6]]
        self.cfg['checks'][0]['limit_mm'] = 5
        result = ps.search(self.path, self.cfg)
        for row, issue in zip(result['candidates'], ['constraint:', 'reserve:', 'overlap:', 'edge:']):
            self.assertTrue(any(x.startswith(issue) for x in row['blockers']))
        self.assertEqual(result['status'], 'none_feasible')

    def test_off_grid_is_not_a_shorter_solution(self):
        self.cfg['moves'] = {'R1': [[1.1, 0, 0]]}
        result = ps.search(self.path, self.cfg)
        self.assertEqual(result['pareto_indices'], [0])
        self.assertIn('incomplete_trial', result['candidates'][1]['blockers'])

    def test_unknown_pin_and_lock(self):
        self.cfg['checks'][0]['pads'][0] = 'R1.9'
        with self.assertRaisesRegex(ValueError, 'ambiguous pad'):
            ps.search(self.path, self.cfg)
        b = k.LoadBoard(str(self.path))
        b.FindFootprintByReference('R1').SetLocked(True)
        k.SaveBoard(str(self.path), b)
        with self.assertRaisesRegex(ValueError, 'locked'):
            ps.search(self.path, CONFIG)

    def test_routed_movable_part_is_refused(self):
        b = k.LoadBoard(str(self.path))
        t = k.PCB_TRACK(b)
        t.SetNet(b.FindNet('SIGNAL'))
        t.SetStart(k.VECTOR2I(2*MM, 5*MM))
        t.SetEnd(k.VECTOR2I(8*MM, 5*MM))
        b.Add(t)
        k.SaveBoard(str(self.path), b)
        with self.assertRaisesRegex(ValueError, 'unrouted'):
            ps.search(self.path, CONFIG)

    def test_pinned_motor_board(self):
        import os
        import re
        from hashlib import sha256
        if not os.getenv('KICAD_ANAVI_BOARD'):
            self.skipTest('set KICAD_ANAVI_BOARD to the pinned ANAVI TB6612 PCB')
        from board_review import blocks
        src = Path(os.environ['KICAD_ANAVI_BOARD'])
        data = src.read_bytes()
        self.assertEqual(sha256(data).hexdigest(),
                         'd342b63cd1355e1c8ab0a3e9816e1157bdf311ca59face97f2086a0c72c76df6')
        text = data.decode()
        for a, b in reversed(list(blocks(text))):
            if re.match(r'\((segment|via|zone|arc)\s', text[a:b]):
                text = text[:a] + text[b:]
        self.path.write_text(text, encoding='utf-8')
        cfg = json.loads(Path(__file__).with_name('motor-placement.json').read_text())
        result = ps.search(self.path, cfg)
        self.assertEqual(src.read_bytes(), data)
        self.assertEqual(len(result['candidates']), 16)
        self.assertEqual(result['pareto_indices'], [10])
        for i, value in [(0, 22.511448), (10, 18.636478)]:
            self.assertAlmostEqual(result['candidates'][i]['checks'][0]['estimate_mm'], value, places=5)


class Outline(unittest.TestCase):
    def test_split_side_and_malformed_edges(self):
        from routing_plan import validate_rectangle
        sides = [((0, 0), (0, 4)), ((0, 4), (4, 4)), ((4, 4), (4, 0)), ((4, 0), (2, 0))]
        validate_rectangle(sides + [((0, 0), (2, 0))])
        for end in [(1, 0), (3, 0), (2, 1)]:
            with self.assertRaises(ValueError):
                validate_rectangle(sides + [((0, 0), end)])
