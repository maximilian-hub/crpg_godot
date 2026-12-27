"""Performance controls for the first comparison and per-decision scratch storage."""
import unittest

from check_dupre_runtime import ARCHIVE as VALIDATION
from dupre_deeper_order import PACKED
from dupre_supplement import digest, read
from probe_dupre_runtime import ARCHIVE as TIMINGS, ROOT, schedule, sources, summarize
from test_dupre_search_trial import SearchComparison


class RuntimeCost(unittest.TestCase):
    def test_isolated_measurement(self):
        data = read(TIMINGS)
        self.assertEqual(data["sources"],sources())
        control = read(ROOT/"work.json")
        self.assertEqual(data["builds"]["early"],control["builds"]["early"])
        self.assertEqual(data["builds"]["generated"],control["builds"]["lean"])
        self.assertEqual(data["work"],1612657)
        self.assertEqual(6,len(data["batches"]))
        for batch,(order,keys) in zip(data["batches"],schedule()):
            self.assertEqual(list(order),list(batch))
            self.assertCountEqual(PACKED,keys)
            for values in batch.values(): self.assertEqual(keys,list(values))
        self.assertEqual(data["summary"],summarize(data["batches"],data["builds"]))
        self.assertEqual(1294907.5,data["summary"]["early"]["median"])
        self.assertEqual(966264.5,data["summary"]["generated"]["median"])
        self.assertEqual(5,data["summary"]["generated"]["faster"])

    def test_routes(self):
        from pathlib import Path
        result = read(VALIDATION)
        work = read(ROOT/"work.json")
        for path,h in result["sources"].items(): self.assertEqual(h,digest(Path(path)))
        for name in ("five","seven"):
            known = work["levels"][name]["early"]["rows"]
            self.assertEqual(known,work["levels"][name]["lean"]["rows"])
            self.assertEqual(known,result[name])
        self.assertEqual({"0","840"},set(result["cuts"]))
        self.assertEqual(dict(boards=188,roots=2205,pending=255,unsupported=0,rejected=11535),
                         result["routes"]["counts"])
        for compiler in result["compilers"].values():
            self.assertIn("-fsanitize=address,undefined",compiler["flags"])


class RuntimeSearch(SearchComparison,unittest.TestCase):
    recipe = "runtime"

    def test_first_response(self):
        v = self.checked("interrupts")["arms"]
        prior = v["both"]["unsafe"]
        for arm in ("early","lean"):
            current = v[arm]["unsafe"]
            self.assertTrue(all(not set(cuts)-set(prior[k]) for k,cuts in current.items()))
            self.assertEqual(list(range(116)),current["delay.white.rook"])
            self.assertEqual(list(range(162)),current["delay.black.rook"])
            self.assertEqual(366,sum(map(len,current.values())))
        self.assertEqual(v["early"]["unsafe"],v["lean"]["unsafe"])

    def test_equal_search(self):
        for name,work in (("five",1612657),("seven",67077355)):
            data = self.work["levels"][name]
            self.assertEqual(data["early"],data["lean"])
            self.assertEqual(work,data["lean"]["groups"]["packed"]["total"]["resolutions"])
        self.assertEqual([14,57],[self.work["replay"][k] for k in ("lines","actions")])

    def test_same_earlier_games(self):
        earlier = self.checked("transfer")["arms"]
        self.assertEqual(earlier["early"]["checks"],earlier["lean"]["checks"])

    def test_more_time_for_the_seventh_iteration(self):
        clock = self.checked("clock")
        self.assertEqual((356,1372),tuple(clock["replay"][k] for k in ("lines","actions")))
        self.assertEqual(977,sum(v["outcomes"] for v in clock["immediate"].values()))
        for arm,finished,total in (("both",50,169742067),("early",50,168096466),("lean",54,150233937)):
            entry = clock["stats"][arm]
            panel,all_rows = entry["packed"],entry["all"]
            self.assertEqual({"5":63,"6":63,"7":finished},panel["completed"])
            self.assertEqual(total,panel["cumulative_us"])
            self.assertEqual([177,0,6],[all_rows[k] for k in ("n","late","emergency")])
            replies = [r for batch,b in clock["batches"].items() if batch.endswith("/"+arm)
                       for r in b["rows"] if r["case"]=="wraith42" and r["index"]==1]
            self.assertEqual(["d7a7"]*3,[r["move"] for r in replies])
            if arm=="lean":
                self.assertEqual(3,entry["seven"]["fork14"])
                self.assertEqual(3,entry["seven"]["bones24"])
                self.assertEqual([(7,220)]*3,[(r["depth"],r["value"]) for r in replies])
            else:
                self.assertEqual([(6,None)]*3,[(r["depth"],r["value"]) for r in replies])


if __name__=="__main__":
    unittest.main()
