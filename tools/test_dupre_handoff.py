"""Fast checks of the offline handoff evidence. No user files or installed library needed."""
from collections import Counter
import unittest

from check_dupre_native import compare
from dupre_handoff import SLIME, automatic, chains, delayed
from dupre_rules_archive import before_wraith
from dupre_supplement import read, sha
from run_dupre_handoff import ARCHIVE, OPENING, sources


class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read(ARCHIVE)
        cls.data = cls.archive["checks"]

    @before_wraith
    def test_provenance(self):
        compare(self.archive["sources"],sources())
        self.assertEqual(self.data["auto"]["inputs"],sha(automatic()))
        self.assertEqual(self.data["proof"]["inputs"],sha(chains()))
        old = read(OPENING/"worker.json")
        compare(old["repair"]["rules"],self.data["repair"])
        self.assertEqual(self.data["prior"]["decisions"],old["trials"][1]["decisions"])
        self.assertEqual(self.data["prior"]["attempts"],34)
        self.assertEqual(self.data["prior"]["retained"],12)

    def test_deferred_answers(self):
        r = self.data["auto"]
        self.assertEqual((r["tests"],r["normal"]),(62,6))
        stale = set(r["before"]["stale"])
        self.assertEqual(stale,{t["id"] for t in automatic() if t["fault"] in
                                ("manual","exit","cancel","seed","brain")})
        self.assertEqual(r["after"]["stale"],[])
        release = self.data["release"]
        self.assertEqual(release["count"],28)
        self.assertEqual(release["transcript"],sha(read(SLIME/"checks.json")["cpu"]["handovers"]))

    def test_manual_owners(self):
        r = self.data["interrupt"]
        self.assertEqual((r["count"],r["manual"]),(71,28))
        self.assertEqual(set(r["stale"]),{"single."+s+".before."+f for s in ("white","black")
                         for f in ("cancel","manual","brain","seed","exit")})

    def test_combinations(self):
        r = self.data["proof"]
        self.assertEqual((r["boards"],r["steps"],r["resumed"]),(14,470,44))
        self.assertEqual(r["prompts"],dict(raise_dead=56,promotion=8,split=34,engulf_release=24))
        self.assertEqual(r["delayed"],len(delayed()))
        cases = self.data["play"]["moves"]
        self.assertEqual(len(cases),28)
        for side,rival in (("white","black"),("black","white")):
            def sequence(case):
                return [(c["kind"],c["owner"]) for c in cases[case+"."+side]["choices"]]
            split = [("split",side)]*2
            release = [("engulf_release",side)]
            promotion = [("promotion",side)]
            self.assertEqual(sequence("hostile"),split+release+[("promotion",rival)])
            self.assertEqual(sequence("ally"),split+release)
            self.assertEqual(sequence("impact"),split)
            self.assertEqual(sequence("dual"),promotion+[("raise_dead",rival),("raise_dead",side)])
            self.assertEqual(sequence("allied_forced"),release+promotion)
            self.assertEqual(sequence("allied_spit"),promotion)

    def test_reserve(self):
        r = self.data["interrupt"]
        self.assertEqual(Counter(r["fallbacks"].values()),dict(deadline=2,unsupported=10,missing=2))
        for case in ["descendant.edge","unsupported.wraith42",*delayed(),*self.data["proof"]["unsupported"]]:
            self.assertEqual(r["fallbacks"][case],"unsupported")
        self.assertEqual(len(r["mixed"]),4)
        for c in r["mixed"]:
            self.assertEqual(c["player"],"emergency")
            self.assertEqual((c["actions"],c["choices"]),(1,3))
            self.assertEqual(c["prompts"],["split","split","raise_dead"])

    def test_loading(self):
        cases = self.data["load"]
        self.assertEqual(set(cases),{"valid","missing","wrong_godot","wrong_build","wrong_config","changed"})
        for name,r in cases.items():
            valid = name=="valid"
            self.assertEqual((r["loaded"],r["selected"],r["worker"]),(valid,)*3)
            self.assertEqual((r["disabled"],r["regular"],bool(r["message"])),(not valid,)*3)

    def test_sanitizers(self):
        for build,sanitizer in zip(self.data["stress"],("address,undefined","thread")):
            self.assertIn("-fsanitize="+sanitizer,build["flags"])
            self.assertEqual(build["result"],"100 replacements, shutdown, deadline and invalid input passed")
        self.assertEqual(len(self.data["stress"]),2)


if __name__=="__main__":
    unittest.main()
