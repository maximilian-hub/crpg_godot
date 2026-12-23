"""Archived shared-search evidence and reproducible checks at the Wraith cutoff."""
import os
import tempfile
import unittest
from pathlib import Path

from dupre_supplement import invoke, move, read, sha
from grade_dupre_challenger import native
from run_dupre_challenger import TRIALS, stable
from run_dupre_pair_probe import PAIR, validate_pair
from run_dupre_planning_exam import source


class PairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read("tools/dupre_pair_results.json")

    def test_panel(self):
        cases = self.report["cases"]
        self.assertEqual(len(cases),27)
        for rows in cases.values():
            self.assertEqual([r["trial"] for r in rows],[t[0] for t in TRIALS])
            a,b = (stable(r) for r in rows[:2])
            del a["trial"],b["trial"]
            self.assertEqual(a,b)
        self.assertEqual(self.report["commits"]["fixed1"]["stable"],self.report["commits"]["fixed2"]["stable"])

    def test_two_completed_alternatives(self):
        for name,rows in self.report["cases"].items():
            for r in rows:
                before = r.get("ordinary",r["played"])
                after = r["played"]
                for policy,action in (("baseline",before),("candidate",after)):
                    self.assertEqual(r[policy]["move"],move(action))
                    self.assertEqual(r[policy]["proof"],sha([name,action]))
                    self.assertIn(r[policy]["proof"],self.report["replies"])
                if r["status"]!="partial_comparison":
                    self.assertEqual(before,after)
                    self.assertNotIn("pair",r)
                    continue
                self.assertIsNone(r["value"])
                self.assertEqual(len(r["iterations"]),r["depth"])
                last = r["iterations"][-1]
                self.assertEqual(native(before),native(last["line"][0]))
                self.assertFalse(r["assumptions"]["samples"])
                pair = r["pair"]
                full = self.report["uncapped"][f"{name}.{pair['depth']}"]
                self.assertEqual(full["depth"],pair["depth"])
                self.assertGreaterEqual(full["value"],pair["alternative"]["value"])
                self.assertEqual(pair["depth"],r["depth"]+1)
                self.assertLess(pair["completed_roots"],r["legal"])
                self.assertGreaterEqual(pair["completed_roots"],2)
                self.assertGreater(pair["alternative"]["value"],pair["prior"]["value"])
                for field,action in (("prior",before),("alternative",after)):
                    self.assertEqual(pair[field]["bound"],"exact")
                    self.assertEqual(pair[field]["action"],native(action))
                    self.assertIn(pair[field],full["checked"])
                self.assertFalse(any(v["root"]==native(after) for v in r["vetoes"]))

    @unittest.skipUnless(os.environ.get("GODOT"),"Set GODOT for native cutoff checks")
    def test_wraith_boundary(self):
        c, = [c for c in read("tools/dupre_planning_exam.json")["cases"] if c["id"]=="wraith42"]
        f = source(c,archive_dir=None)["fixture"]
        batch = [dict(id=str(n),position=f["position"],context=f["review_context"],
                      depth=3,work=n,ms=-1,staged=False) for n in (705,706,840,3989)]
        with tempfile.TemporaryDirectory() as tmp:
            rows = invoke(os.environ["GODOT"],Path(tmp),"play",batch,script=PAIR)
        for r,p in zip(rows,batch): validate_pair(r,p)
        self.assertEqual([r["search"]["depth"] for r in rows],[2,2,2,3])
        self.assertEqual([r["search"]["status"] for r in rows],
                         ["last_completed","partial_comparison","partial_comparison","completed"])
        self.assertEqual([move(r["played"]) for r in rows],["b4e1","e6g4","e6g4","e6g4"])
        self.assertEqual([move(r["ordinary"]) for r in rows[1:3]],["b4e1","b4e1"])


if __name__=="__main__":
    unittest.main()
