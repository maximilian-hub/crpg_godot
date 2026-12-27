"""Regression checks for offline search depth, verification and interrupt boundaries."""
from collections import Counter
from copy import deepcopy
import unittest

from dupre_deeper import BOUNDARY, REFERENCE, RELEASE, ROOT, UNSUPPORTED, clock_boards
from dupre_supplement import read, sha
from run_dupre_deeper import ARCHIVE, HORIZON, expensive_bait, sources, verify_line


class Deeper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.control = read(ROOT/"baseline.json")
        cls.data = read(ARCHIVE)
        cls.long = cls.data["long"]

    def test_baseline(self):
        c = self.control
        candidate = read(REFERENCE)["candidate"]
        self.assertEqual(read(RELEASE)["release"],c["release"])
        for key in ("source","compiler"): self.assertEqual(candidate[key],c[key])
        self.assertEqual(self.data["sources"],sources())
        counts = Counter(row.get("depth",0) for row in c["boards"].values())
        self.assertEqual({0:7,1:35,4:2,5:149},counts)
        for limit,r in c["runs"].items():
            self.assertEqual(193,r["rows"])
            self.assertEqual(sorted(UNSUPPORTED+(() if limit=="0" else BOUNDARY)),r["refused"])
            self.assertEqual(r["results"],self.data["equivalent"]["runs"][limit])

    def test_interruptions(self):
        expected = dict(deadlines=100,cancel=100,work=100,partial=4,late=0)
        tests = {**clock_boards(),**{k:p for k,p in expensive_bait().items() if k.startswith("8.")}}
        for stage in ("before","guards"):
            self.assertEqual(sha(tests),self.data[stage]["inputs"])
        self.assertEqual(dict(expected,cancel=90,late=10),self.data["before"]["checks"])
        self.assertEqual(expected,self.data["guards"]["checks"])
        for group in ("guards","sanitized"):
            self.assertIn("-fsanitize=address,undefined",self.data[group]["flags"])
        self.assertEqual([10,10,20,32],[self.data["boundaries"][k] for k in
                                      ("invalid","unsupported","forced_pass","witnesses")])

    def test_independent_lines(self):
        self.assertEqual((35,24,186),tuple(self.long[k] for k in ("boards","exact_boards","ties")))
        self.assertEqual({"7":32,"4":2,"1":1},self.long["depths"])
        self.assertEqual([16,32,3808],[self.long["clock"][k] for k in ("cases","roots","transitions")])
        self.assertEqual([233,853],[self.long["forecasts"][k] for k in ("lines","actions")])

    def test_actual_survival(self):
        self.assertEqual(8,len(self.long["bait"]))
        self.assertEqual(24,len(self.long["follow"]))
        for k,v in self.long["bait"].items():
            self.assertEqual(read(HORIZON)["proof"]["cases"][k]["safe"],v["safe"])
            for i,d in enumerate((5,6,7)):
                game = self.long["follow"][k+"/"+str(d)]
                lost = k.startswith("8.") and k.endswith(".queen") and d<7
                self.assertEqual(v["moves"][i],game["moves"][0])
                self.assertEqual(not lost,v["survives"][i])
                self.assertEqual(not lost,v["moves"][i] in v["safe"])
                self.assertEqual(int(k[0]),len(game["moves"]))
                self.assertEqual(int(k[0])//2,len(game["work"]))
                self.assertEqual(("black" if ".white" in k else "white") if lost else "",game["winner"])

    def test_no_credit_for_interruption_or_extra_action(self):
        row = dict(bound="exact",action="primary",value=0.0)
        it = dict(line=["primary"],depth=1,score=0.0,witness_wins=0)
        completed = dict(status="completed",stop="",depth=1,iterations=[it],tables=[[row]],
                         attempted=1,verification="none",line=it["line"],value=0.0,root_rows=[row])
        verify_line(completed,1)
        for r,d in [(completed,2),(dict(completed,stop="clock"),1),
                    (dict(completed,status="last_completed"),1),(dict(completed,attempted=2),1)]:
            with self.assertRaises(ValueError): verify_line(r,d)
        fake = deepcopy(completed)
        fake["iterations"][0]["line"].append("invented")
        with self.assertRaises(ValueError): verify_line(fake,1)


if __name__=="__main__":
    unittest.main()
