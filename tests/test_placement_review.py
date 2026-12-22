"""Regression for target-scoped placement estimates; no KiCad install required."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from board_review import placement, placement_comparison, audit, MM, mst_edges

def p(ref, num, net, origin, offset=(0,0)):
    return ref,num,net,tuple(v*MM for v in origin),tuple(v*MM for v in offset)

class Placement(unittest.TestCase):
    def test_unrelated_two_pad_net_cannot_rank_target(self):
        pads=[p("J1","1","VBUS",(0,0)),p("U2","1","VBUS",(2,0)),
              p("R1","1","N",(0,5)),p("R2","1","N",(5,5))]
        candidates, outcome=placement_comparison(pads,"J1",None,[(0,0)])
        self.assertEqual(outcome["status"],"insufficient_evidence")
        self.assertEqual(outcome["pareto_candidate_indices"],[])
        self.assertTrue(all(x["span_mm"] is None and x["evaluated_nets"]==0 for x in candidates))
        self.assertEqual(candidates[0]["excluded_supply_like"],["VBUS"])

    def test_multi_terminal_target_changes_span(self):
        pads=[p("U1","1","DATA",(0,0),(2,0)),p("R1","1","DATA",(4,0)),p("R2","1","DATA",(6,0)),
              p("U2","1","UNRELATED",(0,5)),p("U3","1","UNRELATED",(50,5))]
        rows, outcome=placement_comparison(pads,"U1",None,[(0,0)])
        self.assertEqual(rows[0]["evaluated_net_names"],["DATA"])
        self.assertEqual(rows[0]["two_pad_nets"],0)
        self.assertEqual(rows[0]["span_mm"],4)
        self.assertEqual(rows[2]["span_mm"],8)
        self.assertEqual(outcome["status"],"estimate_only")
        self.assertEqual(outcome["pareto_candidate_indices"],[0])

    def test_equal_metrics_no_preference(self):
        pads=[p("U1","1","DATA",(0,0)),p("U2","1","DATA",(5,0))]
        _, outcome=placement_comparison(pads,"U1",None,[(0,0)])
        self.assertEqual(outcome["status"],"no_discriminating_evidence")
        self.assertEqual(outcome["pareto_candidate_indices"],[])

    def test_bounded_multinet_coverage(self):
        pads=[p("U1","1","N",(0,0))]+[p(f"R{i}","1","N",(i,0)) for i in range(81)]
        r=placement(pads,"U1",0)
        self.assertEqual(r["skipped_bounded"],["N"])
        self.assertIsNone(r["span_mm"])

    def test_candidate_geometry_and_locked(self):
        source="""(kicad_pcb (version 20240108) (generator pcbnew)
            (gr_rect (start 0 0)(end 20 20)(layer "Edge.Cuts") (stroke(width .05)(type default))(fill none))
            (footprint "Test" (layer "F.Cu")(at 5 5)(locked yes)
               (property "Reference" "U1")(fp_rect (start -1 -1)(end 1 1)(layer "F.CrtYd"))
               (pad "1" smd rect (at 0 0)(size 1 1)(layers "F.Cu") (net 1 "DATA")))
            (footprint "Test" (layer "F.Cu")(at 8 5)
               (property "Reference" "R1")(fp_rect (start -1 -1)(end 1 1)(layer "F.CrtYd"))
               (pad "1" smd rect (at 0 0)(size 1 1)(layers "F.Cu") (net 1 "DATA"))))"""
        report=audit(source,"U1",[(0,0),(3*MM,0),(-10*MM,0)])
        self.assertIn("locked_footprint",report["rotations"][1]["geometry"]["blockers"])
        self.assertIn("possible_courtyard_overlap:R1",report["rotations"][4]["geometry"]["blockers"])
        self.assertIn("courtyard_outside_rectangular_outline",report["rotations"][8]["geometry"]["blockers"])
        self.assertFalse(report["release_allowed"])

    def test_not_found_is_evidence_gap_not_crash(self):
        report=audit("(kicad_pcb (version 20240108) (generator pcbnew))","UNKNOWN")
        self.assertEqual(report["placement_comparison"]["status"],"insufficient_evidence")

if __name__=="__main__": unittest.main()
