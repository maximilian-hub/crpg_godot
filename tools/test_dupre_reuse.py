"""Offline coverage for equal-work comparisons and defense ownership."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build_dupre_reuse import ARMS,carry,passage,prepare,window
from check_dupre_reuse_history import chess
from check_dupre_slime_cycle import assess,expand
from compare_dupre_reuse import compare_work,signature,summary
from dupre_native_controls import position,unit


class Effort(unittest.TestCase):
    def test_common_depth_only(self):
        a = dict(depth=3,levels=[5,25,85],move="a1a2",result="completed")
        b = dict(depth=2,levels=[5,20],move="a1b2",result="last_completed")
        first = compare_work(a,b)
        self.assertEqual([2,25,20,-5,-1,True],[first[k] for k in
                         ("depth","old","new","difference","depth_change","choice")])
        self.assertEqual(dict(boards=2,before=45,after=45,save=0,lower=1,higher=1,
                        deeper=1,shallower=1,changed=2),summary([first,compare_work(b,a)]))

    def test_bounds(self):
        a = dict(piece_id="p",kind=0,**{"from":[6,0]},target=[7,0],path=[[7,0]])
        row = dict(action=a,value=1,bound="upper")
        self.assertEqual(signature(row),signature(dict(row,value=0)))
        self.assertNotEqual(signature(row),signature(dict(row,bound="exact")))
        self.assertNotEqual(signature(dict(row,bound="exact")),signature(dict(row,bound="exact",value=0)))
        self.assertNotEqual(signature(row),signature(dict(row,action=dict(a,path=[[7,1]]))))

    def test_source_drift(self):
        for fn in (carry,passage,window):
            with self.assertRaises(ValueError): fn("missing","")
        with TemporaryDirectory() as d:
            for arms in ((),("other",),ARMS+ARMS):
                with self.assertRaises(ValueError): prepare(Path(d),arms)

    def test_double_step(self):
        samples = list(chess())
        self.assertEqual(6,len(samples))
        for t in samples:
            d = t["id"].endswith("/double")
            line = t["lines"]["abilities"]
            self.assertEqual(2+int(d),len(line))
            h = t["position"]["last_move"]
            if h: self.assertEqual(1+int(d),abs(h["to"][0]-h["from"][0]))


class Cycle(unittest.TestCase):
    def test_continuation_side(self):
        parent = dict(current_turn="white")
        child = dict(current_turn="black",battle=dict(over=False))
        forecast = dict(iterations=[dict(score=10*i) for i in range(1,8)])
        self.assertEqual([-30,-40,-50,-60,-70],assess(parent,child,forecast))
        self.assertEqual([30,40,50,60,70],assess(child,child,forecast))
        short = dict(iterations=[dict(score=999999)])
        self.assertEqual([-999998]*5,assess(parent,child,short))
        self.assertEqual([999999]*5,assess(parent,dict(battle=dict(over=True,result="white")),None))

    def test_no_missing_alternatives(self):
        a = dict(piece_id="p",kind=0,**{"from":[4,0]},target=[3,0],path=[[3,0]])
        row = dict(action=a,value=1,bound="exact")
        b = dict(row,action=dict(a,target=[4,1],path=[[4,1]]))
        p = position("white",[unit("rook","white",4,0)])
        options = expand("1",p,dict(tables=[[row,b],[b,row]]),{})
        self.assertEqual(2,len(options))
        for tables in ([[row,b],[row]],[[row,row]],[[dict(row,bound="upper")]],
                       [[dict(row,action=dict(a,promotion="queen"))]]):
            with self.assertRaises(ValueError): expand("1",p,dict(tables=tables),{})


if __name__=="__main__":
    unittest.main()
