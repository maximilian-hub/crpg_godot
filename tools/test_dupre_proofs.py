"""Check the strategies and the cutoffs independently of a locally installed game."""
from pathlib import Path
import unittest

from check_dupre_proofs import ARCHIVE, PUBLIC, PROTOCOL, sources
from dupre_native_coverage import notation
from dupre_proofs import goal
from dupre_supplement import read


class Outcomes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.trees = cls.data["trees"]

    def test_inputs(self):
        self.assertEqual(sources(),self.data["sources"])
        self.assertEqual(28,len(self.trees))
        self.assertEqual(28,self.data["cutoffs"])
        self.assertEqual(12,len(self.data["attacks"]))
        self.assertEqual("false leaf",self.data["attacks"]["shorter"])
        self.assertEqual("missing alternatives",self.data["attacks"]["skip"])
        self.assertIn("-fsanitize=address,undefined",self.data["debug"]["flags"])

    def test_structure(self):
        self.assertEqual([14594,200,7974],[sum(t["summary"][k] for t in self.trees.values())
                                             for k in ("actions","prompts","leaves")])
        for key,t in self.trees.items():
            s = t["summary"]
            self.assertEqual(s["selected"],sum(i>0 for i in t["tokens"]))
            self.assertEqual(s["all"],sum(i<0 for i in t["tokens"]))
            self.assertNotIn(0,t["tokens"])
            self.assertEqual(s["leaves"],sum(s["results"].values()))
            self.assertEqual(s["actions"]+s["prompts"],sum(max(1,-i) for i in t["tokens"]))
            self.assertEqual(s["leaves"],sum(v["leaves"] for v in s["roots"]))
            self.assertLessEqual(s["latest"],t["depth"])
            if t["win"]: self.assertEqual({t["side"]},set(s["results"]))
            else: self.assertLessEqual(set(s["results"]),{"live",t["side"],"draw"})

    def test_exact_horizon(self):
        for k,a,b in (("cannon158","d3a6","b6b8"),("quarterly100","e1e2","c8c1")):
            for i in (0,2,3):
                attack,hold = [self.trees[f"{k}.{i}.{side}"] for side in ("white","black")]
                self.assertTrue(attack["win"])
                self.assertFalse(hold["win"])
                self.assertEqual(attack["board"],hold["board"])
                self.assertEqual((6-i,5-i),(attack["depth"],hold["depth"]))
                self.assertEqual(6-i,attack["summary"]["latest"])
                self.assertEqual(5-i,hold["summary"]["latest"])
            r, = self.trees[k+".0.black"]["summary"]["roots"]
            self.assertEqual(a,notation(r["action"]))
            t, = [t for t in self.trees[k+".0.white"]["summary"]["roots"] if notation(t["action"])==a]
            self.assertEqual([b],[notation(m) for m in t["replies"]])

    def test_human_choices(self):
        for side,other in (("white","black"),("black","white")):
            for label,kind in (("promote","promotion"),("grant","movement_type_grant")):
                row = self.trees[label+"."+side]
                self.assertEqual({other+"/"+kind:4},row["summary"]["answers"])
            self.assertEqual(31,self.trees["duplicate."+side]["summary"]["leaves"])
            self.assertEqual(2,self.trees["retained."+side]["summary"]["latest"])
            self.assertFalse(self.trees["knight."+side]["win"])

    def test_honest_bounds(self):
        p = dict(current_turn="black")
        for field in (dict(side="white",first=0),dict(win=1),dict(side="green"),dict(depth=-1),
                      dict(depth=25),dict(depth=3.1),dict(first=-1),dict(limit=-1),dict(depth=0,first=0)):
            with self.assertRaises(ValueError): goal(p,**dict(dict(side="black",win=True,depth=4),**field))


if __name__=="__main__": unittest.main()
