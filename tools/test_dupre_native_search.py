"""Native player regressions. Full Godot checks and sanitizers use run_dupre_native_search.py."""
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from statistics import median

from check_dupre_native import ROOT, compare, frozen, legal_panel
from dupre_supplement import digest, read, sha
from run_dupre_challenger import stable
from run_dupre_native_search import FILES, SOURCES, compile_driver, guards, native, queries
import time_dupre_native_search as timing


class NativeSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = frozen()
        cls.report = read(ROOT/"search.json")
        cls.checks = cls.report["checks"]

    def test_reference(self):
        protocol = self.report["protocol"]
        compare(protocol["sources"],{str(p):digest(p) for p in FILES})
        self.assertEqual(protocol["requests"],sha(queries(self.data)))
        self.assertEqual(self.checks["cpu"]["outputs"],sha(self.data["search"]))
        self.assertEqual(set(self.checks["cpu"]["retained"]),{"knight_white","knight_black"})
        self.assertEqual(self.checks["cpu"]["blocked"],12)
        self.assertEqual(self.checks["cpu"]["interrupted"],5)
        self.assertEqual(set(self.report["builds"]),{"release","sanitized","extension"})
        j = self.checks["judgment"]
        self.assertEqual((j["positions"],j["ordered"],j["squares"],j["policies"]),(551,16733,602176,13))
        s = self.checks["search"]
        self.assertEqual((s["queries"],s["tables"],s["rows"],s["work"]),(54,111,770,10840))
        self.assertEqual(s["status"]["partial_comparison"],4)

    def test_native(self):
        if not (shutil.which(os.environ.get("CXX","clang++")) and shutil.which("pkg-config") and
                subprocess.call(["pkg-config","--exists","libcjson"])==0):
            self.skipTest("Native test requires C++17 and pkg-config libcjson")
        with tempfile.TemporaryDirectory() as directory:
            exe,_ = compile_driver(Path(directory),False,sources=SOURCES,name="checks")
            tasks = queries(self.data)
            payload = [{k:v for k,v in r.items() if k!="id"} for r in tasks]
            rows = stable(native(exe,"search",payload))
            self.assertEqual(sha(rows),self.checks["search"]["outputs"])
            compare(self.checks["guards"],guards(exe,self.data))
            for request,result in zip(tasks,rows):
                if request["work"]>=0:
                    self.assertLessEqual(result["resolutions"],request["work"])
                self.assertEqual(result["depth"],len(result["iterations"]))
                self.assertEqual(result["attempted"],len(result["tables"]))
                if result["status"] in ("unverified_fallback","partial_comparison"):
                    self.assertIsNone(result["value"])
                if request["id"].endswith(".verify"):
                    self.assertEqual((result["depth"],result["stop"],result["verification"]),(1,"work","none"))
            states,actions = legal_panel(self.data["rules"])
            judgments = native(exe,"judgment",[dict(id=str(i),state=s) for i,s in enumerate(states)])
            for r,legal in zip(judgments,actions):
                self.assertEqual(len(legal),len(r["ranked"]))
                self.assertEqual(r["scores"][:3],[-v for v in r["scores"][3:]])
                for action,index,category,priority in r["ranked"]:
                    compare({k:v for k,v in legal[index].items() if k!="color"},action)
                    self.assertGreaterEqual(priority,category*10000)

    def test_two_timing_batches(self):
        runs = [read(ROOT/name) for name in ("timing.json","timing_repeat.json")]
        compare(runs[0]["protocol"],runs[1]["protocol"])
        self.assertNotEqual(runs[0]["raw"],runs[1]["raw"])
        spec = runs[0]["protocol"]
        self.assertEqual(spec["requests"],sha(timing.schedule(self.data)))
        self.assertEqual(spec["library"],self.report["builds"]["extension"]["library"])
        self.assertEqual(spec["driver"],digest(Path(timing.__file__)))
        self.assertEqual(spec["parity"],digest(ROOT/"search.json"))
        for run in runs:
            self.assertEqual(set(run["cases"]),set(self.data["search"]))
            ratios = []
            for name,case in run["cases"].items():
                expected = self.data["search"][name]
                self.assertEqual(len({s["signature"] for a in timing.ARMS for s in case[a]["work"]}),1)
                for arm in timing.ARMS:
                    samples = case[arm]
                    self.assertEqual([len(samples[k]) for k in ("work","seven","full")],[2,3,3])
                    self.assertEqual(samples["median_us"],median(s["us"] for s in samples["full"]))
                    self.assertEqual(samples["timed_solves"],sum(s["solve"] for s in samples["seven"]))
                    for trial in samples["full"]+samples["seven"]:
                        if trial["stop"]=="":
                            self.assertEqual(trial["signature"],sha(expected))
                            self.assertEqual(trial["work"],expected["search"]["resolutions"])
                    self.assertTrue(all(s["solve"] for s in samples["full"]))
                ratios.append(case["gdscript"]["median_us"]/case["native"]["median_us"])
                self.assertEqual(case["ratio"],round(ratios[-1],2))
            self.assertEqual(run["geomean"],round(math.exp(sum(map(math.log,ratios))/len(ratios)),2))
            self.assertEqual(run["common"],6)
            self.assertTrue(run["pilot_pass"])
            for a in timing.ARMS:
                self.assertEqual(run["timed"][a],sum(c[a]["timed_solves"] for c in run["cases"].values()))

    def test_timing_schedule(self):
        batch = timing.schedule(self.data)
        self.assertEqual(len(batch),96)
        for left,right in zip(batch[::2],batch[1::2]):
            self.assertNotEqual(left["native"],right["native"])
            self.assertEqual(left["id"].rsplit(".",1)[0],right["id"].rsplit(".",1)[0])
            self.assertEqual({k:v for k,v in left.items() if k not in ("id","native")},
                             {k:v for k,v in right.items() if k not in ("id","native")})
        for name in self.data["search"]:
            starts = [t["native"] for t in batch[::2] if t["id"].split(".")[0]==name]
            self.assertEqual(len(starts),8)
            self.assertTrue(all(a!=b for a,b in zip(starts,starts[1:])))


if __name__=="__main__":
    unittest.main()
