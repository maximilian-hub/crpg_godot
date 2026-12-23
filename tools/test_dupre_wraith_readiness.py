"""Frozen headless sandbox trial. No installed preview or local games required."""
from collections import Counter
from copy import deepcopy
import unittest

from dupre_supplement import read
from run_dupre_wraith_readiness import (ARCHIVE, COVERAGE, PACKED, RELEASE, SIGNED, WINS,
                                       check_repeat, openings, sources)


class PreviewReadiness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.games = cls.data["decisions"]
        cls.controls = cls.games["seven/controls"]

    def test_builds_and_reproducibility(self):
        self.assertEqual(sources(),self.data["sources"])
        self.assertEqual(RELEASE,self.data["builds"]["six"])
        self.assertEqual(read(WINS)["candidate"]["library"],self.data["libraries"]["seven"])
        self.assertEqual(read(SIGNED)["signed"],self.data["libraries"]["six"])
        repeat = deepcopy(self.data)
        packed = repeat["decisions"]["seven/packed"]
        packed["wraith43"][0]["commit_us"] += 17
        packed["giant22"][0]["move"] = "clock-dependent"
        check_repeat(self.data,repeat)
        packed["wraith43"][0]["move"] = "changed"
        with self.assertRaises(ValueError): check_repeat(self.data,repeat)

    def test_commits_and_independent_checks(self):
        self.assertEqual(74,self.data["standalone"]["requests"])
        self.assertEqual((282,792),tuple(self.data["forecasts"][k] for k in ("lines","actions")))
        self.assertEqual(114,sum(len(g) for b in self.games.values() for g in b.values()))
        self.assertEqual(38,sum(len(r["choices"]) for b in self.games.values() for g in b.values() for r in g))
        for group in self.games.values():
            for rows in group.values():
                for first,last in zip(rows,rows[1:]):
                    self.assertEqual(first["settled"],last["source"])
                for row in rows:
                    self.assertEqual({"regular":"dupre","worker":"dupre_experimental",
                                      "emergency":"emergency"}[row["player"]],row["brain"])
                    self.assertGreater(row["commit_us"],0)
                    if row["player"]=="worker":
                        self.assertEqual(1,row["calls"])
                        self.assertLessEqual(row["commit_us"],7000000)

    def test_coverage_and_regular_fallback(self):
        panel = set(read(COVERAGE)["inventory"])
        result = self.data["packed"]
        self.assertEqual(27,len(panel))
        self.assertEqual(8,len(result["middlegames"]))
        self.assertEqual(set(PACKED),set(result["safe"]))
        self.assertEqual(set(PACKED),set(result["seven"]["accepted"])-set(result["six"]["accepted"]))
        missing = ["charge48","debate33","giant22","queen20","win44"]
        self.assertEqual({"0":missing,"840":missing},self.data["refusal"]["roots"])
        self.assertEqual(missing,result["seven"]["regular"])
        for arm,total,middle in (("six",19,5),("seven",22,6)):
            games = self.games[arm+"/packed"]
            self.assertEqual(panel,set(games))
            accepted = {k for k,(r,) in games.items() if r["player"]=="worker"}
            self.assertEqual(total,len(accepted))
            self.assertEqual(accepted,set(result[arm]["accepted"]))
            self.assertEqual(middle,len(accepted.intersection(result["middlegames"])))
            for k,(r,) in games.items():
                if k in accepted:
                    self.assertEqual(("",-1,1 if k=="race" else 5),(r["fallback"],r["limit"],r["depth"]))
                else:
                    self.assertEqual(("regular","unsupported king",4096,0),
                                     (r["player"],r["fallback"],r["limit"],r["calls"]))

    def test_prior_moves_and_prompt_answers(self):
        for k in self.data["packed"]["six"]["accepted"]:
            old,new = (self.games[a+"/packed"][k][0] for a in ("six","seven"))
            for key in ("source","move","choices","score","depth","settled"):
                self.assertEqual(old[key],new[key],k+" "+key)
            self.assertEqual(3 if k in ("grant_white","grant_black") else 0,new["work"]-old["work"])

    def test_both_sides_of_every_new_opening(self):
        starts = self.games["seven/openings"]
        self.assertEqual(set(openings()),set(starts))
        self.assertEqual(13,len(starts))
        for rows in starts.values():
            self.assertEqual(["white","black"],[r["actor"] for r in rows])
            for r in rows:
                self.assertEqual(("worker","",5,-1),(r["player"],r["fallback"],r["depth"],r["limit"]))
        self.assertEqual({"b2b3":12,"a2a3":1},Counter(a["move"] for a,b in starts.values()))
        self.assertEqual({"b8c6":13},Counter(b["move"] for a,b in starts.values()))

    def test_mixed_reactions_and_mortar_order(self):
        previous = self.games["six/controls"]
        self.assertEqual(4,len(previous))
        for k,(r,) in previous.items():
            self.assertEqual(("emergency","unsupported"),(r["player"],r["fallback"]))
            new, = self.controls[k]
            self.assertEqual(("worker","",5),(new["player"],new["fallback"],new["depth"]))
        a,b = (self.controls["impact."+name][0] for name in ("insertion","sorted"))
        self.assertNotEqual(a["source"],b["source"])
        self.assertNotEqual(a["settled"],b["settled"])
        for r,score,option in ((a,0,[5,4]),(b,-10,[4,5])):
            self.assertEqual(score,r["score"])
            self.assertEqual([("white","split")]*2+[("black","raise_dead")]*2,
                             [(c["owner"],c["kind"]) for c in r["choices"]])
            self.assertEqual(option,r["choices"][-1]["option"])

    def test_promoted_target_and_verified_followups(self):
        for side,other in (("white","black"),("black","white")):
            original,promoted = self.data["targets"][side]
            self.assertNotEqual(original,promoted)
            start,end = self.controls["chase."+side]
            self.assertEqual("knight",start["choices"][0]["option"])
            self.assertEqual(side,end["winner"])
            rows = self.controls["pass_raise."+side]
            self.assertEqual([other]*5,[r["actor"] for r in rows])
            self.assertEqual([4,3,3,2,1],[r["depth"] for r in rows])
            self.assertEqual(["retained_win"]*4+["won"],[r["verification"] for r in rows])
            self.assertEqual([""]*4+[other],[r["winner"] for r in rows])
            recovery, = self.controls["recover."+side]
            self.assertEqual((5,"none",""),(recovery["depth"],recovery["verification"],recovery["winner"]))

    def test_descendant_refusal(self):
        for side,other in (("white","black"),("black","white")):
            k = "boundary."+side
            row, = self.controls[k]
            self.assertEqual(("emergency","unsupported",1),(row["player"],row["fallback"],row["calls"]))
            proof = self.data["refusal"]["descendants"][k]
            self.assertEqual((other,"split"),(proof["owner"],proof["prompt"]))
            self.assertLess(proof["events"].index("turn_passed"),proof["events"].index("arc_mortar_impact"))
            self.assertEqual(["unverified_fallback"]+["last_completed"]*2+["unsupported"]*3,proof["statuses"])

    def test_timeout_is_distinct_from_zero_work(self):
        for side in ("white","black"):
            a,b,zero,win = [self.controls[k+"."+side][0] for k in ("expire","late","zero","bounded")]
            for r,calls in ((a,0),(b,1)):
                self.assertEqual(("emergency","deadline",calls,a["settled"]),
                                 (r["player"],r["fallback"],r["calls"],r["settled"]))
            self.assertEqual(("worker","unverified_fallback",0,0),
                             (zero["player"],zero["fallback"],zero["depth"],zero["limit"]))
            self.assertEqual(("worker","won",840,6,side),
                             (win["player"],win["verification"],win["limit"],win["work"],win["winner"]))
            self.assertEqual("black",a["winner"])
            self.assertEqual(win["settled"],zero["settled"])

    def test_queen_trade_is_only_graded_for_safety(self):
        evidence = self.data["queen"]["wraith42"]
        self.assertEqual((58,67,0,["g4e6"]),tuple(evidence[k] for k in ("legal","outcomes","losses","captures")))

    def test_reset_during_blink_and_fade(self):
        self.assertEqual(['AFTER RESET 0 false 0 ["result", "finished"]',
                          'AFTER RESET 0 false 0 ["beat", "result", "finished"]'],self.data["reset"])


if __name__=="__main__":
    unittest.main()
