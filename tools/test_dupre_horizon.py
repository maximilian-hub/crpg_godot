"""Check the two archived public horizon experiments without opening any games."""
import unittest
import tempfile
from pathlib import Path

from dupre_supplement import move, read, save, sha
from grade_dupre_challenger import native
from grade_dupre_horizon import assess
from grade_dupre_m4 import wraith_safety
from grade_dupre_ordering import targets
from run_dupre_m4 import recorded_protocol
from run_dupre_challenger import stable
from run_dupre_horizon import CASES, LIMITS


class HorizonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pilots = [read("tools/dupre_horizon_results.json"),read("tools/dupre_exchange_results.json")]

    def test_counts_forecasts_and_deadlines(self):
        for report in self.pilots:
            self.assertEqual(report["commits"]["fixed1"]["stable"],report["commits"]["fixed2"]["stable"])
            self.assertEqual(set(report["cases"]),set(CASES))
            arms = report["protocol"]["arms"]
            for name,rows in report["cases"].items():
                self.assertEqual([(r["trial"],r["arm"]) for r in rows],[(t,a) for t,_,_ in LIMITS for a in arms])
                for r in rows:
                    self.assertTrue(r["execution_matches"])
                    self.assertEqual(r["depth"],len(r["iterations"]))
                    x = r["extension"]
                    self.assertLessEqual(x["resolutions"]+x.get("exchange",{}).get("resolutions",0),r["resolutions"])
                    self.assertEqual("exchange" in x,r["arm"]=="exchange")
                    if r["arm"]=="plain": self.assertEqual(x["tested"],0)
                    if r["trial"].startswith("fixed"): self.assertLessEqual(r["resolutions"],840)
                    if r["trial"]=="full":
                        self.assertEqual(r["depth"],3)
                        self.assertFalse(r["stop"])
                    for it in r["iterations"]:
                        if r["trial"].startswith("seven"): self.assertLessEqual(it["ready_us"],7_000_000)
                        if len(it["line"])>it["depth"]:
                            self.assertEqual(it["depth"],3)
                            self.assertIn(r["arm"],("kill","exchange"))
                            self.assertLessEqual(len(it["line"]),4 if r["arm"]=="kill" else 6)
                    for v in r["exact_lines"]:
                        self.assertEqual(v["bound"],"exact")
                        self.assertEqual(v["action"],native(v["line"][0]))
                    if r["status"]=="partial_comparison":
                        self.assertIsNone(r["value"])
                        self.assertEqual(r["pair"]["depth"],3)
                        self.assertEqual(r["depth"],2)
                        for a in ("prior","alternative"):
                            entry = r["pair"][a]
                            key = name+"."+r["arm"]+"."+sha(entry["action"])[:16]
                            self.assertEqual(report["audit"][key]["score"],entry["value"])
                    else:
                        self.assertEqual(r["value"],r["iterations"][-1]["score"])
                        self.assertEqual(native(r["played"]),native(r["iterations"][-1]["line"][0]))
                    self.assertEqual(r["grade"]["proof"],sha([name,r["played"]]))
                    self.assertIn(r["grade"]["proof"],report["replies"])
                    self.assertIn(r["ordinary_grade"]["proof"],report["replies"])

    def test_common_arm_and_work(self):
        a,b = self.pilots
        self.assertEqual(a["protocol"]["panel"],b["protocol"]["panel"])
        for name in CASES:
            def control(report):
                return stable([r for r in report["cases"][name] if r["arm"]=="kill" and
                               not r["trial"].startswith("seven")])
            self.assertEqual(control(a),control(b))

    def test_wraith_diagnostics_do_not_decide_move_quality(self):
        answers = targets()
        for report in self.pilots:
            for row in report["cases"]["wraith42"]:
                grade = assess("wraith42",row,report["replies"],report["probes"],answers)
                self.assertIsNone(grade["passed"])
                self.assertTrue(grade["safe"])
                self.assertEqual(grade["queen_held"],row["move"]=="e6g4")
                for outcome in ("FAIL","UNKNOWN"):
                    proofs = {grade["proof"]:dict(safety=outcome,goal="FAIL")}
                    self.assertFalse(assess("wraith42",row,proofs,report["probes"],answers)["safe"])

    def test_rescore_archived_king_danger_trials(self):
        report = self.pilots[0]
        answers = targets()
        for arm in ("plain","kill"):
            for trial in ("seven1","seven2","seven3"):
                grades = {name:assess(name,row,report["replies"],report["probes"],answers)
                          for name,rows in report["cases"].items() for row in rows
                          if row["arm"]==arm and row["trial"]==trial}
                self.assertEqual(len(grades),10)
                self.assertTrue(all(g["safe"] for g in grades.values()))
                self.assertEqual({k for k,g in grades.items() if g["passed"] is None},{"wraith42"})
                misses = {k for k,g in grades.items() if g["passed"] is False}
                self.assertEqual(misses,{"cannon158"} if arm=="plain" else set())

    def test_defense_is_graded_independently_of_the_suggested_move(self):
        report = self.pilots[0]
        capture,block = [r for r in report["cases"]["cannon158"] if r["trial"]=="full"]
        self.assertEqual([capture["move"],block["move"]],["d3e4","d3a6"])
        # Deliberately recommend the refuted capture. Keep all real proofs.
        suggestions = {"cannon158":capture["played"]}
        for row,holds in ((block,True),(capture,False)):
            grade = assess("cannon158",row,report["replies"],report["probes"],suggestions)
            self.assertTrue(grade["safe"])
            self.assertEqual(grade["target_played"],not holds)
            self.assertEqual(grade["passed"],holds)
        reply = report["cases"]["qb8"][-1]
        grade = assess("qb8",reply,report["replies"],report["probes"],{"qb8":None})
        self.assertFalse(grade["target_played"])
        self.assertTrue(grade["passed"])
        for outcome in ("UNKNOWN","FAIL"):
            evidence = {grade["proof"]:dict(safety=outcome,goal="HOLD")}
            self.assertFalse(assess("qb8",reply,evidence,{},{"qb8":reply["played"]})["passed"])

    def test_m4_archive_and_current_safety(self):
        a = dict(loss=False,floor_witnesses=[None,1],material_reply=1,
                 before=[0,1,0],floor=[0,0,0],answer_unsettled=0,material_answer={"balance":-9})
        self.assertFalse(wraith_safety(a,1)["safe"])
        self.assertTrue(wraith_safety(a,2)["safe"])
        self.assertFalse(wraith_safety(dict(a,loss=True),2)["safe"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            for version,suffix in ((1,"_v1"),(2,"")):
                spec = read("tools/dupre_m4_protocol"+suffix+".json")
                save(path/"protocol.json",spec)
                self.assertEqual(recorded_protocol(path)["version"],version)
            save(path/"protocol.json",dict(spec,safety="changed"))
            with self.assertRaises(ValueError):
                recorded_protocol(path)

    def test_historical_targets(self):
        # Reproduce the locked v1 counts, including the superseded queen target.
        for report in self.pilots:
            for name,rows in report["cases"].items():
                for r in rows:
                    if not r["trial"].startswith("seven"): continue
                    self.assertTrue(r["grade"]["safe"],name)
                    if name=="cannon158": expected = r["arm"]!="plain"
                    elif name=="wraith42": expected = r["arm"]=="plain"
                    else: expected = True
                    self.assertEqual(r["grade"]["passed"],expected,(name,r["arm"]))
            for tag,r in report["audit"].items():
                if not tag.startswith("wraith42."): continue
                queen = move(r["line"][0])=="e6g4"
                plain = tag.split(".")[1]=="plain"
                self.assertEqual(r["score"],-170 if queen and plain else -180)
                if queen: self.assertEqual(move(r["line"][-1]),"b4e1" if plain else "g4e4")
        # Wraith illustrates why a same-valued upper bound needs a separate open-window check.
        normal = next(r for r in self.pilots[0]["cases"]["wraith42"] if r["arm"]=="kill" and r["trial"]=="full")
        self.assertEqual(normal["queen_visit"]["bound"],"upper")
        self.assertEqual(normal["queen_visit"]["value"],normal["value"])


if __name__=="__main__":
    unittest.main()
