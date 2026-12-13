import unittest

from profile_dupre_first_reply import analyze, clocks


class FirstReplyTests(unittest.TestCase):
    def test_suspension_belongs_to_phase_not_cpu_work(self):
        wall,active,wait = clocks([[0,"clear_thought"],[1,"ranking"],[3,"suspend"],[15,"resume"],
                                   [20,"selection"],[22,"end_thought"]])
        self.assertEqual((wall["ranking"],active["ranking"],wait[-1]),(19,7,12))
        with self.assertRaises(ValueError): clocks([[0,"clear_thought"],[1,"resume"],[2,"end_thought"]])

    def test_only_a_completed_forcing_reply_counts(self):
        phases = ["clear_thought","ranking","selection","root_setup","reply_search","attempt",
                  "between_replies","attempt","between_replies","end_forcing_pass","end_thought"]
        r = dict(events=list(map(list,enumerate(phases))),windows=[[5,6,0],[7,8,1]],
                 forcing_end=dict(event=9,roots=[dict(screen_complete=False,phase="incomplete")]),
                 performance=dict(evaluated_reply_count=2,covered_reply_count=1,invalid_root_candidates=0,
                                  backend="classic_core",quiescence_bounds_enabled=False,unverified=True),
                 trace=[dict(valid=True,complete=True,forcing=False),dict(valid=True,complete=False,forcing=True)],
                 completion_schedule=0,reply_batch=4,restored_rng=True,book_enabled=False,selected={})
        stats = analyze(r)
        self.assertIsNone(stats["first"])
        self.assertFalse(stats["screen_closed"])
        r["trace"][1]["complete"] = True
        r["performance"]["covered_reply_count"] = 2
        self.assertEqual(analyze(r)["first"]["end"],dict(wall=8,active=8,wait=0))
