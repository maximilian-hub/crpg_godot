"""Protect the independent planning sample and the distinction between setup and execution."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from check_dupre_transfer import assess, reached, sources, summary
from dupre_supplement import digest, read, sha
from time_dupre_transfer import BATCHES, ROOT, TIMED, order, panels, protocol, seal


def move(file):
    return {"from":[1,file],"target":[2,file],"path":[[2,file]],"kind":0,"piece_id":"piece_"+str(file)}


class Credit(unittest.TestCase):
    def setUp(self):
        p = dict(current_turn="white",random_states={})
        q = dict(current_turn="black",random_states={})
        self.item = dict(depth=3,position=p)
        self.ok = dict(winner="",actor="white",on_time=True)
        self.win = dict(self.ok,winner="white")
        self.defense = dict(self.ok,actor="black")
        self.forecast = dict(result="white",score=999997,turns=[self.ok,self.defense,self.win])
        self.replays = {"tag.line":self.forecast,"tag.previous":dict(result="",score=5,turns=self.forecast["turns"][:2])}
        prev = dict(score=5,line=[move(3),move(1)])
        self.first = dict(self.ok,value=999997,depth=3,status="completed",settled=q,
                          forecast=dict(line=[move(0),move(1),move(2)],iterations=[{},prev,{}]))
        proof = {key:dict(verified=True,board=sha(pos)) for key,pos in (("root",p),("played",q),("reply",p))}
        self.entry = dict(proof=proof,response=dict(move=move(4),choices=[],position=p))
        self.ordinary = [self.defense,self.win]
        self.spoiler = [self.win]

    def score(self):
        with patch("check_dupre_transfer.played",lambda x:x):
            return assess(self.item,self.first,self.ordinary,self.spoiler,self.entry,"tag",self.replays)

    def test_credit(self):
        row = self.score()
        self.assertTrue(row["incremental"] and row["all_conditions"] and row["changed"])
        self.assertFalse(row["refuted_previous"])
        self.entry["proof"]["different"] = dict(verified=True)
        self.assertTrue(self.score()["refuted_previous"])
        self.replays["tag.previous"] = dict(self.forecast,score=5)
        self.assertFalse(self.score()["incremental"])
        self.assertTrue(self.score()["all_conditions"])

    def test_no_pooled_success(self):
        for change in ("partial_comparison","unverified_fallback","all_refuted"):
            self.first["status"] = change
            self.assertFalse(self.score()["predicted"])
        self.first["status"] = "last_completed"
        self.assertTrue(self.score()["predicted"])
        self.first["depth"] = 2
        self.assertFalse(self.score()["predicted"])
        self.first["depth"] = 3
        self.first["on_time"] = False
        self.assertFalse(self.score()["incremental"])
        self.first["on_time"] = True
        self.spoiler = [dict(self.win,on_time=False)]
        self.assertFalse(self.score()["adapted"])
        self.spoiler = [self.win]
        self.ordinary = [self.win]
        self.assertFalse(self.score()["played"])
        self.ordinary = [self.defense,self.win]
        for field in ("root","played"):
            self.entry["proof"][field]["verified"] = False
            self.assertFalse(self.score()["incremental"])
            self.entry["proof"][field]["verified"] = True

    def test_different_defense(self):
        self.entry["response"]["move"] = dict(move(1),promotion="knight")
        with self.assertRaises(ValueError): self.score()
        self.entry["response"] = None
        self.assertFalse(self.score()["adapted"])
        self.entry["proof"]["played"]["board"] = sha(self.item)
        with self.assertRaises(ValueError): self.score()

    def test_true_actors(self):
        self.assertTrue(reached(self.forecast,"white",3))
        self.assertFalse(reached(self.forecast,"black",3))
        self.assertFalse(reached(self.forecast,"white",5))
        self.forecast["turns"][1] = self.ok
        self.assertFalse(reached(self.forecast,"white",3))

    def test_seal(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            seal(path,"first",{"commit":1},True)
            seal(path,"first",{"commit":1},False)
            with self.assertRaises(ValueError): seal(path,"first",{"commit":2},False)
            with self.assertRaises(ValueError): seal(path,"first",{"commit":2},True)


class Sample(unittest.TestCase):
    def test_generation(self):
        import compose_dupre_plans as g
        sets = g.compose()
        all_cases = {k:p for group in sets.values() for k,p in group.items()}
        evidence = read(g.ARCHIVE)
        self.assertEqual(432,len(all_cases))
        self.assertEqual(sha(all_cases),evidence["boards"])
        self.assertEqual(digest(g.PROTOCOL),evidence["protocol"])
        self.assertEqual(digest(Path(g.__file__)),evidence["script"])
        accepted = read(g.PANEL)
        self.assertEqual(26,len(accepted))
        for key,t in evidence["reports"].items():
            label,depth = key.split("/")
            first = next((k for k,v in t["found"].items() if v<=50_000),None)
            self.assertEqual(first,t["chosen"])
            if not first:
                self.assertEqual("skitter/7",key)
                continue
            self.assertEqual(dict(position=all_cases[first],depth=int(depth),group=label),accepted[first])
        counts = Counter()
        for r in evidence["proofs"].values():
            s = r["summary"]
            self.assertEqual(s["all"]+s["selected"],len(r["tokens"]))
            counts.update({k:s[k] for k in ("actions","prompts","leaves")})
        self.assertEqual(dict(actions=239900,prompts=6316,leaves=116933),dict(counts))

    def test_public(self):
        import find_dupre_plans as f
        import extend_dupre_plans as e
        first = read(f.SELECTION)
        extra = read(e.ARCHIVE)
        self.assertEqual(digest(f.SELECTION),extra["previous"])
        for mod,r,p in ((f,first,f.PROTOCOL),(e,extra,e.EXTRA)):
            self.assertEqual(digest(Path(mod.__file__)),r["script"])
            self.assertEqual(digest(p),r["protocol"])
        n = 327
        for d,found in ((3,2),(5,2),(7,1)):
            batches = [first["reports"][str(d)]]+extra["reports"].get(str(d),{}).get("batches",[])
            self.assertEqual(n,sum(b["attack"]["count"] for b in batches))
            self.assertEqual(found,sum(b["count"] for b in batches))
            n -= found
        questions = panels()
        self.assertEqual(Counter({3:11,5:11,7:9}),Counter(t["depth"] for t in questions.values()))
        self.assertEqual({"6","7"},{t["group"] for t in questions.values() if t["public"]})
        for b in BATCHES: self.assertEqual(sorted(questions),sorted(order(questions,b)))
        self.assertEqual(3,len({tuple(order(questions,b)) for b in BATCHES}))


class Recorded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(TIMED)

    def test_frozen(self):
        t = self.data
        self.assertEqual(sources(),t["sources"])
        self.assertEqual(protocol(),t["stamps"]["initial"]["sources"])
        self.assertEqual(summary(panels(),t["games"]),t["summary"])
        self.assertEqual((357,148),(t["checks"]["queries"],t["checks"]["shallower"]))
        replay = t["checks"]["replay"]
        self.assertEqual([623,1728,28,285],[replay[k] for k in ("lines","actions","certificates","verified_replies")])
        self.assertEqual(94,sum(r["verified"] for v in t["decisions"].values() for r in v["proof"].values()))

    def test_time_and_scores(self):
        t = self.data
        cases = list(t["summary"]["positions"].values())
        for key,count,runs in (("forced",30,89),("predicted",30,89),("played",30,89),
                               ("all_conditions",26,77),("incremental",9,27),("refuted_previous",7,21)):
            self.assertEqual(count,sum(v[key]>=2 for v in cases))
            self.assertEqual(runs,sum(v[key] for v in cases))
        self.assertTrue(all(v["d"]==3 for v in cases if v["incremental"]))
        self.assertEqual((669,668,1,1),tuple(t["clock"][k] for k in ("primaries","on_time","emergencies","late")))
        failure, = t["checks"]["emergencies"]
        r = t["games"]["alternate"]["dev.297"]
        self.assertEqual(failure,r["initial"])
        self.assertEqual(["emergency","deadline",0,"a8a7",7086797],
                         [failure[k] for k in ("player","reason","depth","move","commit_us")])
        self.assertFalse(any(r[k] for k in ("forced","predicted","played","adapted","incremental")))
        for group in t["games"].values():
            for k in ("dev.323","skitter.0","queen.5"):
                self.assertTrue(group[k]["incremental"] and group[k]["refuted_previous"])
            self.assertEqual("h4g5",group["skitter.0"]["answer"])
            self.assertEqual("g4g5",group["skitter.0"]["alternative"][0]["move"])
            self.assertTrue(group["dev.296"]["played"])
            self.assertFalse(group["dev.296"]["adapted"])
            self.assertEqual(6,group["dev.296"]["initial"]["depth"])
            self.assertFalse(group["grant.0"]["forced"])

    def test_missing_answers(self):
        import review_dupre_transfer as q
        findings = read(q.REPORT)
        self.assertEqual(digest(TIMED),findings["player"])
        self.assertEqual(digest(q.SCRIPT),findings["oracle"])
        self.assertEqual(digest(Path(q.__file__)),findings["script"])
        self.assertEqual(digest(q.SPEC),findings["protocol"])
        self.assertEqual({},findings["unresolved"])
        self.assertEqual(115,len(findings["trees"]))
        self.assertEqual(29,len(findings["grants"]))
        self.assertEqual("bishop",findings["grants"]["@f7c3"]["policy"])
        self.assertEqual(["grant.0/@f7c3/rook"],[k for k,t in findings["trees"].items()
                         if k.startswith("grant.0/") and t["win"]])
        self.assertEqual({"win":1,"survive":34},findings["summary"]["grant.0"])
        self.assertEqual({"survive":1},findings["summary"]["emergency"])
        for k,n in (("dev.296",66),("charge.0",5),("rook.28",5),("raise.5",3)):
            self.assertEqual({"win":n},findings["summary"][k])


if __name__=="__main__": unittest.main()
