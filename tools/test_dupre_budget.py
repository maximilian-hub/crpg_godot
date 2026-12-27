"""The new stopping policy must agree with the recorded prefix it admits."""
import unittest

from dupre_advanced_budget import settings
from review_dupre_budget import limit, project, summarize


def trace(depth, attempted=None, partial=False):
    steps = [dict(depth=i, line=[str(i)], resolutions=2**i, elapsed_us=3**i)
             for i in range(1,depth+1)]
    return dict(iterations=steps, depth=depth, attempted=attempted or depth,
                line=["better" if partial else str(depth)], resolutions=2**depth+12,
                elapsed_us=3**depth+45, status="partial_comparison" if partial else "last_completed",
                stop="clock")


class Projection(unittest.TestCase):
    def test_original_soft_goal_moved_after_seven(self):
        self.assertEqual(settings()["maximum"]["pace_from"], 7)
        self.assertEqual(settings()["balanced"]["pace_from"], 5)
        self.assertEqual(limit([4,10,15,25,40,42],9,1), (0,""))
        self.assertEqual(limit([1,2,3,4,5,6,7],9,7), (7,"forecast"))

    def test_marginal_cost_and_alternating_growth(self):
        costs = [1,2,3,4,10,30,40]
        self.assertEqual(limit(costs,9,120),(0,""))
        self.assertEqual(limit(costs,9,119),(7,"forecast"))
        self.assertEqual(limit(costs,9,120,1),(7,"forecast"))
        self.assertEqual(limit(costs+[91],9,120),(8,"forecast"))

    def test_new_attempt_must_have_been_admitted(self):
        f = trace(7,8,True)
        self.assertEqual(project(f,7,0)["move"],"7")
        self.assertEqual(project(f,9,255)["move"],"7")
        self.assertEqual(project(f,9,256)["move"],"better")
        self.assertTrue(project(f,9,256)["partial"])
        self.assertEqual(project(f,9,256)["depth"],7)
        self.assertEqual(project(trace(6,7,True),9,1)["move"],"better")

    def test_limit_takes_priority(self):
        self.assertEqual(project(trace(12),9,0)["work"],512)
        self.assertEqual(project(trace(9,10,True),9,0)["stop"],"ceiling")
        self.assertEqual(project(trace(4,5),9,1)["stop"],"clock")

    def test_extra_work_needs_its_own_evidence(self):
        for k in ("strategy_work","defense_work","replay_work"):
            with self.assertRaises((ValueError,AssertionError)):
                project(dict(trace(10),**{k:5}),9,50)

    def test_reliable_depth_is_per_board(self):
        trials = [("a",7),("b",9),("a",9),("a",7),("b",9),("b",8)]
        rows = [(k,project(trace(depth),20,0)) for k,depth in trials]
        self.assertEqual(summarize(rows)["floor"],{"7":2,"8":1,"9":1,"10":0})
        with self.assertRaises((ValueError,AssertionError)):
            summarize(rows[:-1])


if __name__ == "__main__":
    unittest.main()
