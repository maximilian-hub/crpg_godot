"""Check the opt-in rollout and rollback logic without Godot or an installed cache."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dupre_supplement import digest, read
from install_dupre_wraith import (ACTIVE, ARCHIVE, CACHE, LAUNCH, RELEASE, SEVEN_COMMAND, SEVEN_HASH,
                                  SIX, SIX_COMMAND, change, original_hash, qualified, selected)
from run_dupre_wraith_release import CHECKS, validate


class Activation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root/ACTIVE).parent.mkdir(parents=True)
        (self.root/ACTIVE).write_text(SIX)
        self.command = self.root/LAUNCH
        self.command.write_bytes(SIX_COMMAND.read_bytes())
        for name in ("validate_six","stage"):
            mock = patch("install_dupre_wraith."+name)
            self.addCleanup(mock.stop)
            setattr(self,name,mock.start())

    def test_refuse_local_changes(self):
        self.command.write_bytes(b"my local shortcut")
        for enable in (True,False):
            with self.assertRaisesRegex(ValueError,"Unrecognized launcher"):
                change(self.root,None,enable)
        self.stage.assert_not_called()
        self.assertEqual(b"my local shortcut",self.command.read_bytes())

    def test_failed_start_and_wrong_scene(self):
        def stall(root,godot,target):
            self.assertEqual(RELEASE,selected(root))
            raise TimeoutError
        with self.assertRaises(TimeoutError): change(self.root,None,True,start=stall)
        self.assertEqual(original_hash(),digest(self.command))
        with self.assertRaises(ValueError):
            change(self.root,None,True,start=lambda *args:"DUPRE SLIME READY "+SIX)
        self.assertEqual(original_hash(),digest(self.command))
        self.assertEqual(SIX,(self.root/ACTIVE).read_text())

    def test_rollback_after_interrupted_activation_without_cache(self):
        self.command.write_bytes(SEVEN_COMMAND.read_bytes())
        self.assertFalse((self.root/CACHE).exists())
        for i in range(2):
            change(self.root,None,False,start=lambda *args:"DUPRE SLIME READY "+SIX)
            self.assertEqual(original_hash(),digest(self.command))
        self.stage.assert_not_called()

    def test_reject_bad_package_or_invalid_rollback_target_before_switch(self):
        self.stage.side_effect = ValueError("stale")
        with self.assertRaisesRegex(ValueError,"stale"): change(self.root,None,True)
        self.assertEqual(SIX,selected(self.root))
        self.command.write_bytes(SEVEN_COMMAND.read_bytes())
        self.validate_six.side_effect = ValueError("no release")
        with self.assertRaisesRegex(ValueError,"no release"): change(self.root,None,False)
        self.assertEqual(RELEASE,selected(self.root))


class InstalledEvidence(unittest.TestCase):
    def test_launchers_and_rehearsal(self):
        self.assertEqual(original_hash(),digest(SIX_COMMAND))
        self.assertEqual(SEVEN_HASH,digest(SEVEN_COMMAND))
        self.assertIn(str(CACHE/RELEASE/"preview.tscn"),SEVEN_COMMAND.read_text())
        self.assertIn(selected(Path.cwd()),(SIX,RELEASE))
        trial = read(ARCHIVE)
        qualified(trial)
        del trial["rendered"]
        with self.assertRaises(ValueError): qualified(trial)

    def test_verified_mirrors_and_recovery(self):
        report = read(CHECKS)
        validate(report)
        for case,path in (("first",("decision","release")),("rollback",("scene",)),
                          ("restored",("decision","fallback")),("window",("flags",)),
                          ("window",("human",)),("recovery",("interrupted",))):
            with self.subTest(case=case,path=path):
                altered = deepcopy(report)
                target = altered[case]
                for key in path[:-1]: target = target[key]
                target[path[-1]] = "changed"
                with self.assertRaises(ValueError): validate(altered)


if __name__=="__main__":
    unittest.main()
