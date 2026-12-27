"""Shared engine and the earlier forced-pass exceptions."""
from collections import Counter
from pathlib import Path
import unittest

from build_dupre_engine import CORE, SRC, files
from check_dupre_engine_search import ARCHIVE as SEARCH, preserve
from check_dupre_pass_play import ARCHIVE as PLAY
from dupre_deeper import BOUNDARY, REFERENCE, UNSUPPORTED
from dupre_engine_baseline import LOCK
from dupre_engine_passes import ARCHIVE, controls, sources
from dupre_pace import TARGETS, WORK
from dupre_supplement import digest, read, sha
from time_dupre_pace import ARCHIVE as CLOCK


class Standalone(unittest.TestCase):
    def test_clean_source_release(self):
        info = read(LOCK)
        base = read(WORK)
        self.assertEqual(digest(CLOCK),info["clock"])
        self.assertEqual(digest(WORK),info["parent"])
        self.assertEqual(base["shallow"],info["shallow"])
        self.assertEqual(info["profiles"],{k:v["rows"] for k,v in base["profiles"].items()})
        self.assertEqual(base["build"]["compiler"],info["build"]["drivers"]["checks"])
        self.assertEqual(read(CLOCK)["builds"]["maximum"]["library"],info["build"]["worker"]["library"])
        self.assertEqual(sha(info["build"]["files"]),info["build"]["source"])
        paths = set(files(SRC))
        self.assertTrue(set(CORE)<=paths)
        self.assertTrue({"worker.hpp","worker.cpp","bridge.cpp"}<=paths)
        self.assertFalse(list(SRC.glob("*.orig")))

    def test_comparisons_require_unchanged_decisions(self):
        before = {"a":dict(status="completed",depth=1),"b":dict(status="unsupported")}
        self.assertEqual(["b"],preserve(before,before)["refused"])
        for bad in ({"a":before["a"]},dict(before,a=dict(status="completed",depth=2)),
                    dict(before,a=dict(status="unsupported"))):
            with self.assertRaises(ValueError): preserve(before,bad)


class PassEntry(unittest.TestCase):
    def test_paired_rules(self):
        r = read(ARCHIVE)
        self.assertEqual(r["sources"],sources())
        self.assertEqual(r["inputs"],sha(controls()))
        self.assertEqual(22,len(r["cases"]))
        for version in ("optimized","sanitized"):
            records = r[version]["report"]
            self.assertEqual([22,22,354,2286,184],[records[k] for k in
                ("boards","actions","transitions","events","rejected")])
            self.assertEqual({"split":104,"raise_dead":24,"engulf_release":12},records["prompts"])
            self.assertEqual(r["optimized"]["report"],records)
            self.assertEqual(r["optimized"]["rollback"],r[version]["rollback"])
        self.assertIn("-fsanitize=address,undefined",r["sanitized"]["flags"])
        self.assertEqual([30,326,4988,35690],[r["previous"][k] for k in ("boards","actions","transitions","events")])
        for color in ("white","black"):
            def sample(label): return r["cases"][label+"."+color]
            self.assertGreater(sample("later")["passes"],1)
            self.assertEqual(0,sample("continuation")["interrupted"])
            self.assertGreater(sample("resumed")["interrupted"],0)
            self.assertEqual({"white","black"},set(sample("mixed")["owners"]))
            self.assertGreater(sample("mixed")["queued"],0)
            self.assertEqual(6,sample("release")["prompts"]["engulf_release"])
            for label in ("closed","terminal"): self.assertEqual({},sample(label)["prompts"])

    def test_search(self):
        r = read(SEARCH)
        self.assertEqual(r["parent"],digest(LOCK))
        self.assertEqual(digest(Path("tools/check_dupre_engine_search.py")),r["script"])
        self.assertEqual(read(ARCHIVE)["source"],r["source"])
        self.assertEqual(set(TARGETS),set(r["profiles"]))
        self.assertEqual(186,r["five"]["unchanged"])
        self.assertEqual([14,56],[r["replay"][k] for k in ("lines","actions")])
        for result in (r["five"],*r["profiles"].values()):
            self.assertEqual(sorted(UNSUPPORTED),result["refused"])
            self.assertEqual(set(BOUNDARY),set(result["added"]))
        for result in r["profiles"].values():
            self.assertEqual(44,result["unchanged"])
            self.assertEqual([490,493],[result["added"][k]["total"] for k in BOUNDARY])
            for v in result["added"].values():
                self.assertEqual((7,20,12),(v["depth"],v["value"],v["choices"]))

    def test_no_emergency_at_either_turn(self):
        data = read(PLAY)
        self.assertEqual(digest(Path("tools/check_dupre_pass_play.py")),data["script"])
        self.assertEqual(digest(Path("tools/dupre_engine_play.py")),data["harness"])
        self.assertEqual([132,502],[data["replay"][k] for k in ("lines","actions")])
        self.assertEqual(read(REFERENCE)["candidate"]["library"],data["builds"]["installed"]["library"])
        control = data["results"]["installed"]["rows"]
        self.assertEqual(["unsupported"]*4,[r["reason"] for r in control])
        for profile in TARGETS:
            rows = data["results"][profile]["rows"]
            self.assertEqual(22,len(rows))
            self.assertEqual({"split":32,"raise_dead":6,"engulf_release":2},
                             Counter(c["kind"] for r in rows for c in r["choices"]))
            self.assertTrue(all(r["player"]=="worker" and not r["reason"] and r["calls"]==1 and
                                r["depth"]==7 and r["commit_us"]<=7_000_000 for r in rows))
            for old in control:
                new, = [r for r in rows if r["id"]==old["id"]]
                for k in ("actor","index","choices","move","settled"): self.assertEqual(old[k],new[k])


if __name__=="__main__":
    unittest.main()
