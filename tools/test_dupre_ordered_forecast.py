"""Cross-check costs, scope and exact control of a resumed grant."""
from copy import deepcopy
import unittest

import check_dupre_guided_grants as confirm
import check_dupre_ordered_execution as player
import check_dupre_ordered_forecast as order
from test_dupre_guided_grants import grant


class Trials(unittest.TestCase):
    def test_scope_before_seeing_results(self):
        groups = ["verified","verified","negative","forecast","negative"]
        events = {i:dict(case=i,group=g) for i,g in enumerate(groups)}
        jobs = {i:dict(movements=[int(i in [1,4])]) for i in events}
        incl,asked = order.select(events,jobs)
        self.assertEqual(set(incl),{1,2,3,4})
        self.assertEqual(set(incl),set(asked))

    def test_independent_verification_cannot_be_reused_when_any_answer_changes(self):
        a = dict(resolutions=9,extension_win=dict(search=6,audit=3,tokens=[1,2,3]),line=[grant()])
        b = dict(a,resolutions=18,extension_win=dict(a["extension_win"],search=15))
        self.assertEqual(order.normalized(a),order.normalized(b))
        for c in (dict(b,line=[grant("bishop")]),dict(b,resolutions=19),
                  dict(b,extension_win=dict(b["extension_win"],tokens=[1,1,3]))):
            self.assertNotEqual(order.normalized(a),order.normalized(c))

    def test_alternative_must_match_the_current_diagram_and_deadline(self):
        board = dict(current_turn="black",pieces=[])
        q = confirm.check.hint(board,3,[1,2])
        other = confirm.check.hint(board,2,[2])
        q["carry"].extend(other["carry"])
        info = dict(tokens=[3],depth=2,latest=2)
        self.assertEqual(confirm.alternative(q,dict(extension_win=info),3,[2]),other)
        for variant in (dict(info,latest=3),dict(info,depth=4)):
            with self.assertRaises(ValueError):
                confirm.alternative(q,dict(extension_win=variant),3,[2])
        with self.assertRaises(ValueError):
            confirm.alternative(q,dict(extension_win=info),1,[2])
        with self.assertRaises(ValueError):
            confirm.alternative(q,dict(extension_win=info),3,[3])

    def test_what_the_recipient_actually_gained(self):
        move = grant()
        receiver = dict(recipient="piece_3",owner="black")
        expected = dict(command=move,powers=["bishop","knight"],question=receiver,latest=3,local=[2,2])
        case = dict(hint=dict(carry=[dict(route=[3,2])]),expected=expected)
        step = dict(move=move,at=0,stop="continue_win",verification="extended_win",node=[2,2],
                    depth=0,search=0,ordinary={},audit=2,latest=3,us=400)
        controls = [dict(kind="primary",value=move),dict(kind="movement_type_grant",value="knight")]
        r = dict(history=[step],commands=controls,powers=expected["powers"],question=receiver,total=800)
        self.assertEqual(player.assess(case,r)["recipient"],"piece_3")
        bad = deepcopy(r)
        bad["commands"][1]["value"] = "pawn"
        for missed in (bad,dict(r,total=7100000),dict(r,question=dict(recipient="piece_5")),
                       dict(r,powers=["knight"]),dict(r,history=[dict(step,search=2)])):
            with self.assertRaises(ValueError):
                player.assess(case,missed)


if __name__=="__main__": unittest.main()
