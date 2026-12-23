"""Fast checks of the frozen Wraith interruption study and its grading rules."""
from pathlib import Path
import tempfile
import unittest

from dupre_supplement import digest, read, sha
from dupre_wraith_limits import ROOT, PREVIOUS, boundaries, stage
from dupre_wraith_targets import apply, fingerprint
from run_dupre_wraith_limits import ARCHIVE, STOPS, grade, selected, sources
from probe_dupre_wraith_order import ARCHIVE as ORDER, PATCH
from probe_dupre_wraith_pair import ARCHIVE as PAIR, candidate


class WraithLimits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.fixed = cls.data["fixed"]
        cls.ticks = cls.data["ticks"]
        cls.risk = cls.data["exposed"]

    def test_staged_clocks(self):
        self.assertEqual(self.data["sources"],sources())
        builds = self.data["build"]
        self.assertEqual(builds["compiler"],read(PREVIOUS)["build"]["hints"]["compiler"])
        with tempfile.TemporaryDirectory() as folder:
            src = stage(Path(folder))
            self.assertEqual(fingerprint(src),builds["source"])
            apply(src,ROOT/"tick.patch")
            self.assertEqual(fingerprint(src),builds["clock_source"])
        self.assertNotEqual(builds["compiler"]["binary"],builds["clock"]["binary"])

    def test_safety_reference(self):
        ref = self.data["reference"]
        self.assertEqual((ref["boards"],ref["plans"],ref["work"],ref["direct"]),(124,1522,121302,34))
        self.assertEqual(set(ref["losses"]),set(self.risk))
        self.assertEqual(sum(map(len,ref["losses"].values())),64)
        self.assertEqual((len(self.risk),sum(r["limits"] for r in self.risk.values())),(12,1242))
        self.assertEqual({k:v[-1] for k,v in ref["stress"].items()},
                         {"pass_raise.white":8449245,"pass_raise.black":9367716})

    def test_zero_and_expiry(self):
        self.assertEqual(self.fixed["defenses"],sha(read(STOPS)["cases"]))
        for mode in ("zero","expired"):
            r = self.fixed[mode]
            self.assertEqual(r["status"],{"unverified_fallback":124})
            self.assertEqual(r["depth"],{"0":124})
            self.assertEqual((r["direct"],r["verified"]),(34,0))
            self.assertEqual(r["unsafe"],{k:1 for k in read(STOPS)["cases"]})
        self.assertEqual(self.fixed["work"]["count"],1819)
        self.assertEqual(sum(self.fixed["work"]["unsafe"].values()),24)

    def test_windows_of_danger(self):
        prior = read(STOPS)["cases"]
        for k,r in self.risk.items():
            intervals = []
            for i,(w,depth,status,move,safe) in enumerate(r["changes"]):
                self.assertEqual(not safe,move in self.data["reference"]["losses"][k])
                if not safe:
                    end = r["changes"][i+1][0] if i+1<len(r["changes"]) else r["limits"]
                    intervals.extend(range(w,end))
            if k.startswith("engulf_loss."):
                self.assertEqual(intervals,list(range(10,33)))
                self.assertEqual([a[2] for a in r["changes"]],
                    ["unverified_fallback","last_completed","unverified_fallback","last_completed"])
                self.assertTrue(any(not row[-1] for row in self.ticks[k]["changes"]))
            elif k in prior:
                self.assertEqual(intervals,list(range(prior[k]["first_safe"])))
            else:
                self.assertFalse(intervals)

    def test_verification_and_choices(self):
        self.assertEqual(len(self.ticks),46)
        winners = 0
        for r in self.ticks.values():
            last = r["changes"][-1]
            self.assertEqual((last[0],last[2]),(r["stops"],"completed"))
            if last[3]=="won":
                winners += 1
                self.assertEqual(last[1],1)
                self.assertEqual(r["changes"][-2][2:4],["last_completed","rejected"])
                self.assertEqual(last[0]-r["changes"][-2][0],1)
        self.assertEqual(winners,34)
        answers = self.fixed["answers"]
        for color in ("white","black"):
            p = answers["promotion."+color]
            self.assertEqual((p["first"],p["first_answers"],p["last"],p["policy"]),(5,4,"none",0))
            s = answers["split."+color]
            self.assertEqual((s["first"],s["first_answers"],s["last"],s["policy"]),(15,10,"rejected",50))
        for key in ("impact.insertion","impact.sorted"):
            self.assertEqual(answers[key]["first_answers"],4)

    def test_unsupported_search(self):
        guard = self.data["guard"]
        self.assertEqual(guard["minotaur"],8)
        self.assertEqual(set(guard["late"]),set(boundaries()))
        for k,p in boundaries().items():
            self.assertNotEqual(p["current_turn"],guard["late"][k]["owner"])

    def test_reject_bad_claims_and_routes(self):
        move = dict(piece_id="pawn",kind=0,target=[0,2],path=[[0,2]])
        truth = dict(id="test",plans=[dict(move=dict(move,promotion="queen"),pending=True,direct=False,safe=True)])
        self.assertTrue(selected(truth,move)["safe"])
        with self.assertRaises(ValueError): selected(truth,dict(move,path=[[1,1],[0,2]]))
        with self.assertRaises(ValueError): selected(truth,dict(move,promotion="rook"))
        s = dict(line=[move],status="unverified_fallback",value=None,iterations=[],tables=[[]],stop="work",
                 depth=0,attempted=1,root_rows=[],verification="none",resolutions=0,policy_choices=0,
                 promotion_work=dict(prompts=0,choices=0,pruned=0),assumptions=dict(samples={}),
                 extension=dict(resolutions=0,wins=0,nonwins=0,pending=0))
        grade(s,s,truth)
        for patch in (dict(value=0),dict(verification="won"),dict(depth=1),
                      dict(line=[dict(move,promotion="queen")]),dict(pair={})):
            with self.assertRaises(ValueError): grade(dict(s,**patch),s,truth)

    def test_archived_real_clocks(self):
        reports = [read(ROOT/(name+".json")) for name in ("pilot","deadlines","repeat")]
        total = lost = wins = verified = 0
        for timing in reports:
            self.assertEqual(timing["checks"],sha(self.data))
            self.assertEqual(len(timing["batches"]),2)
            for batch in timing["batches"]:
                self.assertEqual(set(batch),{"1","5","25","100","focus"})
                for k,r in batch.items():
                    self.assertEqual(r["count"],300 if k=="focus" else 124)
                    self.assertEqual(sum(r["depth"].values()),r["count"])
                    self.assertEqual(r["clock"]+r["status"].get("completed",0),r["count"])
                    self.assertLessEqual(r["verified"],r["direct"])
                    total += r["count"]
                    lost += sum(r["unsafe"].values())
                    wins += r["direct"]
                    verified += r["verified"]
        self.assertEqual((total,lost,wins,verified),(4776,1,816,815))
        focus = reports[1]["batches"][0]["focus"]
        self.assertEqual(focus["unsafe"],{"delay.white":1})
        self.assertEqual(focus["min_work"]["delay.white"],153)

    def test_candidate_order(self):
        info = read(ORDER)
        for f,h in info["files"].items(): self.assertEqual(h,digest(Path(f)))
        with tempfile.TemporaryDirectory() as folder:
            src = stage(Path(folder))
            apply(src,PATCH)
            self.assertEqual(fingerprint(src),info["compiler"]["source"])
        self.assertEqual(info["positions"],134)
        self.assertEqual(len(info["risk"]),22)
        self.assertEqual(sum(len(r["saves"]) for r in info["risk"].values()),110)
        losses = {k:r["losses"] for k,r in info["risk"].items() if r["losses"]}
        self.assertEqual(losses,{"engulf_loss."+c+".mirror":list(range(23,38)) for c in ("white","black")})
        self.assertEqual(info["risk"]["delay.white"]["saves"],list(range(139,157)))
        for side in ("white","black"):
            name = "engulf_loss."+side
            self.assertEqual(info["risk"][name]["saves"],list(range(12,33)))
            run = info["retained"]["pass_raise."+side]
            self.assertEqual(run["cutoffs"],0)
            self.assertEqual(len(run["turns"]),5)
            self.assertEqual(len({a["actor"] for a in run["turns"]}),1)


    def test_order_after_two_plies(self):
        data = read(PAIR)
        for f,h in data["files"].items(): self.assertEqual(h,digest(Path(f)))
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(fingerprint(candidate(Path(folder))),data["build"]["source"])
        self.assertEqual(data["inputs"],read(ORDER)["inputs"])
        self.assertEqual(set(data["risk"]),set(read(ORDER)["risk"]))
        self.assertEqual(sum(r["limits"] for r in data["risk"].values()),2483)
        self.assertFalse(any(r["losses"] for r in data["risk"].values()))
        windows = {"delay.white":(139,157),"delay.white.mirror":(131,149),
                   "delay.white.bishop":(160,176),"delay.white.rook":(220,236)}
        self.assertEqual(set(data["changed"]),set(windows))
        self.assertEqual({k:r["saves"] for k,r in data["risk"].items() if r["saves"]},
                         {k:list(range(*v)) for k,v in windows.items()})
        self.assertIn(153,data["risk"]["delay.white"]["saves"])


if __name__=="__main__":
    unittest.main()
