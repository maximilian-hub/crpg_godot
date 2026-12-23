"""Fast checks on the preview review and opening trial. No private games required."""
import unittest
from pathlib import Path

from dupre_native_controls import unit, position
from dupre_supplement import digest, read
from probe_dupre_opening import ROOT, choose
from run_dupre_native_worker import ARCHIVE, sources
from run_dupre_native_promotion import PATCH, captures, prompt_tasks
from test_dupre_preview import files


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        self.rook = unit("rook", "black", 0, 0)
        self.knight = unit("knight", "black", 0, 6)
        self.board = position("black", [self.rook, self.knight])
        self.table = [dict(bound="exact", value=0, action=dict(piece_id=p["id"], kind=0,
                      target=square, path=[square], **{"from": p["coordinate"]}))
                      for p, square in [(self.rook, [0, 1]), (self.knight, [2, 5])]]

    def test_true_tie_and_no_change_to_score(self):
        first, other, ties = choose(self.board, self.table)
        self.assertEqual((first, other, ties), (self.table[0]["action"], self.table[1]["action"], 2))
        self.table[1]["value"] = -1
        self.assertEqual(choose(self.board, self.table), (first, first, 1))
        self.table[1]["bound"] = "upper"
        with self.assertRaises(ValueError):
            choose(self.board, self.table)

    def test_protect_captures_and_special_moves(self):
        self.board["pieces"].append(unit("pawn", "white", 0, 1))
        first = self.table[0]["action"]
        self.assertEqual(choose(self.board, self.table), (first, first, 2))
        self.board["pieces"].pop()
        for move in [dict(kind=1), dict(promotion="queen"), dict(path=[[1,0],[0,1]])]:
            self.table[0]["action"] = dict(first, **move)
            self.assertEqual(choose(self.board, self.table)[1], self.table[0]["action"])
        self.table[0]["action"] = first
        self.knight["has_moved"] = True
        self.assertEqual(choose(self.board, self.table), (first, first, 2))


class ReviewTests(unittest.TestCase):
    def test_evidence(self):
        for name, expected in read(ROOT/"protocol.json")["sources"].items():
            self.assertEqual(digest(Path(name)), expected, name)

    def test_worker(self):
        archive = read(ARCHIVE)
        report = read(ROOT/"worker.json")
        self.assertEqual(report["protocol"], archive["protocol"])
        self.assertEqual(report["protocol"]["sources"], sources())
        self.assertEqual(report["repair"]["patch"], digest(PATCH))
        self.assertEqual(report["mirrors"], archive["mirrors"])
        self.assertEqual(report["reference"], archive["reference"])
        self.assertEqual(report["interruptions"], [30, 30])
        self.assertEqual(report["stress"], archive["stress"])
        self.assertEqual([t["decisions"] for t in report["trials"]], [t["decisions"] for t in archive["trials"]])
        self.assertEqual((len(captures()), len(prompt_tasks())), (26, 6))
        rules = report["repair"]["rules"]
        self.assertEqual([rules[k] for k in ("transitions", "events", "choices", "rejections")],
                         [1258, 8702, 1232, 290])
        desktop = report["desktop"]
        self.assertEqual(desktop["files"], files())
        self.assertEqual((desktop["observations"], desktop["resets"], desktop["rendered"]), (15, 12, False))

    def test_recoveries(self):
        data, worker = read(ROOT/"review.json"), read(ROOT/"worker.json")
        self.assertEqual((data["actions"], data["flags"], data["unchanged"]), (657, 16, 313))
        self.assertEqual(data["depths"], {"0":14, "1":3, "4":1, "5":309})
        for name in ("recovery_us", "recovery_repeat_us"):
            self.assertEqual(set(worker[name]), set(data["recovered"]))
            self.assertTrue(all(0 < us <= 7000000 for us in worker[name].values()))
        self.assertEqual(sum(r["played"] != r["new"] for r in data["recovered"].values()), 12)
        follow_up = data["follow_up"]["2.80"]
        self.assertIn(data["recovered"]["2.80"]["new"], follow_up["best"])
        self.assertNotIn(data["recovered"]["2.80"]["played"], follow_up["best"])
        self.assertEqual((follow_up["legal"], follow_up["leaders"]), (82, 3))

    def test_development_did_not_advance(self):
        review = read(ROOT/"review.json")
        self.assertEqual(review["openings"]["totals"], dict(positions=49, multiple=35, changed=5, sides={"black":49}))
        data = read(ROOT/"opening.json")
        self.assertFalse(data["advance"])
        for d, hits in (("3",52), ("4",50)):
            group = data["children"][d]["totals"]
            self.assertEqual((group["positions"], group["changed"], group["old"]["hits"]), (63, 0, hits))
            self.assertEqual(group["old"], group["new"])
        for v in data["mirrors"].values():
            self.assertTrue(all(r["side"] == "white" for r in v["changes"]))


if __name__ == "__main__":
    unittest.main()
