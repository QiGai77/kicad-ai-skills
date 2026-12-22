"""Real KiCad geometry regression; no benchmark files or task-specific rules."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from critical_review import review
try:
    import pcbnew as p
except ImportError:
    p = None


@unittest.skipUnless(p, "KiCad Python required")
class CriticalReview(unittest.TestCase):
    def board(self, different_layer=False, via_offset=0, branch=False, one_side_via=False):
        b = p.BOARD()
        v = lambda x,y: p.VECTOR2I(round(x*1e6),round(y*1e6))
        def track(net,a,z,layer):
            t=p.PCB_TRACK(b)
            t.SetStart(v(*a)); t.SetEnd(v(*z)); t.SetLayer(layer)
            t.SetWidth(200000); b.Add(t); t.SetNetCode(net.GetNetCode())
        def pad(net,ref,x,y,layer):
            f=p.FOOTPRINT(b); f.SetReference(ref); f.SetPosition(v(x,y)); b.Add(f)
            a=p.PAD(f); a.SetNumber("1"); a.SetAttribute(p.PAD_ATTRIB_SMD)
            ls=p.LSET(); ls.AddLayer(layer); a.SetLayerSet(ls); a.SetSize(v(0.6,0.6))
            a.SetPosition(v(x,y)); f.Add(a); a.SetNetCode(net.GetNetCode())
        for i,name in enumerate(("A","B")):
            net=p.NETINFO_ITEM(b,name); b.Add(net)
            y=2+i
            layer=p.B_Cu if i and different_layer else p.F_Cu
            use_via = (i==0 or not one_side_via) if via_offset is not None else False
            end_layer=p.B_Cu if use_via else layer
            pad(net,"S"+name,1,y,layer)
            pad(net,"T"+name,11,y,end_layer)
            if use_via:
                x=6+(via_offset if i else 0)
                track(net,(1,y),(x,y),layer)
                t=p.PCB_VIA(b); t.SetPosition(v(x,y)); t.SetWidth(600000)
                t.SetDrill(300000); t.SetViaType(p.VIATYPE_THROUGH)
                t.SetLayerPair(p.F_Cu,p.B_Cu); b.Add(t); t.SetNetCode(net.GetNetCode())
                track(net,(x,y),(11,y),end_layer)
            else:
                track(net,(1,y),(11,y),layer)
            if branch and not i:
                track(net,(6,y),(6,y+0.4),layer)
        return b
    def config(self):
        return {"pairs":[{"members":[{"net":n,"start_ref":"S"+n,"start_pad":"1"} for n in ("A","B")],
                          "source":"synthetic requirements only", "max_skew_mm":0.05,
                          "max_transition_offset_mm":1.1}]}
    def result(self,**kw):
        return review(self.board(**kw),p,self.config())["pairs"][0]
    def test_matched_straight(self):
        r=self.result(via_offset=None)
        self.assertEqual(r["status"],"PASS"); self.assertEqual(r["skew_mm"],0)
    def test_equal_lengths_wrong_layer(self):
        r=self.result(via_offset=None,different_layer=True)
        self.assertEqual(r["status"],"FAIL"); self.assertFalse(r["checks"]["layer_sequence"])
    def test_matched_transition(self):
        self.assertEqual(self.result()["status"],"PASS")
    def test_offset_transition(self):
        r=self.result(via_offset=2)
        self.assertEqual(r["status"],"FAIL"); self.assertFalse(r["checks"]["transition_offset"])
    def test_unmatched_transition(self):
        self.assertEqual(self.result(one_side_via=True)["status"],"FAIL")
    def test_branch_is_unverified(self):
        self.assertEqual(self.result(branch=True)["status"],"UNVERIFIED")
    def test_length_skew(self):
        b=self.board(via_offset=None)
        track=next(t for t in b.GetTracks() if t.GetNetname()=="B")
        end=p.VECTOR2I(track.GetEnd().x,track.GetEnd().y)
        mid=p.VECTOR2I(6000000,4000000)
        track.SetEnd(mid)
        t=p.PCB_TRACK(b); t.SetStart(mid); t.SetEnd(end)
        t.SetWidth(200000); t.SetLayer(p.F_Cu); b.Add(t)
        t.SetNetCode(track.GetNetCode())
        r=review(b,p,self.config())["pairs"][0]
        self.assertEqual(r["status"],"FAIL"); self.assertFalse(r["checks"]["skew"])
    def test_reject_missing_source(self):
        c=self.config(); c["pairs"][0]["source"]=""
        with self.assertRaises(ValueError): review(self.board(),p,c)
    def test_cli_preserves_input(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"b.kicad_pcb"; cfg=Path(d)/"c.json"
            p.SaveBoard(str(path), self.board())
            cfg.write_text(json.dumps(self.config()))
            original=path.read_bytes()
            result=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/"tools/critical_review.py"),
                                   str(path),str(cfg)],capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            report=json.loads(result.stdout)
            self.assertTrue(report["inputs_unchanged"]); self.assertFalse(report["release_allowed"])
            self.assertEqual(path.read_bytes(),original)
