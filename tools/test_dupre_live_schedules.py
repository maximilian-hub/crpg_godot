import unittest

from compare_dupre_live_schedules import compare_moves, full_roots


def move(path):
    return {"kind":0, "from":[2,4], "target":[4,4], "path":path}


class LiveScheduleTests(unittest.TestCase):
    def test_paths_tradeoffs_and_terminal_danger(self):
        a = dict(action=move([[3,4],[4,4]]), immediate_win=False, immediate_loss=False,
                 unsettled=0, enemy_hp_ceiling=4, floor=[4,1,0,2])
        b = dict(a, action=move([[3,3],[4,4]]))
        self.assertEqual(compare_moves(a,b), "equal_floors")  # not the same action
        self.assertEqual(compare_moves(a,dict(b,floor=[4,1,1,2])), "focus_better")
        self.assertEqual(compare_moves(a,dict(b,floor=[5,1,-1,2])), "tradeoff")
        self.assertEqual(compare_moves(a,dict(b,floor=[4,1,-1,2],enemy_hp_ceiling=3)), "tradeoff")
        self.assertEqual(compare_moves(a,dict(b,immediate_loss=True,floor=[5,1,8,2])), "breadth_better")
        self.assertEqual(compare_moves(a,dict(a,unsettled=1)), "unknown")

    def test_partial_reference_cannot_score_a_root(self):
        a = move([[4,4]])
        r = dict(root_pruning=False, limits=[-1,-1,6], selected=a,
                 reference_roots=[dict(action=a,score=20,status="complete",covered=3,available=4)],
                 performance=dict(prepared_root_candidates=1,quiescence_bounds_enabled=False,
                                  incomplete_root_candidates=0,invalid_root_candidates=0,pruned_root_candidates=0))
        with self.assertRaises(ValueError): full_roots(r)
        r["reference_roots"][0]["covered"] = 4
        self.assertEqual(len(full_roots(r)), 1)
        r["performance"]["prepared_root_candidates"] = 2
        with self.assertRaises(ValueError): full_roots(r)
