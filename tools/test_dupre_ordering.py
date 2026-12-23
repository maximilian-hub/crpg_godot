"""Checks for the archived pilot and its distinction between visits and solves."""
import unittest
from copy import deepcopy

from dupre_supplement import read, sha
from grade_dupre_challenger import native
from grade_dupre_ordering import summarize
from run_dupre_ordering import ARMS, HORIZONS, LIMITS, schedule, stable, validate_batch


class OrderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read("tools/dupre_ordering_results.json")
        cls.cases = cls.report["cases"]

    def test_matrix(self):
        self.assertEqual(set(self.cases),set(HORIZONS))
        panel = dict.fromkeys(HORIZONS,{})
        for name,rows in self.cases.items():
            for trial,ms,work in LIMITS:
                inputs = [p for p in schedule(panel,trial,ms,work) if p["id"].startswith(name+".")]
                self.assertEqual([p["id"] for p in inputs],
                                 [name+"."+r["arm"] for r in rows if r["trial"]==trial])
            for arm in ARMS:
                places = [next(i for i,r in enumerate([x for x in rows if x["trial"]==trial]) if r["arm"]==arm)
                          for trial,ms,work in LIMITS if ms==7000]
                self.assertEqual(sorted(places),[0,1,2])

    def test_fixed_repeat(self):
        commits = self.report["commits"]
        self.assertEqual(commits["fixed1"]["stable"],commits["fixed2"]["stable"])
        for rows in self.cases.values():
            for arm in ARMS:
                a,b = [stable(r) for r in rows if r["arm"]==arm and r["trial"].startswith("fixed")]
                del a["trial"],b["trial"]
                self.assertEqual(a,b)
                self.assertLessEqual(a["resolutions"],256)

    def test_value_and_accounting(self):
        for name,rows in self.cases.items():
            values = {}
            for r in rows:
                self.assertEqual(r["depth"],len(r["iterations"]))
                self.assertEqual(r["proof"],sha([name,r["played"]]))
                if r["trial"]=="full":
                    self.assertEqual(r["depth"],HORIZONS[name])
                    self.assertFalse(r["stop"])
                    counts = r["ordering"]
                    self.assertEqual(counts["generated"]-counts["ranked"],counts["unranked_remainder"]+counts["matches"])
                for it in r["iterations"]:
                    self.assertEqual(values.setdefault(it["depth"],it["score"]),it["score"])
                    self.assertLessEqual(it["ranked"],it["generated"])
                    if r["trial"].startswith("seven"):
                        self.assertLessEqual(it["ready_us"],7000000)
                if r["solved"]:
                    self.assertTrue(r["goal"])
                    self.assertEqual(r["played"],self.report["targets"][name])
                    self.assertIn(r["answer_us"],[it["ready_us"] for it in r["iterations"]])
                    self.assertTrue(any(v.get("bound")=="exact" and v["depth"]==r["depth"]
                                        for v in r["target_visits"]))

    def test_unexpected_defense_needs_an_exact_result_and_a_proof(self):
        choice = self.report["targets"]["cannon158"]
        other = next(row["played"] for row in self.cases["cannon158"] if row["played"]!=choice)
        key = sha(["cannon158",choice])
        visit = dict(depth=1,action=native(choice),bound="exact",value=0)
        search = dict.fromkeys(("nodes","cutoffs","leaves","eval_us","ordering_us","royal_hints"),0)
        search.update(stop="",status="completed",value=0,vetoes=[],assumptions={},
                      resolutions=1,setup_us=0,depth=1,legal=14,attempted=1,execution_matches=True,
                      iterations=[dict(depth=1,score=0,ready_us=400,line=[dict(choice,sampled=False)])],
                      root_rows=[visit],last_iteration_started=[choice],root_visits=[visit],sibling={})
        row = dict(played=choice,id="cannon158.tactical",elapsed_us=500,search=search)
        evidence = self.report["proofs"]
        grade = summarize(row,other,evidence)
        self.assertFalse(grade["target_played"])
        self.assertTrue(grade["solved"])
        self.assertEqual(grade["answer_us"],400)
        refuted = {key:dict(evidence[key],defense=dict(status="refuted"))}
        self.assertFalse(summarize(row,choice,refuted)["solved"])
        visit["bound"] = "upper"
        with self.assertRaisesRegex(ValueError,"Selected a bound"):
            summarize(row,other,evidence)

    def test_started_or_bounded_is_not_a_solve(self):
        # Keep the target in a visit, but supply no completed choice.
        action = self.report["targets"]["wraith42"]
        visit = dict(depth=1,index=1,prior=0,action=native(action),start_us=100)
        search = dict.fromkeys(("nodes","cutoffs","leaves","eval_us","ordering_us","royal_hints"),0)
        search.update(stop="clock",status="unverified_fallback",value=None,vetoes=[],assumptions={},
                      resolutions=1,setup_us=0,depth=0,legal=69,attempted=1,execution_matches=True,
                      line=[action],iterations=[],root_rows=[],last_iteration_started=[action],
                      root_visits=[visit],sibling=dict(generated=69,ranked=69,probes=0))
        r = dict(played=action,id="wraith42.tactical",elapsed_us=7000000,search=search)
        proof = {sha(["wraith42",action]):dict(safety="HOLD",goal="HOLD")}
        self.assertIsNone(summarize(r,action,proof)["solved"])
        self.assertFalse(summarize(r,action,proof)["target_played"])
        visit.update(bound="upper",value=0,finish_us=300,through=1)
        self.assertFalse(summarize(r,action,proof)["target_played"])
        search["iterations"] = [dict(depth=1,score=0,resolutions=1,line=[dict(action,sampled=False)])]
        with self.assertRaisesRegex(ValueError,"Selected a bound"):
            summarize(r,action,proof)
        broken = deepcopy(r)
        broken["search"]["root_visits"].clear()
        with self.assertRaisesRegex(ValueError,"Missing root trace"):
            validate_batch([broken],[dict(id=r["id"],ms=7000,work=-1,depth=4)])
        visit["bound"] = "exact"
        search.update(status="completed",depth=1,stop="",value=0)
        search["iterations"][0]["ready_us"] = 400
        grade = summarize(r,action,proof)
        self.assertTrue(grade["target_played"])
        self.assertTrue(grade["safe"])
        self.assertIsNone(grade["goal"])
        self.assertIsNone(grade["solved"])
        self.assertIsNone(grade["answer_us"])


if __name__=="__main__":
    unittest.main()
