"""Regression checks for the combined offline challenger and its proof archive."""
from copy import deepcopy
import unittest

from dupre_supplement import read, sha
from grade_dupre_challenger import native
from grade_dupre_combined import ARMS, CASES, passed, summary
from run_dupre_promotions import LIMITS, check_combined, schedule


class CombinedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read("tools/dupre_combined_results.json")
        cls.cases = cls.data["cases"]

    def test_complete_schedule(self):
        self.assertEqual(set(self.cases),set(CASES))
        commits = self.data["commits"]
        self.assertEqual(commits["fixed1"]["stable"],commits["fixed2"]["stable"])
        self.assertEqual(self.data["oracle"],read("tools/dupre_promotion_results.json")["oracle"])
        for label,ms,work in LIMITS:
            batch = schedule(dict.fromkeys(CASES,{}),label,ms,work,combined=True)
            self.assertCountEqual([r["id"] for r in batch],[n+"."+a for n in CASES for a in ARMS])
        for name,rows in self.cases.items():
            self.assertEqual([(r["trial"],r["arm"]) for r in rows],
                             [(t,a) for t,_,_ in LIMITS for a in ARMS])
            self.assertEqual(summary(rows),self.data["summary"][name])

    def test_primary_and_retained_results(self):
        shortcuts = 0
        for name,rows in self.cases.items():
            direct = name in ("win44","race")
            if direct:
                a,b = [summary(rows)[arm] for arm in ARMS]
                self.assertLessEqual(2*b["median_us"],a["median_us"])
            for r in rows:
                child = r["follow"]
                self.assertEqual(bool(child),name.startswith(("knight_","queen_","grant_")))
                self.assertEqual(r["proof"],sha([name,r["played"]]))
                self.assertTrue(r["passed"] and passed(name,r,self.data["proofs"],self.data["oracle"]))
                if child:
                    self.assertEqual(child["proof"],sha([r["proof"],child["played"]]))
                    self.assertEqual(r["played"]["next"],child["played"]["color"])
                    self.assertEqual(child["played"]["winner"],r["played"]["color"])
                    self.assertEqual(r["value"],999998)
                for t in [r,child] if child else [r]:
                    self.assertTrue(t["execution_matches"])
                    w = t["promotion_work"]
                    self.assertTrue(0<=t["policy_choices"]<=w["choices"]<=t["resolutions"])
                    if r["trial"].startswith("fixed"):
                        self.assertLessEqual(t["resolutions"],840)
                    else:
                        self.assertLessEqual(max(t["ready_us"]),7000000)
                    if r["arm"]=="choices":
                        self.assertIsNone(t["verification"])
                    elif t is child or direct:
                        shortcuts += 1
                        self.assertEqual(t["verification"],"won")
                        self.assertEqual((t["depth"],t["attempted"],t["value"]),(1,1,999999))
                        self.assertEqual(t["work"],[t["legal"]+w["choices"]])
                        self.assertEqual(t["resolutions"],t["work"][0]+1)
                        self.assertEqual(t["line"],[dict(t["played"],sampled=False)])
                        self.assertFalse(t["played"]["choices"])
                    else:
                        self.assertEqual(t["verification"],"none")
        self.assertEqual(shortcuts,40)

    def test_reject_unverified_followup(self):
        r = self.cases["knight_white"][1]
        proofs = deepcopy(self.data["proofs"])
        proofs[r["follow"]["proof"]]["random_leaves"] = 1
        self.assertFalse(passed("knight_white",r,proofs,self.data["oracle"]))
        self.assertFalse(passed("knight_white",dict(r,follow=None),self.data["proofs"],self.data["oracle"]))

    def test_matched_work_and_cost(self):
        expected = {}
        for name,rows in self.cases.items():
            if name in ("win44","race"): continue
            for a,b in zip(rows[::2],rows[1::2]):
                if (a["depth"],a["played"])==(b["depth"],b["played"]): continue
                for src,dest in ((a,b),(b,a)):
                    key = ".".join((name,src["trial"],dest["arm"]))
                    expected[key] = dict(work=src["resolutions"],depth=src["depth"],
                                         move=src["move"],reproduced=True)
        self.assertEqual(self.data["replay"],expected)
        costs = self.data["matched_cost"]
        for n in ("italian","gambit","grant_white","grant_black","quarterly100"):
            group = [r for r in costs if r["name"]==n]
            self.assertCountEqual([r["arm"] for r in group],list(ARMS)*4)
            self.assertEqual(len({(r["search"],r["work"],r["depth"]) for r in group}),1)

    def test_reject_unpaid_choices_and_verification(self):
        a = self.cases["race"][1]["played"]
        m = native(a)
        line = [dict(a,sampled=False)]
        root = dict(action=m,bound="exact",value=999999)
        s = dict(verification="won",status="completed",stop="",execution_matches=True,depth=1,
                 attempted=1,line=line,value=999999,legal=2,policy_choices=0,setup_us=0,elapsed_us=1,
                 promotion_work=dict(prompts=1,choices=4,pruned=0),resolutions=7,
                 iterations=[dict(line=line,score=999999,resolutions=6)],
                 root_rows=[root,dict(action={},bound="upper",value=0)],last_iteration_started=[m,{}])
        row = dict(id="test",played=a,search=s)
        req = dict(id="test",arm="combined",position=dict(current_turn="white"),ms=-1,work=7)
        check_combined([row],[req])
        for patch in (dict(resolutions=6),dict(policy_choices=5),dict(verification="won",attempted=2),
                      dict(promotion_work=dict(prompts=1,choices=3,pruned=1))):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                check_combined([dict(row,search=dict(s,**patch))],[req])
        for patch in (dict(work=6),dict(arm="choices")):
            with self.assertRaises(ValueError):
                check_combined([row],[dict(req,**patch)])


if __name__=="__main__":
    unittest.main()
