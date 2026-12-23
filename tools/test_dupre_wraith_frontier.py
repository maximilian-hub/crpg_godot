"""Fast checks on the offline win screen and move order comparison."""
from pathlib import Path
import tempfile
import unittest

from dupre_supplement import read, sha
from dupre_wraith_frontier import controls, stage
from dupre_wraith_targets import extra, fingerprint
from run_dupre_wraith_frontier import ARCHIVE, PREVIOUS, sources


class WraithFrontier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.roots = cls.data["roots"]
        cls.cases = cls.roots["cases"]
        cls.previous = read(PREVIOUS)

    def test_rebuild_each_arm(self):
        self.assertEqual(self.data["sources"],sources())
        self.assertEqual(self.data["fixtures"],sha(controls()))
        self.assertEqual(len({r["id"] for r in controls()}),40)
        builds = self.data["build"]
        def verify(name,src):
            self.assertEqual(builds[name]["source"],fingerprint(src))
        with tempfile.TemporaryDirectory() as work:
            src = stage(Path(work),build_arm=verify)
            self.assertEqual(builds["source"],fingerprint(src))
        self.assertEqual(builds["old"]["source"],self.previous["build"]["source"])
        self.assertIn("-fsanitize=address,undefined",builds["sanitized"]["flags"])

    def test_wins_and_work(self):
        for key,baseline,boards,actions,pending,wins,positive,checks in (
                ("roots",4,118,1490,174,106,34,57),
                ("children",10,5692,100163,2604,112,28,64)):
            panel = self.data[key]
            self.assertEqual(panel["old"]["found"],baseline)
            for label in ("old","filter","simple","hints"):
                stats = panel[label]
                self.assertEqual((stats["boards"],stats["actions"],stats["pending"]),(boards,actions,pending))
                self.assertEqual((stats["wins"],stats["winning_boards"]),(wins,positive))
                if label=="old": continue
                self.assertEqual((stats["found"],stats["witnesses"],stats["checks"]),(wins,positive,checks))
                self.assertLess(stats["checks"],stats["exhaustive_until_win"])
            self.assertEqual(panel["old"]["ranked_first"],panel["filter"]["ranked_first"])
            self.assertEqual(panel["hints"]["ranked_first"],positive)
            self.assertEqual(panel["hints"]["fallback"],positive)

    def test_order_independent_of_screen(self):
        for label,first,cost in (("old",20,73),("filter",20,73),("simple",29,64),("hints",34,34)):
            stats = self.roots[label]
            self.assertEqual((stats["ranked_first"],stats["fallback"]),(first,first))
            self.assertEqual(stats["ordered_until_win"],cost)
        for k in ("ranked_loss","fallback_loss"):
            self.assertEqual(self.roots["old"][k],3)
            self.assertEqual(self.roots["hints"][k],0)

        child = self.data["children"]
        self.assertEqual([child[k]["ranked_loss"] for k in ("old","filter","simple","hints")],[10,10,11,0])
        self.assertEqual([child[k]["fallback_loss"] for k in ("old","filter","simple","hints")],[10,10,10,0])

    def test_winning_replacement_and_preservation(self):
        for color in ("white","black"):
            for prefix in ("terminal_","held_loss."):
                t = self.cases[prefix+color]
                self.assertEqual((t["actions"],len(t["wins"])),(6,5))
                self.assertEqual(t["prior"],[])
                self.assertEqual(t["screen"],t["wins"])
                self.assertNotIn(t["first"][0],t["wins"])
                self.assertIn(t["first"][-1],t["wins"])
            for prefix in ("source_","cleanup."):
                t = self.cases[prefix+color]
                self.assertEqual(t["wins"],t["prior"])
                self.assertEqual(t["wins"],t["screen"])
            spent = self.cases["spent."+color]
            self.assertEqual(spent["wins"],[5])
            self.assertEqual(spent["checks"],6)
            self.assertEqual(spent["first"][-1],5)
            self.assertEqual(self.cases["first."+color]["wins"],list(range(5)))
            self.assertEqual(self.cases["keep_king."+color]["wins"],list(range(6)))

    def test_paths_and_choices(self):
        for color in ("white","black"):
            def case(name): return self.cases[name+"."+color]
            for name in ("later","survive","too_tough","gap","broken"):
                self.assertEqual((case(name)["wins"],case(name)["screen"]),([],[]))
            for name in ("combined","power","capture","contact","passes"):
                t = case(name)
                self.assertEqual(len(t["wins"]),1)
                self.assertEqual(t["screen"],t["wins"])
                self.assertEqual(t["wins"],[t["fallback"][-1]])
            for name in ("mortar","chain"):
                self.assertEqual(len(case(name)["wins"]),5)
            for name in ("split","promotion"):
                t = case(name)
                self.assertTrue(t["prompts"])
                self.assertEqual((t["wins"],t["checks"]),([],len(t["prompts"])))
            ambush = case("ambush")
            self.assertEqual(len(ambush["losses"]),1)
            self.assertIn(ambush["fallback"][-1],ambush["wins"])
            self.assertNotIn(case("create")["first"][1],case("create")["wins"])
            self.assertIn(case("create")["first"][-1],case("create")["wins"])

    def test_old_engine_and_boundaries(self):
        for key in ("reference","extended","regression"): self.assertEqual(self.data[key],self.previous[key])
        guarded = self.roots["old"]["boards"]+len(extra())
        worker = self.data["transport"]
        self.assertEqual((worker["blocked"],worker["boards"]),(guarded,guarded+2))
        self.assertEqual(worker["impacts"],[0,-10])
        self.assertEqual(self.data["limits"]["tests"],4*guarded)
        self.assertEqual(self.data["limits"]["boundary"],self.previous["limits"]["boundary"])


if __name__=="__main__":
    unittest.main()
