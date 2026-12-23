"""Fast checks on mobility decisions and evidence. Does not open saved matches."""
import unittest
from pathlib import Path

from dupre_mobility import DESIGN, ROOT, choose, starts
from dupre_mobility_leaf import primary
from dupre_rules_archive import before_wraith
from dupre_supplement import digest, read
from probe_dupre_mobility import replies, verdict


class MobilityRule(unittest.TestCase):
    def setUp(self):
        self.actions = [dict(piece_id="rook", kind=0, target=[0,1], path=[[0,1]], **{"from":[0,0]}),
                        dict(piece_id="pawn", kind=0, target=[2,4], path=[[2,4]], **{"from":[1,4]})]
        self.row = dict(id="test", start=dict(count=10),
                        moves=[dict(action=a, mobility=n) for a,n in zip(self.actions, [10,14])])
        self.table = [dict(action=a, value=10, bound="exact") for a in self.actions]

    def pick(self):
        return choose(self.row, self.table)["after"]

    def test_development_by_other_piece(self):
        self.assertEqual(self.pick(), self.actions[1])
        self.row["moves"][1]["mobility"] = 10
        self.assertEqual(self.pick(), self.actions[0])

    def test_keep_captures_and_forced_results(self):
        del self.row["moves"][0]["mobility"]
        self.assertEqual(self.pick(), self.actions[0])
        self.row["moves"][0]["mobility"] = 10
        del self.row["moves"][1]["mobility"]
        self.assertEqual(self.pick(), self.actions[0])
        self.row["moves"][1]["mobility"] = 14
        for r in self.table:
            r["value"] = 999997
        self.assertEqual(self.pick(), self.actions[0])

    def test_protect_promotion_and_unequal_score(self):
        self.table[1]["action"] = dict(self.actions[1], promotion="rook")
        self.assertEqual(self.pick(), self.actions[0])
        self.table[1]["action"] = self.actions[1]
        self.table[1]["value"] = 0
        self.assertEqual(self.pick(), self.actions[0])

    def test_incomplete_or_unconfirmed(self):
        self.table[1]["bound"] = "upper"
        with self.assertRaises(ValueError):
            self.pick()
        self.table.pop()
        with self.assertRaises(ValueError):
            self.pick()

    def test_duplicate_route_is_still_a_legal_command(self):
        self.row["moves"].append(self.row["moves"][1])
        self.table.append(self.table[1])
        self.assertEqual(self.pick(), self.actions[1])
        self.row["moves"][-1] = dict(self.row["moves"][-1], mobility=99)
        with self.assertRaises(ValueError):
            self.pick()

    def test_primary_projection(self):
        for score in (-500, -10, 0, 10, 500):
            for offset in range(-49, 50):
                self.assertEqual(primary(10*score + offset), score)
        for score in (999997, -999996):
            self.assertEqual(primary(score), score)
        with self.assertRaises(ValueError):
            primary(50)

    def test_defender_perspective_and_pairing(self):
        result = dict(status="completed", depth=5, stop="", line=self.actions, iterations=[{}]*5, value=10)
        tasks = [dict(id="game.1.before"), dict(id="game.1.after")]
        with self.assertRaises(ValueError):
            replies(tasks[:1], [result])
        pair = replies(tasks, [result, dict(result, value=-20)])["game.1"]
        self.assertEqual((pair["before"]["score"], pair["after"]["score"]), (-10,20))


class MobilityEvidence(unittest.TestCase):
    @before_wraith
    def test_freeze(self):
        self.assertEqual(digest(DESIGN), read(ROOT/"freeze.json")["design"])
        self.assertEqual(digest(ROOT/"leaf.json"), read(ROOT/"leaf_freeze.json")["design"])
        self.assertEqual(len(starts()), 28)
        self.assertEqual(sum(t["side"] == "black" for t in starts()), 14)
        for path, expected in read(ROOT/"checks.json")["sources"].items():
            self.assertEqual(digest(Path(path)), expected, path)

    def test_no_adoption(self):
        root = read(ROOT/"assessment.json")
        leaf = read(ROOT/"leaf_results.json")
        self.assertFalse(root["advance"] or leaf["advance"])
        self.assertEqual(verdict(root["panels"], root["defense"])["failed"], root["failed"])
        for data, key, counts in [(root, "fresh", (4,8,1)), (leaf, "holdout", (1,6,2))]:
            for name in ("fresh","children"):
                totals = data["panels"][name]["4"]["totals"]
                self.assertEqual(totals["sides"]["white"] + totals["sides"]["black"], totals["positions"])
                self.assertGreater(totals["changed"], 0)
            t = data["defense"][key]["totals"]
            self.assertEqual(tuple(t[k] for k in ("better","same","worse")), counts)
        self.assertEqual(leaf["replay"]["positions"], 291)
        for key, result in root["proof"].items():
            for choice in (result["before"], result["after"], leaf["guards"][key]):
                self.assertIn(choice, result["safe"])

    def test_separate_diagnostics(self):
        report = read(ROOT/"excerpts.json")["review"]
        self.assertEqual([report[k]["totals"]["positions"] for k in ("all","flagged","ordinary")], [49,6,43])
        games = read(ROOT/"mirror.json")["played"]
        self.assertEqual(set(games), {"control","root","leaf"})
        for arm, moves in games.items():
            self.assertEqual(len(moves), 16)
            self.assertEqual(sum(m in ("a8b8","b8a8") for m in moves), 4 if arm == "control" else 0)


if __name__ == "__main__":
    unittest.main()
