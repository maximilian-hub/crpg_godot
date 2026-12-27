"""Protect the scope of the Charge, Rage, and controller evidence."""
from collections import Counter
from pathlib import Path
import unittest

from check_dupre_minotaur import ARCHIVE, PROOF, ROOT, sources
from dupre_engine_baseline import LOCK
from dupre_minotaur import controls, generated, pairs
from dupre_supplement import digest, read, sha
from time_dupre_minotaur import ARCHIVE as PLAY


class Charge(unittest.TestCase):
    def test_king_coverage(self):
        names = list(pairs())
        self.assertEqual(15,len(set(names)))
        self.assertEqual(set(names),{(b,a) for a,b in names})
        self.assertEqual(72,len(controls()))
        self.assertEqual(60,len(generated()))
        data = read(ARCHIVE)
        self.assertEqual(sources(),data["sources"])
        self.assertEqual(74,len(data["cases"]))
        for color in ("white","black"):
            self.assertTrue(data["cases"]["pass_end."+color]["passes"])
            self.assertTrue(data["cases"]["chain."+color]["automatic"])
            self.assertTrue(data["cases"]["duel."+color]["losses"])

    def test_reference_results(self):
        data = read(ARCHIVE)
        for version in ("optimized","sanitized"):
            r = data[version]["report"]
            self.assertEqual(data["optimized"]["report"],r)
            self.assertEqual([149,3748,4545,28905,493],[r[k] for k in
                             ("boards","actions","transitions","events","rejected")])
            self.assertEqual(dict(split=143,raise_dead=38,promotion=6,movement_type_grant=8),r["prompts"])
            self.assertEqual(data["optimized"]["rollback"],data[version]["rollback"])
            self.assertEqual(12,data[version]["rollback"]["cases"])
        self.assertIn("-fsanitize=address,undefined",data["sanitized"]["flags"])
        for name,expected in (("roots",[149,3748,43,72]),("children",[4174,129325,3070,1200])):
            s = data["leaves"][name]
            self.assertEqual(expected,[s[k] for k in ("boards","actions","pending","wins")])
            self.assertEqual(s["wins"],s["found"])
            self.assertEqual(s["winning_boards"],s["witnesses"])

    def test_challenge_is_forced_after_the_only_delay(self):
        data = read(PROOF)
        r = read(ARCHIVE)["proof"]
        self.assertEqual(sha(data),r["transcript"])
        self.assertEqual([22,1445,2099,11552],[r[k] for k in ("actions","replies","outcomes","steps")])
        self.assertEqual([22,1445,2099,11552],[len(data["roots"]),sum(x["primaries"] for x in data["roots"]),
                         sum(x["answers"] for x in data["roots"]),data["steps"]])
        lone, = [t for t in data["roots"] if not t["immediate"]]
        self.assertEqual(("@h8b8",66,96),(lone["first"],lone["primaries"],lone["answers"]))
        self.assertEqual({"f7d6","f7d8"},{r["move"] for r in lone["forced"]})
        for row in lone["forced"]:
            self.assertEqual(23,len({r["move"] for r in row["replies"]}))
            self.assertTrue(all(r["answer"]["move"] for r in row["replies"]))

    def test_search_profiles(self):
        r = read(ROOT/"search.json")
        self.assertEqual(read(ARCHIVE)["source"],r["source"])
        self.assertEqual(digest(LOCK),r["parent"])
        self.assertEqual(digest(Path("tools/check_dupre_engine_search.py")),r["script"])
        self.assertEqual(186,r["five"]["unchanged"])
        for key,depth in (("maximum",7),("balanced",6),("quick",5),("five",5)):
            v = r["five"] if key=="five" else r["profiles"][key]
            self.assertEqual(["debate33","giant22","queen20"],v["refused"])
            if key!="five": self.assertEqual(44,v["unchanged"])
            charge = v["added"]["charge48"]
            self.assertEqual((depth,-999996),(charge["depth"],charge["value"]))
            self.assertEqual(["@h8b8","f7d6"],charge["line"][:2])
            win = v["added"]["win44"]
            self.assertEqual((1,["e8e1"],"won"),(win["depth"],win["line"],win["verify"]))

    def test_handoff(self):
        r = read(PLAY)
        self.assertEqual(digest(ARCHIVE),r["rules"])
        for k,v in r["sources"].items(): self.assertEqual(digest(Path(k[6:])),v)
        self.assertEqual([259,958],[r["replay"][k] for k in ("lines","actions")])
        rows = [x for b in r["batches"].values() for x in b["rows"]]
        self.assertEqual(117,len(rows))
        for row in rows:
            self.assertEqual(("worker",1,""),(row["player"],row["calls"],row["reason"]))
            self.assertLessEqual(row["commit_us"],7_000_000)
        games = r["batches"]["openings/balanced"]["rows"]
        self.assertEqual(Counter({6:4,7:26}),Counter(x["depth"] for x in games))
        for key,move in (("charge48","@h8b8"),("charge48/reply","f7d6"),("win44","e8e1")):
            self.assertEqual([move]*9,[x["move"] for x in rows if x["id"]==key])
        for k,b in r["batches"].items():
            if not k.startswith("challenges/"): continue
            samples = {x["id"]:x for x in b["rows"]}
            for color in ("white","black"):
                for label in ("lethal","chain","contact_win"):
                    win = samples[label+"."+color]
                    self.assertEqual((color,"won"),(win["winner"],win["verification"]))
                for label in ("trap","contact_loss"):
                    self.assertFalse(samples[label+"."+color]["move"].startswith("@"))
            self.assertEqual(["white"]*6,[x["winner"] for n,x in samples.items() if n.startswith("dodge.")])


if __name__=="__main__": unittest.main()
