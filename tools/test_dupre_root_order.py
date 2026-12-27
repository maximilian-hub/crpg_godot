"""Protect exact prior-best comparisons and their safety and work measurements."""
from copy import deepcopy
from pathlib import Path
import unittest

from build_dupre_root_order import ARMS, PROTOCOL, ROOT
from check_dupre_root_order import inspect, verdict
from dupre_root_order import PREVIOUS
from dupre_supplement import digest, read, sha
from probe_dupre_root_order import verify


def row(n,value,bound="exact",promotion=None):
    action = {"piece_id":str(n),"kind":0,"from":[0,n],"target":[1,n],"path":[[1,n]]}
    if promotion: action["promotion"] = promotion
    return dict(action=action,value=value,bound=bound)


class Comparisons(unittest.TestCase):
    def test_bounds(self):
        exact = [row(1,50),row(2,50),row(3,30)]
        selected = [row(2,50),row(1,50,"upper"),row(3,50,"upper")]
        it = dict(line=[row(2,50)["action"]],score=50)
        self.assertEqual(1,verify(selected,it,exact))
        for bad in ([row(2,50),row(3,29,"upper"),row(1,50,"upper")],
                    [row(2,50),row(3,30,"upper")],
                    [row(2,50),row(2,50,"upper"),row(3,30,"upper")],
                    [row(2,50),row(1,50),row(3,50,"upper")]):
            with self.assertRaises(ValueError): verify(bad,it,exact)
        with self.assertRaises(ValueError): inspect(selected,dict(it,line=[row(1,50)["action"]]))

    def test_promotion_and_grants(self):
        order = [row(1,0),row(1,0,"upper"),row(2,40,promotion="knight")]
        exact = [order[0],order[0],order[2]]
        it = dict(line=[order[2]["action"]],score=40)
        self.assertEqual(1,verify(order,it,exact))
        with self.assertRaises(ValueError): verify(order[1:],it,exact)
        with self.assertRaises(ValueError):
            verify(order,it,[order[0],order[0],row(2,40,promotion="queen")])


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ROOT/"screen.json")
        cls.ranks = read(ROOT/"ranks.json")

    def test_builds_and_grades(self):
        index = self.data["index"]
        self.assertEqual(sha(index),self.ranks["index"])
        self.assertEqual(digest(PROTOCOL),index["protocol"])
        self.assertEqual(digest(Path("tools/dupre_root_order.py")),index["script"])
        self.assertEqual(digest(Path("tools/check_dupre_root_order.py")),self.data["script"])
        self.assertEqual(digest(Path("tools/probe_dupre_root_order.py")),self.ranks["script"])
        previous = read(PREVIOUS)
        self.assertEqual(previous["source"],index["arms"]["parent"])
        for k,table in previous["baseline"].items():
            self.assertEqual(table["after"],index["searches"][k]["static"])
        for arm in ARMS:
            self.assertEqual(digest(ROOT/(arm+".patch")),index["arms"]["builds"][arm]["patch"])
        self.assertEqual(99,len(self.ranks["cases"]))
        self.assertEqual(dict(rows=62463,tables=1794,ties=17322),self.ranks["total"])
        self.assertEqual(102332945,self.ranks["work"])
        self.assertEqual(2887,self.data["verified"]["lines"])
        self.assertEqual(9458,self.data["verified"]["actions"])

    def test_immediate(self):
        d = self.data
        safety = d["safety"]
        self.assertEqual(203,len(safety))
        self.assertEqual([],d["losses"])
        self.assertEqual([],verdict(d["cases"],safety))
        self.assertEqual(8267,sum(s["outcomes"] for s in safety.values()))
        bad = deepcopy(safety)
        _,b = d["cases"]["rook"]["late"]["changes"]["summon"]
        bad[b["safety"]]["lost"] = True
        self.assertIn(["rook","late","summon"],verdict(d["cases"],bad))

    def test_cost_and_coverage(self):
        for group,arms in self.data["cases"].items():
            for name,r in arms.items():
                a,b = r["cost"]
                if group=="quick" and name=="late": self.assertGreater(b,a)
                else: self.assertLess(b,a)
                c,e = r["same_depth"]
                self.assertLess(e,c)
                changed = [k for k,(x,y) in r["changes"].items() if x["depth"]>y["depth"]]
                self.assertEqual(["slime27"] if group=="quick" and name=="early" else [],changed)
                if group=="rook":
                    a,b = r["changes"]["summon"]
                    self.assertEqual(["@e8e3","a8a7",50,50],[a["move"],b["move"],a["value"],b["value"]])
                if group=="public":
                    self.assertEqual(327,r["compared"])
                    self.assertEqual(r["cost"],list(map(sum,zip(*r["games"].values()))))
                    self.assertEqual(83 if name=="early" else 52,r["revised"])


class Controller(unittest.TestCase):
    def test_continuations(self):
        g = read(ROOT/"games.json")
        self.assertEqual(digest(Path("tools/dupre_root_contests.py")),g["seal"]["script"])
        self.assertEqual(digest(ROOT/"contests.json"),g["seal"]["protocol"])
        self.assertEqual((14,116,29),(len(g["starts"]),len(g["games"]),len(g["comparisons"])))
        self.assertEqual((812,5177),(g["checks"]["lines"],g["checks"]["actions"]))
        self.assertTrue(all(len(t["turns"])==11 and not t["winner"] for t in g["games"].values()))
        rook = [r for r in g["comparisons"] if r["cases"]==["rook/summon"]]
        self.assertEqual(set(ARMS),{t["arm"] for t in rook})
        for row in rook:
            self.assertEqual(["@e8e3","a8a7"],row["moves"])
            self.assertEqual([[-30,10],[-40,10]],[t["value"] for t in row["outcomes"]])

    def test_clock(self):
        from check_dupre_root_clock import problems, summarize
        r = read(ROOT/"timed.json")
        self.assertEqual(digest(Path("tools/check_dupre_root_clock.py")),r["script"])
        self.assertEqual(digest(Path("tools/time_dupre_root_order.py")),r["seal"]["script"])
        self.assertEqual(digest(ROOT/"clock.json"),r["seal"]["protocol"])
        self.assertEqual(r["profiles"],summarize(r["batches"]))
        self.assertEqual(990,sum(map(len,r["batches"].values())))
        self.assertEqual([],r["issues"])
        self.assertEqual([],problems(r["batches"],r["safety"]))
        self.assertEqual(443,r["replay"]["lines"])
        self.assertEqual(1417,sum(s["outcomes"] for s in r["safety"].values()))
        for name,completions in (("static",[55,39]),("early",[56,45]),("late",[59,45])):
            pair = r["profiles"][name]
            for mode,n in zip(("maximum","balanced"),completions):
                pack = pair[mode]["pack"]
                self.assertEqual((72,66,n),(pack["n"],pack["completed"]["6"],pack["completed"]["7"]))
                self.assertEqual((0,0),(pack["late"],pack["emergency"]))
        self.assertTrue(all(a<b for a,b in zip(r["profiles"]["late"]["maximum"]["batches_us"],
                                               r["profiles"]["static"]["maximum"]["batches_us"])))

    def test_escape(self):
        rows = read(ROOT/"timed.json")["escapes"]
        self.assertEqual(144,len(rows))
        self.assertEqual(24,sum(not v["unchanged"] for v in rows.values()))
        for key,t in rows.items():
            self.assertTrue(t["survived"] and not t["winner"])
            self.assertTrue(t["unchanged"] or key.startswith("early/"))
            self.assertEqual(int(key.split("/")[-1][0]),len(t["moves"]))


if __name__=="__main__": unittest.main()
