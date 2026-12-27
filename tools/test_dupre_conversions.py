"""Keep matched tactical forks separate from a general match score."""
import unittest
from copy import deepcopy
from itertools import groupby

import check_dupre_conversions as trial
from check_dupre_grant_transport import change_order


def board(turn):
    return dict(current_turn=turn,battle=dict(over=False,result=""),
                pieces=[dict(id=i,color=s) for i,s in enumerate(["white","black","black","white"])])


def record(arm,outcome):
    clock = dict(us=1000,moves=1,late=0,emergency=0,answers=0)
    return dict(arm=arm,pace="maximum",actor="black",fork="position",bound=9,outcome=outcome,
                actions=7,first="e2e4",committed="a",actor_times=clock,defense_times=clock)


class Conversion(unittest.TestCase):
    def test_same_fork_with_alternating_first_player_build(self):
        cases = {"x":dict(position=board("white"),max=7),"y":dict(position=board("black"),max=3)}
        original = deepcopy(cases)
        order = {}
        rows = list(trial.orders(cases,123))
        self.assertEqual(len(rows),8)
        for tag,group in groupby(rows,lambda x:x[2]["id"]):
            (first,k,q),(second,_,repeat) = group
            self.assertNotEqual(first,second)
            self.assertEqual(q,repeat)
            self.assertEqual(q["length"],cases[k]["max"])
            self.assertEqual((q["ms"],q["work"]),(7000,-1))
            turn = q["position"]["current_turn"]
            self.assertEqual(q["players"][turn],"advanced")
            self.assertEqual(list(q["players"].values()).count("openings"),1)
            self.assertFalse(any(q["book"].values()))
            self.assertFalse({"line","forecast","hint","carry"} & set(q))
            order[tag] = first
        self.assertNotEqual(order["x.maximum"],order["x.balanced"])
        self.assertNotEqual(order["x.maximum"],order["y.maximum"])
        self.assertEqual(cases,original)

    def test_win_and_stopped_game(self):
        d = {"installed/a":record("installed","won"),"trial/a":record("trial","unfinished")}
        a = trial.totals(d)["trial/maximum"]
        self.assertEqual((a["forgone_win"],a["unfinished"],a["new_win"]),(1,1,0))
        d["trial/a"].update(outcome="won",finding="converted",claims=[dict(source="resumed")])
        d["installed/a"].update(outcome="unfinished")
        a = trial.totals(d)["trial/maximum"]
        self.assertEqual((a["new_win"],a["converted"],a["resumed"]),(1,1,1))
        d["installed/a"].update(bound=8)
        with self.assertRaises(ValueError): trial.totals(d)

    def test_move_numbers_only_on_the_chosen_side(self):
        b = board("white")
        original = deepcopy(b)
        for owner,ids in (("white",[3,1,2,0]),("black",[0,2,1,3])):
            r = change_order(b,owner,1)
            self.assertEqual([p["id"] for p in r["pieces"]],ids)
            self.assertEqual(change_order(r,owner,1),b)
        self.assertEqual(b,original)


if __name__=="__main__": unittest.main()
