"""Quarterly regressions using packed evidence and freshly compiled authored controls."""
from collections import Counter
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from check_dupre_native import compare
from dupre_native_coverage import COVERAGE, early_win, notation, request
from dupre_native_depth import compile_checks, run_search
from dupre_native_quarterly import FAMILY, OPTIONS, Q, controls, stage_sources
from dupre_supplement import digest, read
from run_dupre_native_quarterly import ARCHIVE, FILES
from time_dupre_native_coverage import schedule


class QuarterlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)

    def test_scope_and_sources(self):
        lock = self.data["protocol"]
        compare(lock["sources"],{str(p):digest(p) for p in FILES})
        old = read(COVERAGE/"checks.json")["inventory"]
        previous = {k for k,v in old.items() if "rejection" not in v}
        admitted = set(self.data["prior"]["accepted"])
        self.assertEqual(previous|set(FAMILY),admitted)
        self.assertEqual(set(old)-admitted,set(self.data["prior"]["excluded"]))
        self.assertEqual((len(admitted),self.data["prior"]["preserved"]),(17,26))
        self.assertEqual(len(controls()),34)
        self.assertEqual(len({t["id"] for t in controls()}),34)

    def test_commands_and_choices(self):
        rules = self.data["rules"]
        steps = rules["steps"]
        self.assertEqual((steps["positions"],steps["sampled"]),(37,103))
        self.assertEqual((steps["transitions"],steps["events"]),(1479,7988))
        self.assertEqual((steps["choices"],steps["rejections"],rules["rejected"]),(328,48,68))
        self.assertEqual(rules["judgment"]["policies"],34)
        self.assertEqual(rules["duplicates"],106)
        self.assertGreater(rules["events"]["arc_mortar_impact"],0)
        self.assertEqual(self.data["searches"]["oracles"],40)
        cpu = self.data["cpu"]
        self.assertEqual((cpu["played"],cpu["retained"]),(121,18))
        self.assertEqual(sum(cpu["grants"].values()),14)

    def test_outcomes(self):
        proofs = self.data["proof"]
        for board in proofs["grants"]:
            side = board["id"].split("_")[1]
            wins = [r for r in board["rows"] if r["wins"]]
            self.assertEqual((len(board["rows"]),len(wins)),(18,3))
            ability, = [r for r in wins if r["move"].startswith("@")]
            self.assertEqual(ability["wins"],["knight"])
            search = self.data["searches"]["boards"][board["id"]]
            self.assertEqual(search["choices"],{side+"/movement_type_grant":573})
            for m in search["moves"][1:]:
                self.assertEqual(m["line"][0],ability["move"])
                self.assertEqual(m["score"],999998)
        holds = [r["move"] for r in proofs["loss"]["rows"] if r["proofs"]==[True,True,False]]
        self.assertEqual(set(holds),{"e1e2","e1f2","e1f1"})
        self.assertTrue(all(not r["proofs"][2] for r in proofs["loss"]["rows"]))
        forecasts = self.data["searches"]["boards"]["quarterly100"]["moves"]
        self.assertTrue(all(m["line"][0] in holds for m in forecasts))
        self.assertEqual((len(forecasts[-1]["line"]),forecasts[-1]["score"]),(6,-999994))

    def test_repeated_clocks(self):
        first,repeat = (read(Q/f) for f in ("timing.json","repeat.json"))
        compare(first["protocol"],repeat["protocol"])
        lock = first["protocol"]
        compare(lock["sources"],{p:digest(Path(p)) for p in lock["sources"]})
        compare(lock["checks"],digest(ARCHIVE))
        batch = schedule(dict.fromkeys(self.data["prior"]["accepted"],{}))
        self.assertEqual(len(batch),306)
        self.assertEqual(len(set(t["id"] for t in batch)),306)
        for report in (first,repeat):
            self.assertEqual(set(report["cases"]),set(self.data["prior"]["accepted"]))
            compare(report["retained_grant_wins"],{"grant_white":18,"grant_black":18})
            self.assertEqual(report["m4"]["missing"],["win44","wraith42"])
            for d in ("3","4","5"):
                answers = report["m4"]["answers"]
                self.assertEqual(answers["quarterly100."+d]["survives"],3)
                self.assertFalse(answers["cannon34."+d]["shot"])
                for name in ("cannon158","promotion"):
                    self.assertTrue(answers[name+"."+d]["holds"])
                    self.assertFalse(answers[name+"."+d]["predicted"])
                trials = [r[d] for r in report["cases"].values()]
                for field,total in (("completed",48),("wins",3),("passes",51),("overruns",0)):
                    self.assertEqual(sum(t[field] for t in trials),total)
                for k,v in report["cases"].items():
                    self.assertEqual(v[d]["cap_pass"],k!="cannon158")
                    for field in ("line","score","resolutions","cap_depth","moves"):
                        compare(v[d][field],first["cases"][k][d][field])

    def test_opening_rehearsal(self):
        from probe_dupre_native_mirror import CLASSIC, KING, evidence
        mirror = read(Q/"mirror.json")
        compare(mirror,evidence(mirror["games"]))
        classic = mirror["games"][CLASSIC]["turns"]
        quarterly = mirror["games"][KING]["turns"]
        self.assertEqual((len(classic),len(quarterly)),(16,16))
        # Track a weakness of this control, never reward repeating it.
        rook = classic[9::2]
        self.assertEqual([r["played"] for r in rook],["a8b8","b8a8"]*2)
        self.assertEqual([len(r["best"]) for r in rook],[22,17,22,22])
        self.assertTrue(all(r["played"]==r["best"][0] for r in classic))
        self.assertEqual(quarterly[7]["played"],"@e8e7=bishop")
        self.assertEqual(quarterly[11]["piece"],quarterly[13]["piece"])
        self.assertEqual(quarterly[13]["played"],"f6c3")

    def test_compiled_controls(self):
        if not (shutil.which(os.environ.get("CXX","clang++")) and shutil.which("patch") and
                shutil.which("pkg-config") and subprocess.call(["pkg-config","--exists","libcjson"])==0):
            self.skipTest("Requires patch, C++17, pkg-config and libcjson")
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            exe,_ = compile_checks(folder,stage_sources(folder))
            boards = {t["id"]:t["position"] for t in controls()}
            for side in ("white","black"):
                tasks = [request(name,boards[name+"_"+side],1) for name in
                         ("free","fatal","waiting","duplicate","passant","borrowed","promote")]
                free,fatal,waiting,duplicate,passing,borrowed,promote = run_search(exe,tasks)
                self.assertEqual(free["assumptions"]["choices"],{side+"/movement_type_grant":1})
                self.assertEqual(free["policy_choices"],1)
                self.assertFalse(fatal["policy_choices"])
                lose, = [r for r in fatal["tables"][0] if r["action"]["kind"]]
                self.assertEqual(lose["value"],-999999)
                self.assertFalse(any(r["action"]["kind"] for r in waiting["tables"][0]))
                # An early win is independently replayed only if another
                # iteration was requested. At depth one it is a normal score.
                self.assertEqual(duplicate["value"],999999)
                confirmed, = run_search(exe,[dict(tasks[3],depth=3)])
                self.assertTrue(early_win(confirmed))
                routes = Counter(notation(r["action"]) for r in duplicate["tables"][0])
                self.assertEqual(routes[notation(duplicate["line"][0])],2)
                target = "d5e6" if side=="white" else "d4e3"
                for s,values in ((passing,[110]),(borrowed,[120,120])):
                    self.assertEqual([r["value"] for r in s["tables"][0]
                                      if notation(r["action"])==target],values)
                self.assertGreater(promote["promotion_work"]["prompts"],0)
                self.assertEqual(promote["line"][0]["promotion"],"queen")
                # No unsupported or repeated imported movement type may be ignored.
                bad = []
                for grants in (list(OPTIONS)+["rook"],["knight","knight"],["king"],["queen"]):
                    p = boards["duplicate_"+side]
                    changed = [dict(u,granted_movement_types=grants) if u["type"]=="rook" else u
                               for u in p["pieces"]]
                    bad.append(request("invalid",dict(p,pieces=changed),1))
                compare(run_search(exe,bad),[{"status":"unsupported"}]*len(bad))


if __name__=="__main__":
    unittest.main()
