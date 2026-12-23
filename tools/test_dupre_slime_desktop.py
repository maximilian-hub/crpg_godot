"""Verify the rendered sandbox evidence without opening Godot or loading a library."""
from collections import Counter
from copy import deepcopy
import argparse
import json
from pathlib import Path
import unittest

from dupre_rules_archive import before_wraith
from probe_dupre_wraith_desktop import ARCHIVE as REGULAR, check
from run_dupre_slime_desktop import ARCHIVE, HANDOVERS, read, sha, verify


def comparison(report):
    verify(report)
    rows = []
    for r in report["results"]:
        row = {k:r[k] for k in ("id","action","selections","continued") if k in r}
        if "decision" in r:
            row["decision"] = {k:v for k,v in r["decision"].items() if k!="elapsed_us"}
        rows.append(row)
    return dict(inputs=report["inputs"],sources=sha(report["sources"]),decisions=sha(rows))


def repeat(report):
    if report["rendered"]: raise ValueError("Expected a headless run")
    checks = comparison(report)
    if checks!=comparison(read(ARCHIVE)): raise ValueError("Headless choices or work changed")
    return dict(**checks,intervals=report["intervals"],raw=report["raw"],
                longest_think_us=max(r.get("think_us",0) for r in report["results"]))


class SlimeDesktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read(ARCHIVE)

    @before_wraith
    def test_rendered(self):
        verify(self.report)
        self.assertTrue(self.report["rendered"])
        self.assertEqual(self.report["resolution"],[2560,1600])
        self.assertEqual(self.report["inputs"],"aa7104df985d4c38b840c09ffbca35bef728259d8567bc15cb2da4b06428989d")
        decisions = [r["decision"]["player"] for r in self.report["results"] if "decision" in r]
        self.assertEqual(Counter(decisions),Counter(worker=14,regular=1,emergency=1))

    def test_human_continuations(self):
        games = {r["id"]:r for r in self.report["results"] if "continued" in r}
        self.assertEqual(set(games),set(HANDOVERS))
        second = games["second.hostile.white"]
        self.assertEqual(second["decision"]["choice_owner"],"human")
        self.assertEqual([(s["owner"],s["controller"],s["kind"]) for s in second["selections"]],
                         [("white","dupre_experimental","split"),("white","human","split"),
                          ("white","human","engulf_release"),("black","human","promotion")])
        self.assertEqual(second["selections"][-1]["option"],"rook")
        self.assertEqual(second["continued"]["color"],"black")

    @before_wraith
    def test_headless(self):
        other = read(ARCHIVE.with_name("headless.json"))
        for k,v in comparison(self.report).items(): self.assertEqual(other[k],v)
        self.assertNotEqual(self.report["raw"],other["raw"])
        self.assertEqual(set(other["intervals"]),set(self.report["intervals"]))
        self.assertTrue(0<other["longest_think_us"]<=7000000)

    def test_regular_think(self):
        report = read(REGULAR)
        check(report)
        check(dict(sources=report["sources"],**report["exploratory"]))
        self.assertNotEqual(report["raw"],report["exploratory"]["raw"])

    @before_wraith
    def test_reject_wrong_owner_or_late_decision(self):
        for field,value in (("owner","black"),("controller","dupre_experimental"),("outer_us",7000001)):
            with self.subTest(field=field):
                bad = deepcopy(self.report)
                row = next(r for r in bad["results"] if r["id"]=="second.hostile.white")
                target = row if field=="outer_us" else row["selections"][1]
                target[field] = value
                with self.assertRaises(ValueError):
                    verify(bad)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless",type=Path,help="Compare a second run against the rendered decisions")
    args,rest = parser.parse_known_args()
    if args.headless:
        print(json.dumps(repeat(read(args.headless/"checks.json")),indent=2))
    else:
        unittest.main(argv=[__file__,*rest])
