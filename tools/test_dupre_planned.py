"""Verify that the two-action shortcut is restricted to the exact submitted choice."""
import unittest
from pathlib import Path

from build_dupre_planned import PLAN, PATCH
from check_dupre_planned import REPORT, GUARDS, claim, selected
from check_dupre_planned_clock import totals
from dupre_opening_trial import SOURCE
from dupre_supplement import digest, read, sha
from guard_dupre_planned import GUARD, TICKS
from time_dupre_planned import CLOCK, PLAN as TIMING


class PlannedWins(unittest.TestCase):
    def test_identity(self):
        r = read(REPORT)
        b = r["build"]
        self.assertEqual([digest(PLAN),digest(PATCH),digest(Path("tools/build_dupre_planned.py"))],
                         [b[k] for k in ("plan","change","builder")])
        guards = read(GUARDS)
        self.assertEqual([b,sha(guards)],[guards["build"],r["safety"]])
        self.assertEqual([digest(GUARD),digest(TICKS),digest(Path("tools/guard_dupre_planned.py"))],
                         [guards[k] for k in ("guard","tick","script")])
        self.assertEqual(dict(deadlines=56,cancel=56,work=24,mutations=180),guards["checks"])
        self.assertEqual(digest(Path("tools/check_dupre_planned.py")),r["script"])
        self.assertEqual(587,r["regression"]["cases"])
        cases = r["regression"]["differences"]
        self.assertEqual(16,len(cases))
        for key,case in r["tests"].items():
            old,new = case["commands"]
            self.assertGreater(old,new)
            self.assertEqual(999998,case["score"])
            self.assertEqual(2,len(case["moves"]))
            self.assertEqual(3,len(case["tokens"]))
            for limit in (840,150000):
                self.assertEqual([min(limit,old),new],cases[key+"/"+str(limit)])
            self.assertEqual(464 if key.startswith("grant") else 99 if key.startswith("queen") else 109,new)

    def test_choice_index(self):
        self.assertEqual(("promotion","knight",4),selected(dict(kind=0,promotion="knight")))
        self.assertEqual(("movement_type_grant","knight",2),selected(dict(kind=1,grant="knight")))
        for choice in [dict(kind=0),dict(kind=1,promotion="queen"),dict(kind=0,grant="rook"),
                       dict(kind=0,promotion="pawn"),dict(kind=1,grant="queen"),
                       dict(kind=0,grant="rook",promotion="bishop")]:
            with self.assertRaises(ValueError): selected(choice)

    def test_false_certificate(self):
        p = dict(current_turn="white")
        first = dict(kind=0,promotion="knight")
        row = dict(action=first,bound="exact",value=999998)
        line = [first,dict(kind=0)]
        it = dict(line=line,score=999998,resolutions=106)
        r = dict(depth=2,attempted=2,status="completed",verification="strategy_win",stop="",value=999998,
                 strategy_size=3,strategy_work=3,strategy=[1,4,2],resolutions=109,iterations=[{},it],
                 line=line,tables=[[],[row]],vetoes=[])
        a,b = claim(p,r)
        self.assertEqual((2,True,3,[1,4,2]),(a["depth"],a["win"],a["limit"],b["tokens"]))
        for bad in [dict(stop="clock"),dict(status="last_completed"),dict(strategy_work=2),
                    dict(resolutions=108),dict(tables=[[],[dict(row,bound="upper")]]),
                    dict(strategy=[1,1,2]),dict(strategy=[1,4,-2]),dict(strategy=[1,4,True]),
                    dict(vetoes=[dict(root=first)]),dict(line=[first,first]),dict(verification="none")]:
            with self.assertRaises(ValueError): claim(p,dict(r,**bad))

    def test_real_play(self):
        r = read(CLOCK)
        head = r["source"]["header"]
        self.assertEqual([digest(REPORT),digest(TIMING),digest(SOURCE),digest(Path("tools/time_dupre_planned.py"))],
                         [head[k] for k in ("proof","plan","approach","script")])
        self.assertEqual(digest(Path("tools/check_dupre_planned_clock.py")),r["script"])
        self.assertEqual(96,len(r["tests"]))
        self.assertEqual([192,64,16],[r["checks"][k] for k in ("commands","questions","trees")])
        self.assertEqual(r["summary"],totals(r["tests"]))
        for name,row in read(REPORT)["tests"].items():
            examples = {k:v for k,v in r["tests"].items() if k.split("/")[-1]==name}
            self.assertEqual(12,len(examples))
            for field in ("positions","played"): self.assertEqual(1,len({v[field] for v in examples.values()}))
            for k,v in examples.items():
                test = k.startswith("proof/")
                self.assertEqual(row["commands"][int(test)],v["work"])
                self.assertEqual(row["moves"],v["route"])
                self.assertEqual([2 if test else 7,1,"won"],[v["initial"]["depth"],v["finish"]["depth"],v["finish"]["stop"]])
                self.assertLessEqual(v["initial"]["us"],v["answer"])
                self.assertLessEqual(max(v["answer"],v["finish"]["us"]),7_000_000)


if __name__=="__main__":
    unittest.main()
