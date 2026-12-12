"""MuJoCo integration tests on the redistributable fixture."""
import unittest
import numpy as np
from panel import Panel,pack,ON,FIRE,bits
from evaluate import run,observe,outcome
from followup import Followup

class TestPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel=Panel()
    def test_contacts(self):
        p=self.panel;p.reset(371)
        a=0xA5
        depth,hi,_=p.play(a)
        self.assertEqual(pack(depth>=ON),a)
        self.assertLess(max(hi),FIRE)
        self.assertGreater(p.d.time,0)
        depth,hi,z=p.play(a,True)
        self.assertEqual(pack(depth>=FIRE),a)
        self.assertGreater(p.d.ncon,0)
        self.assertAlmostEqual(p.d.time,.55)
    def test_score(self):
        h=np.arange(8)[::-1]
        trace=np.tile(bits(7)*.015,(80,1))
        self.assertEqual(outcome(trace[-1],trace,h,224),(1,224))
        trace[60,2]=0
        self.assertEqual(outcome(trace[-1],trace,h,224),(0,224))
        trace[60,2]=.015;trace[7,6]=.012
        self.assertEqual(outcome(trace[-1],trace,h,224),(0,224))
    def test_noise(self):
        h=np.arange(8)[::-1]
        result=observe(bits(15)*.004,h,bits(3),bits(0x48))
        self.assertEqual(result,[-1,-1,0,1,1,1,0,1])
    def test_repeat(self):
        a,b=[run(self.panel,'open',80001,'active') for _ in range(2)]
        for k in a:
            if not k.endswith('_ms'):self.assertEqual(a[k],b[k])
    def test_spread(self):
        p=Followup('spread',3,77,.03,.35)
        for size in [3,3,3,3,2]:
            a=p.probe();self.assertEqual(a.bit_count(),size)
            p.observe(bits(a).astype(int).tolist())
        self.assertEqual(p.decide()[0].bit_count(),2)
    def test_invalid(self):
        for a in (0,31,257):
            with self.assertRaises(ValueError):self.panel.play(a)
