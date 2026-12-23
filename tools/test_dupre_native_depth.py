"""Regression checks for the four- and five-ply pilot. No game recordings."""
from copy import deepcopy
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from check_dupre_native import compare, frozen
from dupre_native_depth import (ARMS, DEPTH, canonical, compare_bounds, compile_checks,
    native_checks, panel, stage)
from dupre_supplement import digest, read, sha
from run_dupre_native_depth import FILES, REPORT
from time_dupre_native_depth import objectives, schedule
import time_dupre_native_depth as timing


class NativeDepthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = frozen()
        cls.report = read(REPORT)
        cls.cases = cls.report["evidence"]["cases"]

    def test_sources_and_proofs(self):
        protocol = self.report["protocol"]
        compare(protocol["sources"],{str(p):digest(p) for p in FILES})
        self.assertEqual(protocol["positions"],sha(panel(self.data)))
        self.assertEqual(set(self.cases),set(panel(self.data)))
        self.assertEqual(len(self.cases),12)
        self.assertEqual(self.report["evidence"]["root_rows"],3070)
        self.assertEqual(self.report["evidence"]["raw_work"],931970)
        self.assertEqual(self.report["checks"]["ties"],192)
        self.assertEqual(self.report["checks"]["interrupted"],18)
        self.assertEqual(self.report["checks"]["full"],44)
        self.assertEqual(self.report["checks"]["legacy"],read(DEPTH.parent/"search.json")["checks"]["search"]["outputs"])
        self.assertEqual(set(self.report["builds"]),{"release","sanitized","extension"})
        goals = objectives(self.cases)
        self.assertEqual(goals["block_2_white"],["a1b2"])
        self.assertEqual(goals["block_2_black"],["a8b7"])
        self.assertEqual(goals["cannon158"],["d3a6"])
        self.assertEqual(self.report["evidence"]["cannon"]["final_defenses"],454)
        for side in ("white","black"):
            self.assertEqual(self.cases["net_1_"+side]["moves"]["6"],[])
            self.assertEqual(len(goals["net_1_"+side]),3)
            self.assertEqual(len(goals["net_2_"+side]),9)
            self.assertEqual(len(goals["blast_"+side]),3)
            self.assertTrue(goals["knight_"+side][0].endswith("=knight"))

    def test_native_and_interrupted_search(self):
        if not (shutil.which(os.environ.get("CXX","clang++")) and shutil.which("patch") and
                shutil.which("pkg-config") and subprocess.call(["pkg-config","--exists","libcjson"])==0):
            self.skipTest("Requires patch, C++17, pkg-config and libcjson")
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            exe,_ = compile_checks(folder,stage(folder))
            results,meta = native_checks(exe,self.data)
            compare(self.report["checks"],meta)
            self.assertEqual(sha({k:canonical(s) for k,s in results.items()}),self.report["evidence"]["oracle"])
            interrupted = [r for r in results.values() if r["stop"]]
            self.assertEqual({s["depth"] for s in interrupted},{3,4})
            self.assertEqual({s["status"] for s in interrupted},{"last_completed","partial_comparison"})
            for name in ("net_1_white","net_1_black","cannon158"):
                s = results[name+".witness"]
                self.assertEqual((s["depth"],len(s["line"]),s["value"]),(5,6,-999994))
                self.assertEqual(results[name+".plain"]["extension"]["resolutions"],0)

    def test_bound_rejections(self):
        a,b = ({"piece_id":n} for n in ("p1","p2"))
        best = dict(action=a,bound="exact",value=2)
        ordered = dict(tables=[[best,dict(action=b,bound="upper",value=2)]],
                       iterations=[dict(line=[a],score=2)])
        exact = dict(tables=[[best,dict(action=b,bound="exact",value=2)]])
        self.assertEqual(compare_bounds(ordered,exact),1)
        for fault in ("tie","under","over"):
            bad = deepcopy(ordered)
            if fault=="tie":
                bad["iterations"][0]["line"] = [b]
            else:
                bad["tables"][0][-1]["value"] = 1 if fault=="under" else 3
            with self.assertRaises(ValueError):
                compare_bounds(bad,exact)

    def test_timing(self):
        batch = schedule(self.data)
        self.assertEqual(len(batch),432)
        for a,b in zip(batch[::2],batch[1::2]):
            self.assertNotEqual(a["witness"],b["witness"])
            ignore = ("id","witness")
            self.assertEqual({k:v for k,v in a.items() if k not in ignore},
                             {k:v for k,v in b.items() if k not in ignore})
        runs = [read(DEPTH/name) for name in ("timing.json","repeat.json")]
        compare(runs[0]["protocol"],runs[1]["protocol"])
        self.assertNotEqual(runs[0]["raw"],runs[1]["raw"])
        spec = runs[0]["protocol"]
        self.assertEqual(spec["parity"],digest(REPORT))
        self.assertEqual(spec["batch"],sha(batch))
        self.assertEqual(spec["driver"],digest(Path(timing.__file__)))
        self.assertEqual(spec["library"],self.report["builds"]["extension"]["library"])
        goals = objectives(self.cases)
        for run in runs:
            self.assertEqual(set(run["boards"]),set(self.cases))
            for name,arms in run["boards"].items():
                for arm in ARMS:
                    for depth in ("3","4","5"):
                        r = arms[arm][depth]
                        self.assertEqual(r["signature"],runs[0]["boards"][name][arm][depth]["signature"])
                        self.assertEqual(r["objective"],r["move"] in goals[name])
                        self.assertEqual(len(r["iteration_work"]),int(depth))
                        self.assertEqual(r["work"],r["iteration_work"][-1])
                        self.assertEqual(r["witness"],r["iteration_witness"][-1])
                        self.assertEqual(len(r["seven_us"]),3)
                        self.assertEqual(sorted(r["seven_us"])[1],r["median_us"])
                        self.assertLessEqual(r["fixed"]["work"],840)
                    if name.startswith("block_"):
                        self.assertFalse(arms[arm]["3"]["objective"])
                        self.assertEqual(arms[arm]["4"]["objective"],arm=="witness")
                        self.assertEqual(arms[arm]["5"]["score"],999995)
                    if name.startswith("knight_"):
                        self.assertEqual(arms[arm]["5"]["score"],999998)
            for arm in ARMS:
                for depth in ("3","4","5"):
                    total = run["totals"][arm+"."+depth]
                    self.assertEqual(total["attempts"],36)
                    samples = [v[arm][depth] for v in run["boards"].values()]
                    self.assertEqual(sum(elapsed<=7000000 and actual==int(depth) for r in samples
                        for elapsed,actual in zip(r["seven_us"],r["seven_depth"])),total["completed"])


if __name__=="__main__":
    unittest.main()
