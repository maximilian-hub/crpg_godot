"""Fast regression checks of the offline reaction evidence. No live cache required."""
from collections import Counter
from pathlib import Path
from statistics import median
import unittest

from check_dupre_native import compare
from dupre_handoff import chains, delayed
from dupre_mixed import boundaries, immediate, overlapping, pinned, positions
from dupre_rules_archive import before_wraith
from dupre_supplement import digest, read, sha
from run_dupre_mixed import ARCHIVE, prior, sources


class MixedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read(ARCHIVE)
        cls.checks = cls.archive["checks"]
        cls.proof = cls.checks["proof"]
        cls.previous = read(prior.ARCHIVE)["checks"]
        cls.play = cls.proof["play"]
        cls.moves = cls.play["decisions"]

    @before_wraith
    def test_inputs(self):
        compare(self.archive["sources"],sources())
        compare(read(prior.ARCHIVE)["sources"],prior.sources())
        compare(read(prior.SLIME/"checks.json")["sources"],prior.slime_sources())
        self.assertEqual(sha(chains()),self.previous["proof"]["inputs"])
        self.assertEqual(sha(immediate()[4:]+pinned()+boundaries()),self.proof["inputs"])
        self.assertEqual(len(positions()),15)

    def test_all_answers(self):
        self.assertEqual(self.proof["boards"],32)
        for data,counts in [(self.proof["rules"],(32,3238,21908,898)),(self.play["rules"],(47,3126,22245,606))]:
            self.assertEqual(tuple(data[k] for k in ("commands","transitions","events","rejections")),counts)
            self.assertEqual(sum(data["prompts"].values()),data["rejections"])
        self.assertEqual(self.proof["rules"]["prompts"],dict(split=232,raise_dead=404,engulf_release=180,promotion=82))

    def test_both_hit_orders(self):
        first = self.play["first_queued"]
        for label in ("pinned.","fixed.delayed."):
            for side in ("white","black"):
                hits = {v for k,v in first.items() if k.startswith(label) and k.endswith(side)}
                self.assertEqual(hits,{"raise_dead","split"})
            self.assertEqual(first[label+"mixed_before.black"],"raise_dead")
            for original in ("mixed_first","mixed_last"):
                self.assertEqual(first[label+original+".black"],"split")

    def test_clock_and_execution(self):
        names = set(positions()) | set(overlapping())
        names.update("reply."+k for k in positions() if k.startswith("delayed."))
        self.assertEqual(set(self.moves),names)
        self.assertEqual(set(self.archive["think_us"]),names)
        previous = set(self.previous["proof"]["unsupported"]) | set(delayed())
        self.assertEqual(len(previous),8)
        for k in previous:
            self.assertEqual(self.previous["interrupt"]["fallbacks"][k],"unsupported")
            self.assertNotIn(k,self.checks["regression"]["interrupt"]["fallbacks"])
        for k,row in self.moves.items():
            self.assertTrue(0<self.archive["think_us"][k]<=7000000)
            self.assertEqual(row["depth"],5)
            self.assertGreater(row["resolutions"],0)
            if k.startswith("impact."):
                continue
            side = k.split(".")[-1]
            other = "black" if side=="white" else "white"
            sequence = [(c["kind"],c["owner"]) for c in row["move"]["choices"]]
            if k.startswith("delayed."):
                self.assertEqual(sequence,[])
            elif k.startswith("mixed"):
                self.assertEqual(sequence,[("raise_dead",other)])
            else:
                self.assertEqual(sequence,[("split",side)]*2+[("raise_dead",other)])
        self.assertEqual(self.checks["search"]["root_scores"],425)
        self.assertEqual(self.checks["search"]["comparisons"],17)

    def test_order_matters(self):
        for key,score,last in (("impact.insertion",0,[5,4]),("impact.sorted",-10,[4,5])):
            row = self.moves[key]
            self.assertEqual(row["value"],score)
            choices = row["move"]["choices"]
            self.assertEqual([c["kind"] for c in choices],["split"]*2+["raise_dead"]*2)
            self.assertEqual(choices[-1]["option"],last)

    def test_partial_states(self):
        data = self.proof["resume"]
        self.assertEqual((data["pending"],data["switched"],data["answers"]),(785,513,2564))
        self.assertEqual(data["judgment"]["policies"],data["pending"])
        self.assertEqual(data["judgment"]["raise_values"],1356)
        self.assertEqual(set(self.proof["guards"]["malformed"]),
                         {"caller","capacity","duplicate","options","order","owner","priority","turn"})

    def test_equal_work(self):
        first,second = [read(ARCHIVE.parent/name) for name in ("cost.json","cost_repeat.json")]
        for key in ("old","queue","boards","inputs","decisions","commands","source"):
            self.assertEqual(first[key],second[key])
        self.assertEqual(first["source"],digest(Path("tools/measure_dupre_mixed.py")))
        self.assertEqual(first["queue"],self.archive["build"]["compiler"]["binary"])
        self.assertEqual(first["old"],read(prior.MATERIAL)["build"]["control"]["compiler"]["binary"])
        self.assertEqual((len(first["boards"]),first["commands"]),(19,1922267))
        for run in (first,second):
            self.assertEqual(len(run["pairs"]),6)
            for pair in run["pairs"]:
                self.assertEqual((len(pair["old"]),len(pair["queue"])),(19,19))
            self.assertEqual(run["ratio"],median(sum(p["queue"])/sum(p["old"]) for p in run["pairs"]))

    def test_regressions(self):
        data = self.checks["regression"]
        self.assertEqual(set(data["unchanged"]),{"repair","auto","release","load","play","prior"})
        for name,value in data["unchanged"].items():
            self.assertEqual(value,sha(self.previous[name]))
        interrupt = data["interrupt"]
        self.assertEqual(interrupt["count"],63)
        self.assertEqual(interrupt["stale"],self.previous["interrupt"]["stale"])
        self.assertEqual(Counter(interrupt["fallbacks"].values()),dict(deadline=2,missing=2,unsupported=2))
        for name in ("unsupported.wraith42","descendant.edge"):
            self.assertEqual(interrupt["fallbacks"][name],"unsupported")
        compare(self.previous["stress"],self.checks["stress"])


if __name__=="__main__":
    unittest.main()
