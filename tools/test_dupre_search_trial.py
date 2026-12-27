"""Tests for requests that compare complete search trees and their real deadlines."""
from collections import Counter
from pathlib import Path
import unittest

from check_dupre_deeper_order import diffs, ARCHIVE as ORIGINAL
from dupre_search_trial import Trial
from dupre_supplement import read, digest
from probe_dupre_reply_cost import ARCHIVE as LAYERS, arms
from run_dupre_deeper_timed import stats
from time_dupre_deeper_order import BATCHES, MIDDLE, PACKED


class Diagnostic(unittest.TestCase):
    def test_unchanged_control_and_local_costs(self):
        study = read(LAYERS)
        data = study["observed"]
        for k,v in study["sources"].items(): self.assertEqual(v,digest(Path(k)))
        self.assertEqual(set(arms()),{(k,int(n)) for k,r in data.items() for n in r})
        for r in data["wraith42"].values():
            t = r["layers"]
            self.assertEqual(r["hints"],sum(t["cuts"]))
            self.assertTrue(all(0<=a<=b<=c for a,b,c in zip(t["cuts"],t["hits"],t["tries"])))
        rows = data["wraith42"]
        self.assertEqual([2904405,2907999,5232726,5479718,7482383,7666246,8476792],
                         [rows[str(i)]["resolutions"] for i in range(7)])
        t = rows["2"]["layers"]
        self.assertEqual([119211,4394710,982],[t[k][1] for k in ("cuts","cut_work","fail_work")])
        self.assertLess(data["gambit"]["3"]["resolutions"],data["gambit"]["1"]["resolutions"])


class SearchComparison:
    @classmethod
    def setUpClass(cls):
        cls.trial = Trial(cls.recipe)
        cls.root = cls.trial.root
        cls.work = read(cls.root/"work.json")

    def checked(self,label):
        data = read(self.root/(label+".json"))
        self.assertEqual(data["work"],digest(self.root/"work.json"))
        return data

    def test_complete_matches(self):
        self.assertEqual(self.trial.sources(),self.work["sources"])
        parent = read(self.trial.parent)
        self.assertEqual(parent["builds"][self.trial.ref],self.work["builds"][self.trial.ref])
        for key in ("inputs","deep"): self.assertEqual(parent[key],self.work[key])
        for name,total in (("five",186),("seven",44)):
            rows = self.work["levels"][name]
            a = rows[self.trial.ref]
            self.assertEqual(a["rows"],parent["levels"][name][self.trial.ref]["rows"])
            self.assertEqual(set(self.trial.arms),set(rows))
            for arm,r in rows.items():
                self.assertEqual([],r["limited"])
                self.assertEqual(a["refused"],r["refused"])
                self.assertEqual(7,len(r["refused"]))
                self.assertEqual(a["decisions"],r["decisions"])
                self.assertEqual(total,r["groups"]["all"]["boards"])
                self.assertEqual(set(PACKED),set(r["packed"]))
                if arm in self.trial.exact: self.assertEqual(a["rows"],r["rows"])

    def test_paired_interruptions(self):
        raw = read(ORIGINAL)
        report = self.checked("interrupts")
        self.assertEqual(report["oracle"],digest(ORIGINAL))
        arms = report["arms"]
        self.assertEqual(set(self.trial.arms),set(arms))
        control = arms[self.trial.ref]["unsafe"]
        for k,arm in arms.items():
            current = arm["unsafe"]
            self.assertEqual(diffs(raw["arms"]["ordinary"]["unsafe"],current),arm["original"])
            if k==self.trial.ref: continue
            self.assertEqual(diffs(control,current),arm["diff"])
            if k not in self.trial.timed: continue
            checks = arm["guard"]["checks"]
            self.assertEqual([100,100,100,0],[checks[f] for f in ("deadlines","work","cancel","late")])
            self.assertEqual([35,24,186],[arm["open"][f] for f in ("bounded","exact","ties")])

    def test_transfer(self):
        from probe_dupre_deeper_transfer import ARCHIVE
        raw = read(ARCHIVE)
        report = self.checked("transfer")
        self.assertEqual(digest(ARCHIVE),report["reference"])
        self.assertEqual(report["probe"],digest(Path("tools/probe_dupre_deeper_transfer.py")))
        for k in ("public","control","groups"): self.assertEqual(raw[k],report[k])
        self.assertEqual(set(self.trial.patch),set(report["arms"]))
        for k,r in report["arms"].items():
            self.assertEqual(self.work["builds"][k],r["build"])
            self.assertEqual((7,327,61218217),(len(r["games"]),r["summary"]["n"],r["summary"]["control"]))
            for field in ("n","less","more","control","work"):
                self.assertEqual(sum(g[field] for g in r["games"].values()),r["summary"][field])
            if k in self.trial.exact:
                parent = read(self.trial.parent.parent/"transfer.json")
                self.assertEqual(parent["arms"][self.trial.ref]["checks"],r["checks"])

    def test_timing_uses_identical_clock(self):
        data = self.checked("clock")
        self.assertEqual(set(self.trial.timed),set(data["stats"]))
        self.assertEqual(1,len({b["ticket"] for b in data["builds"].values()}))
        for name,entry in data["stats"].items():
            build = data["builds"][name]
            self.assertEqual(build["source"],self.work["builds"][name]["source"])
            self.assertEqual(build["search"],self.work["builds"][name]["compiler"]["binary"])
            all_rows,starts = [],[]
            for batch in BATCHES:
                b = data["batches"][batch+"/"+name]
                self.assertEqual(59,len(b["rows"]))
                roots = [r for r in b["rows"] if r["case"] in PACKED and not r["index"]]
                self.assertEqual(Counter(PACKED),Counter(r["case"] for r in roots))
                self.assertEqual(stats(roots),b["primary"])
                all_rows.extend(b["rows"])
                starts.extend(roots)
            self.assertEqual(stats(all_rows),entry["all"])
            self.assertEqual(stats(starts),entry["packed"])
            self.assertEqual(stats([r for r in starts if r["case"] in MIDDLE]),entry["middle"])
            seven = Counter(r["case"] for r in starts if r["depth"]>=7 and r["commit_us"]<=7000000)
            self.assertEqual({k:seven[k] for k in PACKED},entry["seven"])
            self.assertEqual(sorted(k for k in MIDDLE if seven[k]>=2),entry["majority"])
        self.assertTrue(all(not r["losses"] for r in data["immediate"].values()))


class TacticalOrder(SearchComparison,unittest.TestCase):
    recipe = "tactics"

    def test_less_work(self):
        seven = self.work["levels"]["seven"]
        self.assertEqual([80938230,71163547,74519626,65913135],
                         [seven[k]["groups"]["packed"]["total"]["resolutions"] for k in self.trial.arms])
        self.assertEqual([8476792,1275811,7389583,1301982],
                         [seven[k]["packed"]["wraith42"]["total"] for k in self.trial.arms])
        self.assertEqual((15,0),tuple(seven["alert"]["groups"]["packed"][k] for k in ("less","more")))
        self.assertEqual((20,1),tuple(seven["both"]["groups"]["packed"][k] for k in ("less","more")))
        self.assertEqual((163,783),tuple(self.work["replay"][k] for k in ("lines","actions")))

    def test_earlier_defense_and_one_extra_resolution(self):
        arms = self.checked("interrupts")["arms"]
        self.assertEqual({},arms["alert"]["diff"])
        for arm in ("history","both"):
            result = arms[arm]
            self.assertEqual(455,sum(map(len,result["unsafe"].values())))
            self.assertEqual({"delay.black.rook":{"lost":[206],"recovered":[]},
                              "delay.white.rook":{"lost":[],"recovered":list(range(160,196))}},result["diff"])
            self.assertTrue(all(not v["lost"] for v in result["original"].values()))

    def test_overall_gain_keeps_individual_regressions(self):
        outcome = self.checked("transfer")
        p = outcome["arms"]["both"]["summary"]
        self.assertEqual((32442259,264,60),tuple(p[k] for k in ("work","less","more")))
        self.assertEqual(640,outcome["replay"]["lines"])
        self.assertEqual(2733,outcome["replay"]["actions"])

    def test_repeated_success(self):
        stats = self.checked("clock")["stats"]
        for k,n in (("pv",0),("alert",3),("both",3)):
            self.assertEqual(n,stats[k]["seven"]["wraith42"])
        self.assertEqual(["bones24","gambit","italian","slime27","wraith43"],stats["both"]["majority"])
        self.assertEqual(2,stats["both"]["seven"]["bones24"])
        for arm in stats.values():
            self.assertEqual((177,6,0),tuple(arm["all"][k] for k in ("n","emergency","late")))


if __name__=="__main__":
    unittest.main()
