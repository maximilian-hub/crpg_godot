from copy import deepcopy
import unittest

from compare_dupre_quiescence_bounds import BOUND_CASES, load_case, reject_partial_as_exact, verify


def trial():
    move = dict(piece_id="k", kind=0, **{"from":[0,0]}, target=[0,1], path=[[0,1]])
    reply = dict(root=move, piece="r", kind=0, **{"from":[2,1]}, target=[2,3], path=[[2,3]],
                 forcing=False, valid=True, complete=True, defeated_by="", immediate_evidence={})
    p = dict(unverified=False, selected_status="verified", exact_root_candidates=1,
             invalid_root_candidates=0, pruned_root_candidates=0, incomplete_root_candidates=0,
             refuted_root_candidates=0)
    p.update(covered_reply_count=2, exact_reply_score_count=2, bounded_reply_count=0, omitted_quiescence_extensions=0)
    ref = dict(legal=[move], candidates=[{"search_score":40,"status":"complete","action":move,
               "replies_evaluated":2,"exact_reply_scores":2,"bounded_replies":0}], selected=move, performance=p,
               quiescence_nodes=4, trace=[dict(reply, score=40, nodes=1),
               dict(reply, path=[[2,2],[2,3]], score=48, nodes=3)])
    bound = deepcopy(ref)
    bound["trace"][1].update(score=None, lower_bound=40, nodes=1, omitted_extensions=2, stand_pat_cut=False)
    bound["quiescence_nodes"] = 2
    bound["performance"].update(exact_reply_score_count=1, bounded_reply_count=1, omitted_quiescence_extensions=2)
    bound["candidates"][0].update(exact_reply_scores=1,bounded_replies=1)
    return ref, bound


class BoundProofTests(unittest.TestCase):
    def test_mixed_king_fixture_corpus(self):
        for name, stem, frame in BOUND_CASES:
            with self.subTest(name=name):
                case = load_case(name, stem, frame)
                pos = case["position"]
                self.assertTrue(any(p["color"] == pos["current_turn"] and name in p["type"]
                                    for p in pos["pieces"]))
                self.assertNotEqual(int(case["review_context"]["rng_state"]), 0)

    def test_timeout_is_not_verification(self):
        r = {"performance":{"exact_root_candidates":1,"unverified":True},
             "candidates":[{"selected":True,"status":"screening","replies_evaluated":2,"replies_available":3}]}
        reject_partial_as_exact(r)
        r["performance"]["unverified"] = False
        with self.assertRaises(ValueError):
            reject_partial_as_exact(r)

    def test_equality_and_distinct_paths(self):
        result = verify(*trial())
        self.assertEqual((result["covered"], result["omitted"], result["bounded"]), (2, 2, 1))

    def test_reject_false_proof(self):
        for problem in ("low", "high", "other_root", "incomplete", "terminal", "witness",
                        "false_exact", "path", "wrong_work", "misreported_root", "misreported_turn"):
            with self.subTest(problem=problem):
                a, b = trial()
                x, y = a["trace"][1], b["trace"][1]
                if problem == "low": y["lower_bound"] = 39
                if problem == "high": y["lower_bound"] = 49
                if problem == "other_root":
                    x["root"] = y["root"] = dict(x["root"], path=[[1,1],[0,1]])
                if problem == "incomplete": x["complete"] = y["complete"] = False
                if problem == "terminal": x["defeated_by"] = y["defeated_by"] = "white"
                if problem == "witness": y["immediate_evidence"] = {"exchange_unsafe":True}
                if problem == "false_exact": y["score"] = 40
                if problem == "path": y["path"] = [[2,3]]
                if problem == "wrong_work": y["omitted_extensions"] += 1
                if problem == "misreported_root": b["candidates"][0]["exact_reply_scores"] += 1
                if problem == "misreported_turn": b["performance"]["covered_reply_count"] += 1
                with self.assertRaises(ValueError):
                    verify(a,b)
