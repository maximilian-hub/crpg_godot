"""Keep the extended depth experiment separate from desktop search and proof of strength."""
from copy import deepcopy
from pathlib import Path
import unittest

from build_dupre_horizon import MAX, PLAN, board, replace
from check_dupre_extended_depth import ARCHIVE as SCREEN, progress
from check_dupre_horizon import ARCHIVE as LIMITS, ORACLE, clocks, equal
from dupre_supplement import digest, read, sha
from review_dupre_extended_depth import agreement, changes, forecast
from run_dupre_extended_depth import ARMS, SAMPLE, endings, same_prefix


class Ceiling(unittest.TestCase):
    def test_single_change(self):
        self.assertEqual("new",replace("old","old","new"))
        for s in ("none","old old"):
            with self.assertRaises(ValueError): replace(s,"old","new")
        self.assertEqual(20,MAX)
        self.assertEqual(dict(current=7,extended=MAX),ARMS)
        self.assertEqual(MAX,read(PLAN)["ceiling"])

    def test_interruptions_and_delayed_promotions(self):
        data = read(LIMITS)
        src = data["build"]["sources"]
        self.assertEqual(digest(PLAN),data["plan"])
        self.assertEqual(digest(Path("tools/build_dupre_horizon.py")),src["script"])
        self.assertEqual(digest(Path("tools/check_dupre_horizon.py")),data["script"])
        self.assertEqual(digest(ORACLE),data["clock"]["oracle"])
        guard = data["build"]["guard"]
        self.assertEqual(sha([board(c) for c in ("white","black")]),guard["inputs"])
        self.assertEqual(dict(deadlines=30,work=30,cancel=30,partial=0,late=0),guard["checks"])
        self.assertEqual([7,9,19],guard["depths"])
        self.assertEqual(8,len(clocks()))
        self.assertEqual(3*len(clocks()),data["clock"]["tests"])
        self.assertEqual([24,48,128,34256],[data["clock"][k] for k in ("tests","roots","promotions","transitions")])
        self.assertEqual([123,890],[data["replay"][k] for k in ("lines","commands")])
        self.assertEqual([587,8,3],[data["regression"]["cases"],data["regression"]["limits"]["300000"]["book"],
                                    data["regression"]["limits"]["840"]["unsupported"]])
        self.assertEqual([13697024,14942208],data["regression"]["memo"])

    def test_changes_to_decisions_are_detected(self):
        a = dict(memo=dict(bytes=5,hits=1),depth=6,stop="work",status="last_completed")
        b = deepcopy(a)
        b["memo"]["bytes"] += 2
        self.assertEqual((5,7),equal(a,b))
        b["memo"]["hits"] += 1
        with self.assertRaises(ValueError): same_prefix(a,b)
        a = dict(status="completed",depth=7,tables=list(range(7)),iterations=list(range(7)))
        b = dict(a,depth=8,tables=list(range(8)),iterations=list(range(8)))
        same_prefix(a,b)
        b["tables"][5] += 1
        with self.assertRaises(ValueError): same_prefix(a,b)

    def test_results_at_the_same_work_limit(self):
        r = read(SCREEN)
        self.assertEqual(digest(SAMPLE),r["study"])
        self.assertEqual(digest(LIMITS),r["source"]["header"]["bounds"])
        self.assertEqual([digest(Path("tools/"+script+".py")) for script in
                          ("check_dupre_extended_depth","run_dupre_extended_depth","dupre_match_safety")],
                         [r[k] for k in ("verifier","trial","ownership")])
        self.assertEqual([364,2486,2],[r["replay"][k] for k in ("lines","commands","forced")])
        self.assertEqual([38,6,855],[r["safety"][k] for k in ("tests","retained","replies")])
        self.assertEqual(40,len(r["tests"]))
        self.assertEqual({k for k,_ in endings()},{k for k,v in r["tests"].items() if v["group"]=="endings"})
        for tag,deeper,ten in (("packed",11,5),("pursuit",8,8),("endings",8,6)):
            row = progress(r["tests"],tag)
            self.assertEqual(r["summary"][tag],row)
            self.assertEqual([deeper,ten,0,0],[row["deeper"],row["extended"]["ten"],row["worse_safety"],row["worse_hp"]])
        self.assertEqual(["later.black","later.white","passers.black","passers.white"],sorted(changes(r)))
        for case in r["tests"].values():
            a,b = [case["players"][arm] for arm in ARMS]
            self.assertEqual(a["horizons"],b["horizons"][:a["depth"]])
            self.assertLessEqual(b["work"],read(SAMPLE)["budget"])
            self.assertLessEqual(b["depth"],MAX)

    def test_child_against_bound_in_parent_coordinates(self):
        reply = dict(depth=3,iterations=[dict(score=s) for s in (999999,20,-999997)])
        rows = [[dict(action=1,value=v,bound="exact")] for v in (0,-999998,0,999996)]
        turn = forecast(dict(depth=4,tables=rows),1,reply)
        self.assertEqual(["exact","different_frontier","exact"],[r["bound"] for r in turn])
        self.assertEqual([-999998,-20,999996],[r["value"] for r in turn])
        for relation,x in (("lower",1),("upper",-1)):
            row = dict(bound=relation,value=0)
            self.assertEqual(relation,agreement(row,x))
            with self.assertRaises(ValueError): agreement(row,-x)
        with self.assertRaises(ValueError): agreement(dict(bound="equal",value=0),0)


    def test_fresh_replies_and_fixed_wraith_distance(self):
        from check_dupre_survival import ARCHIVE as LAST
        from review_dupre_extended_depth import ARCHIVE, PLAN as GOALS
        r = read(ARCHIVE)
        s = read(LAST)
        self.assertEqual([digest(SCREEN)]*2,[r["screen"],s["screen"]])
        self.assertEqual(digest(GOALS),r["study"])
        self.assertEqual(digest(Path("tools/review_dupre_extended_depth.py")),r["review"])
        self.assertEqual(digest(Path("tools/check_dupre_survival.py")),s["script"])
        self.assertEqual(r["finder"],s["engine"])
        self.assertEqual([104,739],[r["replay"][k] for k in ("lines","commands")])
        self.assertEqual(16,len(r["attempts"]))
        self.assertEqual(4,len(s["proofs"]))
        games = changes(read(SCREEN))
        self.assertEqual(games.keys(),r["tests"].keys())
        for k,options in games.items():
            self.assertEqual(set(ARMS),set(options))
            for arm,v in options.items():
                entry = r["tests"][k][arm]
                self.assertEqual(v["board"],entry["board"])
                self.assertNotEqual(v["actor"],entry["reply"]["actor"])
                self.assertEqual(13,entry["reply"]["depth"])
                self.assertEqual(list(range(2,15)),[t["depth"] for t in entry["common"]])
                values = {p["depth"]:p["value"] for p in entry["common"]}
                if k.startswith("passers"):
                    self.assertEqual([0]*4,[values[i] for i in range(11,15)])
                    if arm=="extended": self.assertEqual([80,0],[values[9],values[10]])
                    continue
                key = k+"/"+arm
                self.assertEqual(-999986,values[14])
                win,short,long = r["attempts"][key+"/win/14"],r["attempts"][key+"/survive/12"],s["proofs"][key]
                for proof,depth,status in [(short,11,"live"),(long,12,"live"),(win,13,entry["reply"]["actor"])]:
                    self.assertEqual("verified",proof["status"])
                    info = proof["summary"]
                    self.assertEqual(depth,info["latest"])
                    self.assertGreater(info["leaves"],0)
                    self.assertEqual({status:info["leaves"]},info["results"])


if __name__=="__main__":
    unittest.main()
