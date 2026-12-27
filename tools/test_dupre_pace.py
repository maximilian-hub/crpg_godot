"""Offline pacing decisions, completed answers and actual requests through commit."""
from collections import Counter
import unittest

from check_dupre_pace import ARCHIVE as GUARD, sources as guard_sources
from dupre_deeper import ROOT as DEPTH
from dupre_pace import TARGETS, WORK, estimate, sources, stop
from dupre_supplement import read
from time_dupre_pace import (ARCHIVE, BATCHES, HANDOFF_US, PACKED, compare_moves, sources as clock_sources,
                             summary, target_ok)


class Projection(unittest.TestCase):
    def test_parity_and_rounding(self):
        self.assertEqual(127,estimate([6,20,38]))
        self.assertEqual(200,estimate([4,20,40]))
        with self.assertRaises(ValueError): estimate([2,1,3])
        with self.assertRaises(ValueError): estimate([0,2,5])
        with self.assertRaises(ValueError): estimate([1,2])

    def test_floor_and_equality(self):
        r = dict(status="completed",iterations=[dict(resolutions=n) for n in (1,2,4,8,16,33,60)])
        self.assertIsNone(stop(r,0))
        self.assertIsNone(stop(r,66))
        self.assertEqual((6,66),stop(r,65))
        self.assertEqual((6,33),stop(r,32))
        self.assertEqual((5,32),stop(r,31))
        self.assertEqual((5,16),stop(r,16))
        self.assertEqual((5,16),stop(r,1))
        r["iterations"] = r["iterations"][:5]
        self.assertIsNone(stop(r,1))
        self.assertIsNone(stop(dict(status="unsupported"),99))

    def test_actual_published_values(self):
        f = dict(status="completed",depth=5,attempted=5,stop="target",resolutions=20,estimated_work=60,
                 iterations=[dict(resolutions=i) for i in [1,2,4,12,20]])
        target_ok(dict(forecast=f),21)
        for target in (0,20,60):
            with self.assertRaises(ValueError): target_ok(dict(forecast=f),target)
        for change in (dict(stop=""),dict(depth=4),dict(attempted=6),dict(estimated_work=59),
                       dict(status="partial_comparison"),dict(resolutions=21)):
            with self.assertRaises(ValueError): target_ok(dict(forecast=dict(f,**change)),21)

    def test_replay_spent_after_the_last_stamp(self):
        # Cannon 158's reply pays for a candidate win before the turn changes.
        counts = [62,232,3813,11692,103093,304951]
        f = dict(status="completed",stop="target",depth=6,attempted=6,resolutions=304952,
                 replay_work=3,verification="none",line=[{}]*5,value=999995,estimated_work=2688883,
                 iterations=[dict(resolutions=n) for n in counts])
        target_ok(dict(forecast=f),1_500_000)
        for change in (dict(value=100),dict(replay_work=0),dict(resolutions=304950),
                       dict(estimated_work=estimate(counts)),dict(verification="retained_win")):
            with self.assertRaises(ValueError): target_ok(dict(forecast=dict(f,**change)),1_500_000)


class Results(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = read(WORK)
        cls.base = DEPTH/cls.work["parent"]
        cls.arm = cls.work["arm"]

    def test_fixed_depth_and_target(self):
        w = self.work
        parent = read(self.base/"work.json")
        self.assertEqual(sources(self.base/"work.json"),w["sources"])
        self.assertEqual(TARGETS,w["targets"])
        self.assertEqual(w["shallow"],parent["levels"]["five"][self.arm]["rows"])
        profiles = w["profiles"]
        self.assertEqual(set(TARGETS),set(profiles))
        self.assertEqual(profiles["maximum"]["rows"],parent["levels"]["seven"][self.arm]["rows"])
        self.assertEqual(0,profiles["maximum"]["stopped"])
        self.assertGreaterEqual(w["fixed"]["requests"],profiles["quick"]["stopped"])
        for k,p in profiles.items():
            rows = p["packed"]
            self.assertEqual(set(PACKED),set(rows))
            self.assertEqual("won",rows["race"]["verify"])
            self.assertEqual(p["stopped"],sum(v["stop"]=="target" for v in rows.values()))
            self.assertEqual(p["total"],sum(v["work"] for v in rows.values()))
            self.assertEqual(p["depths"],Counter(str(v["depth"]) for v in rows.values()))
            self.assertCountEqual(p["changed"],[name for name,v in rows.items() if v["different"]])
            for name,r in rows.items():
                baseline = profiles["maximum"]["packed"][name]
                self.assertLessEqual(r["depth"],baseline["depth"])
                if r["depth"]==baseline["depth"]: self.assertEqual(baseline,r)
                if r["stop"]=="target":
                    self.assertIn(r["depth"],(5,6))
                    self.assertGreaterEqual(r["estimate"],TARGETS[k])
                else: self.assertIsNone(r["estimate"])

    def test_safety(self):
        g = read(GUARD)
        self.assertEqual(guard_sources(self.work["parent"]),g["sources"])
        self.assertEqual(2483,sum(g["limits"].values()))
        self.assertEqual(g["unsafe"],read(self.base/"interrupts.json")["arms"][self.arm]["unsafe"])
        self.assertEqual(dict(clock=48,cancel=64,work=48,targets=16),g["target"]["checks"])
        self.assertIn("-fsanitize=address,undefined",g["target"]["flags"])
        self.assertEqual(0,g["guard"]["checks"]["late"])
        self.assertEqual([35,24,186],[g["open"][k] for k in ("bounded","exact","ties")])
        self.assertEqual(self.work["edges"],g["edges"])
        self.assertEqual((144,8),(g["edges"]["count"],g["edges"]["malformed"]))

    def test_clock(self):
        c = read(ARCHIVE)
        self.assertEqual(clock_sources(),c["sources"])
        self.assertEqual(125000,HANDOFF_US)
        self.assertEqual(HANDOFF_US,c["handoff"])
        for field in ("library","source","search","unmodified","worker"):
            self.assertEqual(1,len({r[field] for r in c["builds"].values()}))
        self.assertEqual(3,len({r["ticket"] for r in c["builds"].values()}))
        actual = {}
        for k,target in TARGETS.items():
            build = c["builds"][k]
            self.assertEqual(self.work["build"]["source"],build["source"])
            self.assertEqual(self.work["build"]["compiler"]["binary"],build["search"])
            self.assertEqual(target,build["target"])
            s = summary(c["batches"],k)
            self.assertEqual(s,c["stats"][k])
            self.assertEqual(66,s["packed"]["n"])
            roots = {name:[] for name in PACKED}
            for b in BATCHES:
                jobs = c["batches"][b+"/"+k]["rows"]
                self.assertEqual(59,len(jobs))
                for row in jobs:
                    if row["case"] in roots and not row["index"]: roots[row["case"]].append(row)
                    if row["player"]=="emergency": continue
                    f = dict(row,iterations=[dict(resolutions=r[0]) for r in row["iterations"]],
                             resolutions=row["work"],line=row["forecast"])
                    if row["estimate"] is not None: f["estimated_work"] = row["estimate"]
                    target_ok(dict(forecast=f),target)
            self.assertEqual({3},set(map(len,roots.values())))
            actual[k] = dict(roots=roots)
        self.assertEqual(c["changed"],compare_moves(actual))
        self.assertFalse(any(r["losses"] for r in c["immediate"].values()))

    def test_depth_wait_and_misses(self):
        data = read(ARCHIVE)
        for profile,six,seven,total in (("maximum",63,57,133398514),
                                        ("balanced",63,39,26571321),
                                        ("quick",45,27,8982931)):
            stats = data["stats"][profile]
            self.assertEqual({"5":63,"6":six,"7":seven},stats["packed"]["completed"])
            self.assertEqual(total,stats["packed"]["cumulative_us"])
            self.assertEqual([6,0,177],[stats["all"][k] for k in ("emergency","late","n")])
        self.assertEqual(6,len(data["stats"]["balanced"]["majority"]["6"]))
        self.assertEqual(3,len(data["stats"]["quick"]["majority"]["6"]))
        self.assertEqual(["italian"],data["stats"]["balanced"]["overshoot"])
        self.assertEqual(["slime27"],data["stats"]["quick"]["overshoot"])
        self.assertEqual(1829009,data["stats"]["balanced"]["packed"]["p99_us"])
        self.assertEqual((350,1341),tuple(data["replay"][k] for k in ("lines","actions")))
        self.assertEqual(1288,sum(r["outcomes"] for r in data["immediate"].values()))

    def test_independent_review(self):
        from check_dupre_deeper_play import EVIDENCE
        from review_dupre_pace import ARCHIVE as CHALLENGE, sources
        data = read(CHALLENGE)
        self.assertEqual(sources(),data["sources"])
        self.assertEqual(data["proof"],read(EVIDENCE)["proof"])
        self.assertEqual(9,len(data["m4"]))
        for checks in data["m4"].values():
            self.assertEqual({"cannon158","promotion","race","cannon34","quarterly100"},set(checks))
            self.assertTrue(all(r["objective"] for r in checks.values()))
            self.assertTrue(checks["cannon158"]["predicted"])
            self.assertFalse(checks["promotion"]["predicted"])
            self.assertEqual([],checks["cannon34"]["friendly_special"])
        self.assertEqual(18,len(data["actual"]))
        self.assertFalse(any(r["losses"] for r in data["immediate"].values()))
        for k,r in data["actual"].items():
            self.assertEqual(("worker",7),(r["player"],r["depth"]))
            self.assertLessEqual(r["commit_us"],7_000_000)
            if k.endswith("/promotion"):
                self.assertTrue(r["promoted"])
            else: self.assertEqual("a6c8",r["move"])
        opposition = data["resistance"]
        self.assertEqual((36,180),tuple(opposition["forecasts"][k] for k in ("lines","actions")))
        self.assertEqual(12,len(opposition["children"]))
        for r in opposition["children"].values():
            self.assertEqual({"4","5","6"},set(r["table"]))
        replies = [r["move"] for k,r in opposition["children"].items() if k.startswith("wraith42.reply1.")]
        self.assertCountEqual(["d7a7","g4e6","e1f1"],replies)


if __name__=="__main__":
    unittest.main()
