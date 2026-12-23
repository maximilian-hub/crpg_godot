"""Fast checks for the offline Slime evidence. No saved games or builds required."""
import unittest
from collections import Counter

from check_dupre_native import compare
from dupre_native_slime import PACKED, controls, handovers, invalid
from dupre_rules_archive import before_wraith
from dupre_supplement import read, sha
from run_dupre_native_slime import ARCHIVE, OPENING, Q, sources


class SlimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.rules = cls.data["rules"]
        cls.cpu = cls.data["cpu"]
        cls.rows = [dict(id=c["id"],initial=dict(position=c["position"])) for c in controls()]

    @before_wraith
    def test_sources(self):
        compare(self.data["sources"],sources())
        self.assertNotEqual(self.data["build"]["original"],self.data["build"]["staged"])
        self.assertEqual(sha(controls()),self.rules["authored"])

    def test_coverage(self):
        prior = read(Q/"checks.json")["prior"]["accepted"]
        result = self.data["regression"]
        self.assertEqual(result["inventory"],27)
        self.assertEqual(set(result["accepted"]),set(prior)|set(PACKED))
        self.assertEqual(len(result["accepted"]),19)
        self.assertEqual(result["playtests"],dict(count=327,results=read(OPENING/"review.json")["fixed"]))

    def test_transitions(self):
        r = self.rules
        self.assertEqual((r["boards"],r["roots"],r["transitions"]),(50,612,1780))
        self.assertEqual(r["resumed"],200)
        self.assertEqual(r["pending"],dict(engulf_release=66,promotion=48,split=88))
        self.assertEqual(r["rejected"],2*sum(r["pending"].values()))
        for side,rival in (("white","black"),("black","white")):
            self.assertEqual(r["branches"][side],dict(paths=56,repeated=3,release=17,promotion_owner=rival))
        for event in ("piece_engulfed","piece_released","engulf_timer_changed","piece_promoted",
                      "reaction_queued","reaction_finished","piece_destroyed","pieces_castled"):
            self.assertGreater(r["events"][event],0)

    def test_decisions(self):
        g,j = self.rules["generator"],self.rules["judgment"]
        self.assertEqual((g["states"],g["actions"],g["abilities"]),(1764,18461,1937))
        self.assertEqual((j["positions"],j["ordered"],j["policies"]),(g["states"],g["actions"],202))
        s = self.data["search"]
        self.assertEqual(s["oracles"],68)
        self.assertEqual(s["rejected"],len(invalid(self.rows)))
        self.assertEqual(s["overflow"],[1,"unsupported"])
        for name,count in zip(PACKED,(47,51)):
            search = s["full"][name]
            self.assertEqual(search["legal"],count)
            self.assertEqual(len(search["lines"]),5)
            for choice in ("black/split","black/engulf_release"):
                self.assertGreater(search["assumptions"][choice],0)

    def test_queen_horizon(self):
        queen = self.data["search"]["queen"]
        for side in ("white","black"):
            one = queen["cycle_"+side+"1"]["depths"]
            two = queen["cycle_"+side+"2"]["depths"]
            self.assertEqual([d["engulf"]-d["contact"] for d in one],[0,0,0,-90,0])
            self.assertEqual([d["engulf"]-d["contact"] for d in two],[90,90,0,-90,-90])
            self.assertEqual([d["played"].startswith("@") for d in two],[True,True,False,False,False])

    def test_controller_handover(self):
        tasks = handovers(self.rows)
        cases = self.cpu["handovers"]
        self.assertEqual(len(cases),28)
        self.assertEqual([t["id"] for t in tasks],[t["id"] for t in cases])
        self.assertEqual(Counter(c["owner"] for c in cases),{"white":14,"black":14})
        for t,c in zip(tasks,cases):
            self.assertEqual(c["owner"],t["owner"])
            self.assertEqual(c["withheld"],t["fault"]!="normal")
            self.assertEqual(c["choices"],["rook" if c["withheld"] else "queen"])

    def test_executed_choices(self):
        self.assertEqual(len(self.cpu["batches"]),2)
        for batch in self.cpu["batches"]:
            self.assertEqual(len(batch),14)
            for name in PACKED:
                search = self.data["search"]["full"][name]
                for index in range(3):
                    trial = batch[name+"."+str(index)]
                    self.assertTrue(0<trial["us"]<=7000000)
                    self.assertEqual(trial["move"],search["lines"][-1]["moves"][0])
                    self.assertEqual(trial["work"],search["work"])
                    self.assertEqual(trial["decision"],search["result"])
                proof = self.cpu["survival"][name]
                self.assertEqual(proof["safe"],proof["roots"])
            for side,rival in (("white","black"),("black","white")):
                split = batch["split_"+side+".0"]["choices"]
                self.assertEqual([(p["kind"],p["owner"]) for p in split],[("split",side)]*2)
                self.assertNotEqual(split[0]["option"],split[1]["option"])
                forced = batch["forced_"+side+".0"]["choices"]
                self.assertEqual([(p["kind"],p["owner"]) for p in forced],
                                 [("engulf_release",side),("promotion",rival)])
                self.assertEqual(forced[-1]["option"],"queen")


if __name__ == "__main__":
    unittest.main()
