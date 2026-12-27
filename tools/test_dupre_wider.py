"""Safeguards for the scoped speed comparison."""
from pathlib import Path
import unittest

from check_dupre_wider import REPORT
from dupre_gain_wide import ORACLE, aggregate, compare_result, evaluation, label
from dupre_supplement import digest, read, sha
from review_dupre_wider import ARCHIVE, PLAN, SCRIPT, disputes, minimax
from time_dupre_wider import ARMS, BATCHES, PANEL, audit, schedule


def event(values):
    return dict(actor="white",winner="",scores=values,worst=dict(safe=1,fork=1))


class Speed(unittest.TestCase):
    def test_original_panel(self):
        self.assertEqual(list(PANEL),list(audit()))
        self.assertEqual(len(PANEL),8)

    def test_rotations(self):
        items = {i:i for i in range(11)}
        rows = list(schedule(items))
        self.assertEqual(15,len(rows))
        self.assertEqual({(b,a) for b in BATCHES for a in ARMS},{(b,a) for b,a,_ in rows})
        for _,_,ids in rows: self.assertEqual(list(items),sorted(ids))
        self.assertEqual([0,2,4],[(i%5) for i,(_,a,t) in enumerate(rows) if a=="live"])

    def test_clock(self):
        a = dict(eligible=True,old_us=100,new_us=2)
        b = dict(eligible=True,old_us=50,new_us=25)
        c = dict(eligible=False,old_us=100,new_us=1)
        row = aggregate(["a","b","c","d"],dict(a=a,b=b,c=c))
        self.assertEqual(10,row["matched"]["geometric"])
        self.assertEqual([150,27],row["matched"]["total_us"])
        self.assertEqual([250,28],row["all"]["total_us"])
        self.assertEqual(["c"],row["missed"])
        self.assertEqual(["d"],row["unsupported"])
        self.assertEqual({},aggregate(["a"],dict(a=c))["matched"])

    def test_immediate(self):
        old = event([5,6,7,8])
        won = dict(old,winner="white",scores=[])
        lost = dict(old,winner="black",scores=[])
        draw = dict(old,winner="draw",scores=[])
        self.assertEqual(1000000,evaluation(won))
        self.assertEqual(-1000000,evaluation(lost))
        self.assertEqual(0,evaluation(draw))
        self.assertIn("missed win",compare_result("test",old,[old,won]))
        self.assertIn("immediate loss",compare_result("test",dict(old,worst=dict(safe=0)),[old]))
        self.assertEqual([],compare_result("test",won,[old]))

    def test_preserve_both(self):
        anchor = event([0,0,0,10])
        live = event([0,0,20,30])
        weaker = event([99,99,30,10])
        self.assertEqual(["depth"],compare_result("test",weaker,[anchor,live]))
        self.assertEqual([],compare_result("test",weaker,[anchor]))
        self.assertEqual([],compare_result("test",event([-50,-60,20,30]),[anchor,live]))
        self.assertIn("fork",compare_result("fork14",dict(live,worst=dict(safe=1,fork=0)),[anchor]))

    def test_refutation(self):
        old = event([1,1,0,0])
        danger = event([1,1,-999995,999998])
        self.assertEqual(["terminal"],compare_result("test",danger,[old]))
        self.assertEqual([],compare_result("test",danger,[danger]))


class Retention(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q = read(REPORT)
        cls.r = read(ARCHIVE)

    def test_sources(self):
        self.assertEqual(self.r["report"],digest(REPORT))
        for name,d in self.q["script"].items():
            self.assertEqual(d,digest(ORACLE if name==ORACLE.name else Path("tools")/name))
        for name,d in self.q["inputs"]["versions"]["files"].items():
            self.assertEqual(d,digest(Path(name)))
        for path in (PLAN,SCRIPT,Path("tools/review_dupre_wider.py")):
            self.assertEqual(self.r["scripts"][path.name],digest(path))

    def test_scoring(self):
        cases = self.q["boards"]
        self.assertEqual(11,len(cases["decisions"]))
        self.assertEqual(23,len(cases["events"]))
        for k,h in cases["decisions"].items():
            references = [cases["events"][t] for a in ("historic","live") for t in h["events"][a]]
            for arm in ARMS:
                row = self.q["results"][arm]["rows"][k]
                self.assertEqual(h["events"][arm],[x["event"] for x in row["trials"]])
                self.assertEqual(row["eligible"],not any(r["flags"] for r in row["trials"]))
                for trial in row["trials"]:
                    e = cases["events"][trial["event"]]
                    self.assertEqual(trial["name"],label(e["move"]))
                    self.assertEqual(trial["event"],sha([k,e["move"]]))
                    self.assertEqual(e["median"],evaluation(e))
                    flags = compare_result(k,e,references)
                    if trial["commit"]>7000000: flags.append("time")
                    self.assertEqual(flags,trial["flags"])
        for arm in ARMS:
            results = self.q["results"][arm]
            self.assertEqual(33,results["trials"])
            for g,ids in self.q["inputs"]["positions"]["groups"].items():
                self.assertEqual(results["groups"][g],aggregate(ids,results["rows"]))
        self.assertEqual({"depth":9,"fork":3},self.q["results"]["four"]["failures"])
        for arm in ("five","balanced","maximum"):
            self.assertFalse(self.q["results"][arm]["failures"])

    def test_prompt_direction(self):
        yes,no = [dict(value=dict(fork=v),settled={}) for v in (1,0)]
        def pick(owner,*choices):
            return dict(owner=owner,answers=[dict(reply=t) for t in choices])
        win = pick("black",yes,no)
        self.assertEqual(1,minimax(win,"black")["fork"])
        self.assertEqual(0,minimax(pick("white",win,no),"black")["fork"])
        self.assertEqual(1,minimax(pick("white",win,yes),"black")["fork"])
        with self.assertRaises(ValueError): minimax(pick("white"),"white")

    def test_challenges(self):
        cases,tags = disputes(self.q)
        self.assertEqual(cases,self.r["cases"])
        self.assertEqual({"fork14","slime27","grant27","gambit"},set(cases))
        self.assertEqual(set(tags),set(self.r["examples"]))
        for k,examples in self.r["examples"].items():
            for t in examples:
                self.assertEqual(t["grade"],minimax(t["choice_tree"],self.q["boards"]["events"][k]["actor"]))
        actions = [t for t in self.r["responses"].values() if "witness" in t["source"]]
        self.assertEqual({"c7a8","c7e8","f2f3","f2f1"},{t["reply"] for t in actions})
        for t in actions:
            if t["case"]=="grant27":
                self.assertEqual(-5,t["facts"]["material"])
                self.assertTrue(all(a["facts"]["material"]==4 for a in t["answers"].values()))
            else:
                self.assertEqual("e6c4",t["action"])
                self.assertEqual(3 if t["reply"]=="c7e8" else 4,t["facts"]["hp"])


if __name__=="__main__":
    unittest.main()
