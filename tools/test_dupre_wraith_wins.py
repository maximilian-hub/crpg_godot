"""Regression checks for the offline consecutive-win trial."""
from collections import Counter
from copy import deepcopy
import unittest

from dupre_supplement import read
from run_dupre_wraith_wins import ARCHIVE, ARMS, BATCHES, COST, STRESS, check_repeat, sources
from time_dupre_wraith_cost import LOCK


class ConsecutiveWins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.scan = cls.data["scan"]
        cls.games = cls.data["games"]

    def test_control_and_reproducibility(self):
        self.assertEqual(self.data["sources"],sources())
        self.assertEqual(read(COST)["builds"]["risk"],self.data["control"])
        self.assertEqual(read(LOCK)["prior"]["pair-risk"]["full"],self.scan["wraith"]["results"])
        self.assertNotEqual(self.data["candidate"]["library"],self.data["control"]["library"])
        repeat = deepcopy(self.data)
        for part in (repeat["scan"],repeat["comparison"],repeat["public"]["fixed"]):
            del part["development"]
        del repeat["games"]
        check_repeat(self.data,repeat)
        repeat["states"] = "changed"
        with self.assertRaises(ValueError): check_repeat(self.data,repeat)

    def test_diagnostic_precedes_selection(self):
        self.assertEqual(dict(earlier=34,wraith=134,traps=16,development=327),
                         {k:v["boards"] for k,v in self.scan.items()})
        self.assertEqual(38,sum(v["direct"] for v in self.scan.values()))
        self.assertEqual(68,sum(v["winning_lines"] for v in self.scan.values()))
        reasons = sum((Counter(v["verdicts"]) for v in self.scan.values()),Counter())
        self.assertEqual(dict(prompt=12,opposing_turn=6,eligible=2),reasons)
        self.assertEqual(set(STRESS),set(self.scan["wraith"]["first"]))
        self.assertEqual(0,len(self.scan["development"]["first"]))

    def test_work_and_other_decisions(self):
        results = self.data["comparison"]
        self.assertEqual(499,sum(r["unchanged"] for r in results.values()))
        self.assertEqual(12,sum(r["probes"] for r in results.values()))
        self.assertEqual(2,sum(r["disabled"] for r in results.values()))
        self.assertEqual(dict(proven=10,declined=18),
                         sum((Counter(r["charged"]) for r in results.values()),Counter()))
        for name,report in self.data["public"]["fixed"].items():
            self.assertEqual(self.scan[name]["boards"],report["boards"])
            self.assertEqual([],report["changed"])
        self.assertEqual(8,self.data["public"]["seeds"]["count"])

    def test_full_search_cannot_shorten_these_wins(self):
        follow = self.data["followups"]
        self.assertEqual((8,2,6),(follow["boards"],follow["direct"],len(follow["first"])))
        for name in STRESS:
            first = self.scan["wraith"]["first"][name]
            for i in range(4):
                proof = first if i==0 else follow["first"][name+"/"+str(i)]
                self.assertFalse(proof["faster"])
                self.assertEqual(first["moves"][i:],proof["moves"])
                self.assertEqual(proof["moves"],proof["final"])
                self.assertEqual([1]*(4-i)+[0],proof["passes"])
                self.assertEqual([4,3,3,2][i],proof["depth"])
                self.assertGreater(proof["full"],proof["work"]+5-i)

    def test_fresh_worker_on_every_pass(self):
        self.assertEqual((26,56),tuple(self.data["forecasts"][k] for k in ("lines","actions")))
        for name in STRESS:
            base = self.games["forward/risk"][name]["turns"]
            actor = "black" if name.endswith("white") else "white"
            for group in self.games.values():
                turns = group[name]["turns"]
                self.assertEqual(5,len({r["public"] for r in turns}))
                for i,(r,control) in enumerate(zip(turns,base)):
                    for key in ("public","settled","move","actor","winner","forecast","value"):
                        self.assertEqual(control[key],r[key],key)
                    self.assertEqual([actor,actor if i==4 else "","worker",1,"",999995+i],
                                     [r[k] for k in ("actor","winner","player","calls","reason","value")])
                    self.assertEqual([t["move"] for t in turns[i:]],r["forecast"])
                    self.assertEqual(len(r["iterations"]),r["depth"])

    def test_budget_and_depth(self):
        late = []
        for batch in BATCHES:
            for arm in ARMS:
                for game in self.games[batch+"/"+arm].values():
                    turns = game["turns"]
                    self.assertEqual(game["commit_us"],sum(r["commit_us"] for r in turns))
                    self.assertEqual(game["work"],sum(r["work"] for r in turns))
                    self.assertEqual(("won",1),(turns[-1]["verification"],turns[-1]["depth"]))
                    for i,r in enumerate(turns):
                        self.assertTrue(0<=r["ticket_us"]<=r["submit_us"]<r["think_us"]<=r["commit_us"])
                        if r["commit_us"]>7000000: late.append((arm,r["commit_us"]))
                        if i==4: continue
                        if arm=="fast":
                            self.assertEqual(("completed","","retained_win",5-i),
                                tuple(r[k] for k in ("status","stop","verification","replay")))
                            self.assertEqual(r["work"],r["iterations"][-1][0]+r["replay"])
                            self.assertEqual([4,3,3,2][i],r["depth"])
                            self.assertEqual(r["depth"],r["attempted"])
                        else:
                            self.assertEqual(("last_completed","clock","none",4,5),
                                tuple(r[k] for k in ("status","stop","verification","depth","attempted")))
        self.assertEqual([("risk",7016992)],late)

    def test_recovered_king_and_proof_interruptions(self):
        r = self.data["recoveries"]
        self.assertEqual(["boundary.black","boundary.white"],r["refused"])
        self.assertEqual(set(STRESS),set(r["proof"]))
        for p in r["proof"].values():
            self.assertNotEqual(p["actors"][0],p["actors"][1])
            self.assertEqual((5,"none"),(p["depth"],p["verification"]))
            self.assertLess(p["score"],999994)
        self.assertEqual(dict(before=8,interrupted=28,verified=8),self.data["cutoffs"]["counts"])
        self.assertIn("16 deadlines",self.data["guards"]["result"])
        for section in ("guards","lifecycle"):
            self.assertIn("-fsanitize=address,undefined",self.data[section]["flags"])
        self.assertEqual(2,len(self.data["lifecycle"]["results"]))
        for result in self.data["lifecycle"]["results"].values():
            self.assertIn("100 replacements",result)


if __name__=="__main__":
    unittest.main()
