"""Fast checks for the offline Slime material decision. No recordings or worker required."""
from collections import Counter
import unittest

from check_dupre_native import compare
from dupre_cargo import ARMS, ROOT, SLIME, consensus, fresh, judge, verdict
from dupre_native_slime import PACKED
from dupre_supplement import digest, read, sha
from run_dupre_cargo import ARCHIVE, sources, verify


class MaterialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read(ARCHIVE)
        cls.data = cls.archive["evidence"]

    def test_locked_inputs(self):
        compare(self.archive["sources"],sources())
        frozen = read(ROOT/"freeze.json")
        self.assertEqual(sha(fresh()),frozen["panels"]["fresh"])
        self.assertEqual(digest(ROOT/"design.json"),frozen["design"])
        self.assertEqual(self.data["groups"],dict(fresh=48,queens=4,guards=12,packed=2))
        base = self.archive["build"]["control"]["source"]
        self.assertEqual(base,read(SLIME/"checks.json")["build"]["staged"])
        self.assertNotEqual(base,self.archive["build"]["trial"]["source"])

    def test_safety(self):
        r = self.data
        self.assertEqual((r["roots"],r["lines"]),(724,760))
        self.assertEqual(r["safety"]["tests"],132)
        self.assertEqual(r["safety"]["passed"],dict(control=132,trial=132))
        self.assertEqual(r["guards"]["moves"]["knight_black"],"b2b1=knight")
        for s in r["search"].values():
            self.assertEqual((s["full"],len(s["immediate"])),(62,4))
            self.assertEqual(sum(s["short_depths"].values()),66)

    def test_queen(self):
        s = self.data["search"]
        for side in ("white","black"):
            key = "cycle_"+side+"2"
            self.assertEqual(s["control"]["queen_margin"][key],[90,90,0,-90,-90])
            self.assertEqual(s["trial"]["queen_margin"][key],[0,0,-90,-90,-90])

    def test_independent_replies(self):
        rows = self.data["changed"]
        self.assertEqual(len(rows),31)
        self.assertEqual(len({k for r in rows for k in r["positions"]}),self.data["responses"]["positions"])
        self.assertEqual(self.data["responses"]["positions"],42)
        for r in rows:
            delta = [v[1]-v[0] for v in r["scores"].values()]
            self.assertEqual(r["result"],consensus(delta))
            self.assertFalse(r["new_loss"])
        short = [r for r in rows if r["level"]=="cap"]
        self.assertEqual([r["result"] for r in short],["gain"]*3)
        self.assertEqual({r["id"] for r in short},{"rook.armored.white","rook.armored.black","timer.later.black"})
        lost = [r["id"] for r in rows if r["result"]=="loss"]
        self.assertEqual(Counter(lost),{"delay.far.white":2,"delay.far.black":2})

    def test_actor_and_terminal(self):
        def state(turn="",end=""):
            return dict(current_turn=turn,battle=dict(over=bool(end),result=end))
        starts = dict(retained=state("white"),passed=state("black"),draw=state(end="draw"),
                      won=state(end="white"),lost=state(end="black"))
        searches = {arm:{k:dict(value=10,line=[]) for k in ("retained","passed")} for arm in ARMS}
        pairs = [dict(side="white",positions=p) for p in (("passed","retained"),("draw","lost"),("won","draw"))]
        a,b,c = judge(pairs,starts,searches)
        self.assertEqual(a["scores"]["control"],[-10,10])
        self.assertEqual(a["result"],"gain")
        self.assertTrue(b["new_loss"])
        self.assertEqual(c["result"],"loss")
        self.assertFalse(c["new_loss"])
        for delta in ([0,1],[-1,1],[-1,0]):
            self.assertEqual(consensus(delta),"uncertain")

    def test_decision(self):
        s = self.data
        self.assertEqual(s["summary"]["normal"],dict(positions=66,lines=11,moves=0,scores=0))
        self.assertEqual(sum(s["rescored"]["5"].values()),22)
        self.assertEqual(s["summary"]["short"]["moves"],3)
        sub = s["children"]
        self.assertEqual((sub["positions"],sub["moves"],sub["scores"],sub["lines"]),(98,0,0,5))
        self.assertEqual(s["reject"],["no mirrored full-depth gain"])
        self.assertEqual(verdict(s["changed"],{}),s["reject"])

    def test_one_color_and_prior_examples_cannot_promote(self):
        def gain(side,group="fresh"):
            return dict(group=group,id="case."+side,result="gain",level="5",new_loss=False)
        both = [gain("white"),gain("black")]
        self.assertTrue(verdict([both[0],gain("black","queens")],{}))
        self.assertFalse(verdict(both,{}))
        self.assertIn("lost defense",verdict(both,{"s":[True,False]}))
        self.assertIn("new terminal loss",verdict(both+[dict(gain("black"),new_loss=True)],{}))
        self.assertIn("full-depth regression",verdict(both+[dict(gain("black","packed"),result="loss")],{}))
        self.assertIn("negative short balance",verdict(both+[dict(gain("black"),level="cap",result="loss")],{}))

    def test_cpu_trials(self):
        verify(self.archive,self.archive)
        self.assertEqual(len(self.archive["timings"]),2)
        old = read(SLIME/"checks.json")["search"]["full"]
        for batch in self.archive["timings"]:
            self.assertEqual(Counter((r["id"],r["arm"]) for r in batch),{(k,a):3 for k in PACKED for a in ARMS})
            for r in batch:
                self.assertEqual(r["move"],old[r["id"]]["lines"][-1]["moves"][0])
                self.assertTrue(0<r["first"]<=r["us"]<=7000000)


if __name__=="__main__":
    unittest.main()
