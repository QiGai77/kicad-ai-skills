"""Deterministic comparison. Optional CLI baseline is an importable routing_plan module."""
import importlib
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import routing_plan as rp


def fixture(seed):
    points = random.Random(seed).sample(
        [(x, y) for x in range(10, 100, 10) for y in range(10, 100, 10)], 10)
    layers = ('F.Cu',)
    nets = []
    for j in range(0, 8, 2):
        pins = tuple(rp.Terminal(str(i), p, frozenset(layers))
                     for i, p in enumerate(points[j:j+2]))
        nets.append(rp.Net(str(j), pins, 2, 1, 4, layers, 0))
    blocks = [rp.Obstacle(rp.Rect(x-3, y-3, x+3, y+3), frozenset(layers))
              for x, y in points[-2:]]
    blocks += [rp.Obstacle(rp.Rect(*p.xy, *p.xy).expand(1), frozenset(layers), n.name, True)
               for n in nets for p in n.terminals]
    return nets, blocks, rp.Rect(0, 0, 100, 100), layers, 10, 1000


class ConflictRecovery(unittest.TestCase):
    def test_shared_budget_and_recovery(self):
        for seed in (6, 7, 8, 10, 12):
            args = fixture(seed)
            first = rp.compare(*args, rp.Policy(retries=0))[0]
            rows = rp.compare(*args)
            self.assertEqual(rows, rp.compare(*args))
            for row in rows:
                self.assertLessEqual(row['states'], args[-1])
                self.assertGreaterEqual(row['attempts'][-1]['remaining'], 0)
            if seed != 10:
                self.assertEqual(len(first['routed']), 3)
                self.assertEqual(len(rows[0]['routed']), 4)
                self.assertGreater(len(rows[0]['attempts']), 1)
            else:
                self.assertTrue(rows[0]['unrouted'])


if __name__ == '__main__':
    routers = [('current', rp.compare),
               ('without retries', lambda *a: rp.compare(*a, rp.Policy(retries=0)))]
    if len(sys.argv) > 1:
        routers.append(('baseline', importlib.import_module(sys.argv[1]).compare))
    for name, compare in routers:
        counts = [len(compare(*fixture(i))[0]['routed']) for i in range(20)]
        print(name, counts, sum(counts), 'nets,', counts.count(4), 'complete')
