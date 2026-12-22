"""Planner geometry and ordering regression tests; optional pcbnew CLI fixture."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from routing_plan import Rect,Obstacle,Terminal,Net,Budget,route,compare,validate_config,MM

F='F.Cu'; B='B.Cu'; CU=(F,B)
def t(x,y,layer=F): return Terminal(str((x,y)),(x,y),frozenset([layer]))
def n(name,terms,layers=(F,),vias=0): return Net(name,tuple(terms),2,1,4,tuple(layers),vias)

class RoutingPlanTests(unittest.TestCase):
    def test_diagonal_cannot_clip_expanded_box(self):
        self.assertTrue(Rect(5,5,8,8).hit((0,0),(12,12)))
        self.assertTrue(Rect(6,4,8,6).hit((0,0),(12,12)))
        self.assertFalse(Rect(6,2,8,3).hit((0,0),(12,12)))

    def test_branch_tree_and_no_crossing_reserved_copper(self):
        extent=Rect(0,0,100,100)
        first=n('first',[t(10,10),t(50,10),t(50,50)])
        second=n('second',[t(30,5),t(30,30)])
        rows=compare([first,second],[],extent,CU,5,100000)
        self.assertEqual(len(rows),2)
        self.assertEqual(len(rows[0]['routed']),2)
        self.assertEqual(len(next(x for x in rows[0]['routed'] if x['net']=='first')['paths']),2)
        self.assertEqual(rows[0]['through_vias'],0)

    def test_multilayer_detour_and_via_limit(self):
        extent=Rect(0,0,100,100)
        barrier=Obstacle(Rect(45,0,55,100),frozenset([F]))
        candidate=n('signal',[t(20,50),t(80,50)],CU,2)
        paths,error=route(candidate,[barrier],extent,CU,5,Budget(30000))
        self.assertIsNone(error)
        self.assertEqual(sum(a[2]!=b[2] for p in paths for a,b in zip(p,p[1:])),2)
        paths,error=route(n('signal',[t(20,50),t(80,50)],CU,1),[barrier],extent,CU,5,Budget(30000))
        self.assertIsNone(paths)
        self.assertIsNotNone(error)

    def test_budget_and_grid_refuse_without_partial_output(self):
        extent=Rect(0,0,100,100)
        paths,error=route(n('offgrid',[t(11,10),t(90,90)]),[],extent,CU,5,Budget(500))
        self.assertIsNone(paths); self.assertIn('off-grid',error)
        paths,error=route(n('budget',[t(10,10),t(90,90)]),[],extent,CU,5,Budget(1))
        self.assertIsNone(paths); self.assertIn('budget',error)

    def test_invalid_configuration_fails_closed(self):
        for cfg in ({}, {"nets":[{"name":"N","layers":"F.Cu"}]}, {"nets":[{"name":"N","layers":["F.Cu"],"width_mm":.2,"clearance_mm":.2,"via_diameter_mm":.1}]}):
            with self.assertRaises(ValueError): validate_config(cfg)

    def test_native_cli_read_only(self):
        try:
            import pcbnew as k
        except ImportError:
            self.skipTest('optional native KiCad pcbnew binding unavailable; run with KiCad Python')
        with tempfile.TemporaryDirectory() as d:
            board,config=Path(d)/'board.kicad_pcb',Path(d)/'config.json'
            b=k.BOARD();s=k.PCB_SHAPE(b);s.SetShape(k.SHAPE_T_RECT)
            s.SetStart(k.VECTOR2I(0,0));s.SetEnd(k.VECTOR2I(10*MM,10*MM));s.SetLayer(k.Edge_Cuts);b.Add(s)
            net=k.NETINFO_ITEM(b,'SIGNAL');b.Add(net)
            for i,(x,y) in enumerate([(2*MM,2*MM),(8*MM,8*MM)]):
                f=k.FOOTPRINT(b);f.SetReference(f'J{i+1}');f.SetPosition(k.VECTOR2I(x,y));b.Add(f)
                pad=k.PAD(f);pad.SetNumber('1');pad.SetAttribute(k.PAD_ATTRIB_SMD);pad.SetShape(k.PAD_SHAPE_RECT)
                pad.SetSize(k.VECTOR2I(500000,500000));pad.SetPosition(k.VECTOR2I(x,y))
                pad.SetLayer(k.F_Cu);pad.SetLayerSet(pad.SMDMask());pad.SetNet(net);f.Add(pad)
            k.SaveBoard(str(board),b)
            config.write_text(json.dumps({'grid_mm':.5,'nets':[{'name':'SIGNAL','class':'ordinary_signal','reference_review':'confirmed','layers':[F,B],'width_mm':.2,'clearance_mm':.2,'via_diameter_mm':.6,'max_vias':2}]}))
            before=hashlib.sha256(board.read_bytes()).digest()
            out=subprocess.run([sys.executable,str(ROOT/'tools/routing_plan.py'),str(board),str(config)],capture_output=True,text=True,timeout=30)
            self.assertEqual(out.returncode,0,out.stderr)
            report=json.loads(out.stdout)
            self.assertFalse(report['release_allowed'])
            self.assertTrue(report['evidence']['source_unchanged'])
            self.assertEqual(before,hashlib.sha256(board.read_bytes()).digest())
            # Materialize ONLY on this synthetic test copy to test the geometry
            # against KiCad's DRC; no schematic or parity claim.
            cli=shutil.which('kicad-cli')
            if cli:
                def drc(path, label):
                    target=Path(d)/f'{label}.json'
                    check=subprocess.run([cli,'pcb','drc','--format','json','--severity-all','-o',str(target),str(path)], capture_output=True,timeout=30)
                    self.assertEqual(check.returncode,0,check.stderr)
                    return json.loads(target.read_text())
                base=drc(board,'base')
                dest=Path(d)/'candidate.kicad_pcb'
                result=k.LoadBoard(str(board))
                net_code=result.FindNet('SIGNAL').GetNetCode()
                for candidate in report['orders'][0]['routed']:
                    for path in candidate['paths']:
                        for a,bp in zip(path,path[1:]):
                            self.assertEqual(a[2],bp[2]) # fixture needs no vias
                            track=k.PCB_TRACK(result)
                            track.SetStart(k.VECTOR2I(round(a[0]*MM),round(a[1]*MM)))
                            track.SetEnd(k.VECTOR2I(round(bp[0]*MM),round(bp[1]*MM)))
                            track.SetWidth(200000);track.SetLayer(result.GetLayerID(a[2]));track.SetNetCode(net_code)
                            result.Add(track)
                k.SaveBoard(str(dest),result)
                after=drc(dest,'after')
                self.assertGreater(len(base['unconnected_items']),0)
                self.assertEqual(len(after['unconnected_items']),0)
                self.assertFalse(any(v['severity']=='error' and not v.get('excluded',False) for v in after['violations']))
                self.assertEqual(before,hashlib.sha256(board.read_bytes()).digest())

if __name__=='__main__': unittest.main()
