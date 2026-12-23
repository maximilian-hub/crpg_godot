"""Regression checks on the public Wraith panel. No game recordings or native library."""
from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
import tempfile
import unittest

from check_dupre_wraith_preview import ARCHIVE as RELEASE_ARCHIVE, REPORT
from dupre_supplement import read, sha
from dupre_wraith import PACKED, ROOT, check_live, check_rules, controls, fixtures
from refresh_dupre_wraith import RELEASE, UPDATED
from run_dupre_wraith import ARCHIVE, check_seed, rules, sources


class WraithTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.boards = cls.data["boards"]

    def test_sources(self):
        self.assertEqual(self.data["sources"], sources())
        self.assertEqual(self.data["rules"], rules())
        self.assertEqual(self.data["controls"], sha(controls()))
        self.assertEqual(set(self.boards), set(PACKED) | {k+"_due" for k in PACKED} | {c["id"] for c in controls()})

    def test_packed(self):
        self.assertEqual(self.data["unsupported"], {f"{k}.{d}":"unsupported" for k in PACKED for d in (1,5)})
        for name, (count, _) in PACKED.items():
            for suffix in ("", "_due"):
                row = self.boards[name+suffix]
                self.assertEqual((row["actions"],row["steps"],row["prompts"]), (count,count,{}))
                self.assertEqual(row["projectile_steps"], count if suffix else 0)

    def test_evidence(self):
        totals = {k:sum(r[k] for r in self.boards.values()) for k in ("actions","steps","events","rejected")}
        self.assertEqual(totals, dict(actions=830,steps=1682,events=11928,rejected=212))
        for owner, enemy in (("white","black"), ("black","white")):
            prompts = Counter()
            for name, row in self.boards.items():
                if name.endswith("_"+owner): prompts.update(row["prompts"])
            self.assertEqual(prompts, {enemy+"/"+key:n for key,n in
                             (("split",45),("raise_dead",6),("engulf_release",6),("promotion",1))})
            self.assertEqual(self.boards["pass_"+owner]["passes"], 3)

    @unittest.skipUnless(os.environ.get("GODOT"), "Set GODOT for a fresh rules comparison")
    def test_oracle_from_pack(self):
        # Future sessions can reproduce every board without the historical
        # native binaries, local exports or a retained coverage directory.
        from run_dupre_native_coverage import inventory
        from run_dupre_native_search import group
        godot = os.environ["GODOT"]
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder).resolve()
            public, _ = inventory(godot, out)
            boards = {r["id"]: r for r in public if r["id"] in PACKED}
            self.assertEqual(sha([boards[k] for k in PACKED]), self.data["public"])
            batch = fixtures(boards)
            self.assertEqual(sha(batch), self.data["fixtures"])
            results = group(godot, out/"oracle", batch, "res://"+str(ROOT/"oracle.gd"))
            self.assertEqual(check_rules(results, boards), self.boards)

    def test_promotion(self):
        check_live(self.data["live"])
        for key, value in (("presented",["piece_3"]),("eligible_again",True),("preserved",False),
                           ("wait_moves",6),("hit",False),("after_reload",7),("mismatches",1)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                changed = deepcopy(self.data["live"])
                changed[-1][key] = value
                check_live(changed)

    def test_hidden_seed_cannot_change_a_reply(self):
        row = dict(id="test", initial=dict(position=dict(random_states={"wraith_curse_mark":"1"})),
                   roots=[dict(state=dict(position=dict(random_states={"wraith_curse_mark":"1"}), legal=["a"]))])
        other = deepcopy(row)
        for state in [other["initial"], other["roots"][0]["state"]]:
            state["position"]["random_states"]["wraith_curse_mark"] = "2"
        check_seed([row], [deepcopy(other)])
        other["roots"][0]["state"]["legal"] = ["b"]
        with self.assertRaises(ValueError): check_seed([row], [other])

    def test_preview(self):
        current, old = read(REPORT), read(RELEASE_ARCHIVE)
        self.assertEqual((current["release"],current["legacy"],current["rules"]), (RELEASE,UPDATED,rules()))
        self.assertEqual(current["previous"],old["release"])
        self.assertEqual(current["signed"],old["signed"])
        self.assertEqual(current["loader"],old["checks"])
        self.assertEqual(current["transitions"],old["transitions"])
        self.assertEqual(current["controls"],17)


if __name__ == "__main__":
    unittest.main()
