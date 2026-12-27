"""Preserve actor ownership and early-stop evidence when combining the three experiments."""
from copy import deepcopy
from pathlib import Path
import unittest

from build_dupre_combined import ROOT, ingredients
from check_dupre_combined import ARCHIVE
from check_dupre_combined_owner import ARCHIVE as OWNER, DRIVER, MODES
from dupre_combined import attest
from dupre_supplement import digest, read
from find_dupre_grants import OPTIONS
from time_dupre_combined import ARCHIVE as CLOCK, distinct, schedule, sources


class TestProof(unittest.TestCase):
    def setUp(self):
        data = read(ARCHIVE)["strategies"]
        self.tree = next(t for t in data.values() if t["side"]+"/movement_type_grant" in t["summary"]["answers"])
        root = self.tree["summary"]["roots"][0]["action"]
        self.move = dict(root,grant=OPTIONS[self.tree["tokens"][1]-1])
        self.answer = dict(line=[self.move],strategy_size=len(self.tree["tokens"]))

    def test_attached_choice(self):
        attest(self.answer,self.tree)
        for bad in ["queen",None,*[x for x in OPTIONS if x!=self.move["grant"]]]:
            with self.assertRaises(ValueError):
                attest(dict(self.answer,line=[dict(self.move,grant=bad)]),self.tree)
        del self.move["grant"]
        with self.assertRaises(ValueError): attest(self.answer,self.tree)

    def test_wrong_command(self):
        for change in (dict(piece_id="wrong"),dict(kind=0),dict(target=[7,7]),dict(path=[[1,2]])):
            with self.assertRaises(ValueError): attest(dict(self.answer,line=[dict(self.move,**change)]),self.tree)

    def test_other_prompt(self):
        key = self.tree["side"]+"/movement_type_grant"
        for variation in ({},{key:2},{key:1,self.tree["side"]+"/promotion":1}):
            bad = deepcopy(self.tree)
            bad["summary"]["answers"] = variation
            with self.assertRaises(ValueError): attest(self.answer,bad)
        bad = deepcopy(self.tree)
        bad["tokens"][1] = 0
        with self.assertRaises(ValueError): attest(self.answer,bad)


class Records(unittest.TestCase):
    def test_controller(self):
        t = read(OWNER)
        self.assertEqual(digest(DRIVER),t["driver"])
        self.assertEqual(digest(Path("tools/check_dupre_combined_owner.py")),t["script"])
        self.assertEqual(list(MODES),t["modes"])
        worker = read(ARCHIVE)["index"]["version"]["worker"]
        for k,v in t["results"].items():
            self.assertEqual(worker,t["controllers"][k]["library"])
            self.assertEqual([56,392,40],[v[f] for f in ("count","lookups","rescued")])
        self.assertEqual(t["results"]["maximum"],t["results"]["balanced"])

    def test_interruptions(self):
        t = read(ROOT/"interrupt.json")
        self.assertEqual(digest(Path("tools/check_dupre_combined_interrupt.py")),t["script"])
        self.assertEqual(digest(ROOT/"interrupt.patch"),t["patch"])
        self.assertEqual(read(ARCHIVE)["source"],t["source"])
        self.assertIn("-fsanitize=address,undefined",t["flags"])
        self.assertEqual(dict(positions=8,adversarial=128,false_lines=24,clock=1296,cancel=1304,work=636),t["counts"])

    def test_coverage(self):
        data = read(ARCHIVE)
        self.assertEqual(ingredients(),data["index"]["version"]["sources"])
        self.assertEqual(digest(Path("tools/dupre_combined.py")),data["index"]["script"])
        self.assertEqual(digest(Path("tools/check_dupre_combined.py")),data["script"])
        self.assertEqual(data["source"],data["index"]["version"]["source"])
        self.assertEqual([190,48,48,48,1,327],[s["supported"] for s in data["results"].values()])
        self.assertEqual([],data["losses"])
        self.assertEqual(155,len(data["safety"]))
        self.assertEqual([2825,9884],[data["lines"][k] for k in ("lines","commands")])
        self.assertEqual(19,data["certificates"]["certificates"])
        self.assertEqual(193,data["certificates"]["verified_replies"])

    def test_proof(self):
        r = read(ARCHIVE)
        self.assertEqual([193,81],r["comparisons"]["debug"])
        self.assertEqual(35,r["comparisons"]["cuts"]["count"])
        self.assertEqual(35,len(r["strategies"]))
        self.assertEqual(140,r["rejected"]["n"])
        self.assertEqual(15,len(r["studies"]))
        self.assertTrue(all(c["success"] for c in r["studies"].values()))
        self.assertEqual(4540,r["studies"]["grant.0"]["work"])

    def test_scheduling(self):
        self.assertEqual(45,len(distinct()))
        cases = list(schedule())
        self.assertEqual(6,len(cases))
        self.assertEqual(6,len({(batch,mode) for _,batch,mode in cases}))
        self.assertEqual(6,len({(prior,mode) for prior,_,mode in cases}))

    def test_play(self):
        t = read(CLOCK)
        self.assertEqual(digest(Path("tools/check_dupre_combined_clock.py")),t["script"])
        self.assertEqual(digest(Path("tools/review_dupre_combined.py")),t["studies"]["resistance"])
        self.assertEqual(sources(),t["inputs"]["sources"])
        self.assertEqual(read(ARCHIVE)["index"]["version"],t["inputs"]["worker"])
        self.assertEqual(read(OWNER)["controllers"],t["inputs"]["builds"])
        r = t["verified"]
        self.assertEqual([1332,1332,0],[r["records"][k] for k in ("primaries","on_time","late")])
        self.assertEqual([],r["late_or_fallback"])
        self.assertEqual([419,73,132],[r[k] for k in ("queries","strategies","prompt_count")])
        self.assertEqual([1152,3643],[r["replay"][k] for k in ("lines","commands")])
        self.assertEqual(43,r["short"]["certificates"])
        self.assertEqual(392,r["short"]["verified_replies"])

    def test_fresh_defenses(self):
        t = read(CLOCK)["studies"]
        for group in t["plans"].values():
            self.assertEqual(31,len(group))
            self.assertTrue(all(r["forced"] and r["predicted"] and r["played"] for r in group.values()))
            self.assertEqual(27,sum(r["adapted"] for r in group.values()))
            self.assertTrue(group["grant.0"]["adapted"])
            self.assertEqual("@f7c3/rook",group["grant.0"]["initial"]["move"])
        for data in t["answers"].values():
            self.assertEqual(24,data["win"]["valid"])
            self.assertEqual(21,data["survive"]["valid"])

    def test_packed(self):
        t = read(CLOCK)["packed"]
        self.assertEqual([],t["issues"])
        self.assertEqual(48,len(t["escapes"]))
        self.assertTrue(all(m["survived"] for m in t["escapes"].values()))
        for mode,six,seven in (("maximum",66,57),("balanced",63,45)):
            result = t["profiles"][mode]
            self.assertEqual({"5":66,"6":six,"7":seven},result["pack"]["completed"])
            self.assertEqual(["a8a7"]*3,result["rook"])
            self.assertEqual(["d8c7"]*3,result["cases"]["fork14"]["moves"])


if __name__=="__main__":
    unittest.main()
