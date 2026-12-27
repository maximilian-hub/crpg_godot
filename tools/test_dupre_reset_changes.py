"""Controls for isolating an initial-state change from the work allowed."""
from copy import deepcopy
import unittest

from review_dupre_reset_changes import at,difference,impact,record
from test_dupre_advanced_reset import pair


def observations():
    old,new = pair()
    def sample(p,x,work):
        move = dict(piece_id="pawn",color="white",kind=0,target=[x,0],path=[[x,0]],choices=[])
        move["from"] = [6,0]
        t = dict(played=move,public=p,engine="advanced",forecast=dict(stop="clock" if work>=0 else "target"))
        return t,at(dict(position=p,depth=9),work)
    a,p = sample(old,4,128)
    b,q = sample(new,5,345)
    return a,b,p,q


class Distinguish(unittest.TestCase):
    def test_first_turn_only(self):
        a,b = pair()
        self.assertEqual("pending",difference(a,b))
        self.assertEqual("equal",difference(b,deepcopy(b)))
        c = deepcopy(b)
        for u in c["pieces"]:
            if u["type"].endswith("_king") and u["color"]=="white":
                u["current_cooldown"] += 1
        self.assertEqual("cooldown",difference(b,c))
        self.assertEqual("both",difference(a,c))
        c["pieces"][0]["current_hp"] += 1
        self.assertEqual("other",difference(a,c))
        c = deepcopy(b)
        for u in c["pieces"]:
            if u["color"]=="black": u["current_cooldown"] += 1
        self.assertEqual("other",difference(a,c))

    def test_exchange_preserves_advice_and_only_changes_budget(self):
        a,b,p,q = observations()
        r = at(p,q["work"])
        self.assertEqual(p,at(r,p["work"]))
        self.assertNotEqual(q["id"],r["id"])
        self.assertNotEqual(p["id"],r["id"])
        self.assertEqual(a["public"],r["position"])
        item,rows = record(a,b,p,q)
        self.assertEqual([(a,p),(b,q)],rows)
        self.assertEqual([True,True],item["clock"])
        self.assertNotIn("effect",item)

    def test_factors_are_not_assigned_to_whole_games(self):
        a,b,p,q = observations()
        result,_ = record(a,b,p,at(q,p["work"]))
        self.assertEqual("board",result["effect"])
        result,_ = record(a,b,p,dict(q,tried=["different history"]))
        self.assertEqual("advice",result["effect"])
        result,_ = record(a,b,p,None)
        self.assertEqual("reserve",result["effect"])
        same = dict(b,public=a["public"])
        result,_ = record(a,same,p,at(p,q["work"]))
        self.assertEqual("work",result["effect"])
        with self.assertRaises(ValueError):
            record(a,same,p,p)

    def test_different_response_has_no_primary_classification(self):
        a,b,p,q = observations()
        b["played"] = dict(a["played"],choices=[dict(kind="grant")])
        self.assertEqual("choice",record(a,b,p,q)[0]["effect"])
        b["played"] = dict(a["played"],winner="black")
        self.assertEqual("settlement",record(a,b,p,q)[0]["effect"])

    def test_hold_one_variable_constant(self):
        self.assertEqual("board",impact([[1,1],[2,2]]))
        self.assertEqual("work",impact([[1,2],[1,2]]))
        self.assertEqual("interaction",impact([[1,1],[1,2]]))
        self.assertEqual("interaction",impact([[1,3],[4,2]]))
        self.assertEqual("unscored",impact([[1,None],[3,2]]))
        with self.assertRaises(ValueError):
            impact([[1,3],[4,1]])


if __name__=="__main__":
    unittest.main()
