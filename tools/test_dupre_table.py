"""Cache-independent decisions and a full comparison on each table hit."""
from collections import Counter
import unittest

from check_dupre_table import ARCHIVE, sources
from dupre_deeper_order import PACKED
from dupre_supplement import read
from test_dupre_search_trial import SearchComparison


class ReuseTrials(SearchComparison,unittest.TestCase):
    recipe = "table"

    def test_unchanged_comparisons(self):
        for level,expected in (("five",[1612657,1417224,1493089]),
                               ("seven",[67077355,55228300,57873128])):
            data = self.work["levels"][level]
            self.assertEqual(expected,[data[arm]["groups"]["packed"]["total"]["resolutions"]
                                       for arm in ("lean","all","deep")])
        self.assertEqual((15,95),tuple(self.work["replay"][k] for k in ("lines","actions")))

    def test_exact_and_cutoff_hits(self):
        info = read(ARCHIVE)
        self.assertEqual(sources(),info["sources"])
        for name,r in info["arms"].items():
            self.assertEqual(dict(mutations=20,slots=8192,bytes=13565952),r["collision"]["tests"])
            self.assertIn("-fsanitize=address,undefined",r["collision"]["build"]["flags"])
            for level,rows in r["levels"].items():
                self.assertEqual(set(rows),set(PACKED))
                total = Counter()
                for k,rec in rows.items():
                    hits = sum(rec[q] for q in ("upper","lower","exact"))
                    self.assertLessEqual(hits,rec["matches"])
                    self.assertLessEqual(rec["matches"],rec["probes"])
                    self.assertLessEqual(rec["filled"],8192)
                    self.assertEqual(hits+rec["filled"]+rec["replaced"],rec["probes"])
                    self.assertEqual(13565952 if rec["filled"] else 0,rec["bytes"])
                    if k=="race": self.assertEqual(0,rec["probes"])
                    total.update(rec)
                if level=="seven":
                    expected = (6929138,353677,90,197628,150042) if name=="all" else (1366124,50244,48,18355,28262)
                    self.assertEqual(expected,tuple(total[k] for k in ("probes","matches","exact","lower","upper")))

    def test_cold_and_interrupted(self):
        for name,r in read(ARCHIVE)["arms"].items():
            cuts = r["cuts"]
            counts = cuts["counts"]
            self.assertEqual(160 if name=="all" else 161,cuts["samples"])
            self.assertEqual(cuts["samples"],counts["last_completed"]+counts["partial_comparison"])
            self.assertTrue(0<counts["allocated"]<cuts["samples"])
        for k,v in self.checked("interrupts")["arms"].items():
            self.assertEqual({},v.get("diff",{}),k)
            self.assertEqual(366,sum(map(len,v["unsafe"].values())))

    def test_measured_decision(self):
        data = self.checked("clock")
        control = data["stats"]["lean"]["packed"]
        for arm,count,total,late,extra in (("lean",54,150199837,0,0),
                                          ("all",57,138409790,0,3),
                                          ("deep",57,136560091,0,3)):
            trial = data["stats"][arm]
            self.assertEqual([177,6,late],[trial["all"][k] for k in ("n","emergency","late")])
            self.assertEqual({"5":63,"6":63,"7":count},trial["packed"]["completed"])
            self.assertEqual(total,trial["packed"]["cumulative_us"])
            self.assertEqual(extra,trial["seven"]["cannon34"])
            self.assertEqual(5,len(trial["majority"]))
            if arm!="lean":
                self.assertLess(total,control["cumulative_us"]*.95)
                self.assertLess(trial["packed"]["median_us"],control["median_us"])
        for field in ("median_us","cumulative_us"):
            self.assertLess(data["stats"]["deep"]["packed"][field],
                            data["stats"]["all"]["packed"][field])


if __name__=="__main__":
    unittest.main()
