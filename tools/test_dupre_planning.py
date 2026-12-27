"""Protect the sealed M4 transfer, full-window diagnostics and actual impacts."""
from copy import deepcopy
from pathlib import Path
import unittest

from check_dupre_planning import ARCHIVE, PANEL, ROOT, SEAL, summarize
from dupre_planning import RESPONSES, route, shot, sources
from dupre_native_coverage import notation
from dupre_supplement import digest, read
from grade_dupre_m4 import credit
from time_dupre_planning import ORIGINAL, protocol, schedule


class Planning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.games = {(int(k[0]),k[2:]):v for k,v in cls.data["games"].items()}

    def test_seals(self):
        stamp = read(ORIGINAL)
        self.assertEqual(protocol(),stamp["protocol"])
        replies = read(ROOT/RESPONSES)
        self.assertEqual(sources(),replies["sources"])
        self.assertEqual(digest(ORIGINAL),replies["original"])
        self.assertEqual(digest(ORIGINAL),self.data["initial"])
        self.assertEqual(digest(ROOT/RESPONSES),self.data["followups"])
        self.assertEqual(digest(Path("tools/check_dupre_planning.py")),self.data["grader"])
        self.assertEqual(stamp["builds"]["4"]["library"],stamp["builds"]["7"]["library"])
        self.assertNotEqual(stamp["builds"]["4"]["ticket"],stamp["builds"]["7"]["ticket"])
        for cap,batch,names in schedule():
            self.assertEqual(names,list(self.games[cap,batch]))
            self.assertEqual(set(PANEL),set(names))
        self.assertEqual(6,len(stamp["decisions"]))
        self.assertEqual(6,len(replies["responses"]))

    def test_safety_and_plans(self):
        self.assertEqual(self.data["summary"],summarize(self.games))
        for cap,summary in self.data["summary"].items():
            self.assertEqual((21,6,27),tuple(summary[k] for k in ("safety","challenges","on_time")))
            self.assertFalse(summary["passed"])
            self.assertEqual({"promotion":3,"cannon158":3,"cannon34":0},summary["adaptations"])
            self.assertFalse(any(summary["incremental"].values()))
        for (cap,_),games in self.games.items():
            d = games["cannon158"]
            self.assertEqual(([61,61,55,0],["a6c8"]),([d["defense"][key] for key in
                              ("checked","total","answers","unresolved")],d["defense"]["holding"]))
            self.assertEqual(["d3a6","b6b8","a6c8"],[d["move"],d["challenge"],d["follow"]["move"]])
            self.assertEqual(3,d["evidence_depths"][0])
            self.assertEqual(cap==7,d["predicted"])
            self.assertEqual(0 if cap==7 else 1,d["resistance"]["higher"])
            self.assertEqual(4 if cap==7 else 1,len(d["resistance"]["leaders"]))
            self.assertFalse(games["cannon34"]["forecast_ok"])
            self.assertEqual(3,games["promotion"]["evidence_depths"][0])
            self.assertEqual("c7c8=queen",games["promotion"]["follow"]["move"])
            self.assertTrue(games["wraith42"]["safe"])
            self.assertFalse(games["wraith42"]["queen_held"])
            for key in ("win44","race"):
                self.assertEqual("won",games[key]["verification"])
                self.assertEqual(games[key]["actor"],games[key]["winner"])
        checks = self.data["checks"]
        self.assertEqual((32,14),(checks["queries"],checks["shallower"]))
        self.assertEqual([47,175],[checks["replay"][k] for k in ("lines","actions")])

    def test_independent_repeat(self):
        first = ROOT/"first"
        evidence = read(first/SEAL)
        replies = read(first/RESPONSES)
        games = read(first/ARCHIVE.name)
        self.assertEqual(evidence["original_sha256"],games["initial"])
        self.assertEqual(games["initial"],replies["original"])
        self.assertEqual(digest(first/RESPONSES),games["followups"])
        self.assertEqual((34,15),(games["checks"]["queries"],games["checks"]["shallower"]))
        self.assertEqual(games["checks"]["replay"],self.data["checks"]["replay"])
        current = read(ORIGINAL)
        fresh = read(ROOT/RESPONSES)
        for field in ("release","builds","positions"): self.assertEqual(current[field],evidence[field])
        for field in ("sources","oracle"): self.assertEqual(fresh[field],replies[field])
        self.assertNotEqual(current["decisions"],evidence["decisions"])
        self.assertNotEqual(fresh["responses"],replies["responses"])
        for batch,rows in games["games"].items():
            self.assertEqual(current["decisions"][batch]["inputs"],evidence["decisions"][batch]["inputs"])
            for field in ("inputs","branches"):
                self.assertEqual(fresh["responses"][batch][field],replies["responses"][batch][field])
            for k,r in rows.items():
                new = self.data["games"][batch][k]
                for field in ("move","safe","on_time"):
                    self.assertEqual(new[field],r[field])
                for field in ("planning_credit","predicted"): self.assertEqual(new.get(field),r.get(field))
                if "follow" in r: self.assertEqual(r["follow"]["move"],new["follow"]["move"])
        self.assertEqual([{"id":"cannon34","depth":6,"status":"last_completed"}],games["summary"]["7"]["misses"])
        self.assertEqual([],self.data["summary"]["7"]["misses"])

    def test_safety_gate(self):
        games = deepcopy(self.games)
        for (cap,batch),items in games.items():
            if batch=="trial2": continue
            for k in ("cannon158","promotion"):
                items[k]["planning_credit"] = True
        self.assertTrue(all(s["passed"] for s in summarize(games).values()))
        games[7,"trial0"]["wraith42"]["safe"] = False
        games[4,"trial0"]["promotion"]["follow"]["on_time"] = False
        self.assertFalse(any(s["passed"] for s in summarize(games).values()))
        for status in ("partial_comparison","unverified_fallback","all_refuted"):
            self.assertFalse(credit(dict(status=status,depth=7,line=[1,2,3]),True,True,True,True))

    def test_rules(self):
        with self.assertRaises(ValueError): route(dict(promotion="knight"))
        self.assertIsNone(shot([{"shot_targets":[{"type":"pawn"}]}]))
        self.assertIsNone(shot([{"shot_targets":[]},{"shot_targets":[{"type":"queen"}]}]))
        self.assertEqual(2,shot([{"shot_targets":[]},{"shot_targets":[]},{"shot_targets":[{"type":"cannon_king"}]}]))


class Offense(unittest.TestCase):
    def test_complete_rankings(self):
        from review_dupre_offense import ARCHIVE as PATH, source
        r = read(PATH)
        self.assertEqual(source(),r["sources"])
        self.assertEqual([7599636,43883994],r["work"])
        self.assertTrue(all(len(t["scores"])==73 for t in r["scores"]))
        scores = r["scores"][-1]
        self.assertEqual(["d8d6","d8e7"],scores["leaders"])
        self.assertEqual(5,len(scores["shots"]))
        for k,v in r["matched"].items(): self.assertEqual(-scores["scores"][k],v["value"])
        self.assertEqual("d6f6",r["cases"]["d8d6"]["result"]["action"])
        self.assertEqual("@e7g2",r["cases"]["e8e7"]["result"]["action"])

    def test_impact(self):
        from dupre_offense_impact import ARCHIVE as IMPACT, PRESSURE, observed
        r = read(IMPACT)
        self.assertEqual(digest(PRESSURE),r["pressure"])
        self.assertEqual(digest(Path("tools/dupre_offense_impact.py")),r["source"])
        self.assertEqual(6,len(r["cases"]))
        for k,v in r["cases"].items():
            self.assertTrue(v["impact"])
            self.assertTrue(all(x["side"]=="white" and x["unit"]=="pawn" for x in v["impact"]))
            self.assertEqual(sum(x["amount"] for x in v["impact"]),
                             sum(e["amount"] for e in observed(dict(events=v["events"],position=dict(autonomous_entities=[])),
                                                              v["target"]["id"])))
        self.assertIsNone(observed(dict(events=[]),"missing"))

    def test_corner(self):
        from review_dupre_corner import ARCHIVE as CORNER, PROTOCOL, PRESSURE
        r = read(CORNER)
        self.assertEqual(digest(PRESSURE),r["pressure"])
        self.assertEqual(digest(PROTOCOL),r["protocol"])
        self.assertEqual(digest(Path("tools/review_dupre_corner.py")),r["script"])
        for k in ("corner","evacuate"):
            case = r["cases"][k]
            self.assertEqual(5,len(case["turns"]))
            self.assertEqual(["knight","pawn"],sorted(h["type"] for h in case["impact"]))
        self.assertEqual("g1f3",r["cases"]["evacuate"]["unavailable"])


    def test_rook_tie(self):
        from review_dupre_rook import ARCHIVE as ROOK, CORNER, PROTOCOL
        r = read(ROOK)
        self.assertEqual(digest(CORNER),r["corner"])
        self.assertEqual(digest(PROTOCOL),r["protocol"])
        self.assertEqual(digest(Path("tools/review_dupre_rook.py")),r["script"])
        self.assertEqual(["a8a7","a8b8"],r["scores"][-2]["leaders"])
        self.assertEqual(["@e8e3","a8a7","a8b8"],r["scores"][-1]["leaders"])
        for k,v in r["games"].items():
            self.assertEqual("white",v["actor"])
            self.assertEqual(10,len(v["moves"]))
            self.assertEqual([],v["remaining"])
            self.assertEqual(k!="@e8e3",v["moves"][-1]["rook"])
            self.assertEqual(30 if k=="@e8e3" else -10,v["next"]["value"])
            shots = [m["commit"] for m in v["moves"] if m["commit"]["impact"]]
            self.assertEqual([2 if k=="@e8e3" else 4],[len(q["damage"]) for q in shots])


if __name__=="__main__": unittest.main()
