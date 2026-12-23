"""Regression checks for the partial M4 diagnostic on the original Slime worker."""
import unittest

from check_dupre_native import compare
from check_dupre_slime_planning import ARCHIVE, M4, Q, inputs
from dupre_supplement import read


class PlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)

    def test_panel(self):
        r = self.data
        compare(r["sources"],inputs())
        self.assertEqual(r["missing"],["win44","wraith42"])
        self.assertEqual(sorted([*r["roots"],*r["missing"]]),sorted(read(M4)["panel"]))
        old = read(Q/"timing.json")["cases"]
        for k,s in r["roots"].items():
            self.assertEqual(s["line"],old[k]["5"]["line"])
            self.assertEqual(s["value"],old[k]["5"]["score"])
            self.assertEqual([len(b) for b in s["times"]],[3,3])
            self.assertTrue(all(0<t<=7000000 for b in s["times"] for t in b))

    def test_adaptation(self):
        a = self.data["challenges"]
        self.assertEqual({k:s["answer"] for k,s in a.items()},dict(cannon158="a6c8",promotion="c7c8=queen"))
        for k,s in a.items():
            self.assertFalse(s["predicted"])
            self.assertEqual(self.data["roots"][k]["line"][1],s["expected"])
            self.assertNotEqual(s["expected"],s["challenge"])
            self.assertEqual(s["remaining"][0],s["answer"])
            self.assertEqual(len(s["times"]),2)
            self.assertTrue(all(0<t<=7000000 for t in s["times"]))

    def test_alternatives(self):
        a = self.data["alternatives"]
        self.assertEqual({k:r["legal"] for k,r in a.items()},dict(cannon158=61,promotion=4))
        for k,s in a.items():
            self.assertEqual((s["higher"],len(s["leaders"])),(0,4))
            for name in ("expected","challenge"):
                self.assertIn(self.data["challenges"][k][name],s["leaders"])
            self.assertEqual(s["best"],s["forecast"])
            self.assertEqual(s["best"],s["challenge"])


if __name__=="__main__":
    unittest.main()
