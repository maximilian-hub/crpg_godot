"""Prevent timing selection bias and enforce the original interruption requirements."""
from collections import Counter
import unittest

from check_dupre_reuse_clock import comparable, report
from check_dupre_reuse import PLAN
from compare_dupre_reuse import ARCHIVE as STUDY, compare_work, summary
from dupre_supplement import read
from time_dupre_reuse import schedule


class Reuse(unittest.TestCase):
    def test_shared_work(self):
        data = read(STUDY)
        for k,t in data["result"].items():
            stats = {key:compare_work(old,data["players"][k][key]) for key,old in data["players"]["prior"].items()}
            self.assertEqual(stats,t["cases"])
            self.assertEqual(summary(list(stats.values())),t["summary"])
            self.assertEqual(0,t["summary"]["changed"])
        self.assertEqual({"passage","carry"},{k for k,t in data["result"].items() if t["summary"]["save"]>0})
        self.assertEqual(["cannon34","wraith43"],sorted(k for k,r in data["result"]["passage"]["cases"].items()
                                                         if r["depth_change"]>0))
        self.assertEqual(0,data["result"]["passage"]["summary"]["higher"])
        self.assertEqual("3d.3l.2",read(PLAN)["phase"])

    def test_pacing(self):
        boards = {str(n):{} for n in range(24)}
        arms = ["prior","passage","carry"]
        marks,rounds = Counter(),Counter()
        for i,(arm,mode,label,jobs) in enumerate(schedule(boards,arms)):
            self.assertEqual(4,len(jobs))
            rounds[(arm,mode,i%6)] += 1
            for q in jobs:
                self.assertEqual([7,7000,-1,False,False],[q[k] for k in ("depth","ms","work","black","white")])
                marks[(label.split("-")[0],arm,mode,q["id"])] += 1
        self.assertEqual({1},set(marks.values()))
        self.assertEqual({3},set(rounds.values()))
        self.assertEqual(432,len(marks))

    def test_drop_board_if_one_trial_not_matched(self):
        def item(engine,i,elapsed):
            return dict(key="k",player=engine,pace="maximum",round=str(i),us=elapsed,hit=False,
                        action="m",actual="worker",board="p",move="a2a3",value=50,work=10,
                        stop="none",depth=7,status="completed",error="",verified="none",
                        attempted=7,risks=dict(safe=True))
        rows = {i:item("prior" if i<3 else "passage",i%3,200 if i<3 else 100) for i in range(6)}
        def test():
            changes = {}
            result = report(rows,"passage","maximum",{"k":{"current_turn":"white"}},changes)
            return result,changes
        matched = test()[0]["same"]
        self.assertEqual((1,2,2),(matched["count"],matched["geometric"],matched["median_speed"]))
        base = rows[5]
        for change in (dict(depth=6),dict(status="partial_comparison"),dict(value=51),dict(stop="clock"),
                       dict(error="unsupported"),dict(us=7000001),dict(actual="emergency")):
            rows[5] = dict(base,**change)
            result,changes = test()
            self.assertEqual(0,result["same"]["count"])
            self.assertFalse(changes)
        rows[5] = dict(base,action="m2",move="b2b3",board="p2")
        result,changes = test()
        self.assertEqual(["k"],result["changes"])
        self.assertEqual(1,len(changes))
        self.assertEqual(0,result["same"]["count"])
        self.assertIsNone(comparable(dict(base,us=7000001)))
