"""Fast checks of the Wraith desktop rehearsal. No installation required."""
from copy import deepcopy
import unittest

from dupre_supplement import read
from run_dupre_wraith_display import (ARCHIVE, ARMS, ENDING, LABELS, READINESS, WINS, check_repeat,
                                       compare_move, sources, validate_controls)


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.window = cls.data["rendered"]

    def test_provenance(self):
        self.assertEqual(self.data["sources"],sources())
        prior = read(READINESS)
        for k in ("six","seven"):
            for group in ("builds","libraries"):
                self.assertEqual(prior[group][k],self.data[group][k])
        self.assertEqual(self.data["libraries"]["risk"],read(WINS)["control"]["library"])
        self.assertEqual(3,len(set(self.data["builds"].values())))

    def test_replay_and_frame_accounting(self):
        replay = self.data["replay"]
        self.assertEqual(144,replay["primaries"])
        self.assertGreater(replay["actions"],replay["lines"])
        for mode in ("headless","rendered"):
            for arm,n in (("seven",23),("six",2),("risk",10)):
                run = self.data[mode][arm]
                self.assertEqual(n,len(run["decisions"]))
                self.assertEqual(sum(r["frames"]["frames"] for r in run["decisions"].values()),
                                 sum(v["frames"] for k,v in run["intervals"].items() if k!="settlement"))
                for r in run["decisions"].values():
                    self.assertEqual(r["late_us"],max(0,r["commit_us"]-7000000))
                    self.assertGreater(r["return_us"],0)
                    if r["player"]=="regular": continue
                    self.assertLessEqual(r["ticket_us"],r["commit_us"])
                    self.assertEqual(0 if r["limit"]==-1 and r["fallback"]=="deadline" and arm=="seven" else 1,r["calls"])

    def test_automatic_decisions_and_settlement(self):
        trace = self.data["automatic"]
        self.assertEqual([*ENDING,*reversed(ENDING)],[r["id"] for r in trace["runs"]])
        totals = trace["intervals"]
        self.assertEqual(sum(r["frames"] for r in trace["runs"]),sum(t["frames"] for t in totals.values()))
        self.assertEqual(sum(len(r["slow"]) for r in trace["runs"]),sum(t["over_50ms"] for t in totals.values()))
        for run in trace["runs"]:
            events = run["events"]
            self.assertEqual(["thinking","returned","commit","settled"]*5,[e[0] for e in events])
            self.assertEqual(run["durations_us"],[b[1]-a[1] for a,b in zip(events[::4],events[2::4])])
            self.assertTrue(all(0<t<=7000000 for t in run["durations_us"]))

    def test_no_unexpected_candidate_fallback(self):
        for mode in ("headless","rendered"):
            rows = self.data[mode]["seven"]["decisions"]
            self.assertEqual({"boundary.white/0":"unsupported","expire.white/0":"deadline",
                              "zero.white/0":"unverified_fallback","queen20/0":"unsupported king",
                              "giant22/0":"unsupported king"},
                             {k:r["fallback"] for k,r in rows.items() if r["fallback"]})
            self.assertEqual(18,sum(not r["fallback"] for r in rows.values()))
            for r in rows.values():
                if not r["fallback"]:
                    self.assertEqual(("worker",0,1),(r["player"],r["late_us"],r["calls"]))
            self.assertEqual("worker",rows["zero.white/0"]["player"])
            self.assertEqual("emergency",rows["expire.white/0"]["player"])
            self.assertEqual("white",rows["zero.white/0"]["winner"])
            self.assertEqual("black",rows["expire.white/0"]["winner"])
            self.assertEqual("regular",self.data[mode]["six"]["decisions"]["wraith42/0"]["player"])

    def test_published_deadline_misses(self):
        older = self.data["headless"]["risk"]["decisions"]
        self.assertEqual(["pass_raise.black/3"],[k for k,r in older.items() if r["fallback"]])
        missed = older["pass_raise.black/3"]
        self.assertEqual(("emergency","deadline",0), (missed["player"],missed["fallback"],missed["depth"]))
        self.assertGreater(missed["frames"]["max_us"],100000)
        self.assertGreater(missed["late_us"],0)
        self.assertTrue(all(r["late_us"]==0 for r in self.window["risk"]["decisions"].values()))
        for name in ("giant22/0","queen20/0"):
            self.assertGreater(self.window["seven"]["decisions"][name]["late_us"],0)

    def test_five_fresh_decisions_and_defender_recovery(self):
        for key in ENDING:
            earlier,current = [[self.window[arm]["decisions"][key+"/"+str(i)] for i in range(5)]
                               for arm in ("risk","seven")]
            for old,new in zip(earlier,current):
                compare_move(old,new,False)
            self.assertEqual([4,3,3,2,1],[r["depth"] for r in current])
            self.assertEqual(["retained_win"]*4+["won"],[r["verification"] for r in current])
            self.assertEqual([""]*4+[current[0]["actor"]],[r["winner"] for r in current])
            self.assertLess(sum(r["commit_us"] for r in current),sum(r["commit_us"] for r in earlier))
            recovery = self.window["seven"]["decisions"][key.replace("pass_raise","recover")+"/0"]
            self.assertEqual((5,"none",""),(recovery["depth"],recovery["verification"],recovery["winner"]))

    def test_takeovers_and_cancellation(self):
        controls = self.window["takeover"]["controls"]
        self.assertEqual(self.data["headless"]["takeover"]["controls"],controls)
        validate_controls(controls)
        for mode in ("headless","rendered"):
            stops = self.data[mode]["takeover"]["cancel"]
            self.assertEqual({"side.wraith43","reset.fork14"},set(stops))
            for v in stops.values(): self.assertTrue(0<v["handler_us"]<=v["idle_us"])
        for k in ("split","raise","promote.white","promote.black"):
            changed = deepcopy(controls)
            changed[k][0]["choices"][-1]["controller"] = "dupre_experimental"
            with self.assertRaises(ValueError): validate_controls(changed)

    def test_labels_and_screen_captures(self):
        labels = self.data["labels"]
        self.assertNotEqual(self.data["builds"]["seven"],labels["build"])
        self.assertEqual(set(LABELS),set(labels["images"]))
        rows = labels["decisions"]
        self.assertIn("Emergency move",rows["boundary.white/0"]["label"][1])
        self.assertIn("Test · 0 ply",rows["zero.white/0"]["label"][1])
        self.assertEqual("Using regular Dupré",rows["queen20/0"]["label"][1])
        for k in ("wraith43/0","boundary.white/0","zero.white/0"):
            compare_move(rows[k],self.window["seven"]["decisions"][k],True)
        for k in (*ARMS,"takeover"):
            self.assertEqual([2560,1600],self.window[k]["resolution"])

    def test_repeat_ignores_clocks_but_detects_stale_moves(self):
        trial = deepcopy(self.data)
        rows = trial["rendered"]["seven"]["decisions"]
        rows["fork14/0"]["commit_us"] += 10
        check_repeat(self.data,trial)
        rows["fork14/0"]["settled"] = "wrong"
        with self.assertRaises(ValueError): check_repeat(self.data,trial)


if __name__=="__main__":
    unittest.main()
