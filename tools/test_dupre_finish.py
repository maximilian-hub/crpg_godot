"""Check proof invariants in addition to replaying saved timing comparisons."""
from copy import deepcopy
from pathlib import Path
import unittest

from check_dupre_finish import sources
from dupre_finish import ARCHIVE, PUBLIC, controls, evaluate
from dupre_supplement import digest, read


class Forced(unittest.TestCase):
    def test_proved(self):
        q = read(ARCHIVE)
        self.assertEqual(sources(),q["sources"])
        self.assertEqual(16,len(controls()))
        proof = q["proofs"]
        self.assertEqual(11,len(proof))
        self.assertEqual((111,231),(sum(v["replies"] for v in proof.values()),sum(v["steps"] for v in proof.values())))
        self.assertEqual((6236,47,23,6283),tuple(proof[PUBLIC][k] for k in ("search","steps","replies","work")))
        self.assertEqual(10,q["diagnostics"])
        for side in ("white","black"):
            self.assertEqual(1,proof["later."+side]["terminal"])
            self.assertEqual(31,proof["duplicate."+side]["replies"])
            self.assertNotIn("retained."+side,proof)
            for key in ("knight","promote","grant"): self.assertIn(key+"."+side,q["adversaries"])
        self.assertEqual(58,q["replay"]["lines"])
        self.assertEqual(123,q["replay"]["actions"])

    def test_clock_and_cancellation(self):
        tests = read(ARCHIVE)["interruptions"]
        self.assertIn("-fsanitize=address,undefined",tests["flags"])
        self.assertEqual(dict(positions=11,adversarial=149,false_lines=6,clock=495,cancel=506,work=231),tests["counts"])

    def test_regression(self):
        q = read(ARCHIVE)["baseline"]
        self.assertEqual(193,q["five"]["count"])
        self.assertEqual({"later."+s:dict(before=160,after=70) for s in ("white","black")},q["five"]["changed"])
        for k in ("maximum","balanced","quick"):
            self.assertEqual(51,q[k]["count"])
            self.assertEqual(q[k]["before"],q[k]["after"])
            self.assertFalse(q[k]["changed"])

    def fixture(self):
        proof = dict(status="completed",stop="",verification="reply_win",depth=3,value=999997.0,line=[1,2,3],
                     resolutions=104,iterations=[dict(resolutions=100,line=[1,2,3])],vetoes=[],replay_work=4,
                     root_rows=[dict(action=1,bound="exact",value=999997.0)],verified_replies=2,
                     proof=[dict(reply=2,finish=3),dict(reply=4,finish=None)])
        judge = dict(first=1,status="normal",actor="white",replies=[
            dict(reply=2,result="normal",wins=[3,6]),dict(reply=4,result="white",wins=[])])
        return proof,judge

    def test_do_not_trust_score_or_one_line(self):
        p,j = self.fixture()
        self.assertEqual(4,evaluate(p,j))
        for damage in (dict(depth=2),dict(stop="work"),dict(value=999998.0),dict(vetoes=[dict(root=1)]),
                       dict(pair={"depth":4}),dict(resolutions=103),dict(replay_work=3),dict(verified_replies=1),
                       dict(proof=p["proof"][:1]),dict(proof=p["proof"][::-1]),
                       dict(root_rows=[dict(p["root_rows"][0],bound="lower")])):
            with self.assertRaises(ValueError): evaluate(dict(p,**damage),j)
        for reply in (3,6,None):
            for status in ("pending","retained","draw","black"):
                broken = deepcopy(j)
                broken["replies"][1]["result"] = status
                broken["replies"][1]["wins"] = [reply]
                with self.assertRaises(ValueError): evaluate(p,broken)
        p["proof"][0]["finish"] = 6  # a different winning move from the one published
        with self.assertRaises(ValueError): evaluate(p,j)

    def test_repeat_replies_count(self):
        p,j = self.fixture()
        p["proof"].append(p["proof"][0])
        j["replies"].append(j["replies"][0])
        p.update(resolutions=106,replay_work=6,verified_replies=3)
        self.assertEqual(6,evaluate(p,j))
        p["proof"].pop()
        with self.assertRaises(ValueError): evaluate(p,j)


class Clock(unittest.TestCase):
    def test_all_rotations(self):
        from time_dupre_finish import ARCHIVE as CLOCK, report
        r = read(CLOCK)
        for k,v in r["sources"].items(): self.assertEqual(v,digest(Path(k[6:])))
        self.assertEqual(r["summary"],report(r["batches"]))
        self.assertEqual(126,sum(len(b["rows"]) for b in r["batches"].values()))
        self.assertEqual([29,85,3,29,59],[r["replay"][k] for k in
                         ("lines","actions","certificates","verified_replies","proof_work")])
        for profile in ("maximum","balanced","quick"):
            a,b = [r["summary"][arm][profile][PUBLIC] for arm in ("before","after")]
            self.assertEqual(["f7d6"]*3,b["moves"])
            self.assertEqual(a["moves"],b["moves"])
            self.assertEqual([23]*3,b["proof"])
            self.assertEqual(6283,b["work"])
            self.assertLess(b["median_us"],a["median_us"])
            self.assertEqual(r["builds"]["before"][profile]["ticket"],r["builds"]["after"][profile]["ticket"])

if __name__=="__main__": unittest.main()
