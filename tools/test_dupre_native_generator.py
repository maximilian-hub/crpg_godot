"""Replay the native generator against the frozen oracle. No game files or editor required."""
from copy import deepcopy
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from check_dupre_native import ROOT, compare, frozen, legal_panel
from dupre_native_controls import invalid_inputs, submissions, synthetic, targeted
from dupre_supplement import read, sha
from run_dupre_native_generator import compile_driver, counts, inspect, run


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = frozen()
        cls.states, cls.actions = legal_panel(cls.data["rules"])
        cls.report = read(ROOT/"generator.json")
        cls.checks = cls.report["checks"]

    def test_saved_comparison(self):
        compare(self.checks["frozen"], counts(self.states, self.actions))
        self.assertEqual(self.report["protocol"]["probes"], sha(targeted()+synthetic()))
        self.assertEqual(set(self.report["builds"]), {"release", "sanitized"})
        self.assertEqual(self.checks["public_roots"]["actions"], 92)
        self.assertEqual(set(invalid_inputs(self.states)), set(self.checks["rejected_states"]))
        tests, answers = submissions(self.states, self.actions)
        self.assertEqual(self.checks["submitted"], dict(accepted=165, rejected=1654,
                         inputs=sha(tests), answers=sha(answers)))
        for key, expected in (("targeted", (30, 737, 469)), ("synthetic", (256, 8381, 2277))):
            panel = self.checks[key]
            self.assertEqual((panel["states"], panel["actions"], panel["abilities"]), expected)

    def test_native(self):
        compiler = os.environ.get("CXX", "clang++")
        if not (shutil.which(compiler) and shutil.which("pkg-config") and
                subprocess.call(["pkg-config", "--exists", "libcjson"]) == 0):
            self.skipTest("Native test requires C++17 and pkg-config libcjson")
        with tempfile.TemporaryDirectory() as folder:
            exe, _ = compile_driver(Path(folder), False)
            self.round_trips(exe)
            self.rejections(exe)
            self.stale_command(exe)

    def round_trips(self, exe):
        # Interleave empty lists and live positions. Input order cannot supply a move hint.
        states, lists = self.states[::-1], self.actions[::-1]
        actual, _ = inspect(exe, states, lists)
        compare(lists, actual)
        roots = [r["initial"] for r in self.data["rules"]]
        inspect(exe, [r["position"] for r in roots], [r["legal"] for r in roots], "public")
        # Shuffling insertion order leaves row-major generation intact.
        changed = deepcopy(self.states[0])
        changed["piece_order"].reverse()
        changed["position"]["random_states"]["lunacy"] = "-9223372036854775808"
        inspect(exe, [changed], [self.actions[0]])

    def rejections(self, exe):
        invalid = invalid_inputs(self.states)
        results, _ = run(exe, "controls", list(invalid.values()))
        for name, row in zip(invalid, results):
            self.assertEqual(set(row), {"error"}, name)
        tasks, expected = submissions(self.states, self.actions)
        rows, _ = run(exe, "controls", tasks)
        compare(expected, [r["accepted"] for r in rows])

    def stale_command(self, exe):
        # Valid square and path, wrong identity after promotion. Reusing the
        # pawn ID must fail even though the knight can execute this command.
        tasks = []
        for row in self.data["rules"]:
            if not row["id"].startswith("knight_"):
                continue
            before, promotion, finish = row["lines"]["forecast"]
            state = dict(promotion["state"])
            del state["legal"]
            move = finish["command"]["action"]
            old = dict(move, piece_id=before["command"]["action"]["piece_id"])
            tasks.append(dict(state=state, commands=[old, move]))
        rows, _ = run(exe, "controls", tasks)
        self.assertEqual([r["accepted"] for r in rows], [[False, True], [False, True]])


if __name__ == "__main__":
    unittest.main()
