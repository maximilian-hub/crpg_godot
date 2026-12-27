"""Check the separate eight-king sandbox and its stored qualification evidence."""
from copy import deepcopy
from pathlib import Path
import unittest

from check_dupre_lab import identity
from dupre_lab_package import LAUNCH, LIB, PAYLOAD, ROOT, assets, valid
from dupre_lab_scene import cases
from dupre_supplement import digest, read
from install_dupre_lab import approved
from qualify_dupre_lab import EVIDENCE, compare_runs


class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release = approved()
        cls.data = [read(p) for p in EVIDENCE]

    def test_rebuild(self):
        v = read(ROOT/"verified.json")
        self.assertEqual(self.release["release"],v["reconstructed"])
        self.assertEqual("DUPRE LAB READY "+v["reconstructed"],v["smoke"])
        self.assertEqual(v["lab"],digest(LAUNCH))
        self.assertEqual(v["original"],digest(Path("Play Experimental Dupre.command")))
        self.assertEqual(v["install"],digest(Path("tools/install_dupre_lab.py")))
        self.assertNotEqual(v["rollback"],v["previous"])
        self.assertEqual(set(PAYLOAD),set(assets()))
        for bad in ("","F"*64,"a"*63,".."+"x"*62,"a"*63+"/","a"*64+"z"):
            with self.assertRaises(ValueError): valid(bad)

    def test_identity(self):
        r = self.release
        info = dict(study="development",release=r["release"],rules=r["rules"],build=r["worker"])
        args = (Path(info["release"]),dict(files={LIB:r["worker"]},rules=r["rules"]))
        identity(info,*args)
        for key in info:
            with self.assertRaises(ValueError): identity(dict(info,**{key:"stale"}),*args)

    def test_distinct_pursuits(self):
        # These two panels share a case name but have very different rules.
        boards = dict.fromkeys(("boundary.white","boundary.black","pass_raise.white","pass_raise.black",
                                "ambush.white","impact.sorted","impact.insertion","wraith43","fork14"))
        for side in ("white","black"): boards["chase."+side] = {"promotion":side}
        pursuit,_ = cases(boards,"controls")
        rage,_ = cases(boards,"hazards")
        for side in ("white","black"):
            self.assertEqual({"promotion":side},pursuit["chase."+side])
            self.assertIn("pieces",rage["chase."+side])
            for d in self.data[:2]:
                c = d["batches"]["controls"]["cases"]["promote."+side]
                self.assertEqual([dict(controller="human",kind="promotion",option="rook",owner=side)],c[0]["choices"])
                self.assertEqual(c[0]["settled"],c[1]["source"])
                self.assertEqual(8,len(d["batches"]["ownership"]["cases"]["8."+side+".queen"]))

    def test_clock_and_moves(self):
        for name in ("headless","window"):
            block = self.release["measured"][name]
            self.assertEqual(60,block["normal"]["count"])
            self.assertEqual(0,block["normal"]["gaps_over_50ms"])
            self.assertEqual({"7":25,"6":5},block["openings"]["depths"])
            self.assertEqual(2,block["regular"]["count"])
        for d in self.data[:2]:
            rows = d["batches"]["direct"]["rows"]
            self.assertEqual("@h8b8",rows["charge48/0"]["move"])
            answer = rows["charge48/1"]
            self.assertEqual(["f7d6",23,"reply_win"],[answer[k] for k in ("move","replies","verification")])
            self.assertEqual("black",rows["win44/0"]["winner"])

    def test_reject_divergence(self):
        for field,value in (("commit_us",7_000_001),("replies",22),("move","f7d8"),("depth",1),
                            ("fallback","deadline"),("work",0),("pace","quick")):
            a,b,invalid = deepcopy(self.data)
            b["batches"]["direct"]["rows"]["charge48/1"][field] = value
            with self.assertRaises(ValueError,msg=field): compare_runs(a,b,invalid,self.release["release"])

    def test_reject_broken_safeguards(self):
        a,b,invalid = deepcopy(self.data)
        self.assertEqual(8,len(invalid["outcomes"]))
        invalid["outcomes"][0]["loaded"] = True
        with self.assertRaises(ValueError): compare_runs(a,b,invalid,self.release["release"])
        b["batches"]["ownership"]["cases"]["search"][0]["pace"] = "maximum"
        with self.assertRaises(ValueError): compare_runs(a,b,self.data[2],self.release["release"])


if __name__=="__main__": unittest.main()
