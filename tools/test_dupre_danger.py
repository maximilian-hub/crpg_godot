"""Audit the saved decisions without touching any player recording."""
from copy import deepcopy
import unittest

from dupre_supplement import move, read, sha
from grade_dupre_danger import REFERENCE, assess
from run_dupre_challenger import stable
from run_dupre_danger import ARMS, CASES, LIMITS, ORDINARY, PANEL, SMALL, schedule
from run_dupre_danger_window import FOCUS


class DangerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read("tools/dupre_danger_results.json")
        cls.cases = cls.data["cases"]
        cls.refs = read(PANEL)
        cls.oracle = read(REFERENCE)["oracle"]

    def test_locked_panel(self):
        self.assertEqual(set(self.cases),set(CASES))
        self.assertEqual(self.data["commits"]["fixed1"]["stable"],self.data["commits"]["fixed2"]["stable"])
        for n in SMALL:
            self.assertEqual(self.data["protocol"]["positions"][n]["position"],sha(self.refs[n]["position"]))
        orders = []
        for label,ms,work in LIMITS:
            rows = schedule(dict.fromkeys(CASES,{}),label,ms,work)
            self.assertEqual(len({r["id"] for r in rows}),2*len(CASES))
            orders.append({r["id"].split(".")[0]:r["arm"] for r in rows[::2]})
        for i in (1,3,4):
            self.assertTrue(all(orders[i][n]!=orders[i-1][n] for n in CASES))

    def test_decisions_and_budgets(self):
        for n,rows in self.cases.items():
            self.assertEqual([(r["trial"],r["arm"]) for r in rows],[(t,a) for t,_,_ in LIMITS for a in ARMS])
            for a,b in zip(rows[::2],rows[1::2]):
                self.assertEqual(a["shallow"],b["shallow"])
                self.assertFalse(any(a["extension"].values()))
            for r in rows:
                self.assertEqual(r["proof"],sha([n,r["played"]]))
                self.assertEqual(r["grade"],assess(n,r,self.data["proofs"],self.data["probes"],self.refs,self.oracle))
                self.assertTrue(r["grade"]["safe"])
                if r["follow"]:
                    self.assertEqual(r["follow"]["proof"],sha([r["proof"],r["follow"]["played"]]))
                    self.assertEqual(r["follow"]["verification"],"won")
                x = r["extension"]
                self.assertLessEqual(x["wins"],x["lists"])
                self.assertLessEqual(x["resolutions"]+r["promotion_work"]["choices"],r["resolutions"])
                self.assertTrue(r["execution_matches"])
                self.assertLessEqual(r["depth"],3)
                if r["trial"].startswith("fixed"): self.assertLessEqual(r["resolutions"],840)
                if r["trial"].startswith("seven"): self.assertLessEqual(max(r["ready_us"]),7000000)
                if len(r["line"])>3:
                    self.assertEqual(r["depth"],3)
                    self.assertEqual(r["arm"],"danger")
                    last = r["line"][-1]
                    self.assertEqual(last["winner"],last["color"])
                    self.assertFalse(last["choices"] or any(m["sampled"] for m in r["line"]))

    def test_terminal_audit(self):
        audit = self.data["audit"]
        self.assertEqual(set(audit),set(SMALL))
        self.assertEqual(sum(x["confirmed"] for x in audit.values()),1459)
        for n in SMALL:
            rows = self.cases[n]
            self.assertEqual(rows[-1]["extension"]["wins"],audit[n]["confirmed"])
            failed = {r["proof"] for r in rows if not r["grade"]["passed"]}
            self.assertEqual(failed,set(audit[n]["refutations"]))
            for refutation in audit[n]["refutations"].values():
                self.assertEqual(len(refutation["answers"]),11)
                self.assertEqual(len({x[0] for x in refutation["answers"]}),11)
                self.assertTrue(all(x[1] for x in refutation["answers"]))

    def test_mirrored_saves(self):
        for n,rows in self.cases.items():
            for r in rows[4:]:
                missed = r["arm"]=="combined" and n in ("net_1_white","net_1_black","cannon158")
                self.assertEqual(r["grade"]["passed"],not missed)
                if n in ORDINARY: self.assertEqual(r["depth"],3)
        # Ignore the recorded choice for grading. Even an unsuggested
        # equivalent defense is valid. The 2 HP controls allow every move.
        for n in ("net_1_white","net_2_white"):
            for root in self.refs[n]["roots"]:
                a = dict(root["action"],choices=[])
                r = dict(played=a,proof="example")
                proofs = {"example":dict(safety="HOLD" if root["holds_two"] else "FAIL")}
                self.assertEqual(assess(n,r,proofs,{},self.refs,self.oracle)["passed"],root["holds_four"])
        for r in self.cases["wraith42"]:
            probes = deepcopy(self.data["probes"])
            k = r["grade"]["original_probe"]
            probes["wraith42"][k]["held"] = not probes["wraith42"][k]["held"]
            self.assertTrue(assess("wraith42",r,self.data["proofs"],probes,self.refs,self.oracle)["passed"])

    def test_replayed_disagreements(self):
        expected = {}
        for n,rows in self.cases.items():
            for a,b in zip(rows[4:10:2],rows[5:10:2]):
                if (a["played"],a["depth"])==(b["played"],b["depth"]): continue
                key = n+"."+str(min(a["resolutions"],b["resolutions"]))
                expected.setdefault(key,[]).append(a["trial"])
        self.assertEqual(set(expected),set(self.data["matched"]))
        for k,tests in expected.items():
            r = self.data["matched"][k]
            self.assertEqual(r["trials"],tests)
            for arm in ARMS:
                self.assertLessEqual(r[arm]["work"],int(k.split(".")[1]))
                self.assertEqual(r[arm]["move"],move(r[arm]["played"]))

    def test_window(self):
        data = read("tools/dupre_danger_window_results.json")
        self.assertEqual(data["protocol"],sha(self.data["protocol"]))
        self.assertEqual(data["reference"],self.data["commits"]["full"])
        self.assertEqual(set(data["comparison"]),set(CASES))
        for n,r in data["comparison"].items():
            a = self.cases[n][-1]
            self.assertEqual((a["move"],a["value"],a["line"]),(r["move"],r["value"],r["line"]))
            self.assertEqual(a["resolutions"],r["work"])
            self.assertLessEqual(r["skipped"],r["checked"])
            self.assertLessEqual(r["remaining"],r["tries"])
            self.assertEqual(r["work"]-r["window"],r["tries"]-r["remaining"])
        self.assertEqual(set(data["cases"]),set(FOCUS))
        for n,rows in data["cases"].items():
            for arm in ("danger","window"):
                a,b,*timed = [r for r in rows if r["arm"]==arm]
                self.assertEqual(stable(dict(a,trial=None)),stable(dict(b,trial=None)))
                self.assertLessEqual(a["work"],840)
                self.assertEqual(len(timed),3)
                for t in timed:
                    if t["depth"]==3:
                        self.assertEqual(t["played"],self.cases[n][-1]["played"])
                        field = "work" if arm=="danger" else "window"
                        self.assertEqual(t["work"],data["comparison"][n][field])


if __name__=="__main__":
    unittest.main()
