"""Offline horizon regressions. Only authored positions and packed evidence are used."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from check_dupre_native import compare
from dupre_native_coverage import complete, notation
from dupre_native_depth import compile_checks, run_search
from dupre_native_exchange import EX, MODES, impacts, query, scenario, sparse, stage_sources
from dupre_supplement import digest, read, sha
from probe_dupre_native_exchange import scores, summary
from run_dupre_native_exchange import FILES, grade
from time_dupre_native_exchange import ARMS, schedule


class ExchangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read(EX/"checks.json")
        cls.timing = read(EX/"timing.json")
        cls.ties = read(EX/"ties.json")

    def test_sources_and_rules(self):
        lock = self.report["protocol"]
        compare(lock["sources"],{str(p):digest(p) for p in FILES})
        compare(lock["arms"],list(range(6)))
        for name,items in (("sparse",sparse()),("impacts",impacts()),("oracle",scenario())):
            compare(lock[name],sha(items))
        self.assertEqual(self.report["native"]["sanitized"],144)
        self.assertEqual(self.report["native"]["rejected"],12)
        rules = self.report["rules"]
        self.assertEqual((rules["roots"],rules["work"]),(144,188436))
        hits = rules["impacts"]
        self.assertEqual(hits["transitions"],hits["commands"]+hits["choices"])
        self.assertEqual((hits["choices"],hits["dual_prompts"],hits["events"],hits["rejections"]),
                         (570,6,4144,66))
        cpu = self.report["preflight"]
        self.assertEqual((cpu["cpu"],cpu["follow"],cpu["interrupted"]),(216,24,10))
        self.assertGreater(cpu["ties"],0)

    def test_selection_gate(self):
        results = self.report["paired"]["children"]
        self.assertEqual((results["cases"],results["early"],results["exact_rows"]),(63,0,2585))
        for d,best,gap in (("3",52,190),("4",50,200)):
            rows = results["summary"][d]
            self.assertEqual((rows["0"]["best"],rows["0"]["gap"]),(best,gap))
            self.assertTrue(all(rows[str(m)]["gap"]>gap for m in MODES[1:]))
        arms = self.report["preflight"]["arms"]
        self.assertEqual(len(arms["0"]["misses"]),3)
        for m in ("3","5"):
            self.assertFalse(arms[m]["misses"])
        sparse_report = self.report["paired"]["sparse"]
        self.assertEqual((sparse_report["cases"],sparse_report["early"]),(96,19))
        self.assertEqual([r["id"] for r in sparse_report["changes"]],["sparse30","sparse59"])
        for row in sparse_report["changes"]:
            self.assertEqual(row["depth"],4)
            holds = sparse_report["proofs"][row["id"]]["holds"]
            for m,(selected,score) in enumerate(row["picks"]):
                self.assertEqual(selected in holds,m in (3,5))
                self.assertEqual(score==-999994,m not in (3,5))
        with self.assertRaises(ValueError):
            grade([{"id":"missing"}],[],[[] for _ in MODES])
        with self.assertRaises(ValueError):
            scores([{"bound":"upper","value":0}])

    def test_exact_ties(self):
        self.assertEqual(self.ties["source"],digest(Path("tools/probe_dupre_native_exchange.py")))
        self.assertEqual(self.ties["checks"],digest(EX/"checks.json"))
        for d,repair,risk in (("3",4,16),("4",7,8)):
            group = self.ties["children"][d]
            result = summary(group["rows"])
            compare(group["summary"],result)
            self.assertEqual((result["count"],result["repairable"],result["at_risk"]),(63,repair,risk))
        for m,count in zip(("1","2","3","4"),(23,23,24,25)):
            r = self.ties["roots"]["gambit"][m][-1]
            self.assertEqual((r["selected"],r["ties"],r["gap"],r["best_gap"]),("a8b8",count,20,0))

    def test_timing_and_challenges(self):
        cases,lock = self.timing["cases"],self.timing["protocol"]
        compare(lock["sources"],{p:digest(Path(p)) for p in lock["sources"]})
        compare(lock["checks"],digest(EX/"checks.json"))
        batch = schedule(dict.fromkeys(cases,{}))
        self.assertEqual(len(batch),1296)
        self.assertEqual(len({t["id"] for t in batch}),1296)
        self.assertEqual(list(ARMS),lock["arms"])
        for m in ("0","4","5"):
            for d in ("3","4","5"):
                trials = [r[m][d] for r in cases.values()]
                self.assertEqual(sum(t["completed"] for t in trials),69)
                self.assertEqual(sum(t["early"] for t in trials),3)
                self.assertFalse(any(t["stops"] or t["overruns"] for t in trials))
                self.assertTrue(all(len(t["line"])<=int(d)+3 for t in trials))
                self.assertTrue(all(t["extra"]<=t["work"] for t in trials))
                self.assertTrue(all(len(t["times_us"])==3 for t in trials))
            self.assertTrue(all(r[m]["5"]["passes"]==3 for r in cases.values()))
        challenge = self.timing["m4"]
        self.assertEqual(set(challenge["missing"]),{"quarterly100","win44","wraith42"})
        self.assertFalse(challenge["shot"])
        answers = challenge["answers"]
        self.assertTrue(len(answers)==18 and all(r["holds"] for r in answers.values()))
        compare({k:v["forecast"] for k,v in answers.items() if v["forecast"]},{"cannon158.4.4":3})

    def test_compiled_choices_and_limits(self):
        if not (shutil.which(os.environ.get("CXX","clang++")) and shutil.which("patch") and
                shutil.which("pkg-config") and subprocess.call(["pkg-config","--exists","libcjson"])==0):
            self.skipTest("Requires patch, C++17, pkg-config and libcjson")
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            exe,_ = compile_checks(folder,stage_sources(folder))
            for r,expected in zip(scenario(),("d6d7","d6d5")):
                answers = run_search(exe,[query(r["id"],r["position"],m,3) for m in MODES])
                self.assertTrue(all(complete(s,3) and notation(s["line"][0])==expected for s in answers))
            for index in (30,59):
                board = sparse()[index]
                name,p = board["id"],board["position"]
                tasks = [query(name,p,m,4) for m in MODES]
                results = run_search(exe,tasks)
                safe = self.report["paired"]["sparse"]["proofs"][name]["holds"]
                for m,s in enumerate(results):
                    self.assertTrue(complete(s,4))
                    self.assertEqual(notation(s["line"][0]) in safe,m in (3,5))
                    compare(s["iterations"][:2],results[0]["iterations"][:2])
                self.assertGreater(results[5]["exchange"]["forced"],0)
                cap = results[5]["resolutions"]-1
                t = tasks[5]
                cut,*bad = run_search(exe,[dict(t,work=cap),dict(t,exchange=6),dict(t,witness=False)])
                self.assertEqual((cut["stop"],cut["depth"],cut["resolutions"]),("work",3,cap))
                compare(cut["iterations"],results[5]["iterations"][:3])
                compare(bad,[{"status":"unsupported"}]*2)


if __name__=="__main__":
    unittest.main()
