"""Recorded-position regression; set GODOT to a Godot 4 executable to run."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from compare_dupre_completion import BOUND_CASES, load_case, read_trial
from review_dupre_matches import key


@unittest.skipUnless(os.environ.get("GODOT"), "set GODOT for recorded-position integration test")
class CheckedDefenseReplay(unittest.TestCase):
    def test_wraith_frame_14(self):
        fixture = load_case(*next(case for case in BOUND_CASES if case[0] == "wraith"))
        retreat = {"kind": 0, "from": [0, 4], "target": [1, 3], "path": [[1, 3]]}
        capture = {"kind": 0, "from": [0, 3], "target": [1, 2], "path": [[1, 2]]}
        with tempfile.TemporaryDirectory() as directory:
            d = Path(directory)
            (d/"input.json").write_text(json.dumps(fixture))
            cmd = [os.environ["GODOT"], "--headless", "--path", ".", "--log-file", str(d/"run.log"),
                   "--script", "res://tools/benchmark_dupre_fixture.gd", "--", "--fixture="+str(d/"input.json")]
            (d/"choices.json").write_text(json.dumps([retreat,capture]))
            audited = {key(x): x for x in read_trial(cmd + ["--mode=audit", "--audit-choices="+str(d/"choices.json")])["audit"]}
            self.assertTrue(all(not row["loss"] and not row["unsettled"] for row in audited.values()))
            self.assertEqual(audited[key(retreat)]["material_reply"]["target"], [0, 0])
            self.assertEqual(audited[key(retreat)]["floor"], [4, 1, -7, 1])
            self.assertEqual(audited[key(capture)]["floor"], [4, 1, 0, 2])
            for cap in [24, 70]:
                run = read_trial(cmd + ["--mode=schedule", "--schedule=breadth", f"--reply-budget={cap}"])
                with self.subTest(cap=cap):
                    self.assertEqual(run["performance"]["covered_reply_count"], cap)
                    self.assertTrue(run["performance"]["unverified"])
                    self.assertFalse(run["performance"]["exact_root_candidates"])
                    by_move = {key(c["action"]): c for c in run["candidates"]}
                    witness = by_move[key(retreat)]["checker_took_major"]
                    self.assertEqual((witness["checker"],witness["major"],witness["net_material_loss"]),
                                     ("piece_26","piece_1",5))
                    defense = by_move[key(capture)]
                    if cap == 24:
                        self.assertFalse(defense["forcing_coverage_complete"])
                        self.assertNotIn("avoided_checker_capture", defense)
                    else:
                        self.assertTrue(defense["forcing_coverage_complete"])
                        self.assertEqual(key(run["selected"]), key(capture))
                        self.assertEqual(defense["avoided_checker_capture"], witness)
