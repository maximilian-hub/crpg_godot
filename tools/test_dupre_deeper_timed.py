"""The seven-second comparison counts delivered choices and completed work separately."""
from collections import Counter
from pathlib import Path
import unittest

from check_dupre_deeper_play import EVIDENCE
from dupre_deeper_timed import (ARCHIVE, BATCHES, BOUNDARY, CAPS, PACKED, PROOF, REFERENCE,
                                 STRESS, TRAPS, UNSUPPORTED, schedule)
from dupre_supplement import digest, read, sha
from run_dupre_deeper_timed import MIDDLE, sources, stats, summarize


class DepthTrials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.play = read(EVIDENCE)

    def test_controls(self):
        self.assertEqual(sources(),self.data["sources"])
        self.assertEqual({k:digest(Path(k)) for k in self.play["sources"]},self.play["sources"])
        self.assertEqual(sha(self.data["originals"]),self.play["original"])
        builds = self.data["builds"]
        for key in ("source","worker","library"):
            self.assertEqual(read(REFERENCE)["candidate"][key],builds["5"][key])
        self.assertEqual(read(PROOF)["equivalent"]["source"],builds["7"]["source"])
        self.assertEqual(builds["6"]["library"],builds["7"]["library"])
        self.assertEqual(3,len(set(group["ticket"] for group in builds.values())))
        self.assertEqual(list(UNSUPPORTED),self.data["missing"])
        self.assertEqual(list(MIDDLE),self.data["middle"])
        self.assertEqual({"giant22","debate33"},set(MIDDLE)-set(PACKED))
        self.assertEqual([5,6,7,6,7,5,7,5,6],[d for _,d in schedule()])

    def test_board_coverage(self):
        self.assertEqual(summarize(self.data),self.data["stats"])
        self.assertEqual([b+"/"+str(d) for b,d in schedule()],list(self.data["batches"]))
        for name,batch in self.data["batches"].items():
            rows = batch["rows"]
            self.assertEqual(59,len(rows))
            self.assertEqual(set(PACKED+TRAPS+STRESS+BOUNDARY),{r["case"] for r in rows})
            self.assertEqual(34,sum(r["index"]==0 for r in rows))
            for row in rows:
                self.assertEqual(row["depth"],len(row["iterations"]))
                self.assertLessEqual(row["depth"],int(name[-1]))
                self.assertTrue(0<=row["ticket_us"]<=row["submit_us"]<=row["think_us"]<=row["commit_us"])
                if row["partial"]:
                    self.assertIsNone(row["value"])
                    self.assertEqual(row["depth"]+1,row["partial"]["depth"])
                if row["case"] in BOUNDARY:
                    self.assertEqual(("emergency","unsupported"),(row["player"],row["reason"]))
                if row["case"] in STRESS:
                    self.assertEqual((4,"retained_win"),(row["depth"],row["verification"]))
                if row["case"]=="race":
                    self.assertEqual((1,"won",row["actor"]),(row["depth"],row["verification"],row["winner"]))

    def test_credited_depth(self):
        expected = {"5":(63,0,0),"6":(63,60,0),"7":(62,60,33)}
        for d,group in self.data["stats"].items():
            p = group["packed"]
            self.assertEqual(expected[d],tuple(p["completed"][str(i)] for i in CAPS))
            self.assertEqual((66,18,0),(p["n"],p["middle"],p["partial"]))
            self.assertEqual(0,len(group["majority"]["7"]))
            self.assertEqual(6,len(group["majority"]["5"]))
            self.assertEqual(0 if d=="5" else 6,len(group["majority"]["6"]))
            self.assertEqual((1,1) if d=="7" else (0,0),(p["emergency"],p["late"]))
            self.assertEqual(2 if d=="7" else 0,group["all"]["late"])
        self.assertEqual(70_627_714,self.data["stats"]["7"]["packed"]["unfinished"])
        # A late decision and the previous depth of a partial comparison count
        # separately. A high attempted depth alone is never credited.
        pair = next(r for r in self.data["batches"]["reverse/7"]["rows"] if r["partial"])
        self.assertEqual([6,7,"g4e6","d7a7"],[pair[k] for k in ("depth","attempted","last","move")])
        self.assertEqual({"5":1,"6":1,"7":0},stats([pair])["completed"])
        self.assertEqual({"5":0,"6":0,"7":0},stats([dict(pair,commit_us=7000001)])["completed"])

    def test_safety_and_conditional_estimates(self):
        self.assertEqual(205,self.data["requests"])
        self.assertEqual([355,1296],[self.data["replay"][k] for k in ("lines","actions")])
        outcomes = list(self.data["immediate"].values())
        self.assertEqual(dict(holds=27,retained=6,terminal=1),Counter(r["status"] for r in outcomes))
        self.assertEqual([1251,1320,0],[sum(r[k] for r in outcomes) for k in ("legal","outcomes","losses")])
        queen, = self.data["queen"].values()
        self.assertEqual([58,67,0,["g4e6"]],[queen[k] for k in ("legal","outcomes","losses","captures")])
        diag = read(ARCHIVE.parent/"partial.json")
        later, = diag["answers"].values()
        self.assertEqual([3,7,7],[len(later["cases"]),later["depth"],len(later["line"])])
        self.assertEqual(["d7a7","g4e6"],[later["line"][0],later["line"][-1]])
        for batch in BATCHES:
            pair, = [r["partial"] for r in self.data["batches"][batch+"/7"]["rows"] if r["partial"]]
            self.assertEqual(220,pair["alternative"]["value"])
            self.assertEqual(210,pair["prior"]["value"])
            self.assertEqual(later["value"],pair["alternative"]["value"])

    def test_pursuit_decisions(self):
        proof = read(PROOF)["long"]["follow"]
        for name,batch in self.data["batches"].items():
            for k in TRAPS:
                group = [r for r in batch["rows"] if r["case"]==k]
                moves = [move for r in group for move in (r["move"],r.get("shuffle")) if move]
                case = proof[k+"/"+name[-1]]
                self.assertEqual(case["moves"],moves)
                self.assertEqual(case["winner"],group[-1]["result"])
                self.assertTrue(all(r["commit_us"]<=7000000 and r["player"]=="worker" for r in group))

    def test_response_and_fresh_decisions(self):
        self.assertEqual((9,28),(len(self.play["m4"]),len(self.play["actual"])))
        for name,review in self.play["m4"].items():
            self.assertTrue(all(row["objective"] for row in review.values()))
            self.assertEqual([],review["cannon34"]["friendly_special"])
            for k,answer in (("cannon158","a6c8"),("promotion","c7c8=queen")):
                self.assertFalse(review[k]["predicted"])
                r, = self.play["actual"]["test-"+name+"/"+k]
                self.assertEqual(answer,r["move"])
        self.assertEqual(38,sum(len(game) for game in self.play["actual"].values()))
        for game in self.play["actual"].values():
            self.assertTrue(all(r["player"]=="worker" and r["commit_us"]<=7000000 for r in game))
        counts = self.play["immediate"].values()
        self.assertEqual([1028,0],[sum(r[k] for r in counts) for k in ("outcomes","losses")])
        self.assertEqual([137,504],[self.play["forecasts"][k] for k in ("lines","actions")])

    def test_completed_resistance(self):
        verified = self.play["resistance"]
        self.assertEqual([30,150],[verified["forecasts"][k] for k in ("lines","actions")])
        for k,pair in (("slime27",(-260,-250)),("bones24",(-60,-60)),("italian",(-10,-10)),
                       ("gambit",(-10,0)),("mortar119",(-140,-80))):
            variants = [verified["children"][k+"."+str(i)] for i in (0,1)]
            self.assertEqual(9,sum(len(v["from_caps"]) for v in variants))
            self.assertEqual(pair,tuple(v["table"]["6"]["value"] for v in variants))
            self.assertNotEqual(variants[0]["settled"],variants[1]["settled"])


if __name__=="__main__":
    unittest.main()
