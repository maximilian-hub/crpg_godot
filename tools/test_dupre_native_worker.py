"""Fast checks on the recorded worker comparisons. The runner repeats the live tests."""
import copy
import unittest

from dupre_rules_archive import before_wraith
from dupre_supplement import read
from probe_dupre_native_desktop import DESKTOP, host_files, verify
from run_dupre_native_worker import ARCHIVE, ORDER, Q, sources, summary


class WorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)

    def test_sources_and_build(self):
        p = self.data["protocol"]
        self.assertEqual(p["sources"],sources())
        self.assertEqual((p["book"],p["ms"],p["seed"]),(False,7000,90210))
        w = self.data["worker"]
        for key in ("abi","cjson","godot","archs"):
            self.assertEqual(w[key],self.data["control"][key])
        self.assertTrue(all(lib.startswith("/usr/lib/") for lib in w["deps"]))
        runs = self.data["stress"]
        self.assertEqual(len(runs),2)
        for r,mode in zip(runs,("address,undefined","thread")):
            self.assertIn("-fsanitize="+mode,r["flags"])
            self.assertIn("100 replacements",r["result"])

    def test_decisions_and_openings(self):
        self.assertEqual(self.data["mirrors"],{k:v["game"] for k,v in read(Q/"mirror.json")["games"].items()})
        trials = self.data["trials"]
        self.assertEqual([r["arm"] for r in trials],ORDER)
        self.assertEqual(len({r["decisions"] for r in trials}),1)
        for t in trials:
            self.assertGreater(t["peak_bytes"],0)
            for arm,work,depth in (("clock",1566738,16),("capped",13311,1)):
                v = t[arm]
                self.assertEqual((v["roots"],v["retained"],v["work"],v["five"],v["wins"]),(17,6,work,depth,1))
                self.assertEqual(v["over_budget"],0)
                self.assertEqual(v["ticks"]>0,t["arm"]=="worker")
                self.assertTrue(0<v["max_gap_us"]<=v["max_us"]<=7000000)
                self.assertTrue(v["over_16ms"]>=v["over_33ms"]>=v["over_50ms"])

    def test_gap_includes_blocking_and_trailing_intervals(self):
        r = dict(gaps_us=[100000],elapsed_us=100004,search=dict(depth=2,resolutions=20,status="completed",verification="none"))
        self.assertEqual(summary([r])["over_50ms"],1)
        self.assertEqual(summary([r])["ticks"],0)
        r["gaps_us"] = [500,1000,98500]
        self.assertEqual(summary([r])["max_gap_us"],98500)
        self.assertEqual(summary([r])["ticks"],2)
        with self.assertRaises(ValueError): summary([dict(r,gaps_us=[])])
        with self.assertRaises(ValueError): summary([dict(r,gaps_us=[100005])])

    def test_cancellation_and_prompts(self):
        self.assertEqual(len(self.data["interruptions"]),2)
        for run in self.data["interruptions"]:
            rows = {r["id"].split(".")[0]:r for r in run}
            self.assertEqual(len(set(r["id"] for r in run)),30)
            for name in ("cancel","seed","brain","exit","disable","revision","side","restart","auto_cancel",
                         "route","piece","promotion","thought","actor","stale","drop","clear"):
                self.assertEqual((rows[name]["actions"],rows[name]["choices"]),(0,0))
            self.assertEqual(rows["replace"]["actions"],1)
            for name in ("cancel_prompt","disable_prompt","cancel_grant"):
                self.assertEqual((rows[name]["stale_answers"],rows[name]["choices"]),(0,1))
            self.assertTrue(rows["unload"]["active"])
            self.assertEqual({r["side"] for r in run if r["id"].startswith("auto.")},{"white","black"})

    def test_fallback_and_completed_prefix(self):
        for run in self.data["interruptions"]:
            rows = {r["id"].split(".")[0]:r for r in run}
            for name,reason in (("missing","missing"),("unsupported","unsupported"),("descendant","unsupported"),
                                ("late","deadline"),("expired","deadline")):
                r = rows[name]
                self.assertEqual((r["player"],r["fallback"],r["actions"],r["depth"]),("emergency",reason,1,0))
            prefix = rows["short"]
            self.assertEqual((prefix["stop"],prefix["player"]),("clock","worker"))
            self.assertTrue(0<prefix["depth"]<5 and prefix["elapsed_us"]<180000)

    @before_wraith
    def test_desktop_record(self):
        data = read(DESKTOP/"smoke.json")
        self.assertTrue(data["headless"])
        self.assertEqual(data["files"],host_files())
        library = self.data["worker"]["library"]
        verify(data["rows"],library)
        wrong = copy.deepcopy(data["rows"])
        wrong["slime27"]["preview"]["player"] = "worker"
        with self.assertRaises(ValueError): verify(wrong,library)


if __name__=="__main__":
    unittest.main()
