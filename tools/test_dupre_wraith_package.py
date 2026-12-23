"""Check the signed Wraith rehearsal record without a local cache or Godot."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dupre_supplement import digest, read
from dupre_wraith_package import (BACKUP, CACHE, FILES, SIX, TRIAL, inputs, launcher,
                                  original_hash, replace_launcher, switch)
from install_dupre_slime import ACTIVE, LAUNCH, LIB
from install_dupre_wraith import SIX_COMMAND
from run_dupre_wraith_package import ARCHIVE, FAULTS, validate_results


class Package(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)

    def test_measured_sources(self):
        validate_results(self.data)
        manifest = self.data["manifest"]
        self.assertEqual(set(FILES),set(manifest["files"]))
        self.assertEqual(inputs(Path.cwd()),manifest["inputs"])
        self.assertEqual(read(TRIAL)["libraries"]["seven"],manifest["worker"])
        self.assertNotEqual(manifest["worker"],manifest["files"][LIB])
        self.assertGreater(self.data["bytes"],0)
        self.assertTrue(manifest["dependencies"])
        for path in manifest["dependencies"]:
            self.assertTrue(path.startswith(("/usr/lib/","/System/")))

    def test_every_mutation_disables_native(self):
        self.assertEqual(7,len(FAULTS)-1)
        for name,r in self.data["loader"].items():
            self.assertEqual(name=="valid",r["loaded"])
            self.assertEqual(r["loaded"],r["worker"])
            self.assertNotEqual(r["loaded"],r["regular"])
        changed = deepcopy(self.data)
        changed["loader"]["library"]["loaded"] = True
        with self.assertRaises(ValueError): validate_results(changed)

    def test_reject_changed_decisions_and_prior_build(self):
        for path in (("manifest","worker"),("rollback","restored"),("rendered","launch",0),
                     ("rendered","panel","decisions","wraith42/0","settled"),
                     ("headless","takeover","controls","promote.black",0,"choices",0,"option")):
            with self.subTest(path=path):
                changed = deepcopy(self.data)
                target = changed
                for key in path[:-1]: target = target[key]
                target[path[-1]] = "changed"
                with self.assertRaises(ValueError): validate_results(changed)

    def test_return_to_the_same_signed_release(self):
        for mode in ("headless","rendered"):
            run = self.data[mode]
            self.assertEqual(["DUPRE WRAITH READY "+self.data["release"],"DUPRE SLIME READY "+SIX],run["launch"])
            self.assertEqual(14,len(run["takeover"]["controls"])+len(run["takeover"]["cancel"]))
            self.assertEqual(23,len(run["panel"]["decisions"]))
            self.assertEqual(48,run["replay"]["primaries"])
            self.assertEqual(18,run["replay"]["answers"])
            self.assertEqual(66,run["replay"]["lines"])
            self.assertEqual(176,run["replay"]["actions"])
            self.assertEqual(run["panel"]["resolution"],run["takeover"]["resolution"])
            self.assertEqual(bool(run["panel"]["images"]),mode=="rendered")
            self.assertEqual(bool(run["takeover"]["images"]),mode=="rendered")
        self.assertEqual(self.data["rendered"]["takeover"]["controls"],self.data["headless"]["takeover"]["controls"])
        self.assertEqual(self.data["rendered"]["replay"]["transcript"],self.data["headless"]["replay"]["transcript"])

    def test_pacing_and_fallbacks(self):
        for mode in ("headless","rendered"):
            run = self.data[mode]
            rows = run["panel"]["decisions"]
            self.assertEqual({"boundary.white/0":"unsupported","expire.white/0":"deadline",
                              "zero.white/0":"unverified_fallback","giant22/0":"unsupported king",
                              "queen20/0":"unsupported king"},
                             {k:r["fallback"] for k,r in rows.items() if r["fallback"]})
            for key,label in (("boundary.white","Emergency move\nUnsupported"),
                              ("expire.white","Emergency move\nDeadline"),("zero.white","Unverified Fallback")):
                self.assertTrue(rows[key+"/0"]["label"][-1].endswith(label))
            for key,r in rows.items():
                self.assertEqual(max(r["commit_us"]-7000000,0),r["late_us"])
                if not r["fallback"]: self.assertEqual(("worker",0),(r["player"],r["late_us"]),key)
            auto = run["automatic"]
            for r in auto["runs"]:
                self.assertEqual(["thinking","returned","commit","settled"]*5,[e[0] for e in r["events"]])
                stamps = [e[1] for e in r["events"]]
                self.assertEqual(sorted(stamps),stamps)
                self.assertEqual([stamps[i+2]-stamps[i] for i in range(0,20,4)],r["durations_us"])
                self.assertTrue(all(0<t<=7000000 for t in r["durations_us"]))
            self.assertEqual(sum(len(r["slow"]) for r in auto["runs"]),
                             sum(v["over_50ms"] for v in auto["intervals"].values()))

    def test_activation_isolated_and_failure_atomic(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp).resolve()/"project"
            (project/CACHE).mkdir(parents=True)
            (project/ACTIVE).parent.mkdir(exist_ok=True,parents=True)
            (project/ACTIVE).write_text(SIX)
            (project/BACKUP).write_bytes(SIX_COMMAND.read_bytes())
            self.assertEqual(original_hash(),digest(project/BACKUP))
            replace_launcher(project,launcher(project,None))
            release = self.data["release"]
            def interrupted(root,godot,target,render):
                self.assertEqual(launcher(project,release),(project/LAUNCH).read_bytes())
                raise TimeoutError("No startup")
            with patch("dupre_wraith_package.validate_six"),patch("dupre_wraith_package.verify"):
                with self.assertRaises(TimeoutError):
                    switch(project,"godot",release,True,start=interrupted)
                self.assertEqual(original_hash(),digest(project/LAUNCH))
                (project/LAUNCH).write_text("local changes")
                with self.assertRaises(ValueError):
                    switch(project,"godot",release,True,start=interrupted)
                self.assertEqual("local changes",(project/LAUNCH).read_text())
                self.assertEqual(SIX,(project/ACTIVE).read_text())


if __name__=="__main__":
    unittest.main()
