"""Regression checks for the two-activation Wraith experiment."""
from copy import deepcopy
import unittest

from dupre_supplement import read, sha
from dupre_wraith_horizon import board, cases, expensive_bait
from run_dupre_wraith_horizon import ARCHIVE, COST, MAIN, ROOT, sources


class WraithHorizon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.search = cls.data["search"]
        cls.prior = cls.data["prior"]

    def test_inputs_and_isolation(self):
        self.assertEqual(self.data["sources"],sources())
        self.assertEqual(self.data["inputs"],sha({**cases(),**expensive_bait()}))
        builds = self.data["build"]
        for arm in ("pair-risk","pair-strong"):
            self.assertEqual(builds[arm]["source"],builds[arm+"-asan"]["source"])
        self.assertEqual(len({b["source"] for b in builds.values()}),7)
        self.assertEqual(set(COST),set(self.search))

    def test_activation_schedule_and_controls(self):
        tests = cases()
        for key in MAIN:
            n,side = key.split(".")
            p = tests[key]
            self.assertEqual(p,board(side,int(n)))
            e, = p["autonomous_entities"]
            self.assertEqual(e["custom"]["next_move_turn"]-p["global_turn_number"],
                             int(side=="black")+(2 if n=="6" else 0))
            self.assertEqual(len(p["tile_effects"]),1 if n=="6" else 3)
            self.assertEqual(dict(p,tile_effects=[]),tests[key+".clear"])
            moved = deepcopy(p)
            moved["autonomous_entities"][0]["custom"]["next_move_turn"] += -1 if n=="6" else 1
            self.assertEqual(moved,tests[key+".shift"])
        with self.assertRaises(ValueError): board("white",7)

    def test_godot_proofs(self):
        proof = self.data["proof"]["cases"]
        for k in MAIN:
            r = proof[k]
            self.assertEqual(len(r["safe"]),2)
            self.assertTrue(r["clear"])
            self.assertEqual(r["shifted"],k.startswith("8"))
            self.assertEqual(r["deaths"],{"3":1,"5":3,"6":16} if k.startswith("6") else {"5":2,"7":13,"8":138})
            self.assertEqual(r["safe"],proof[k+".queen"]["safe"])

    def test_depth_is_separate_from_score(self):
        for arm in ("pair","control"):
            for k in MAIN:
                n = int(k[0])
                test = self.search[arm][k]
                self.assertEqual(test["plain"]["first"],n)
                self.assertEqual(test["extended"]["first"],n-1)
                self.assertEqual(test["normal"]["first"],5 if n==6 else None)
                self.assertEqual(test["normal"]["moves"],test["extended"]["moves"][:5])
                trial = self.search[arm+"-risk"][k]["normal"]
                self.assertEqual(trial["safe"],list(range(1 if n==6 else 2,6)))
                self.assertEqual(trial["work"][trial["first"]-1],6 if n==6 else 32)
                self.assertTrue(all(abs(v)<900000 for v in trial["scores"]))
                capture = "a2b3" if k.endswith("white") else "a7b6"
                self.assertEqual(self.search[arm+"-risk"][k+".clear"]["normal"]["moves"][-1],capture)

    def test_higher_penalty_regression(self):
        for arm,prior in self.prior.items():
            self.assertEqual((prior["boards"],prior["direct"],prior["fixed_losses"],prior["changed"]),(134,34,[],[]))
        self.assertEqual(self.prior["pair"]["unsafe"],1289)
        smaller = self.prior["pair-risk"]
        self.assertEqual(smaller["unsafe"],530)
        self.assertEqual(sum(d["saved"] for d in smaller["differences"].values()),759)
        self.assertFalse(any(d["lost"] for d in smaller["differences"].values()))
        for side in ("white","black"):
            self.assertEqual(smaller["differences"]["engulf_loss."+side]["saved"],23)
            k = "8."+side+".queen"
            self.assertIsNone(self.search["pair-risk"][k]["normal"]["first"])
            self.assertEqual(self.search["pair-strong"][k]["normal"]["first"],2)
        larger = self.prior["pair-strong"]["differences"]
        self.assertEqual({k:v["lost"] for k,v in larger.items() if v["lost"]},
                         {"delay.black.rook":list(range(222,236))})

    def test_slow_iteration_does_not_hide_losses(self):
        extra = self.data["extra"]
        self.assertEqual(sum(1+r["last"]-r["first"] for r in extra.values()),107)
        self.assertEqual({k:r["unsafe"] for k,r in extra.items() if r["unsafe"]},
                         {"delay.black.rook":{"pair-strong":list(range(236,252))}})
        self.assertEqual(extra["delay.black.rook"]["last"],253)

    def test_repeated_decisions(self):
        outcomes = self.data["play"]["outcomes"]
        self.assertEqual(len(outcomes),56)
        for k in MAIN:
            self.assertTrue(outcomes["pair/"+k+"/840"])
            self.assertFalse(outcomes["pair-risk/"+k+"/840"])
            self.assertFalse(outcomes["pair-risk/"+k+"/-1"])
            self.assertFalse(outcomes["pair-deep/"+k+"/-1"])
        self.assertEqual(self.data["lines"]["lines"],3294)
        self.assertEqual(self.data["lines"]["actions"],9572)

    def test_new_work_limits(self):
        trials = self.data["edges"]
        self.assertEqual(set(trials),set(MAIN)|set(expensive_bait()))
        self.assertEqual(sum(len(r["limits"]) for r in trials.values()),240)
        self.assertEqual(sum(len(r["saved"]["pair-risk"]) for r in trials.values()),84)
        for r in trials.values():
            self.assertEqual(r["limits"],sorted(set(r["limits"])))
            self.assertIn(840,r["limits"])
            self.assertFalse(r["lost"]["pair-risk"])
            self.assertTrue(set(r["saved"]["pair-risk"])<=set(r["unsafe"]))

    def test_cost_panels(self):
        for file in ("timings.json","repeat.json"):
            clock = read(ROOT/file)
            for label,panel in clock.items():
                for arm,rows in panel["samples"].items():
                    self.assertEqual(len(rows),6)
                    expected = self.prior[arm]["work"]["packed"] if label=="packed" else sum(
                        self.search[arm][k]["normal"]["work"][-1] for k in MAIN)
                    self.assertTrue(all(r["work"]==expected and min(r["cpu_us"],r["search_us"])>0 for r in rows))


if __name__=="__main__":
    unittest.main()
