"""Run from the game root. Set GODOT for native replay and adversarial checks."""
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from dupre_supplement import (MANIFEST, LOCK, digest, load_inputs, read, split_check, invoke,
                              summarize, committed, save, sha, validate)


class SupplementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec, cls.data = load_inputs(check_local=False)
        cls.cases = {c["id"]: c for c in cls.spec["cases"]}

    def test_coverage(self):
        depth = [c for c in self.cases.values() if c["depth"]]
        self.assertEqual(len(self.cases), 20)
        self.assertEqual(len(depth), 8)
        self.assertEqual(sum(c["side"] == "white" for c in depth), 4)
        self.assertEqual(len({c["group"] for c in self.cases.values() if "record" in c}), 10)
        self.assertEqual(sum(c["armies"]["white"] == c["armies"]["black"] for c in depth), 2)
        self.assertEqual(sum(x["split"] == "sealed" for x in self.spec["inventory"]), 1)
        self.assertEqual(digest(MANIFEST), read(LOCK)[str(MANIFEST)])

    def test_prefix_crosses_split(self):
        spec = deepcopy(self.spec)
        r = next(x for x in spec["inventory"] if x["split"] == "development")
        spec["inventory"].append(dict(r, record="later continuation", split="sealed"))
        with self.assertRaisesRegex(ValueError, "across splits"):
            split_check(spec, self.data)

    def test_public_duplicate_even_with_new_seed(self):
        data = deepcopy(self.data)
        data["queen_white"]["position"] = deepcopy(data["knight_white"]["position"])
        data["queen_white"]["position"]["random_states"]["lunacy"] = "12345"
        with self.assertRaisesRegex(ValueError, "Duplicate public"):
            split_check(self.spec, data)

    def test_execution_and_choice_required(self):
        case = self.cases["knight_white"]
        p = dict(selected_status="winning_continuation", unverified=False,
                 work_units_started=1, covered_reply_count=1)
        a = {"kind":0, "color":"white", "from":[1,1], "target":[0,1], "winner":"",
             "choices":[dict(kind="promotion", owner="white", option="knight")]}
        row = dict(played=a, performance=p, elapsed_us=50)
        follow = dict(played={"from":[0,1], "winner":"white", "color":"white"}, elapsed_us=40)
        self.assertTrue(summarize(case,row,{},follow)["passed"])
        self.assertFalse(summarize(case,row,{},None)["passed"])
        for wrong in ({"owner":"black"}, {"option":"queen"}, {"kind":"movement_type_grant"}):
            copy = deepcopy(row)
            copy["played"]["choices"][0].update(wrong)
            self.assertFalse(summarize(case,copy,{},follow)["passed"])
        a["choices"][0]["option"] = "rook"
        self.assertTrue(summarize(self.cases["queen_white"],row,{},follow)["passed"])

    def test_frozen_report(self):
        report = read("tools/dupre_supplement_baseline.json")
        self.assertEqual(report["build"]["lock"], digest(LOCK))
        batches = report["runs"]
        for label, _, cap in self.spec["protocol"]["trials"]:
            self.assertEqual([x["id"] for x in batches[label]], list(self.cases))
            for row in batches[label]:
                c = self.cases[row["id"]]
                self.assertLessEqual(row["work"], cap)
                self.assertEqual(row["counters"]["chance_policy"], "public_sample_v1")
                self.assertEqual(row["counters"]["invalid_root_candidates"], 0)
                self.assertEqual(row["counters"]["root_action_count"], c["legal"])
                self.assertEqual(row["path"]["color"], c["side"])
                if c["depth"] or c["category"] == "mortar119":
                    self.assertIsNone(row["passed"])
        for first, second in zip(batches["fixed1"], batches["fixed2"]):
            for key in ("path", "work", "proof", "status", "covered", "counters", "passed", "follow"):
                self.assertEqual(first.get(key), second.get(key))
        timed = [batches["seven" + str(i)] for i in range(1, 4)]
        solved = [sum(r["passed"] is True for r in trials) >= 2 for trials in zip(*timed)]
        self.assertEqual(sum(solved), 9)
        depth = [r for batch in timed for r in batch if self.cases[r["id"]]["depth"]]
        self.assertEqual(sum(r["fallback"] for r in depth), 18)
        self.assertEqual(sum(r["counters"]["exact_root_candidates"] == 0 for r in depth), 18)

    def test_bad_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/"fixed1").mkdir()
            save(folder/"fixed1/commit.json", {"sha256":sha([]),"inputs":sha([])})
            save(folder/"fixed1/play.out", [{"id":"changed"}])
            with self.assertRaisesRegex(ValueError, "Changed decisions"):
                committed(folder,"fixed1",-1,48,[])

    @unittest.skipUnless(os.environ.get("GODOT"), "Set GODOT for native cases")
    def test_native_denials_and_adverse_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            godot = os.environ["GODOT"]
            playable = validate(godot, folder, self.spec, self.data)
            self.assertTrue(all(set(p)=={"position","context","id"} for p in playable))
            cases = []
            for name in ("charge48","escape_white","queen20","fork14"):
                c = self.cases[name]
                cases.append(dict(id=name, side=c["side"], position=self.data[name]["position"], lines=c["lines"]))
            refs = invoke(godot, folder, "validate", cases)
            grades = []
            for c,r in zip(cases,refs):
                for n in (0,1):
                    grades.append(dict(id=c["id"]+str(n), category=self.cases[c["id"]]["category"],
                                       position=c["position"], played=r["lines"][n][0]))
            results = invoke(godot, folder, "grade", grades)
            self.assertEqual((results[0]["replies"],results[0]["leaves"]), (66,96))
            self.assertEqual([x["goal"] for x in results], ["HOLD","FAIL"]*4)
            altered = deepcopy(self.data["charge48"]["recorded"])
            altered["action"]["path"].append([0,7])
            with self.assertRaisesRegex(ValueError, "expected one route"):
                invoke(godot,folder,"validate",[dict(cases[0],recorded=altered)])
            with self.assertRaisesRegex(ValueError, "unsettled move"):
                invoke(godot,folder,"validate",[dict(cases[1],lines=["b7b8"])])


if __name__ == "__main__":
    unittest.main()
