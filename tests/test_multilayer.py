import os
from pathlib import Path
import shutil
import unittest
from test_escape_plan import k, pad, vec, ep, MM


@unittest.skipUnless(k and shutil.which('kicad-cli'), 'native KiCad required')
class Multilayer(unittest.TestCase):
    from test_escape_plan import Copper
    setUp = Copper.setUp
    wire = Copper.wire
    drc = Copper.drc

    def via(self, name, pos):
        v = k.PCB_VIA(self.b)
        v.SetPosition(vec(*pos))
        v.SetWidth(round(MM*self.cfg['via_mm']))
        v.SetDrill(round(MM*self.cfg['drill_mm']))
        v.SetLayerPair(k.F_Cu, k.B_Cu)
        v.SetNet(self.b.FindNet(name))
        self.b.Add(v)

    def test_cross_and_return(self):
        self.cfg.update(mode='transition', pads=['P1.1','P2.1','N1.1','N2.1'],
                        grid_mm=.25, max_gap_mm=.8, route_layers=['F.Cu','In2.Cu','F.Cu'],
                        via_mm=.6, drill_mm=.3, stitch_net='GND', stitch_radius_mm=2)
        for name, y in [('P',10), ('N',11)]:
            net = k.NETINFO_ITEM(self.b, name)
            self.b.Add(net)
            pad(self.b, name+'1', (5,y), net)
            pad(self.b, name+'2', (18,y), net)
        for name in ('BLOCK','GND'):
            self.b.Add(k.NETINFO_ITEM(self.b, name))
        self.wire('BLOCK', (12, 3), (12, 20), k.F_Cu)
        for x in (8, 16):
            self.via('GND', (x, 9))
        self.wire('GND', (8,9), (16,9), k.B_Cu)
        k.SaveBoard(str(self.path), self.b)
        result = ep.plan(self.path, self.cfg)
        self.assertEqual(len(result['transitions']), 2)
        for name, line in zip(('P','N'), result['paths']):
            for i, (a, b) in enumerate(zip(line, line[1:])):
                if a == b:
                    self.via(name, a)
                else:
                    self.wire(name, a, b, self.b.GetLayerID(result['layers'][i]))
        self.assertEqual(self.drc(), 0)
        with self.assertRaises(ValueError):
            ep.plan(self.path, dict(self.cfg, stitch_radius_mm=.1, states=1000))
        with self.assertRaises(ValueError):
            ep.plan(self.path, dict(self.cfg, via_mm=.9))

    def array(self, native=False):
        self.b.SetCopperLayerCount(10)
        if native:
            path = Path(os.environ['CYNTHION_BOARD'])
            original = k.LoadBoard(str(path))
            f = original.FindFootprintByReference('IC1')
            points = [(p.GetNumber(), p.GetPosition().x/MM-112, p.GetPosition().y/MM-72,
                       p.GetSize().x/MM) for p in f.Pads()]
            shutil.copyfile(path.with_suffix('.kicad_pro'), self.path.with_name('candidate.kicad_pro'))
            pitch, width, via, drill, gap = .8, .127, .41, .15, .127
        else:
            points = [(str(i*10+j), 14+1.27*i, 14+1.27*j, .45)
                      for i in range(10) for j in range(10)]
            pitch, width, via, drill, gap = 1.27, .2, .6, .3, .2
        f = k.FOOTPRINT(self.b)
        f.SetReference('U1')
        self.b.Add(f)
        keys = []
        for i, (num, x, y, size) in enumerate(points):
            n = k.NETINFO_ITEM(self.b, 'DATA'+str(i))
            self.b.Add(n)
            p = k.PAD(f)
            p.SetNumber(num)
            p.SetAttribute(k.PAD_ATTRIB_SMD)
            p.SetShape(k.PAD_SHAPE_CIRCLE)
            p.SetSize(vec(size, size))
            p.SetLayer(k.F_Cu)
            p.SetLayerSet(p.SMDMask())
            p.SetPosition(vec(x,y))
            p.SetNet(n)
            f.Add(p)
            keys.append('U1.'+num)
            pad(self.b, 'R'+str(i), (1+i%8, 2+i//8), n)
        self.cfg.update(mode='array', pads=keys, exit_layers=['In%d.Cu'%i for i in range(1,9)],
                        via_mm=via, drill_mm=drill, pitch_mm=pitch, width_mm=width, clearance_mm=gap)
        k.SaveBoard(str(self.path), self.b)
        result = ep.plan(self.path, self.cfg)
        self.assertEqual(len(result['escapes']), len(keys))
        self.assertEqual(len(result['per_layer']), 8 if native else 5)
        for row in result['escapes'].values():
            n = row['net']
            self.wire(n, row['ball'], row['via'], k.F_Cu)
            self.via(n, row['via'])
            layer = self.b.GetLayerID(row['layer'])
            self.wire(n, row['via'], row['elbow'], layer)
            self.wire(n, row['elbow'], row['exit'], layer)
        self.assertEqual(self.drc(), len(keys))
        with self.assertRaises(ValueError):
            ep.plan(self.path, dict(self.cfg, exit_layers=['B.Cu']))
        with self.assertRaises(ValueError):
            ep.plan(self.path, dict(self.cfg, pads=keys[:-1]))

    def test_full_array(self):
        self.array()

    @unittest.skipUnless(os.getenv('CYNTHION_BOARD'), 'set CYNTHION_BOARD')
    def test_ecp5_geometry(self):
        self.array(True)
