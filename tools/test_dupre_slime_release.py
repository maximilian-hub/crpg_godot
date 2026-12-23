"""Verify the signed Slime rollout evidence and failure handling without a local library."""
from copy import deepcopy
from functools import wraps
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from dupre_rules_archive import before_wraith, reconstruct
from install_dupre_slime import ACTIVE, ARCHIVE, pointer, read, switch
from run_dupre_slime_release import LAUNCH, verify


def six_king_trial(test):
    # Restore the original launcher together with the historical rules,
    # only inside the temporary copy. Keep the original verifier and hashes.
    def restore(root):
        reconstruct(root)
        shutil.copy2(root/"tools/dupre_preview/slime/launcher.txt",root/LAUNCH)

    @wraps(test)
    def run(self):
        with patch("dupre_rules_archive.reconstruct",restore):
            return before_wraith(test)(self)
    return run


class SlimeReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read(ARCHIVE)

    @six_king_trial
    def test_clean_project(self):
        verify(self.report)
        for phase in ("headless","rendered"):
            rows = self.report[phase]["trial"]
            self.assertEqual(len(rows),19)
            self.assertEqual(sum(len(r.get("selections",[])) for r in rows),42)
            self.assertEqual(sum(r.get("decision",{}).get("depth")==5 for r in rows),14)

    @six_king_trial
    def test_reject_changed_answers_and_stale_install(self):
        for field,value in [("controller","human"),("release","previous"),("work",1),("depth",4)]:
            with self.subTest(field=field):
                bad = deepcopy(self.report)
                row = bad["rendered"]["trial"][8]
                target = row["selections"][0] if field=="controller" else row["decision"]
                target[field] = value
                with self.assertRaises(ValueError):
                    verify(bad)
        bad = deepcopy(self.report)
        bad["checks"]["rules"]["loaded"] = True
        with self.assertRaises(ValueError):
            verify(bad)

    @six_king_trial
    def test_mixed_controller_attribution(self):
        bad = deepcopy(self.report)
        bad["headless"]["controls"][1]["selections"][0]["controller"] = "dupre_experimental"
        with self.assertRaises(ValueError):
            verify(bad)

    def test_preserve_last_working_release(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for prior in (b"",b"a"*64):
                pointer(root,prior)
                with patch("install_dupre_slime.validate",side_effect=ValueError("stale build")), \
                        self.assertRaises(ValueError):
                    switch(root,"godot","b"*64)
                self.assertEqual((root/ACTIVE).read_bytes(),prior)
                with patch("install_dupre_slime.validate"), \
                        patch("install_dupre_slime.launch",side_effect=RuntimeError("failed start")), \
                        self.assertRaises(RuntimeError):
                    switch(root,"godot","b"*64)
                self.assertEqual((root/ACTIVE).read_bytes(),prior)


if __name__=="__main__":
    unittest.main()
