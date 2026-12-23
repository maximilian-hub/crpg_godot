"""Check the archived primary decisions, promotion prompts and real continuations."""
import unittest

from dupre_supplement import move, read, sha
from grade_dupre_promotions import outcome
from run_dupre_challenger import stable
from run_dupre_promotions import ARMS, CASES, LIMITS, SMALL, schedule


class PromotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read("tools/dupre_promotion_results.json")
        cls.cases = cls.data["cases"]

    def test_independent_sets(self):
        oracle = self.data["oracle"]
        self.assertEqual(set(oracle),set(SMALL))
        self.assertEqual(sum(b["followups"] for b in oracle.values()),550)
        for name,b in oracle.items():
            roots = b["roots"]
            self.assertEqual(len(roots),7)
            self.assertEqual(len({sha(r["action"]) for r in roots}),7)
            self.assertEqual(sum(r["replies"] for r in roots),b["followups"])
            if name.startswith("escape"):
                self.assertEqual(len([r for r in roots if r["safe"]]),2)
                self.assertTrue(all(not r["safe"] for r in roots if r["action"]["choices"]))
            else:
                winners = [r["action"]["choices"][0]["option"] for r in roots if r["winning"]]
                self.assertCountEqual(winners,["knight"] if name.startswith("knight") else ["queen","rook"])

    def test_frozen_trials(self):
        commits = self.data["commits"]
        self.assertEqual(commits["fixed1"]["stable"],commits["fixed2"]["stable"])
        self.assertEqual(set(self.cases),set(CASES))
        for label,ms,work in LIMITS:
            requests = schedule(dict.fromkeys(CASES,{}),label,ms,work)
            self.assertEqual(len({p["id"] for p in requests}),len(CASES)*2)
        for name,rows in self.cases.items():
            self.assertEqual([(r["trial"],r["arm"]) for r in rows],
                             [(label,a) for label,_,_ in LIMITS for a in ARMS])
            for r in rows:
                a = r["played"]
                self.assertEqual(r["move"],move(a))
                self.assertEqual(r["proof"],sha([name,a]))
                proof = self.data["proofs"][r["proof"]]
                second = r["follow"] and r["follow"]["played"]
                self.assertEqual(r["passed"],outcome(name,a,proof,second,self.data["oracle"]))
                if name in SMALL or name.startswith("grant"):
                    self.assertEqual(r["passed"],not (name.startswith("knight") and r["arm"]=="plain"))
                if name in ("win44","race","promotion"): self.assertTrue(r["passed"])
                for turn in [r,r["follow"]] if second else [r]:
                    self.assertTrue(turn["execution_matches"])
                    if r["trial"].startswith("fixed"): self.assertLessEqual(turn["resolutions"],840)
                    self.assertEqual(turn["promotion_work"] is not None,r["arm"]=="choices")
                    if turn["promotion_work"]:
                        self.assertLessEqual(turn["promotion_work"]["choices"],turn["resolutions"])
            for a,b in zip(rows[:2],rows[2:4]):
                self.assertEqual(stable(dict(a,trial=None)),stable(dict(b,trial=None)))

    def test_execution_matches_the_promoted_piece(self):
        for name in SMALL:
            if name.startswith("escape"): continue
            for r in self.cases[name]:
                if r["arm"]!="choices": continue
                a = r["played"]
                b = r["follow"]["played"]
                self.assertEqual(a["choices"][0]["owner"],a["color"])
                self.assertEqual(a["color"],a["next"])
                self.assertEqual(a["target"],b["from"])
                self.assertNotEqual(a["piece_id"],b["piece_id"])
                self.assertEqual(b["winner"],a["color"])
                self.assertEqual(r["line"][1],dict(b,sampled=False))
                self.assertEqual(r["value"],999998)
                self.assertGreater(r["promotion_work"]["choices"],0)


if __name__=="__main__":
    unittest.main()
