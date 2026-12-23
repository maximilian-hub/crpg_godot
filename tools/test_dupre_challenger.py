"""Consistency tests for the committed experiments. No matches or editor import needed."""
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from challenge_dupre_lines import BRANCH
from dupre_supplement import digest, invoke, load_inputs, move, read, save, sha
from grade_dupre_challenger import LIVE, control, native
from run_dupre_challenger import TRIALS, play, stable
from run_dupre_planning_exam import engine


class ChallengerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read("tools/dupre_challenger_results.json")
        cls.lines = read("tools/dupre_challenger_lines.json")
        cls.cases = {c["id"]:c for c in load_inputs(check_local=False)[0]["cases"]}

    def test_panel(self):
        actual = set(self.report["cases"])
        expected = set(self.cases) | set(read("tools/dupre_m4_protocol.json")["panel"])
        self.assertEqual(actual,expected)
        self.assertEqual(self.report["live"],digest(LIVE))
        self.assertEqual(self.report["protocol"]["trials"], [list(t) for t in TRIALS])
        self.assertEqual(self.lines["protocol"],sha(self.report["protocol"]))
        for rows in self.report["cases"].values():
            self.assertEqual([r["trial"] for r in rows], [t[0] for t in TRIALS])

    def test_fixed(self):
        commits = self.report["commits"]
        self.assertEqual(commits["fixed1"]["stable"],commits["fixed2"]["stable"])
        for rows in self.report["cases"].values():
            a,b = [stable(r) for r in rows[:2]]
            a.pop("trial")
            b.pop("trial")
            self.assertEqual(a,b)
            self.assertLessEqual(a["resolutions"],256)

    def test_iteration_contract(self):
        for rows in self.report["cases"].values():
            for r in rows:
                self.assertEqual(len(r["iterations"]),r["depth"])
                self.assertIn(r["stop"],["","work","clock"])
                prev = 0
                for i,it in enumerate(r["iterations"],1):
                    self.assertEqual(i,it["depth"])
                    self.assertLessEqual(len(it["line"]),i)
                    self.assertTrue(len(it["line"]) == i or it["line"][-1]["winner"])
                    self.assertLess(prev,it["resolutions"])
                    prev = it["resolutions"]
                    self.assertLessEqual(prev,r["resolutions"])
                    if r["trial"].startswith("seven"): self.assertLessEqual(it["ready_us"],7000000)
                if "fallback_line" in r:
                    self.assertIsNone(r["value"])
                    self.assertIn(r["status"],["all_refuted","unverified_fallback"])
                else:
                    last = r["iterations"][-1]
                    self.assertEqual(r["value"],last["score"])
                    self.assertEqual(native(r["played"]),native(last["line"][0]))
                    self.assertIn(r["status"],["last_completed","completed"])

    def test_proof_and_played_prompt(self):
        for name,case in self.cases.items():
            for r in self.report["cases"][name]:
                self.assertEqual(r["proof"],sha([name,r["played"]]))
                self.assertEqual(r["move"],move(r["played"]))
                proof = self.report["replies"][r["proof"]]
                follow = r.get("follow")
                self.assertEqual(r["passed"],control(case,r,proof,follow)["passed"])
                if follow and r["passed"]:
                    # A proposed move, or a legal but unplayed option, earns nothing.
                    fake = deepcopy(r)
                    fake["played"]["choices"] = []
                    self.assertFalse(control(case,fake,proof,follow)["passed"])
                    self.assertFalse(control(case,r,proof,None)["passed"])

    def test_interventions_start_with_real_moves(self):
        live = read(LIVE)["runs"]
        for tag,record in self.lines["lines"].items():
            arm,name,key,reply = tag.split(".")
            if arm=="live":
                roots = [r["path"] for t,rows in live.items() if t.startswith("seven") for r in rows if r["id"]==name]
            elif arm=="uncapped":
                roots = [self.lines["uncapped"][name]["played"]]
            else:
                roots = [r["played"] for r in self.report["cases"][name][2:]]
            line = record["line"]
            self.assertIn(line[0],roots)
            self.assertEqual(key,sha(line[0])[:12])
            self.assertEqual(move(line[1]).split("=")[0],reply)
            self.assertEqual(line[2::2],[r["played"] for r in record["turns"]])
            if reply=="@b3e3": self.assertTrue(record["projectile"] and (record["landed"] or record["winner"]))

    def test_evasion_changes_only_after_first_response(self):
        experiment = read("tools/dupre_challenger_evasion.json")
        self.assertEqual(experiment["original"],sha(self.lines))
        self.assertEqual(set(experiment["lines"]),{k for k in self.lines["lines"] if k.endswith(".@b3e3")})
        for key,r in experiment["lines"].items():
            self.assertEqual(r["line"][:3],self.lines["lines"][key]["line"][:3])
            self.assertEqual(move(r["line"][3]).split("=")[0],"b3b4")
            self.assertEqual(r["line"][2::2],[x["played"] for x in r["turns"]])
            self.assertTrue(r["landed"] or r["winner"])

    def test_every_immediately_surviving_escape_gets_played(self):
        extra = read("tools/dupre_challenger_escapes.json")
        self.assertEqual(extra["original"],sha(self.lines))
        replies = set()
        for row in extra["audit"]:
            self.assertFalse(row["failed"])
            if row["status"]=="survives":
                self.assertEqual(row["settled"],row["total"])
                replies.add(move(row["action"]))
            else:
                self.assertEqual(row["status"],"lost")
                self.assertTrue(row["witness"])
        self.assertEqual(replies,{k.split(".")[-1] for k in extra["lines"]})
        for key,r in extra["lines"].items():
            tag,reply = key.rsplit(".",1)
            self.assertEqual(r["line"][:3],self.lines["lines"][tag]["line"][:3])
            self.assertEqual(move(r["line"][3]).split("=")[0],reply)
            self.assertEqual(r["line"][2::2],[x["played"] for x in r["turns"]])
            self.assertTrue(r["landed"] or r["winner"])

    @unittest.skipUnless(os.environ.get("GODOT"),"Set GODOT for the real mortar timeout")
    def test_completed_defense_survives_timeout(self):
        # Keep the pre-fix evidence. Build the board by replay, without a
        # second copy of a historical game or an answer in the play request.
        godot = os.environ["GODOT"]
        extra = read("tools/dupre_challenger_escapes.json")
        record, = [v for k,v in extra["lines"].items() if k.endswith(".b3b2")]
        prefix = record["line"][:6]
        old = record["turns"][-1]
        self.assertEqual((old["status"],old["played"]["winner"]),("unverified_fallback","black"))
        start = load_inputs(check_local=False)[1]["mortar119"]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            request = dict(id="impact",position=start["position"],actions=prefix[::2],
                           replies=[move(a) for a in prefix[1::2]])
            board, = invoke(godot,folder,"grade",[request],script=BRANCH)
            self.assertEqual(board["line"],prefix)
            fx = folder/"impact.json"
            save(fx,dict(schema="crpg_dupre_fixed_work_fixture",position=board["position"],
                         source=dict(record="mortar119",frame=119)))
            audit = engine(godot,folder,fx,"last-defense")["roots"]
            self.assertEqual(len(audit),84)
            self.assertTrue(all(r["status"]=="lost" and not r["failed"] for r in audit))
            delayed = {move(r["action"]) for r in audit if r["total"]}
            self.assertEqual(delayed,{"e3d4","e3d3"})
            context = dict(start["context"])
            context["own_actions"] = context["own_actions"] + prefix[::2]
            context["settled_history"] = (context["settled_history"] + board["own_history"])[-12:]
            limits = [it["resolutions"]+1 for it in old["iterations"][1:]] + [old["resolutions"]]
            inputs = [dict(id=str(n),position=board["position"],context=context,ms=-1,work=n,depth=5,staged=False)
                      for n in limits]
            for r,d in zip(play(godot,folder/"plays",inputs),[2,3,3]):
                s = r["search"]
                self.assertEqual((s["depth"],s["stop"],s["status"]),(d,"work","last_completed"))
                self.assertEqual((s["line"],s["value"]),(old["iterations"][d-1]["line"],-999998))
                self.assertIn(move(r["played"]),delayed)
                self.assertFalse(r["played"]["winner"])


if __name__=="__main__":
    unittest.main()
