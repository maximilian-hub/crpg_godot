"""Independent work, timing and safety regressions for deeper full-width comparisons."""
from pathlib import Path
from collections import Counter
import unittest

from check_dupre_deeper_order import ARCHIVE as GUARD, diffs, sources as check_sources
from dupre_deeper_order import BOUNDARY, UNSUPPORTED, VARIANTS, counters
from dupre_supplement import digest, read
from run_dupre_deeper_order import ARCHIVE, sources


class OrderingWork(unittest.TestCase):
    def test_exact_answers(self):
        data = read(ARCHIVE)
        self.assertEqual(data["sources"],sources())
        self.assertEqual([887,2845],[data["replay"][k] for k in ("lines","actions")])
        self.assertEqual(3,len({d["compiler"]["binary"] for d in data["builds"].values()}))
        for level,count in (("five",186),("seven",44)):
            arms = data["levels"][level]
            self.assertEqual(1,len({r["decisions"] for r in arms.values()}))
            for name,r in arms.items():
                self.assertEqual([],r["limited"])
                self.assertEqual(sorted(UNSUPPORTED+BOUNDARY),r["refused"])
                self.assertEqual(count,r["groups"]["all"]["boards"])
                self.assertEqual((22,6),tuple(r["groups"][k]["boards"] for k in ("packed","middle")))
                if name=="ordinary": self.assertEqual([],r["changed"])
                else: self.assertEqual(13 if level=="five" else 8,len(r["changed"]))

    def test_paid_work(self):
        levels = read(ARCHIVE)["levels"]
        for level,totals in (("five",[2545291,2027249,1785172]),("seven",[109804673,88919878,80938230])):
            arms = levels[level]
            self.assertEqual(totals,[arms[k]["groups"]["packed"]["total"]["resolutions"] for k in VARIANTS])
            for arm in arms.values():
                for r in arm["packed"].values():
                    values = dict(sibling=r["hints"],resolutions=r["total"],cutoffs=r["cutoffs"],status=r["status"])
                    if r["scout"] is not None: values["scout"] = r["scout"]
                    counters(values)
                    self.assertLessEqual(r["by_depth"][-1],r["total"])
        pv = levels["seven"]["pv"]["groups"]["packed"]["total"]
        self.assertEqual([46906,740,9303794],[pv[k] for k in ("pv_probes","pv_retries","pv_retry_work")])
        raw = levels["seven"]["ordinary"]["packed"]
        tuned = levels["seven"]["pv"]["packed"]
        self.assertGreater(tuned["wraith42"]["total"],raw["wraith42"]["total"]*2)
        self.assertLess(tuned["mortar119"]["total"],raw["mortar119"]["total"]//2)
        self.assertEqual(["b6b8","a6c8"],tuned["cannon158"]["line"][1:3])

    def test_counters_reject_impossible_work(self):
        baseline = dict(status="completed",sibling=dict(probes=3,matches=2,early_cuts=1,
                         generated=50,ranked=49),resolutions=140,cutoffs=5)
        counters(baseline)
        for k,v in (("ranked",50),("matches",4),("early_cuts",3)):
            with self.assertRaises(ValueError):
                counters(dict(baseline,sibling=dict(baseline["sibling"],**{k:v})))
        for retry,work in ((5,35),(1,144)):
            with self.assertRaises(ValueError):
                counters(dict(baseline,scout=dict(probes=4,retries=retry,retry_work=work)))

    def test_new_losses_stay_visible(self):
        old = {"control":[0,1],"changed":[0,1,3]}
        new = {"control":[0,1],"changed":[0,2,4]}
        self.assertEqual({"changed":{"recovered":[1,3],"lost":[2,4]}},diffs(old,new))
        with self.assertRaises(ValueError): diffs(old,{"control":[0,1]})


class ClockedOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from time_dupre_deeper_order import ARCHIVE as CLOCK
        cls.data = read(CLOCK)

    def test_equal_clock(self):
        from time_dupre_deeper_order import BATCHES, MIDDLE, PACKED, sources as timed_sources, stats
        self.assertEqual(timed_sources(),self.data["sources"])
        self.assertEqual(1,len({v["ticket"] for v in self.data["builds"].values()}))
        self.assertEqual(3,len({v["library"] for v in self.data["builds"].values()}))
        for arm,observed in self.data["stats"].items():
            decisions = []
            for batch in BATCHES:
                record = self.data["batches"][batch+"/"+arm]
                original = [r for r in record["rows"] if r["case"] in PACKED and not r["index"]]
                self.assertEqual(59,len(record["rows"]))
                self.assertEqual(22,len(original))
                self.assertEqual(stats(original),record["primary"])
                decisions.extend(original)
            self.assertEqual(observed["packed"],stats(decisions))
            self.assertEqual(observed["middle"],stats([r for r in decisions if r["case"] in MIDDLE]))
            self.assertTrue(all(r["depth"]==len(r["iterations"]) for r in decisions))

    def test_common_depth_includes_setup_separately(self):
        from time_dupre_deeper_order import MIDDLE
        def elapsed(arm):
            middles = [r for name,batch in self.data["batches"].items() if name.endswith("/"+arm)
                       for r in batch["rows"] if r["case"] in MIDDLE and not r["index"]]
            self.assertEqual(18,len(middles))
            self.assertTrue(all(r["depth"]>=6 and r["iterations"][5][1]<r["commit_us"] for r in middles))
            return sum(r["iterations"][5][1] for r in middles)
        self.assertEqual(27_389_103,elapsed("ordinary"))
        self.assertEqual(12_666_218,elapsed("pv"))
        self.assertEqual([],self.data["stats"]["ordinary"]["majority"])
        self.assertEqual(["gambit","italian","slime27","wraith43"],self.data["stats"]["pv"]["majority"])

    def test_emergencies_and_exact_switches(self):
        immediate = self.data["immediate"]
        self.assertEqual(Counter(holds=23,retained=6,terminal=1),Counter(r["status"] for r in immediate.values()))
        self.assertEqual(1062,sum(r["outcomes"] for r in immediate.values()))
        self.assertTrue(all(not r["losses"] for r in immediate.values()))
        self.assertEqual([371,1446],[self.data["replay"][k] for k in ("lines","actions")])
        for arm,results in self.data["stats"].items():
            self.assertEqual((177,6,0),tuple(results["all"][k] for k in ("n","emergency","late")))
            cases = [r for key,b in self.data["batches"].items() if key.endswith("/"+arm) for r in b["rows"]]
            escaped = Counter(r["case"] for r in cases if r["status"]=="unsupported")
            self.assertEqual(Counter({k:3 for k in BOUNDARY}),escaped)
            changed = [r for r in cases if r["partial"]]
            self.assertEqual(0 if arm=="ordinary" else 3,len(changed))
            for r in changed:
                pair = r["partial"]
                self.assertEqual(("wraith42",6,7),(r["case"],r["depth"],pair["depth"]))
                self.assertGreater(pair["alternative"]["value"],pair["prior"]["value"])
                self.assertTrue(all(pair[k]["bound"]=="exact" for k in ("alternative","prior")))


class Interruptions(unittest.TestCase):
    def test_full_sweep_and_memory(self):
        data = read(GUARD)
        self.assertEqual(check_sources(),data["sources"])
        self.assertEqual((22,2483),(len(data["limits"]),sum(data["limits"].values())))
        control = data["arms"]["ordinary"]["unsafe"]
        self.assertEqual(530,sum(map(len,control.values())))
        for arm,n in (("siblings",148),("pv",40)):
            v = data["arms"][arm]
            self.assertEqual(diffs(control,v["unsafe"]),v["diff"])
            self.assertEqual({"delay.white.rook","delay.black.rook"},set(v["diff"]))
            self.assertEqual(n,sum(len(r["recovered"]) for r in v["diff"].values()))
            self.assertFalse(any(r["lost"] for r in v["diff"].values()))
            self.assertEqual(dict(cancel=100,work=100,deadlines=100,partial=4,late=0),v["guard"]["checks"])
            self.assertEqual((35,24,186),tuple(v["open"][k] for k in ("bounded","exact","ties")))
            self.assertIn("-fsanitize=address,undefined",v["open"]["compiler"]["flags"])


class Transfer(unittest.TestCase):
    def test_locked_public_positions(self):
        from probe_dupre_deeper_transfer import ARCHIVE as TRANSFER, REFERENCE, profile
        results = read(TRANSFER)
        for path,tag in results["sources"].items():
            self.assertEqual(tag,digest(Path(path)))
        before = read(REFERENCE)
        self.assertEqual(before["comparison"]["development"]["results"],results["control"])
        self.assertEqual(before["scan"]["development"]["inputs"],results["public"])
        self.assertEqual([225,905],[results["replay"][k] for k in ("lines","actions")])
        for arm,work,better,worse in (("siblings",38195032,235,89),("pv",35458528,245,79)):
            info = results["arms"][arm]
            self.assertEqual(read(ARCHIVE)["builds"][arm],info["build"])
            self.assertEqual(7,len(info["games"]))
            self.assertTrue(all(g["control"]>g["work"] for g in info["games"].values()))
            for k,target in zip(("n","control","work","less","more"),(327,61218217,work,better,worse)):
                self.assertEqual(target,info["summary"][k])
                self.assertEqual(target,sum(g[k] for g in info["games"].values()))
        a,b = ({"x":{"resolutions":v}} for v in (3,4))
        self.assertEqual(dict(n=1,control=4,work=3,more=0,less=1,median=.75,best=.75,worst=.75),
                         profile(a,b,["x"]))


if __name__=="__main__":
    unittest.main()
