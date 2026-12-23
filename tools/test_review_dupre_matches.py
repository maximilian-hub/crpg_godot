import copy
import json
from pathlib import Path
import tempfile
import unittest

from review_dupre_matches import archive_notes, fixture, inventory, key, frame_reports


def example():
    move = {"color":"black","kind":0,"from":[0,0],"target":[1,1],"path":[[1,1]],"piece_id":"x"}
    ctx = {"seed":12,"dupre_settings":{"black":{"think_seconds":7},"white":{"think_seconds":15}}}
    before = {"current_turn":"black","pieces":[]}
    frame = {"ai":{"color":"black","brain_id":"dupre","selected":move.copy(),"pre_decision_context":{}},
             "action":move,"kind":"gameplay","position":{"current_turn":"white","pieces":[]},"context":ctx}
    return {"report":{},"build":{"platform":"test"},"frames":[{"kind":"baseline","position":before,"action":{}},frame]}


class ReviewTests(unittest.TestCase):
    def test_android_notes_archived_without_losing_replay_data(self):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            data = example()
            data["build"]["platform"] = " Android "
            data["created_utc"] = "2026-11-11T21:26:22"
            data["report"] = {"flagged_frame": 1, "note": "legacy judgment"}
            data["reports"] = [dict(data["report"], reasoning="new judgment")]
            self.assertEqual(frame_reports(data), [])
            original = json.dumps(data)
            file = folder / "renamed.crpggame"
            file.write_text(original)
            legacy = dict(data, build={})
            del legacy["reports"]
            (folder / "ANDROID_old.crpggame").write_text(json.dumps(legacy))
            records, summary = inventory(folder)
            self.assertEqual(file.read_text(), original)
            self.assertEqual(summary["unique_recorded_dupre_decisions"], 1)
            self.assertEqual(len(records), 2)
            self.assertNotIn("judgment", json.dumps([records,summary]))
            for row in summary["exports"]:
                self.assertEqual(row["annotation_status"], "archived")
                self.assertEqual(row["ai_turns"], 1)
                self.assertEqual(row["reports"], [])
            self.assertEqual(fixture(records["renamed"],"test",1),fixture(data,"test",1))

    def test_future_android_reviews_use_creation_time(self):
        data = example()
        data["build"]["platform"] = "Android"
        for stamp in ("2026-12-21T03:23:59", "2026-12-20T21:23:59-06:00", "", "bad date"):
            self.assertTrue(archive_notes(dict(data,created_utc=stamp),"renamed"))
        for stamp in ("2026-12-21T03:24:00","2026-12-21T03:24:00Z","2026-12-20T21:24:00-06:00"):
            self.assertFalse(archive_notes(dict(data,created_utc=stamp),"android_new"))
        data["created_utc"] = "2026-12-22T15:00:00"
        data["report"] = dict(flagged_frame=1,note="Check this sacrifice")
        self.assertEqual(frame_reports(data), [data["report"]])
        data["frames"].append(copy.deepcopy(data["frames"][1]))
        data["reports"] = [data["report"],dict(flagged_frame=2,note="Could decline")]
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            (folder / "android_new.crpggame").write_text(json.dumps(data))
            records, summary = inventory(folder)
            row, = summary["exports"]
            self.assertEqual(row["annotation_status"],"unreviewed")
            self.assertEqual(row["reports"], data["reports"])
            self.assertEqual(records["android_new"], data)

    def test_matching_laptop_record_keeps_its_own_notes(self):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            for platform in ["Android","macOS"]:
                data = example()
                data["build"]["platform"] = platform
                data["report"] = dict(flagged_frame=1, note=platform)
                (folder / (platform+".crpggame")).write_text(json.dumps(data))
            _, summary = inventory(folder)
            self.assertEqual(summary["unique_recorded_dupre_decisions"],1)
            android, laptop = summary["exports"]
            self.assertEqual(android["report"],{})
            self.assertEqual(laptop["reports"],[dict(flagged_frame=1,note="macOS")])
            self.assertEqual(laptop["annotation_status"],"unreviewed")

    def test_archived_games_are_not_ordinary_unflagged_samples(self):
        from study_dupre_alarm_frequency import cohort
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            for stem, platform in [("android_old",""), ("renamed","Android"), ("other","macOS")]:
                game = dict(build=dict(platform=platform), frames=[])
                (folder / (stem + ".crpggame")).write_text(json.dumps(game))
            game = dict(build=dict(platform="Android"), created_utc="2026-12-22T11:30:00", frames=[])
            (folder / "android_new.crpggame").write_text(json.dumps(game))
            self.assertEqual(cohort(folder), dict(counts=dict(exports=4,archived=2),cases=[]))

    def test_completion_results(self):
        """Optional integrity check, deliberately independent of timer thresholds."""
        import os
        from compare_dupre_completion import CASES, summarize
        folder = os.environ.get("DUPRE_COMPLETION_RESULTS")
        if not folder:
            self.skipTest("set DUPRE_COMPLETION_RESULTS to a completed six-fixture run")
        rows = summarize(Path(folder))
        self.assertEqual(len(rows), len(CASES)*2)
        for row in rows:
            self.assertEqual(len(row["samples"]), 3)
            for s in row["samples"]:
                self.assertEqual(s["audit"]["unsettled"], 0)
                self.assertFalse(s["audit"]["loss"], row["case"])
                self.assertEqual(len(s["audit"]["floor"]), 4)
                if s["verified"]:
                    self.assertGreaterEqual(s["first_exact_usec"], 0)
                    selected, = [r for r in s["roots"] if r["selected"]]
                    self.assertEqual(selected["phase"], "complete")
                    self.assertEqual(*selected["replies"])
        for n, _, _ in CASES[:4]:
            a, b = [json.loads((Path(folder)/f"{n}.fixed.{arm}.json").read_text())
                    for arm in ("breadth", "incumbent")]
            self.assertEqual(a["legal"], b["legal"])
            for r in (a, b):
                self.assertEqual(len(r["trace"]), 32)
                self.assertTrue(all(t["valid"] and t["complete"] for t in r["trace"]))

    def test_completion_fixture_corpus(self):
        from compare_dupre_completion import CASES, load_case
        for case in CASES:
            with self.subTest(case=case):
                fx = load_case(*case)
                ctx = fx["review_context"]
                self.assertEqual(fx["position"]["current_turn"], "black")
                self.assertIsInstance(ctx["settled_history"], list)
                self.assertLessEqual(len(ctx["settled_history"]), 12)
                self.assertTrue(ctx["own_actions"])
                self.assertTrue(int(ctx["rng_state"]))
                self.assertEqual(ctx["settings"]["think_seconds"], 5 if case[0] == "charge" else 7)

    def test_schedule_replay(self):
        """Optional integration check against a default paired scheduling run."""
        import os
        from compare_dupre_schedules import CAPS
        if not os.environ.get("DUPRE_SCHEDULE_RESULTS"):
            self.skipTest("set DUPRE_SCHEDULE_RESULTS to a completed comparison directory")
        folder = Path(os.environ["DUPRE_SCHEDULE_RESULTS"])
        def result(name, cap, arm):
            return json.loads((folder / f"{name}.{cap}.{arm}.json").read_text())
        for name, limits in CAPS.items():
            for cap in limits:
                with self.subTest(case=name, cap=cap):
                    b, f = [result(name, cap, arm) for arm in ["breadth", "finish"]]
                    self.assertEqual(b["performance"]["evaluated_reply_count"], f["performance"]["evaluated_reply_count"])
                    self.assertEqual(b["performance"]["invalid_root_candidates"], 0)
                    self.assertEqual(f["performance"]["invalid_root_candidates"], 0)
                    self.assertEqual(b["legal"], f["legal"])
                    if name != "summon" or cap != 141:
                        self.assertEqual(key(b["selected"]), key(f["selected"]))
                    if name == "win":
                        self.assertEqual(f["performance"]["evaluated_reply_count"], 0)
                        self.assertFalse(f["performance"]["unverified"])
        b, f = [result("summon", 141, arm) for arm in ["breadth", "finish"]]
        self.assertEqual(b["trace"][:140], f["trace"][:140])
        self.assertEqual(b["selected"]["target"], [2, 7])
        self.assertEqual(f["selected"]["target"], [4, 7])
        self.assertTrue(f["performance"]["unverified"])
        bonus = f["trace"][140]
        self.assertTrue(bonus["complete"] and bonus["valid"] and bonus["forcing"])
        self.assertEqual((bonus["from"], bonus["target"], bonus["path"]), ([7, 6], [5, 5], [[5, 5]]))
        self.assertEqual(result("summon", 142, "breadth")["trace"][141], bonus)
        later = result("summon", 157, "breadth")
        self.assertEqual(later["selected"]["target"], [4, 7])
        self.assertEqual(later["performance"]["refuted_root_candidates"], 4)

    def test_history_and_settings(self):
        data = example()
        data["frames"].extend([dict(kind="gameplay",position=data["frames"][0]["position"],ai={},action={}),
                               copy.deepcopy(data["frames"][1])])
        x = fixture(data,"test",3)
        self.assertEqual(x["position"]["current_turn"],"black")
        self.assertEqual(x["review_context"]["settings"]["think_seconds"],7)
        self.assertEqual(x["review_context"]["settled_history"],[data["frames"][1]["position"]])
        self.assertNotIn("rng_state",x["review_context"])
        self.assertEqual(x["review_context"]["own_actions"],[data["frames"][1]["action"]])
        data["frames"][2]["kind"]="edit"
        self.assertEqual(fixture(data,"test",3)["review_context"]["own_actions"],[])

    def test_identity_and_wrong_frame(self):
        data = example()
        with self.assertRaises(ValueError): fixture(data,"test",0)
        selected = data["frames"][1]["ai"]["selected"]
        selected["path"]=[[0,1],[1,1]]
        self.assertNotEqual(key(selected),key(data["frames"][1]["action"]))
        with self.assertRaises(ValueError): fixture(data,"test",1)

    def test_inventory_keeps_each_flag_once(self):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            data = example()
            data["frames"].append(copy.deepcopy(data["frames"][-1]))
            first = {"flagged_frame": 1, "note": "good"}
            second = {"flagged_frame": 2, "observed": "missed a capture"}
            for name, fields in [
                ("clean", {"report": {"flagged_frame": -1}, "reports": []}),
                ("legacy", {"report": first}),
                ("multi", {"report": first, "reports": [first, second]}),
            ]:
                (folder / (name + ".crpggame")).write_text(json.dumps(dict(data, **fields)))
            _, summary = inventory(folder)
            self.assertEqual([row["reports"] for row in summary["exports"]], [[], [first], [first, second]])
            self.assertEqual(summary["unique_recorded_dupre_decisions"], 2)

    def test_shared_prefix_and_divergence(self):
        with tempfile.TemporaryDirectory() as path:
            folder=Path(path)
            data=example()
            for i in range(3):
                data["report"]={"note":str(i)}
                if i==1: data["frames"].append(copy.deepcopy(data["frames"][-1]))
                if i==2: data["frames"][1]["position"]["current_turn"]="black"
                (folder/(str(i)+".crpggame")).write_text(json.dumps(data))
            _, summary=inventory(folder)
            self.assertEqual(summary["unique_recorded_dupre_decisions"],4)
            self.assertEqual(summary["exports"][0]["shared_prefix_frames"],{"1.crpggame":2,"2.crpggame":1})
            self.assertEqual([r["report"]["note"] for r in summary["exports"]],["0","1","2"])

    def test_review_results(self):
        """Optional integration check: validate a completed run, not a timing threshold."""
        import os
        from summarize_dupre_review import summarize
        if not os.environ.get("DUPRE_REVIEW_RESULTS"):
            self.skipTest("set DUPRE_REVIEW_RESULTS to a completed ten-case review directory")
        folder = Path(os.environ["DUPRE_REVIEW_RESULTS"])
        rows = summarize(folder)
        self.assertEqual(len(rows), 10)
        for row in rows:
            with self.subTest(case=row["name"]):
                self.assertTrue(row["fixed_repeat"])
                self.assertTrue(row["current_legal"])
                d=json.loads((folder/(row["name"]+".diagnostic.0.json")).read_text())
                legal={key(a) for a in d["legal"]}
                ranked={key(r["action"]) for r in d["ranked"]}
                short={key(a) for a in d["shortlist"]}
                self.assertTrue(short <= ranked <= legal)
                self.assertTrue(all(key(r["root"]) in short for r in d["examined"]))
                self.assertEqual(len(d["audit"]),len(legal))
                if row["name"]=="win":
                    self.assertTrue(next(r["win"] for r in d["audit"] if key(r)==key(d["selected"])))
                if row["name"]=="queen":
                    # Guard the interpretation of the fixture, not Dupre's
                    # current mistake. Later policy patches should change it.
                    roots=[r for r in d["audit"] if r.get("from")==[7,6]]
                    hit=next(r for r in roots if r["target"]==[7,5])
                    self.assertFalse(hit["win"])
                    self.assertEqual(hit["floor"][1],0)
                    self.assertTrue(any(r["floor"][1]>0 and r["unsettled"]==0 for r in roots))


if __name__ == "__main__":
    unittest.main()
