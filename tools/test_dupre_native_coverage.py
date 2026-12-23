"""Coverage and horizon regressions. Uses packed results and authored boards only."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from check_dupre_native import compare
from dupre_native_coverage import COVERAGE, controls, early_win, request, route_key
from dupre_native_depth import compile_checks, run_search, stage
from dupre_supplement import digest, read, sha
from run_dupre_native_coverage import CHECKS, FILES
from time_dupre_native_coverage import schedule


class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read(CHECKS)

    def test_inputs_and_proofs(self):
        compare(self.report["protocol"]["sources"],{str(p):digest(p) for p in FILES})
        self.assertEqual(self.report["protocol"]["controls"],sha(controls()))
        inv = self.report["inventory"]
        self.assertEqual(len(inv),27)
        self.assertEqual(sum(v["legal"] for v in inv.values()),758)
        accepted = {k for k,v in inv.items() if "rejection" not in v}
        self.assertEqual(len(accepted),14)
        self.assertEqual(accepted,set(self.report["proofs"]))
        self.assertEqual(set(self.report["search"]["oracles"]),{"gambit","bones24"})
        self.assertEqual(inv["grant_white"]["prompts"],{"white/movement_type_grant":1})
        self.assertEqual(inv["wraith43"]["tiles"],{"cursed_mark":7})
        self.assertEqual(inv["debate33"]["lunacy"]["white"],3)
        self.assertEqual(self.report["proofs"]["mortar119"]["passing"],79)
        self.assertEqual(self.report["proofs"]["cannon158"]["passing"],1)
        self.assertEqual(self.report["cpu"]["played"],78)
        self.assertEqual(self.report["cpu"]["retained"],12)

    def test_routes(self):
        rules = self.report["rules"]
        compare(rules["replies"],dict(parents=33,routes=1712,skitters=419,returns=98,spikes=4))
        self.assertEqual(rules["rejected"],180)
        self.assertEqual(rules["steps"]["events"],16290)
        self.assertEqual(rules["steps"]["transitions"],rules["steps"]["commands"]+163)
        self.assertEqual(rules["judgment"]["policies"],31)
        action = {"piece_id":"p","kind":0,"from":[3,3],"target":[3,3],"path":[[2,2],[3,3]]}
        self.assertNotEqual(route_key(action),route_key(dict(action,path=[[4,4],[3,3]])))
        self.assertNotEqual(route_key(action),route_key(dict(action,promotion="queen")))

    def test_horizon_traps(self):
        report = self.report["openings"]
        self.assertEqual(report["replayed"],130)
        italian = report["boards"]["italian"]["roots"]
        self.assertEqual(italian["f3g5"][:2],[20,-20])
        self.assertEqual(italian["c1g5"][:2],[20,-10])
        self.assertEqual(italian["f3g5"][2][0],"c8g4")
        replies = {r["id"]:r for r in report["spoilers"]}
        for depth,square in ((3,"b2c3"),(5,"e3d4")):
            r = replies["gambit."+str(depth)]
            self.assertEqual((r["victim"],r["reply"]),("queen",square))
            self.assertLess(r["after"],0)
        gambit = report["boards"]["gambit"]["roots"]
        self.assertEqual(gambit["b7b5"][1],max(v[1] for v in gambit.values()))

    def test_fresh_turn(self):
        report = read(COVERAGE/"frontier.json")
        self.assertEqual(report["checks"],digest(CHECKS))
        self.assertEqual(report["source"],digest(Path("tools/probe_dupre_native_frontier.py")))
        for d in ("3","5"):
            keep = report["results"]["italian."+d]
            drop = report["results"]["gambit."+d]
            self.assertEqual(keep["played"],keep["forecast"])
            self.assertEqual(keep["fresh_value"],keep["forecast_value"])
            self.assertNotEqual(drop["played"],drop["forecast"])
            self.assertGreaterEqual(drop["fresh_value"]-drop["forecast_value"],70)

    def test_spike_and_unsupported_state(self):
        if not (shutil.which(os.environ.get("CXX","clang++")) and shutil.which("patch") and
                shutil.which("pkg-config") and subprocess.call(["pkg-config","--exists","libcjson"])==0):
            self.skipTest("Requires patch, C++17, pkg-config and libcjson")
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            src = stage(folder)
            subprocess.run(["patch","-f","-F","0","-p1","-i",(COVERAGE/"arakne.patch").resolve()],
                           cwd=src,check=True)
            exe,_ = compile_checks(folder,src)
            cases = {r["id"]:r["position"] for r in controls()}
            for side in ("white","black"):
                one,two = [cases[f"spike{n}_{side}"] for n in (1,2)]
                unsupported = dict(one,tile_effects=[{}])
                dead,live,bad = run_search(exe,[request("probe",p,2) for p in (one,two,unsupported)])
                self.assertTrue(early_win(dead))
                self.assertEqual(dead["line"][0]["path"],[])
                self.assertFalse(early_win(live))
                self.assertLess(abs(live["value"]),100000)
                self.assertEqual(bad,{"status":"unsupported"})
                castle, = run_search(exe,[request("castle",cases["castle_"+side],1)])
                moves = [r["action"] for r in castle["tables"][0]]
                routes = [a for a in moves if len(a["path"])==2]
                self.assertEqual(len(routes),16)
                self.assertEqual(len({route_key(a) for a in moves}),len(moves))
                self.assertTrue(any(a["from"]==a["target"] for a in routes))
                self.assertTrue(any(a["from"]==b["from"] and a["target"]==b["target"] and
                                len(b["path"])==1 for a in routes for b in moves))

    def test_timing_and_challenges(self):
        a,b = [read(COVERAGE/f) for f in ("timing.json","repeat.json")]
        compare(a["protocol"],b["protocol"])
        self.assertNotEqual(a["results"],b["results"])
        self.assertEqual(a["protocol"]["checks"],digest(CHECKS))
        for f,h in a["protocol"]["sources"].items():
            self.assertEqual(digest(Path(f)),h)
        tasks = schedule(dict.fromkeys(a["cases"],{}))
        self.assertEqual(len({r["id"] for r in tasks}),252)
        self.assertEqual(sum(t["ms"]==7000 and t["work"]==-1 for t in tasks),126)
        for run in (a,b):
            self.assertEqual(set(run["cases"]),set(self.report["proofs"]))
            for depth in ("3","4","5"):
                samples = [r[depth] for r in run["cases"].values()]
                self.assertEqual(sum(s["completed"] for s in samples),39)
                self.assertEqual(sum(s["wins"] for s in samples),3)
                self.assertEqual(sum(s["overruns"] for s in samples),0)
                self.assertEqual(sum(s["passes"] for s in samples),42)
                self.assertEqual(sum(s["cap_pass"] for s in samples),13)
                self.assertEqual(run["cases"]["race"][depth]["wins"],3)
                arms = run["m4"]["answers"]
                self.assertTrue(arms["cannon158."+depth]["holds"])
                self.assertEqual(arms["cannon158."+depth]["answer"],"a6c8")
                self.assertEqual(arms["promotion."+depth]["answer"],"c7c8=queen")
                self.assertFalse(arms["cannon34."+depth]["shot"])
            self.assertEqual(run["m4"]["missing"],["win44","quarterly100","wraith42"])
        for name in a["cases"]:
            for d,r in a["cases"][name].items():
                for key in ("moves","line","resolutions","cap_depth","cap_status"):
                    self.assertEqual(r[key],b["cases"][name][d][key])


if __name__=="__main__":
    unittest.main()
