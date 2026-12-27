"""The solver must confirm the exact submission, even when another option wins."""
from copy import deepcopy
import unittest

from check_dupre_guided_grants import request,submitted,counts


def grant(kind="knight"):
    return dict(kind=1,piece_id="piece_1",color="black",**{"from":[2,3]},
                target=[6,5],path=[],grant=kind)


class Forecast(unittest.TestCase):
    def test_action_shape_and_planned_movement_are_separate(self):
        move = grant()
        q = request(dict(current_turn="black"),[move,grant("bishop")])
        self.assertEqual(q["movements"],[2,3])
        self.assertEqual(list(q["forecast"][0]),["action"])
        self.assertNotIn("grant",q["forecast"][0]["action"])
        self.assertTrue(submitted(q,move))
        for alternative in (grant("bishop"),dict(move,target=[3,2]),dict(move,promotion="knight"),
                            q["forecast"][0]["action"],dict(move,piece_id="piece_2")):
            self.assertFalse(submitted(q,alternative))

    def test_grant_cannot_double_as_a_promotion(self):
        for invalid in (dict(grant(),promotion="rook"),dict(grant(),kind=0),grant("queen")):
            with self.assertRaises(ValueError):
                request(dict(current_turn="black"),[invalid])

    def test_no_relabeling_decisions_or_credit_for_open_tries(self):
        pair = dict(case="a",group="forecast",depth=3)
        events = {"first":pair,"second":deepcopy(pair)}
        r = dict(proof="d",latest=3,grants=1,search=120)
        self.assertEqual(counts(events,{"a":r})["forecast"]["verified"],2)
        self.assertEqual(counts(events,{"a":{"search":20}}),{"forecast":{"turns":2}})
        for changed in (dict(pair,group="negative"),dict(pair,depth=2)):
            with self.assertRaises(ValueError): counts(dict(first=changed),{"a":r})


if __name__=="__main__": unittest.main()
