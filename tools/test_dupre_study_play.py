"""Protect user-facing restart tests from inherited AI or recording state."""
from copy import deepcopy
import unittest

from check_dupre_study_play import assess,schedule
from dupre_supplement import read
from test_dupre_advanced_records import TEST,example


class StudyForks(unittest.TestCase):
    def test_each_checkpoint_is_selectable_and_played_at_both_paces(self):
        rows = list(schedule(False))
        self.assertEqual(20,len({k for k,_,_ in rows}))
        self.assertEqual(7,len({p for _,p,_ in rows}))
        for key,path,q in rows:
            game = read(path)
            self.assertIn(q["frame"],[note["flagged_frame"] for note in game["reports"]])
            self.assertLess(q["frame"]+1,len(game["frames"]))
            self.assertEqual(key,q["id"])
            self.assertEqual(set(q),{"id","file","frame","pace"})
        self.assertEqual([(p,q["frame"]) for _,p,q in rows if q["pace"]=="maximum"],
                         [(p,q["frame"]) for _,p,q in reversed(rows) if q["pace"]=="balanced"])

    def test_reject_unrelated_parent_memory_and_wrong_actor(self):
        original = example()
        fork = deepcopy(original)
        fork.update(provenance=dict(parent_record_id="example",parent_frame=0),record_id="child")
        frame = fork["frames"][1]
        frame.update(context=dict(seed=43742))
        frame["ai"]["native_preview"]["tried"] = []
        def grade(saved):
            return assess(dict(frame=0,pace="maximum"),original,saved,TEST)
        self.assertTrue(grade(fork)["same_action"])
        with self.assertRaises(ValueError):
            grade(dict(fork,provenance=dict(parent_record_id="example",parent_frame=2)))
        frame["ai"]["native_preview"]["tried"] = ["earlier"]
        with self.assertRaises(ValueError): grade(fork)
        frame["ai"]["native_preview"]["tried"] = []
        frame["selections"] = [dict(owner="black",controller="dupre_experimental")]
        with self.assertRaises(ValueError): grade(fork)


if __name__=="__main__": unittest.main()
