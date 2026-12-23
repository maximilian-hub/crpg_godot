"""Compact resolver regression checks. Full oracle comparison is in run_dupre_native_settlement.py."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from check_dupre_native import ROOT, compare, frozen
from dupre_native_controls import position, unit
from dupre_settlement_controls import shot
from dupre_supplement import read, sha
from run_dupre_native_settlement import SOURCES, compare_pack, compile_driver, native, panels


def control(units, move, hazard=None):
    p = position("white", units)
    if hazard:
        p["autonomous_entities"] = [hazard]
    state = dict(position=p, piece_order=[u["id"] for u in units], last_move={}, passes=0, sequence=0,
                 choice=None, context={}, queue=[], fool={}, socratic="", victory="",
                 socratic_turns=dict(white=0, black=0))
    target = move[1]
    cmd = dict(action={"piece_id":units[-1]["id"], "kind":0, "color":"white",
                       "from":move[0], "target":target, "path":[target]})
    return dict(state=state, commands=[cmd])


class SettlementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = frozen()
        cls.report = read(ROOT/"settlement.json")

    def test_saved_runs(self):
        self.assertEqual(self.report["protocol"]["probes"], {k:sha(v) for k,v in panels(self.data).items()})
        self.assertEqual(set(self.report["builds"]), {"release","sanitized"})
        results = self.report["checks"]
        self.assertEqual(results["frozen"]["outputs"], sha(self.data["rules"]))
        self.assertEqual(results["frozen"]["counts"]["transitions"], 182)
        self.assertEqual(results["resume"]["states"], 4)
        for key, counts in (("targeted", (28,32,178,4)), ("interior", (116,260,265,0)),
                            ("synthetic", (245,499,1053,11))):
            self.assertEqual(tuple(results[key][k] for k in ("sampled","commands","transitions","dual_prompts")),counts)
        self.assertEqual(results["interior"]["by_ply"], {"1":19,"2":29,"3":58,"-1":10})

    def test_native(self):
        if not (shutil.which(os.environ.get("CXX","clang++")) and shutil.which("pkg-config") and
                subprocess.call(["pkg-config","--exists","libcjson"])==0):
            self.skipTest("Native test requires C++17 and pkg-config libcjson")
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            exe, _ = compile_driver(folder, False, sources=SOURCES, name="replay")
            compare(self.report["checks"]["frozen"], compare_pack(exe, self.data, folder))
            self.unsupported(exe)
            self.resume(exe)

    def unsupported(self, exe):
        # Do not expose a partially resolved win, board or event stream when
        # a promotion also queues a reaction or a mortar interrupts turn entry.
        kings = [unit("classic_king","white",7,4), unit("necromancer_king","black",0,4)]
        promotion = control(kings+[unit("knight","black",0,3), unit("pawn","white",1,2)], ([1,2],[0,3]))
        interrupted = control(kings+[unit("rook","white",3,4), unit("pawn","white",6,0)],
                              ([6,0],[5,0]), shot("black",11,[3,3]))
        rows = native(exe, "samples", [promotion, interrupted])
        for row in rows:
            self.assertEqual(row[0]["status"], "unsupported")
            self.assertTrue(row[0]["unchanged"])
            self.assertEqual(row[0]["events"], [])

    def resume(self, exe):
        tasks, expected = [], []
        for case in self.data["rules"]:
            for step in case["lines"]["forecast"]:
                if not step["state"]["choice"]:
                    continue
                state = dict(step["state"])
                del state["legal"]
                answers = [step["rejected"], *step["answers"]]
                tasks.append(dict(state=state, commands=[a["command"] for a in answers]))
                expected.append(answers)
        self.assertEqual(len(tasks), 3)
        compare(expected, native(exe, "samples", tasks), "resume")


if __name__=="__main__":
    unittest.main()
