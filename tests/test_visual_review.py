"""Synthetic regression fixtures for visual preflight, plus optional native board."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from visual_review import overlap, overlapping_pairs, board_review

try:
    import pymupdf
    import sheet_review
except ImportError:
    pymupdf = None
try:
    import pcbnew
except ImportError:
    pcbnew = None


class VisualTests(unittest.TestCase):
    def test_same_side_overlap_only(self):
        a = {"layer": "F", "box_mm": [0,0,2,2]}
        b = {"layer": "F", "box_mm": [1,1,3,3]}
        c = {"layer": "B", "box_mm": [0,0,2,2]}
        d = {"layer": "F", "box_mm": [3,0,5,2]}
        self.assertEqual(overlap(a["box_mm"], b["box_mm"]), 1)
        self.assertEqual(list(overlapping_pairs([a,b,c,d])), [(a,b,1)])

    @unittest.skipUnless(pymupdf, "PyMuPDF unavailable")
    def test_pdf_small_font_density_and_edge_candidates(self):
        with pymupdf.open() as doc:
            page = doc.new_page(width=100, height=100)
            page.insert_text((2, 12), "edge", fontsize=8)
            page.insert_text((50, 55), "tiny", fontsize=3)
            page.insert_text((25, 28), "normal", fontsize=8)
            data = sheet_review.page_metrics(page, page.get_text("words"))
            self.assertEqual(data["font_spans"], 3)
            self.assertIn("tiny", [x["text"] for x in data["small_font_candidates"]])
            self.assertIn("edge", [x["word"] for x in data["within_3mm_of_page_edge_candidates"]])
            self.assertGreater(data["density_grid"]["occupied_cells"], 1)
            self.assertEqual(sheet_review.page_metrics(page, [])["measurement_status"], "limited; inspect rendered page")

    @unittest.skipUnless(pcbnew, "pcbnew unavailable in this Python")
    def test_native_text_parts_and_trace_candidates(self):
        b = pcbnew.BOARD()
        def tx(value, layer, height, x, y):
            t = pcbnew.PCB_TEXT(b)
            t.SetText(value)
            t.SetLayer(layer)
            t.SetTextSize(pcbnew.VECTOR2I(height, height))
            t.SetTextThickness(100000)
            t.SetPosition(pcbnew.VECTOR2I(x,y))
            b.Add(t)
        tx("AB", pcbnew.F_SilkS, 500000, 1000000, 1000000)
        tx("CD", pcbnew.F_SilkS, 500000, 1100000, 1000000)
        tx("EF", pcbnew.B_SilkS, 500000, 1000000, 1000000)
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(0,0))
        t.SetEnd(pcbnew.VECTOR2I(100000,50000))
        t.SetLayer(pcbnew.F_Cu)
        t.SetWidth(100000)
        b.Add(t)
        r = board_review(b, pcbnew)
        self.assertEqual(r["coverage"]["visible_silk_text"], 3)
        self.assertEqual(len(r["silk"]["small_text"]), 3)
        self.assertEqual(len(r["silk"]["possible_text_overlaps"]), 1)
        self.assertEqual(len(r["routes"]["non_octilinear_straight_candidates"]), 1)
        self.assertEqual(len(r["routes"]["short_straight_candidates"]), 1)
        self.assertFalse(r["release_allowed"])


if __name__ == "__main__":
    unittest.main()
