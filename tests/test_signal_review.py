from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from function_review import check
from return_path import gaps
try:
    from shapely import Polygon
except ImportError:
    Polygon = None


class Contract(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.xml = Path(tmp.name) / 'test.xml'
        self.xml.write_text('<export><components><comp ref="J1"><value>Jack</value></comp>'
                            '</components><nets><net name="DP"><node ref="J1" pin="1"/>'
                            '</net></nets></export>')
        self.spec = dict(source='fixture', parts={'J1':'Jack'}, nets={'DP':['J1.1']})
        self.board, self.f, self.p = Mock(), Mock(), Mock()
        self.board.GetFootprints.return_value = [self.f]
        self.f.GetReference.return_value = 'J1'
        self.f.GetValue.return_value = 'Jack'
        self.f.Pads.return_value = [self.p]
        self.p.GetNumber.return_value = '1'
        self.p.GetNetname.return_value = 'DP'

    def findings(self):
        return check(self.board, self.xml, {'link':self.spec})['functions']['link']['findings']

    def test_both_files_agree_but_wrong_requirement(self):
        self.assertFalse(self.findings())
        self.spec['nets'] = {'DN':['J1.1']}
        self.assertEqual(self.findings()[0]['expected'], 'DN')

    def test_missing_component(self):
        self.board.GetFootprints.return_value = []
        self.assertEqual(len(self.findings()), 2)

    def test_swapped_net(self):
        self.p.GetNetname.return_value = 'DN'
        self.assertEqual(self.findings()[0]['pcb'], ['DN'])

    def test_duplicate_pin(self):
        self.spec['nets']['DN'] = ['J1.1']
        with self.assertRaises(ValueError):
            self.findings()

    @skipUnless(Polygon, 'requires shapely')
    def test_copper_hole_and_outside(self):
        p = Polygon([(0,0),(10,0),(10,10),(0,10)], holes=[[(4,4),(6,4),(6,6),(4,6)]])
        self.assertEqual(gaps([[(1,5),(9,5)]], p)['uncovered_mm'], 2)
        self.assertEqual(gaps([[(1,2),(9,2)]], p)['uncovered_mm'], 0)
        self.assertEqual(gaps([[(1,2),(11,2)]], p)['uncovered_mm'], 1)
