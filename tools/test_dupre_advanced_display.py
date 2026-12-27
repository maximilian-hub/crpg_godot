"""Keep identical positions, pacing and strict ordinary search credit for the desktop test."""
import unittest

from dupre_advanced_display import PLAN,aliases,schedule,summarize
from dupre_supplement import read


class Display(unittest.TestCase):
    def test_real_desktop_schedule(self):
        blocks = list(schedule(read(PLAN)))
        self.assertEqual([k for k,b,o in blocks],["round1-maximum","round1-balanced",
                         "round2-balanced","round2-maximum","round3-maximum","round3-balanced"])
        first = set(blocks[0][1])
        self.assertEqual(len(first),48)
        self.assertEqual(len({tuple(boards) for label,boards,opts in blocks}),3)
        for label,boards,opts in blocks:
            self.assertEqual(boards,blocks[0][1])
            self.assertEqual(opts["order"],list(boards))
            self.assertEqual(set(opts["seeds"].values()),{23017})
            self.assertEqual(set(opts["skip"]),first)
            self.assertEqual(set(opts["balanced"]),first if label.endswith("-balanced") else set())
            self.assertTrue(all(set(x)=={"white","black"} for x in opts["skip"].values()))

    def setUp(self):
        self.desktop = {}
        prior = {}
        frames = dict(frames=200,over_50ms=2,over_100ms=1,max_us=139000)
        for pace in ("maximum","balanced"):
            for i in (1,2,3):
                turn = "round"+str(i)
                for n in range(48):
                    key = str(n)+".white"
                    tag = turn+"-"+pace+"/"+key+"/0"
                    proof = "strategy_win" if n==3 and i!=3 else "none"
                    self.desktop[tag] = dict(pace=pace,cycle=turn,case=key,side="white",
                        ordinary=proof=="none",depth=7 if i==3 or n!=1 else 6,
                        action="other" if n==2 else "move",us=1000 if n else 7000000,
                        return_us=1,answers=["promotion"] if n==3 else [],proof=proof,
                        stop="none",status="completed",frames=frames,safe=True,missed=False)
                    prior[tag] = dict(case=key,side="white",pace=pace,book=False,visits=0,
                        ordinary=True,depth=7,action="move",player="advanced")
        self.reference = aliases(prior)

    def test_proof_and_cutoff(self):
        summary = summarize(self.desktop,self.reference)["maximum"]
        self.assertEqual(summary["floors"]["5"],47)
        self.assertEqual(summary["floors"]["7"],46)
        self.assertEqual(summary["depths"],{"0":140,"-1":2})
        self.assertEqual(len(summary["changes"]),3)
        self.assertEqual(summary["stalls"],144)
        self.assertEqual(summary["late"],0)
        self.assertEqual(summary["prompts"],{"promotion":3})

    def test_reject_bad_pair(self):
        first = next(iter(self.desktop))
        for field,value in (("side","black"),("cycle","round3"),("ordinary",False)):
            row = self.desktop[first]
            with self.assertRaises(ValueError):
                summarize({**self.desktop,first:{**row,field:value}},self.reference)
        for field,value in (("visits",1),("book",True),("case","other")):
            row = self.reference[first]
            with self.assertRaises(ValueError):
                summarize(self.desktop,{**self.reference,first:{**row,field:value}})
