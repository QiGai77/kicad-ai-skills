import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import escape_plan as ep
import routing_plan as rp
from routing_plan import MM

try:
    import pcbnew as k
except ImportError:
    k = None


class Search(unittest.TestCase):
    def test_pressure_budget(self):
        b = rp.Budget(1)
        self.assertTrue(b.spend())
        self.assertFalse(b.spend())
        self.assertFalse(b.spend())
        self.assertEqual(b.left, 0)
        for setting in [dict(via=0), dict(retries=True), dict(bend=float('nan')),
                        dict(cost=2), dict(proximity=-1)]:
            with self.assertRaises(ValueError):
                rp.policy({'policy': setting})

    def test_jump_requires_clearance(self):
        def detour(a, b, offset):
            return not (b[0] == 5 and b[1] == 0)
        args = ((0, 0), (12, 0), (0, 4), 1)
        result = ep.pair(*args, 1, 4, 1, detour, 100)
        self.assertGreater(result['length_each_mm'], 12/MM)
        with self.assertRaisesRegex(ValueError, 'no coupled'):
            ep.pair(*args, 2, 4, 1, detour, 100)
        with self.assertRaisesRegex(ValueError, 'budget'):
            ep.pair(*args, 1, 4, 1, detour, 1)

    def test_conflicting_exits(self):
        compatible = lambda a, b: a != b
        with self.assertRaisesRegex(ValueError, 'no compatible'):
            ep.assign({'a': [1], 'b': [1]}, compatible, 100)
        solution, _ = ep.assign({'a': [1, 2], 'b': [1]}, compatible, 100)
        self.assertEqual(solution, {'a': 2, 'b': 1})
        with self.assertRaisesRegex(ValueError, 'budget'):
            ep.assign({'a': [1, 2], 'b': [1]}, compatible, 1)


def vec(x, y):
    return k.VECTOR2I(round(x*MM), round(y*MM))


def pad(b, ref, pos, net):
    f = k.FOOTPRINT(b)
    f.SetReference(ref)
    f.SetPosition(vec(*pos))
    b.Add(f)
    p = k.PAD(f)
    p.SetNumber('1')
    p.SetAttribute(k.PAD_ATTRIB_SMD)
    p.SetShape(k.PAD_SHAPE_CIRCLE)
    p.SetSize(vec(.4, .4))
    p.SetPosition(f.GetPosition())
    p.SetLayer(k.F_Cu)
    p.SetLayerSet(p.SMDMask())
    p.SetNet(net)
    f.Add(p)


@unittest.skipUnless(k and shutil.which('kicad-cli'), 'native KiCad required')
class Copper(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'board.kicad_pcb'
        self.b = b = k.BOARD()
        b.SetCopperLayerCount(6)
        edge = k.PCB_SHAPE(b)
        edge.SetShape(k.SHAPE_T_RECT)
        edge.SetStart(vec(0, 0))
        edge.SetEnd(vec(40, 40))
        edge.SetLayer(k.Edge_Cuts)
        b.Add(edge)
        self.cfg = dict(source='synthetic geometry test', layer='F.Cu', states=20000,
                        reference_review='confirmed', width_mm=.2, clearance_mm=.2)

    def wire(self, name, a, b, layer):
        t = k.PCB_TRACK(self.b)
        t.SetNet(self.b.FindNet(name))
        t.SetStart(vec(*a))
        t.SetEnd(vec(*b))
        t.SetLayer(layer)
        t.SetWidth(round(self.cfg['width_mm']*MM))
        self.b.Add(t)

    def drc(self):
        target = self.path.with_name('candidate.kicad_pcb')
        k.SaveBoard(str(target), self.b)
        out = target.with_suffix('.json')
        subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--severity-all',
                        '-o', str(out), str(target)], capture_output=True, check=True, timeout=45)
        data = json.loads(out.read_text())
        errors = [v['type'] for v in data['violations'] if v['severity'] == 'error']
        self.assertFalse(errors, errors[:10])
        return len(data['unconnected_items'])

    def test_pair_detour(self):
        for name, y in [('P', 10), ('N', 11)]:
            net = k.NETINFO_ITEM(self.b, name)
            self.b.Add(net)
            pad(self.b, name+'1', (5, y), net)
            pad(self.b, name+'2', (18, y), net)
        wall = k.NETINFO_ITEM(self.b, 'BLOCK')
        self.b.Add(wall)
        self.wire('BLOCK', (12, 9), (12, 12), k.F_Cu)
        self.cfg.update(mode='pair', pads=['P1.1', 'P2.1', 'N1.1', 'N2.1'],
                        grid_mm=.25, max_gap_mm=.8, clearance_mm=.2)
        k.SaveBoard(str(self.path), self.b)
        before = self.path.read_bytes()
        result = ep.plan(self.path, self.cfg)
        self.assertGreater(result['length_each_mm'], 13)
        for name, path in zip(('P', 'N'), result['paths']):
            for a, b in zip(path, path[1:]):
                self.wire(name, a, b, k.F_Cu)
        self.assertEqual(self.drc(), 0)
        self.assertEqual(before, self.path.read_bytes())
        with self.assertRaisesRegex(ValueError, 'no coupled'):
            ep.plan(self.path, dict(self.cfg, reference_voids_mm=[[8, 0, 9, 40]]))
        with self.assertRaisesRegex(ValueError, 'polarity'):
            ep.plan(self.path, dict(self.cfg, pads=['P1.1', 'P2.1', 'N2.1', 'N1.1']))
        with self.assertRaisesRegex(ValueError, 'reference'):
            ep.plan(self.path, dict(self.cfg, reference_review='unknown'))

    def test_bga(self):
        lib = Path(os.environ.get('KICAD_BGA_LIB','/usr/share/kicad/footprints/Package_BGA.pretty'))
        name = 'BGA-100_11.0x11.0mm_Layout10x10_P1.0mm_Ball0.5mm_Pad0.4mm_NSMD'
        if not (lib/(name+'.kicad_mod')).exists():
            self.skipTest('set KICAD_BGA_LIB')
        f = k.FootprintLoad(str(lib), name)
        f.SetReference('U1')
        f.SetPosition(vec(20, 20))
        self.b.Add(f)
        keys = ['D4', 'D5', 'D6', 'D7', 'E4', 'E7', 'F4', 'F7', 'G4', 'G5', 'G6', 'G7']
        for i, ball in enumerate(keys):
            n = k.NETINFO_ITEM(self.b, 'DATA'+str(i))
            self.b.Add(n)
            f.FindPadByNumber(ball).SetNet(n)
            pad(self.b, 'R'+str(i), (4+i*2, 4), n)
        self.cfg.update(mode='bga', pads=['U1.'+v for v in keys], exit_layer='B.Cu',
                        drill_mm=.3, via_mm=.6, pitch_mm=1)
        k.SaveBoard(str(self.path), self.b)
        before = self.path.read_bytes()
        result = ep.plan(self.path, self.cfg)
        self.assertEqual(len(result['escapes']), len(keys))
        for row in result['escapes'].values():
            n = row['net']
            self.wire(n, row['ball'], row['via'], k.F_Cu)
            v = k.PCB_VIA(self.b)
            v.SetPosition(vec(*row['via']))
            v.SetWidth(600000)
            v.SetDrill(300000)
            v.SetLayerPair(k.F_Cu, k.B_Cu)
            v.SetNet(self.b.FindNet(n))
            self.b.Add(v)
            self.wire(n, row['via'], row['exit'], k.B_Cu)
        self.assertEqual(self.drc(), len(keys))  # fanout only, destinations remain open
        self.assertEqual(before, self.path.read_bytes())
        with self.assertRaisesRegex(ValueError, 'no compatible'):
            ep.plan(self.path, dict(self.cfg, via_mm=.8))
