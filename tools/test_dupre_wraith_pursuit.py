"""Offline evidence checks. Run the full runner to regenerate Godot and native traces."""
from pathlib import Path
from statistics import median
import tempfile
import unittest

from dupre_supplement import digest, read, sha
from dupre_wraith import PACKED
from dupre_wraith_pursuit import ROOT, extended, stage
from dupre_wraith_targets import MIXED, extra, fingerprint
from probe_dupre_wraith_frontier import ARCHIVE as FRONTIER, DRIVER
from run_dupre_wraith_pursuit import ARCHIVE, GENERATOR, sources


class WraithPursuit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.old = read(GENERATOR)

    def test_staged_sources(self):
        self.assertEqual(sources(),self.data["sources"])
        self.assertEqual(sha(extended()),self.data["fixtures"])
        with tempfile.TemporaryDirectory() as work:
            self.assertEqual(self.data["build"]["source"],fingerprint(stage(Path(work))))
        self.assertIn("-fsanitize=address,undefined",self.data["build"]["replay"]["flags"])
        self.assertEqual(self.data["bounds"]["sizes"],self.old["panel"]["sizes"])

    def test_reference(self):
        ref = self.data["reference"]
        self.assertEqual((ref["boards"],ref["actions"],ref["transitions"]),(48,830,1682))
        self.assertEqual((ref["events"],ref["replies"],ref["rejected"]),(11928,29542,212))
        self.assertEqual(ref["prompts"],dict(promotion=2,split=90,raise_dead=12,engulf_release=12))
        self.assertEqual(ref["replies"],self.old["panel"]["settled"]["actions"])
        self.assertEqual(ref["kinds"]["tile_effect_refreshed"],12)
        self.assertEqual(ref["kinds"]["tile_effect_removed"],38)
        actual = self.data["activations"]
        for name,(count,_) in PACKED.items():
            self.assertEqual(actual[name],dict(actions=count,moved=0,hits=0))
            self.assertEqual(actual[name+"_due"],dict(actions=count,moved=count,hits=0 if name=="fork14" else count))

    def test_mirrors_and_lines(self):
        panel = self.data["extended"]
        cases = {r["id"] for r in extended()}
        self.assertEqual(len(cases),panel["boards"])
        self.assertEqual({s[:-6]+".black" for s in cases if s.endswith(".white")},
                         {s for s in cases if s.endswith(".black")})
        self.assertEqual((panel["actions"],panel["transitions"],panel["replies"]),(326,4988,74667))
        self.assertEqual((panel["events"],panel["rejected"]),(35690,706))
        self.assertEqual(panel["prompts"],dict(raise_dead=316,split=124,engulf_release=98,promotion=108))
        for side in ("white","black"):
            timer = self.data["lines"]["clock."+side]
            self.assertEqual((timer["commands"],timer["rounds"],timer["effect"]),(19,[14,17,20],"effect_1001"))
            self.assertIn("_rook_",timer["killed"])
            retarget = self.data["lines"]["promoted."+side]
            self.assertEqual((retarget["commands"],retarget["rounds"]),(8,[14]))
            self.assertEqual((retarget["killed"],retarget["effect"]),("piece_1001","effect_1002"))

    def test_rejections(self):
        bounds = self.data["bounds"]
        self.assertEqual((bounds["malformed"],bounds["rollbacks"]),(31,8))
        prompts = sum(sum(self.data[k]["prompts"].values()) for k in ("reference","extended"))
        self.assertEqual(bounds["pending"],prompts)
        for k in ("reference","extended"):
            self.assertEqual(self.data[k]["rejected"],2*self.data[k]["boards"]+sum(self.data[k]["prompts"].values()))
        worker = self.data["transport"]
        self.assertEqual(worker["blocked"],self.data["reference"]["boards"]+len(extended())+len(extra()))
        self.assertEqual(worker["boards"],worker["blocked"]+2)
        self.assertEqual(worker["impacts"],[0,-10])
        self.assertEqual(self.data["limits"]["tests"],4*worker["blocked"])
        self.assertEqual(self.data["limits"]["boundary"],self.old["limits"]["boundary"])

    def test_old_search_and_cost(self):
        self.assertEqual(self.data["regression"],self.old["regression"])
        cost = read(ROOT/"cost.json")
        prior = read(MIXED.with_name("cost.json"))
        self.assertEqual(cost["mixed"],prior["queue"])
        self.assertEqual(cost["pursuit"],self.data["build"]["compiler"]["binary"])
        self.assertEqual(cost["resolutions"],prior["commands"])
        for k in ("inputs","boards","decisions"): self.assertEqual(cost[k],prior[k])
        repeat = read(ROOT/"repeat.json")
        for k in ("boards","inputs","decisions","resolutions","mixed","pursuit"):
            self.assertEqual(cost[k],repeat[k])
        for batch in (cost,repeat):
            self.assertEqual(len(batch["pairs"]),6)
            for i,pair in enumerate(batch["pairs"]):
                self.assertEqual(list(pair),["pursuit","mixed"] if i%2 else ["mixed","pursuit"])
                for times in pair.values():
                    self.assertEqual(len(times),19)
                    self.assertGreater(min(times),0)
            ratios = [sum(p["pursuit"])/sum(p["mixed"]) for p in batch["pairs"]]
            self.assertEqual(batch["ratio"],median(ratios))
        cpu = repeat["child_seconds"]
        self.assertEqual(len(cpu),6)
        self.assertEqual(repeat["cpu_ratio"],median(p["pursuit"]/p["mixed"] for p in cpu))

    def test_historical_filter_control(self):
        # Freeze the gap in this pre-search build. A successor must improve
        # on this result in a separate comparison, preserving these controls.
        result = read(FRONTIER)
        self.assertEqual(result["source"],self.data["build"]["source"])
        self.assertEqual(result["driver"],digest(DRIVER))
        self.assertEqual(result["grader"],digest(Path("tools/probe_dupre_wraith_frontier.py")))
        self.assertEqual((result["boards"],result["actions"]),(78,1156))
        self.assertEqual(len(result["wins"]),8)
        for side in ("white","black"):
            for prefix in ("terminal_","held_loss."):
                case = result["wins"][prefix+side]
                self.assertEqual((case["actions"],len(case["wins"])),(6,5))
                self.assertEqual(case["screen"],[])
                self.assertTrue(case["replaced"])
                self.assertNotIn(case["first"],case["wins"])
            for prefix in ("source_","cleanup."):
                case = result["wins"][prefix+side]
                self.assertEqual(case["found"],case["wins"])
                self.assertEqual(case["wins"],[case["first"]])


if __name__=="__main__":
    unittest.main()
