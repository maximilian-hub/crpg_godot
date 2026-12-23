"""Regression checks for the worker and earlier-king comparisons."""
from collections import Counter
import unittest

from dupre_supplement import read
from dupre_wraith_cost import WORKER_LOCK
from run_dupre_wraith_cost import ARMS, ARCHIVE, MAIN, sources
from time_dupre_wraith_cost import BASE, LOCK, ROOT, ratios, schedule


class WraithCost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.arms = cls.data["arms"]
        cls.builds = cls.data["builds"]
        cls.before = read(WORKER_LOCK)["arms"]["pair"]

    def test_inputs_and_engines(self):
        self.assertEqual(sources(),self.data["sources"])
        self.assertEqual(self.before["build"]["library"],self.builds["pair"]["library"])
        for key,name in (("pair","pair"),("risk","pair-risk")):
            self.assertEqual(read(LOCK)["build"][name]["compiler"]["binary"],self.builds[key]["search"])
            self.assertIsNone(self.builds[key]["ordinary"])
        self.assertTrue(self.builds["split"]["ordinary"])
        self.assertEqual(3,len({v["library"] for v in self.builds.values()}))
        self.assertEqual(self.arms["risk"],self.arms["split"])

    def test_matched_interruption_windows(self):
        self.assertEqual(self.before["stats"],self.arms["pair"]["stats"])
        for key in ARMS:
            item = self.arms[key]
            base = "pair" if key=="pair" else "pair-risk"
            self.assertEqual(item["windows"],read(LOCK)["prior"][base]["windows"])
            self.assertEqual(2483,item["limits"])
            self.assertEqual(1289 if key=="pair" else 530,sum(item["unsafe"].values()))
            for side in ("white","black"):
                self.assertEqual(23 if key=="pair" else 0,item["unsafe"]["engulf_loss."+side])
            self.assertEqual(107,item["extra"]["safe"])
            self.assertEqual(self.before["safety"],item["safety"])
            stats = item["stats"]
            self.assertEqual([2771,14,8],[stats[k] for k in ("comparisons","follow","rejected")])

    def test_play_through_and_queen_control(self):
        for key in ARMS:
            games = self.arms[key]["defenses"]
            self.assertEqual(28,games["turns"])
            for name in MAIN:
                for suffix in ("",".queen"):
                    game = games["played"][name+suffix]
                    lost = (key=="pair") if not suffix else (name!="6.black")
                    self.assertEqual(lost,bool(game["result"]))
                    self.assertEqual(int(name[0]),len(game["moves"]))
                    self.assertTrue(all(0<w<=840 for w in game["work"]))
        path = self.arms["split"]["defenses"]["played"]["8.white"]
        self.assertEqual(["h1g2","g2f3","f3e4","e4d5"],path["moves"][::2])

    def test_shared_execution_and_cancellation(self):
        for item in self.arms.values():
            self.assertEqual(self.before["execution"],item["execution"])
            self.assertEqual(self.before["faults"],item["faults"])
            checks = item["stress"]
            self.assertIn("-fsanitize=address,undefined",checks["flags"])
            self.assertEqual({"pass_raise.white/race","mortar119/contact.black"},set(checks["results"]))
            self.assertTrue(all(r.startswith("100 replacements") for r in checks["results"].values()))
            self.assertEqual(self.arms["pair"]["ordinary"],item["ordinary"])
            normal = item["ordinary"]
            self.assertEqual(72,normal["count"])
            for work in ("840","-1"):
                for order in ("insertion","sorted"):
                    self.assertEqual(["white/split"]*2+["black/raise_dead"]*2,
                                     normal["prompts"]["impact."+order+"/"+work])
                for side in ("white","black"):
                    self.assertEqual([side+"/movement_type_grant"],normal["prompts"]["grant_"+side+"/"+work])

    def test_balanced_cost_comparisons(self):
        old = read(BASE)
        for filename in ("cost","dispatch","repeat"):
            data = read(ROOT/(filename+".json"))
            self.assertEqual(old["commands"],data["work"])
            for k in ("boards","inputs","decisions"): self.assertEqual(old[k],data[k])
            engines = data["engines"]
            self.assertEqual(old["old"],engines["six"])
            self.assertEqual(old["queue"],engines["mixed"])
            for k in ("risk","pair" if filename=="cost" else "split"):
                self.assertEqual(self.builds[k]["search"],engines[k])
            pairs = data["pairs"]
            self.assertEqual(schedule(list(engines)),[list(row) for row in pairs])
            follows = Counter()
            for row in pairs:
                order = list(row)
                follows.update(zip(order,order[1:]))
                for obs in row.values():
                    self.assertEqual(len(old["boards"]),len(obs["positions"]))
                    self.assertEqual(sum(obs["positions"]),obs["elapsed_us"])
                    self.assertGreater(obs["cpu_us"],0)
            self.assertEqual({(a,b):2 for a in engines for b in engines if a!=b},dict(follows))
            for label,values in data["ratios"].items():
                name,_,other = label.partition("_over_")
                self.assertEqual(ratios(pairs,other or "mixed",name),values)


if __name__=="__main__":
    unittest.main()
