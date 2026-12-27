"""The complete-game panel and the earlier opening diagnostics remain reproducible."""
from pathlib import Path
import unittest

from check_dupre_development_cases import ARCHIVE as SCREEN, PLAN as QUESTIONS
from check_dupre_pairs import comparable, placement, repetition
from check_dupre_recovery import PLAN as RECOVERY, STUDY, summarize
from dupre_supplement import digest, read
from play_dupre_pairs import PLAN, schedule


class Shortcuts(unittest.TestCase):
    def test_prior_questions(self):
        r = read(SCREEN)
        self.assertEqual(digest(QUESTIONS),r["study"])
        self.assertEqual(digest(Path("tools/check_dupre_development_cases.py")),r["script"])
        self.assertEqual([692,608,194],[r["stats"][k]["prior"]["n"] for k in ("distinct","sequence","game")])
        self.assertEqual(97,len(r["changed"]))
        self.assertEqual(11,len(r["depths"]))
        self.assertEqual([4504,18776],[r["replay"][k] for k in ("lines","commands")])
        for label,work,qty,smaller,larger in (("rook",560032827,23,1,5),("bishop",551096093,91,2,5)):
            totals = r["stats"]["distinct"][label]
            self.assertEqual([work,qty,smaller,larger],[totals[k] for k in ("work","changed","shorter","longer")])
            games = [v["players"] for v in r["changed"].values() if label in v["players"]]
            self.assertEqual(qty,len(games))
            for choices in games:
                old,new = choices["prior"],choices[label]
                self.assertNotEqual(old["move"],new["move"])
                self.assertEqual(1,new["risks"]["safe"])
                self.assertEqual(old["risks"]["hp"],new["risks"]["hp"])
                self.assertFalse(old["checked"] or new["checked"])

    def test_counterfactual(self):
        s = read(STUDY)
        self.assertEqual(digest(RECOVERY),s["protocol"])
        self.assertEqual(digest(Path("tools/check_dupre_recovery.py")),s["script"])
        self.assertEqual((118,111),(len(s["cases"]),len(s["changed"])))
        for phase,count,retained in (("direct",62,21),("recovery",74,25)):
            row = summarize(s["cases"],phase=="recovery")
            self.assertEqual(s["summary"][phase],row)
            self.assertEqual([count,retained],[row["n"],row["keep"]])
        for k,row in s["cases"].items():
            old,new = [row["players"][p] for p in ("prior","book")]
            self.assertEqual(k in s["changed"],old["board"]!=new["board"])
            self.assertEqual((0,1,0),(new["depth"],new["risks"]["safe"],new["risks"]["hp"]-old["risks"]["hp"]))
            self.assertEqual(row["strict"],row["gaps"][1]==0 and row["at_six"]==0)
            self.assertGreaterEqual(min(row["at_six"],row["at_seven"]),0)

    def test_quarterly_is_one_board(self):
        cases = [v for v in read(STUDY)["cases"].values() if v["at_seven"]>10]
        self.assertEqual(2,len(cases))
        self.assertEqual(1,len({r["players"]["book"]["board"] for r in cases}))
        for r in cases:
            self.assertEqual([5,10,30,False],[r[k] for k in ("checked","at_six","at_seven","strict")])
            self.assertEqual(["f6e4","c7c5"],[r["players"][k]["move"] for k in ("prior","book")])


class Opponents(unittest.TestCase):
    def test_reversed(self):
        spec = read(PLAN)
        games = list(schedule(spec))
        self.assertEqual(24,len(games))
        self.assertEqual(len(games),len({g[0] for g in games}))
        self.assertEqual(16,sum(a==b for _,a,b,_ in games))
        for i in range(0,len(games),2):
            a,b = games[i:i+2]
            self.assertEqual(a[1:3],b[1:3])
            self.assertNotEqual(a[-1],b[-1])
            self.assertEqual("white" if i%4==0 else "black",a[-1])

    def test_exact_recurrence(self):
        self.assertIsNone(repetition("abcabc"))
        self.assertIsNone(repetition("abacaba"))
        self.assertEqual(dict(start=2,period=3,size=6,copies=2,through=7,at_end=False),repetition("ZabcabcaQ"))
        self.assertEqual(dict(start=1,period=2,size=7,copies=3,through=7,at_end=True),repetition("abababab"))

    def test_timed_effects_and_rights(self):
        def board(n,due,**extra):
            entity = dict(custom=dict(next_move_turn=due))
            return dict(current_turn="white",pieces=[],global_turn_number=n,autonomous_entities=[entity],**extra)
        a,b = board(5,6),board(10,11)
        self.assertEqual(comparable(a),comparable(b))
        self.assertNotIn("last_move",a)
        self.assertEqual(6,a["autonomous_entities"][0]["custom"]["next_move_turn"])
        for c in (board(10,12),board(10,11,last_move="e2e4"),board(10,11,cooldown=1)):
            self.assertEqual(placement(b),placement(c))
            self.assertNotEqual(comparable(b),comparable(c))
        self.assertNotEqual(placement(a),placement(dict(a,current_turn="black")))


if __name__=="__main__":
    unittest.main()
