import unittest

from profile_dupre_breadth_gap import analyze, check_reference_pair
from summarize_dupre_trace import summarize


class FrameTests(unittest.TestCase):
    def test_frame_interval_is_not_a_compute_slice(self):
        row = {"frames": [0, 2000, 40000, 61000, 100000], "events": [
            [1000, "ranking"], [5000, "suspend"], [42000, "resume"], [44000, "static"],
            [47000, "suspend"], [60500, "resume"], [62000, "done"]]}
        s = summarize(row)
        self.assertEqual(s["during_frames"], 2)
        self.assertEqual(s["top_frames"][0], dict(ms=38, ai_ms=3, outside_ai_ms=35, compute={"ranking":3}))
        self.assertEqual(s["longest_slice"], 5)
        self.assertEqual((s["over_25ms"], s["over_25ms_majority_ai"]), (1,0))

    def test_idle_does_not_count_timer_wait_as_ai(self):
        r = summarize({"frames":[0, 1000, 21000, 51000, 52000],
                       "events":[[1000, "idle"], [51000, "done"]]})
        self.assertEqual(r["top_frames"][0]["ai_ms"], 0)
        self.assertEqual(r["p95_ms"], 30)


def example():
    move = dict(piece_id="king", kind=0, **{"from":[1,1]}, target=[2,1], path=[[2,1]])
    other = dict(move, piece_id="rook", path=[[3,1]])
    cost = dict(start={"active":0}, end={"active":60}, static=30, resolve=20, nodes=1, phase="screen")
    row = dict(move, root=move, piece="enemy", cost=cost, valid=True, complete=True, forcing=True, score=4)
    rows = [row, dict(row, root=other), dict(row, path=[[1,2]],cost=dict(cost, phase="breadth"),
                                               forcing=False, lower_bound=5,score=None)]
    p = dict(invalid_root_candidates=0, unverified=False, quiescence_bounds_enabled=True, evaluated_reply_count=3)
    tail = dict(first_exact=dict(action=move, covered=2, available=2, score=4, wall=350), trace=rows,
                restored_rng=True, seed=123, legal=[move,other], source="fixture", performance=p, selected=move)
    c = dict(action=move, forcing_replies_total=1, forcing_replies_evaluated=1,
             replies_available=2, replies_evaluated=1, bounded_replies=0)
    timed = dict(tail, performance=dict(p,unverified=True), limits=[5000,4096,6], candidates=[c,dict(c,action=other)],
                 cost=dict(completed_replies=2, quiescence_node_count=2, thinking_usec=5000000,
                           cooperative_wait_usec=1000000,screening_usec=12000,exhaustive_verification_usec=400))
    return timed, tail


class BreadthTests(unittest.TestCase):
    def test_interrupted_attempt_is_not_coverage(self):
        timed, tail = example()
        r = analyze(timed,tail)
        self.assertEqual((r["closest_missing"],r["first_at"],r["additional_on_first"],
                          r["attempted_minus_covered"],r["suffix_extensions"]), (1,3,1,1,1))

    def test_rejects_wrong_partition_path_and_first_score(self):
        for flaw in ("bounded", "path", "first", "pair"):
            with self.subTest(flaw=flaw), self.assertRaises(ValueError):
                timed, tail = example()
                if flaw == "bounded": timed["candidates"][0]["bounded_replies"] = 1
                if flaw == "path": tail["trace"][0]["root"] = dict(tail["selected"],path=[[3,3]])
                if flaw == "first": tail["first_exact"]["score"] = 5
                if flaw == "pair":
                    changed = dict(tail, trace=tail["trace"][::-1])
                    check_reference_pair(tail,changed)
                else: analyze(timed,tail)
