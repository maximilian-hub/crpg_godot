"""Replay the quiet-opening decisions and test the independent comparison rules."""
from copy import deepcopy
from pathlib import Path
import unittest

from build_dupre_development import ARMS, PLAN, ROOT
from check_dupre_development import DIAGNOSIS, REPORT, qualifies
from dupre_repertoire import query
from dupre_supplement import digest, read
from review_dupre_development import evaluate, one_earlier, outcome


class OpeningOrder(unittest.TestCase):
    def test_unmodified_controls(self):
        a = read(DIAGNOSIS)
        first = read(REPORT)
        self.assertEqual(digest(REPORT),a["input"])
        self.assertEqual(first["player"],a["builds"]["parent"])
        self.assertEqual(digest(PLAN),a["builds"]["plan"])
        self.assertEqual(digest(Path("tools/build_dupre_development.py")),a["builds"]["builder"])
        self.assertEqual(digest(Path("tools/check_dupre_development.py")),a["tool"])
        self.assertEqual(8,len(a["limits"]))
        self.assertEqual([66,331],[a["replay"][k] for k in ("lines","commands")])
        self.assertEqual(list(ARMS),a["follow"])
        for label in ARMS:
            self.assertEqual(digest(ROOT/(label+".patch")),a["builds"]["arms"][label]["patch"])
            results = a["results"][label]
            self.assertTrue(qualifies(results))
            for n,conditions in results.items():
                for setting,trial in conditions.items():
                    old = first["roots"][n]["play" if setting=="on" else "control"]
                    self.assertEqual(old["work"]+trial["change"],trial["work"])
                    self.assertEqual(old["line"][0],trial["former"])
                    self.assertEqual(old["value"],trial["value"])
                    self.assertEqual(7,len(trial["path"]))
                    for move,score in zip(trial["path"],first["roots"][n]["scores"]):
                        self.assertIn(move,score["leaders"])
                    outcome_key = n+"/"+trial["line"][0]
                    self.assertEqual(first["games"][outcome_key]["black"],trial["renewed"])
                    self.assertEqual(trial["prior"],trial["renewed"])

    def test_block_a_worse_or_unchanged_loop(self):
        d = read(DIAGNOSIS)["results"]["rook"]
        worse = deepcopy(d)
        worse["12"]["on"]["renewed"] -= 10
        self.assertFalse(qualifies(worse))
        for n in ("12","14"):
            d[n]["on"]["line"][0] = d[n]["on"]["former"]
        self.assertFalse(qualifies(d))


class Challenge(unittest.TestCase):
    def test_terminal_distance(self):
        self.assertEqual([-999998,999998,0,-50,10],[one_earlier(n) for n in (-999999,999999,0,-50,10)])
        p = dict(battle=dict(over=True,result="black"))
        self.assertEqual(1_000_000,outcome(p,"black"))
        self.assertEqual([-1_000_000]*4,evaluate("white",p,{},None,None))
        p["battle"]["result"] = "draw"
        self.assertEqual(0,outcome(p,"white"))

    def test_reply_can_retain_actor(self):
        p = dict(current_turn="black",battle=dict(over=False))
        a = dict(current_turn="white",battle=dict(over=False))
        b = dict(current_turn="black",battle=dict(over=False),passes=1)
        choices = {"5":dict(value=10,reply="r"),"6":dict(value=0,reply="s"),"7":dict(value=20,reply="s")}
        fresh = {}
        # A five-ply defense searches differently from the longer line and
        # becomes the strongest reply once the other player is thinking.
        for board,v,w in ((a,-10,-30),(b,20,10)):
            fresh[query(board,6)["id"]] = dict(value=v)
            fresh[query(board,7)["id"]] = dict(value=w)
        self.assertEqual([-10,0,-20,-30],evaluate("white",p,choices,dict(r=a,s=b),fresh))
        self.assertEqual([10,0,20,30],evaluate("black",p,choices,dict(r=a,s=b),fresh))
        fresh[query(b,6)["id"]]["value"] -= 10
        with self.assertRaises(ValueError): evaluate("white",p,choices,dict(r=a,s=b),fresh)


    def test_all_changed_choices_get_a_response(self):
        from check_dupre_development_cases import ARCHIVE as SCREEN, CHECKER, PLAN as STUDY
        from review_dupre_development import ARCHIVE, PLAN as PROTOCOL, count
        s = read(SCREEN)
        r = read(ARCHIVE)
        self.assertEqual([digest(x) for x in [STUDY,CHECKER,DIAGNOSIS,Path("tools/check_dupre_development_cases.py")]],
                         [s[k] for k in ("study","cases","diagnosis","script")])
        self.assertEqual([digest(x) for x in [SCREEN,PROTOCOL,Path("tools/review_dupre_development.py")]],
                         [r[k] for k in ("source","protocol","script")])
        self.assertEqual([692,608,194],[s["stats"][k]["prior"]["n"] for k in ("distinct","sequence","game")])
        self.assertEqual([35,16,21],[s["stats"]["distinct"][k]["pieces"]["rook"] for k in ("prior","rook","bishop")])
        self.assertEqual([97,11,196],[len(s["changed"]),len(s["depths"]),s["safety"]["tests"]])
        self.assertEqual([196,294,1176],[r[k] for k in ("positions","defenses","forecasts")])
        self.assertEqual([3430,14392],[r["replay"][k] for k in ("lines","commands")])
        self.assertEqual(s["changed"].keys(),r["comparisons"].keys())
        self.assertEqual(r["summary"],{k:count(r["comparisons"],k) for k in ARMS})
        replaced = {k:[] for k in ARMS}
        for k,case in s["changed"].items():
            opts = case["players"]
            comparison = r["comparisons"][k]
            self.assertEqual(opts.keys(),comparison.keys())
            for label,choice in opts.items():
                item = comparison[label]
                self.assertEqual(choice["move"],item["move"])
                self.assertEqual([a-b for a,b in zip(item["values"],comparison["prior"]["values"])],item["change"])
                self.assertEqual(4,len(item["change"]))
                if opts["prior"]["kind"]=="rook" and choice["kind"]!="rook":
                    replaced[label].append(item["change"][-1])
        self.assertEqual([0]*15,replaced["bishop"])
        self.assertEqual([-10]+[0]*17+[10],sorted(replaced["rook"]))
        for arm in ARMS:
            self.assertTrue(all(r["summary"][arm][k]==0 for k in ("stable_loss","threat","new_loss","worse_hp")))


    def test_resisting_recovery(self):
        from check_dupre_recovery import CHALLENGE, PLAN as PROTOCOL, STUDY, summarize
        from review_dupre_development import count
        s,r = read(STUDY),read(CHALLENGE)
        self.assertEqual([digest(Path("tools/check_dupre_recovery.py")),digest(PROTOCOL)],
                         [s["script"],s["protocol"]])
        self.assertEqual([digest(STUDY),s["player"]],[r["source"],r["player"]])
        self.assertEqual([118,111,198,283,1158],[len(s["cases"]),len(s["changed"]),r["positions"],r["defenses"],r["forecasts"]])
        self.assertEqual(s["changed"].keys(),r["comparisons"].keys())
        self.assertEqual([3360,13897],[r["replay"][k] for k in ("lines","commands")])
        self.assertEqual(r["summary"]["book"],count(r["comparisons"],"book"))
        self.assertEqual(3,r["summary"]["book"]["stable_loss"])
        seen = {True:{},False:{}}
        for k,t in s["cases"].items():
            a,b = [t["players"][lab] for lab in ("prior","book")]
            self.assertEqual(a["board"]!=b["board"],k in s["changed"])
            self.assertEqual(t["gaps"][1]==0 and t["at_six"]==0,t["strict"])
            if k in s["changed"]:
                pairs = r["comparisons"][k]
                delta = pairs["book"]["change"]
                self.assertEqual([x-y for x,y in zip(pairs["book"]["values"],pairs["prior"]["values"])],delta)
                self.assertEqual(b["move"],pairs["book"]["move"])
            else:
                delta = [0]*4
            for v in t["samples"]:
                key = (a["board"],b["board"])
                item = (delta,t["strict"])
                self.assertEqual(item,seen[v["recovery"]].setdefault(key,item))
        for recovery,label,n,after in [(True,"recovery",74,[14,47,7,2]),(False,"direct",62,[11,30,1,0])]:
            rows = seen[recovery].values()
            data = summarize(s["cases"],recovery)
            self.assertEqual(s["summary"][label],data)
            self.assertEqual(n,data["n"])
            self.assertEqual(after,[sum(x[-1]<0 for x,_ in rows),sum(x[-1]==0 for x,_ in rows),
                                    sum(x[-1]>0 for x,_ in rows),sum(max(x)<0 for x,_ in rows)])
        strict = [x[-1] for x,keep in seen[True].values() if keep]
        self.assertEqual([0]*22+[10]*3,sorted(strict))


if __name__=="__main__":
    unittest.main()
