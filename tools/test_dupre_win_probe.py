"""Offline first-iteration results and failure paths. No saved games required."""
from copy import deepcopy
import unittest

from dupre_supplement import read
from grade_dupre_challenger import native
from grade_dupre_win_probe import compare, WINS
from run_dupre_win_probe import ARMS, CASES, LIMITS, check, schedule


class WinProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read("tools/dupre_win_results.json")

    def test_protocol(self):
        commits = self.report["commits"]
        self.assertEqual(commits["fixed1"]["stable"],commits["fixed2"]["stable"])
        self.assertEqual(set(self.report["cases"]),set(CASES))
        orders = []
        for label,ms,work in LIMITS:
            rows = schedule(dict.fromkeys(CASES,{}),label,ms,work)
            order = {r["id"].split(".")[0]:r["arm"] for r in rows[::2]}
            self.assertEqual(set(order),set(CASES))
            orders.append(order)
        for i in (1,3,4):
            self.assertTrue(all(orders[i][n]!=orders[i-1][n] for n in CASES))

    def test_decisions(self):
        for name,rows in self.report["cases"].items():
            self.assertEqual([(r["trial"],r["arm"]) for r in rows],
                             [(t,a) for t,_,_ in LIMITS for a in ARMS])
            summary = compare(name,rows,self.report["proofs"])
            self.assertEqual(summary,self.report["summary"][name])
            if name in WINS: self.assertTrue(summary["meets_time_goal"])
            for r in rows:
                if r["trial"].startswith("fixed"): self.assertLessEqual(r["resolutions"],840)
                if r["verification"]=="won":
                    self.assertEqual(r["depth"],1)
                    self.assertEqual(r["attempted"],1)
                    self.assertEqual(r["score"],999999)
                    self.assertEqual(r["resolutions"],r["legal"]+1)
                    self.assertEqual(r["line"],[dict(r["played"],sampled=False)])
                    self.assertFalse(r["played"]["choices"])
                    self.assertLessEqual(r["first_us"],r["elapsed_us"])
                if name not in WINS and r["trial"].startswith("fixed"):
                    other = next(x for x in rows if x["trial"]==r["trial"] and x["arm"]!=r["arm"])
                    for key in ("played","line","resolutions","depth","attempted","pair","assumptions"):
                        self.assertEqual(r[key],other[key])

    def test_matched_replay(self):
        expected = {}
        for name,rows in self.report["cases"].items():
            if name in WINS: continue
            for a,b in zip(rows[::2],rows[1::2]):
                if (a["played"],a["depth"])==(b["played"],b["depth"]): continue
                for item,other in ((a,b),(b,a)):
                    key = ".".join((name,item["trial"],other["arm"]))
                    expected[key] = dict(work=item["resolutions"],depth=item["depth"],
                                         move=item["move"],reproduced=True)
        self.assertEqual(expected,self.report["replay"])
        rows = self.report["quarterly_followup"]
        self.assertEqual(len(rows),8)
        self.assertEqual(len({r["search"] for r in rows}),1)
        self.assertTrue(all(r["depth"]==4 and r["work"]==4544 for r in rows))

    def test_reject_bad_proof(self):
        m = self.report["cases"]["race"][1]["played"]
        line = [dict(m,sampled=False)]
        root = dict(action=native(m),bound="exact",value=999999)
        result = dict(id="race.verify",played=m,search=dict(verification="won",status="completed",
            stop="",execution_matches=True,depth=1,attempted=1,line=line,value=999999,legal=1,
            root_rows=[root],last_iteration_started=[native(m)],setup_us=5,elapsed_us=20,resolutions=2,
            iterations=[dict(line=line,score=999999,resolutions=1)]))
        req = dict(id=result["id"],arm="verify",work=2,ms=1,position=dict(current_turn="white"))
        check([result],[req])
        for patch in (dict(depth=2),dict(attempted=2),dict(stop="clock"),dict(execution_matches=False),
                      dict(resolutions=1),dict(elapsed_us=996),dict(root_rows=[dict(root,bound="upper")]),
                      dict(last_iteration_started=[]),dict(value=999998)):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                check([dict(result,search=dict(result["search"],**patch))],[req])
        for field,value in (("winner","draw"),("color","black"),("choices",[{}]),("path",[])):
            broken = deepcopy(result)
            broken["played"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                check([broken],[req])
        for arm in ("plain","verify"):
            with self.assertRaises(ValueError):
                check([result],[dict(req,arm=arm,work=1)])


if __name__=="__main__":
    unittest.main()
