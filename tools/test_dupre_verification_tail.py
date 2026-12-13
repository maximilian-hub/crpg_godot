import unittest

from profile_dupre_verification_tail import analyze


def sample():
    move = {"from":[0,0], "target":[1,1], "path":[[1,1]], "kind":0}
    rows = []
    for i, phase in enumerate(("screen","incumbent","incumbent")):
        rows.append(dict(move, piece="attacker", path=[[i,1]], forcing=i == 0, root=move,
                         valid=True, complete=True, score=42-i, cost=dict(
                             phase=phase, start={"active":10*i}, end={"active":10*i+9},
                             nodes=2, reasons={"ordinary_capture":2}, resolutions=3,
                             static=5, resolve=3, extension_active=7)))
    meta = dict(source="test", legal=[move], performance={"invalid_root_candidates":0,"unverified":False})
    trace = dict(meta, trace=rows, selected=move, restored_rng=True, screen_end={"wall":10},
                 first_exact={"action":move,"score":40,"available":3,"covered":3},
                 cost={"incumbent_completion_succeeded":True})
    timed = dict(meta, cost={"completed_replies":2}, candidates=[{"action":move,"replies_evaluated":2}])
    return timed, trace


class TailTests(unittest.TestCase):
    def test_same_destination_different_paths_and_unfinished_reply(self):
        result = analyze(*sample())
        self.assertEqual(result["beyond_deadline"]["replies"], 1)
        self.assertEqual(result["focus"]["nodes"], 4)
        self.assertEqual(result["quiet_lowers_floor"], 2)

    def test_invalid_evidence_is_not_reported(self):
        for error in ("duplicate_path", "partial_reply", "wrong_count", "wrong_score", "wrong_prefix"):
            with self.subTest(error=error):
                timed, trace = sample()
                last = trace["trace"][-1]
                if error == "duplicate_path": last["path"] = trace["trace"][1]["path"]
                if error == "partial_reply": last["complete"] = False
                if error == "wrong_count": last["cost"]["nodes"] += 1
                if error == "wrong_score": trace["first_exact"]["score"] += 1
                if error == "wrong_prefix": timed["candidates"][0]["replies_evaluated"] -= 1
                with self.assertRaises(ValueError):
                    analyze(timed, trace)
