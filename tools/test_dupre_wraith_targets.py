"""Check the offline import experiment and timers without local recordings or builds."""
from collections import Counter
from pathlib import Path
from statistics import median
import tempfile
import unittest

from dupre_supplement import read
from dupre_wraith_targets import MIXED, PATCH, ROOT, apply, extra, fingerprint, grant_flags, previous
from run_dupre_wraith_targets import ARCHIVE, REFERENCE, integers, sources


class WraithTargets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.panel = cls.data["panel"]
        cls.prior = read(MIXED)
        cls.reference = read(REFERENCE)

    def test_rebuild_sources(self):
        self.assertEqual(self.data["sources"],sources())
        with tempfile.TemporaryDirectory() as work:
            src = previous(Path(work))
            apply(src,PATCH)
            apply(src,ROOT/"packing.patch")
            self.assertEqual(self.data["build"]["source"],fingerprint(src))
        self.assertNotEqual(self.data["build"]["libraries"]["worker"],self.data["build"]["libraries"]["probe"])

    def test_legal_actions(self):
        roots = self.panel["roots"]
        reference = self.reference["boards"]
        self.assertEqual(roots["states"],len(reference))
        self.assertEqual(roots["actions"],sum(row["actions"] for row in reference.values()))
        self.assertEqual(roots["abilities"],112)
        settled = self.panel["settled"]
        pending = self.panel["refused"]["pending"]
        self.assertEqual(pending,116)
        self.assertEqual(pending+settled["states"],sum(row["steps"] for row in reference.values()))
        self.assertEqual((settled["actions"],settled["abilities"]),(29542,5448))

    def test_bounds(self):
        malformed = self.panel["refused"]["malformed"]
        self.assertEqual(len(malformed),31)
        self.assertEqual(malformed["third"],"too many pursuits")
        self.assertEqual(malformed["mortars"],"too many mortars")
        self.assertEqual(malformed["order"],"inconsistent entity order")
        self.assertEqual(malformed["cargo"],"invalid Wraith target")
        self.assertEqual(malformed["counter"],"stale next ID")
        self.assertEqual(malformed["overlap"],"multiple marks on one square")
        self.assertEqual(malformed["target_repeated"],"duplicate Wraith target")

    def test_no_wraith_decision(self):
        transport = self.data["transport"]
        self.assertEqual(transport["blocked"],len(self.reference["boards"])+len(extra()))
        self.assertEqual(transport["boards"],68)
        self.assertEqual(transport["actions"],948)
        self.assertEqual(transport["impacts"],[0,-10])
        self.assertEqual(self.data["limits"]["tests"],4*transport["blocked"])
        self.assertEqual(integers([1.0,True,1.5]),[1,True,1.5])
        self.assertIs(integers(True),True)

    def test_storage(self):
        self.assertEqual(self.panel["sizes"],dict(board_bytes=1536,action_bytes=8))
        self.assertEqual(self.data["regression"]["generated"]["states"],366)
        grants = Counter(len(r["position"]["pieces"][1]["granted_movement_types"]) for r in grant_flags())
        self.assertEqual(grants,{n:16 for n in range(5)})
        for side in ("white","black"):
            state = extra()["both."+side]
            self.assertEqual(len({tuple(m["coordinate"]) for m in state["tile_effects"]}),64)
            self.assertEqual(Counter(e["type"] for e in state["autonomous_entities"]),dict(wraith=4,arc_mortar=8))

    def test_old_roster(self):
        regression = self.data["regression"]
        self.assertEqual(len(regression["accepted"]),19)
        self.assertTrue(set(regression["accepted"]).isdisjoint(("wraith43","wraith42","fork14")))
        self.assertEqual(regression["pack"]["counts"]["transitions"],182)
        self.assertEqual(set(regression["mixed"]),{"ordered","exact","limits"})
        for key,h in regression["mixed"].items(): self.assertEqual(h,self.prior["checks"]["search"][key])

    def test_timing_comparison(self):
        prior = read(MIXED.with_name("cost.json"))
        for name in ("cost.json","repeat.json"):
            data = read(ROOT/name)
            self.assertEqual(data["mixed"],prior["queue"])
            self.assertEqual(data["targets"],self.data["build"]["compiler"]["binary"])
            self.assertEqual(data["resolutions"],prior["commands"])
            for field in ("inputs","boards","decisions"): self.assertEqual(data[field],prior[field])
            self.assertEqual(len(data["pairs"]),6)
            for i,pair in enumerate(data["pairs"]):
                self.assertEqual(list(pair),["targets","mixed"] if i%2 else ["mixed","targets"])
                for times in pair.values():
                    self.assertEqual(len(times),19)
                    self.assertGreater(min(times),0)
            self.assertEqual(data["ratio"],median(sum(p["targets"])/sum(p["mixed"]) for p in data["pairs"]))


if __name__=="__main__":
    unittest.main()
