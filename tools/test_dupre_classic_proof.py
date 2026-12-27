"""Guard the connection between the compact evidence and the original fork."""
import unittest

from dupre_classic_proof import confirmed, controls, original, proposal, receipt, tasks
from review_dupre_advanced_records import PUBLIC


class ClassicProof(unittest.TestCase):
    def test_compare_both_moves_to_the_same_absolute_deadline(self):
        jobs = tasks()
        self.assertEqual(set(jobs), set(original()))
        for case, depth in (("60421", 9), ("60424", 11)):
            a,b = [jobs[case + "-" + branch] for branch in ("control","departure")]
            self.assertEqual((a["depth"],b["depth"]), (depth,depth))
            self.assertEqual((a["side"],b["side"]), ("white","white"))
            self.assertTrue(a["win"] and b["win"])
            left, right = a["position"], b["position"]
            self.assertEqual(left["random_states"], PUBLIC)
            self.assertEqual(right["random_states"], PUBLIC)
            self.assertEqual(left["current_turn"], right["current_turn"])
            diffs = [(p,q) for p,q in zip(left["pieces"], right["pieces"]) if p != q]
            (p,q), = diffs
            self.assertEqual((p["color"],p["type"]), ("black","classic_king"))
            self.assertEqual(dict(p,coordinate=q["coordinate"]),q)

    def test_control_results_never_overwrite_the_build_identity(self):
        header = dict(inputs=dict(source="cpp", engine="engine"), script="py")
        with self.assertRaises(ValueError):
            receipt(header, inputs="jobs")
        proof = receipt(header, questions="jobs")
        self.assertEqual({k:proof[k] for k in header},header)
        self.assertEqual(proof["questions"],"jobs")

    def test_require_a_complete_claim_and_game_replay(self):
        k = "60421-control-1"
        q = controls()[k]
        for status in ("unsupported","limit"):
            with self.assertRaises(ValueError):
                proposal(k, q, dict(status=status, tokens=[]))
        answer = dict(status="survives", tokens=[-1000000], commands=0, references=0, safe=1)
        base = dict(actions=0, prompts=0, references=0, leaves=0, safe=1, roots=[])
        valid = dict(summary=base, error="")
        self.assertFalse(proposal(k,q,answer)["win"])
        self.assertEqual(confirmed(k,answer,valid)["status"],"survives")
        for check in (dict(valid,error="available king capture"),
                      dict(valid,summary=dict(base,references=1)),
                      dict(valid,summary=dict(base,actions=1)),
                      dict(valid,summary=dict(base,leaves=1))):
            with self.assertRaises(ValueError):
                confirmed(k,answer,check)
