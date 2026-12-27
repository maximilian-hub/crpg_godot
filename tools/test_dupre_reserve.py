"""Keep both ways of choosing an unsearched action honest."""
from collections import Counter
from pathlib import Path
import unittest

from check_dupre_emergency import ARCHIVE as ACTUAL
from check_dupre_reserve import ARCHIVE, ROOT, index
from dupre_supplement import digest, read
from review_dupre_emergency import ARCHIVE as RETREAT, COMPARE
from review_dupre_reserve import ARCHIVE as REVIEW
from time_dupre_reserve import ARCHIVE as OLD


class Interrupted(unittest.TestCase):
    def test_route_includes_path(self):
        a = dict(piece_id="piece_2",kind=1,target=[3,3],path=[[3,4]])
        b = dict(a,path=[[4,3]])
        self.assertEqual(1,index([a,b],dict(b,color="white")))
        with self.assertRaises(StopIteration): index([a,b],dict(a,path=[]))

    def test_no_work_enters_first_ply(self):
        x = read(ARCHIVE)
        for k,v in x["sources"].items(): self.assertEqual(digest(Path(k[6:])),v)
        for s,expected in (("roots",[34,2,35,0]),("children",[925,6,926,0])):
            self.assertEqual(expected,[x[s][arm][field] for arm in ("before","after") for field in ("wins","losses")])
            self.assertEqual(x[s]["after"],x[s]["guard"])
        self.assertEqual(x["after"],x["guard"])
        self.assertEqual(x["before"]["complete"],x["after"]["complete"])
        for arm,tallies in (("before",{"immediate_loss":290}),("after",{"holds":262,"reply_loss":28})):
            checks = Counter()
            for k,v in x[arm]["positions"].items():
                self.assertEqual(v["one_ply"],sum(v["interruptions"].values()))
                self.assertEqual(k=="3924",v["holds"]==0)
                checks.update(v["interruptions"])
            self.assertEqual(tallies,dict(checks))
        self.assertEqual(10860,x["replies"])

    def test_check_every_changed_move(self):
        r = read(REVIEW)
        self.assertEqual(digest(ARCHIVE),r["parent"])
        self.assertEqual(digest(Path("tools/review_dupre_reserve.py")),r["script"])
        self.assertEqual([33,31,[],54171],[len(r["cases"]),len(r["held"]),r["lost"],r["replies"]])
        x = read(ARCHIVE)
        self.assertEqual(set(r["cases"]),set(x["roots"]["after"]["changed"]+x["children"]["after"]["changed"]))
        for k,v in r["cases"].items():
            self.assertNotEqual(v["before"],v["after"])
            self.assertEqual(v["safe"]>0,v["after"]["held"])

    def test_real_commit(self):
        ref = read(OLD)
        result = read(ACTUAL)
        self.assertEqual(digest(OLD),result["before"])
        self.assertEqual(digest(Path("tools/check_dupre_emergency.py")),result["grader"])
        for r in (ref,result):
            self.assertEqual(digest(ARCHIVE),r["parent"])
            self.assertEqual(digest(Path("tools/time_dupre_reserve.py")),r["script"])
            self.assertEqual(ref["replay"],r["replay"])
            self.assertEqual(read(ARCHIVE)["source"],r["source"])
            for name,arm in r["results"].items():
                expected = [2,3,4] if name=="expire" and r==ref else [0,7,0]
                self.assertEqual(expected,[arm[k] for k in ("immediate","holds","avoidable")])
                for key,row in arm["rows"].items():
                    self.assertEqual(int(name!="expire"),row["calls"])
                    self.assertEqual(7 if name=="normal" else 0,row["depth"])
                    if name!="normal": self.assertEqual((0,None),(row["work"],row["value"]))
                    if name!="expire": self.assertEqual(ref["results"][name]["rows"][key]["move"],row["move"])
                    if r==result: self.assertEqual(key!="3924",row["holds"])

    def test_two_lost_wins_recovered(self):
        a = read(ROOT/"wide-retreat.json")
        b = read(RETREAT)
        self.assertEqual(digest(ROOT/"wide-play.json"),a["before"])
        self.assertEqual(digest(ACTUAL),b["before"])
        self.assertEqual(digest(COMPARE),b["observer"])
        self.assertEqual(digest(Path("tools/review_dupre_emergency.py")),b["script"])
        self.assertEqual(a["inputs"],b["inputs"])
        self.assertEqual(["overlap.white","overlap.black"],a["lost_win"])
        self.assertEqual([73,27,43824,[],[]],[b[k] for k in ("reviewed","different","replies","lost","lost_win")])
        self.assertEqual(set(a["saved"]),set(b["saved"]))
        self.assertEqual(set(b["saved"]),set(b["cases"]))
        self.assertTrue(set(a["lost_win"]).isdisjoint(b["cases"]))


if __name__=="__main__": unittest.main()
