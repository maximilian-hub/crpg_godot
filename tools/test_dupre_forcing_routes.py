"""Assignments, choices and deadlines for the separate forcing-line experiments."""
from copy import deepcopy
import json
import unittest

import check_dupre_executable as review
import check_dupre_guided as guide
from check_dupre_native import compare
from dupre_supplement import sha
import time_dupre_executable as play


def promotion():
    pawn = {"piece_id":"piece_2","kind":0,"from":[1,1],"target":[0,1],"path":[[0,1]],"color":"white"}
    knight = {"piece_id":"piece_37","kind":0,"from":[0,1],"target":[2,0],"path":[[2,0]],"color":"white"}
    moves = [dict(kind="primary",value=pawn),dict(kind="promotion",value="knight"),
             dict(kind="primary",value=knight)]
    line = [dict(deepcopy(m),owner="white") for m in moves]
    game = dict(position=dict(current_turn="white"),line=line,
                stats=dict(proof=sha([1,4,2]),depth=2,promoted=1,placed=0))
    job = dict(id="retained",balanced=False,auto=True)
    first = dict(move=dict(pawn,promotion="knight"),at=0,stop="extended_win",node=[1,4,2],audit=3,
                 us=1600,ordinary=dict(depth=7),latest=2,promoted=1,placed=0,depth=0,search=11,
                 verification="extended_win")
    second = dict(move=knight,at=2,stop="continue_win",node=[2],audit=1,us=200,ordinary={},latest=1,search=0)
    return game,job,dict(id="retained",history=[first,second],commands=moves,winner="white")


class Controller(unittest.TestCase):
    def test_retained_turn_does_not_spend_a_ply_on_the_prompt(self):
        result = play.assess(*promotion())
        self.assertEqual(result["latest"],2)
        self.assertEqual(result["prompts"],{"white/promotion":1})
        self.assertEqual(result["timing"],[1600,200])
        self.assertEqual(result["first"],"b7b8=knight")
        compare(result,json.loads(json.dumps(result)))

    def test_controller_evidence_must_match_every_step(self):
        for change in ("wrong_target","bad_promotion","omitted","winner","work","primary","handoff","expired"):
            with self.subTest(change=change),self.assertRaises(ValueError):
                study,q,r = promotion()
                first,second = r["history"]
                if change=="wrong_target": r["commands"][2]["value"]["target"] = [3,2]
                if change=="bad_promotion": first["move"]["promotion"] = "rook"
                if change=="omitted": del r["commands"][1]
                if change=="winner": r["winner"] = "black"
                if change=="work": first["search"] = 63489
                if change=="primary": second["at"] = 1
                if change=="handoff": second["search"] = 1
                if change=="expired": second["latest"] = 2
                play.assess(study,q,r)

    def test_no_credit_for_an_ordinary_search(self):
        c,q,r = promotion()
        first = r["history"][0]
        first.update(stop="target",verification="none",node=[],depth=7)
        result = play.assess(c,q,r)
        self.assertFalse(result["extended"])
        self.assertNotIn("winner",result)
        with self.assertRaises(ValueError): play.assess(c,dict(q,hint=[]),r)

    def test_a_diagram_collision_is_only_a_lookup(self):
        p = dict(type="cannon_king",color="black",coordinate=[3,1],current_hp=1)
        start = dict(current_turn="black",pieces=[p])
        saved = review.hint(start,4,[1])
        other = review.hint(dict(start,pieces=[dict(p,current_hp=3)]),4,[1])
        self.assertEqual(saved["carry"],other["carry"])
        self.assertNotEqual(saved["position"],other["position"])
        self.assertNotEqual(review.diagram(start),review.diagram(dict(start,current_turn="white")))


class Forecast(unittest.TestCase):
    def test_order_only_receives_actions_and_the_current_option(self):
        c,_,output = promotion()
        guesses = [dict(x["move"],reply="hidden",rating=12) for x in output["history"]]
        q = guide.query(c["position"],guesses)
        self.assertEqual(q["promotion"],4)
        self.assertEqual(len(q["forecast"]),2)
        for node in q["forecast"]:
            self.assertEqual(set(node["action"]),{"from","target","path","piece_id","kind","color"})

    def test_earlier_search_may_show_a_different_win(self):
        row = dict(case="x",group="forecast",depth=3,proof="none")
        proven = dict(work=5,proof="receipt",same=True,steps=3)
        results = dict(first=dict(work=12),guided=proven,wide=proven,extend=dict(proven,steps=5))
        votes = guide.counts({"a":row,"b":row},{"x":results})
        self.assertEqual(votes["forecast"]["extend"],2)
        self.assertEqual(votes["forecast"]["gain"],2)
        self.assertEqual(votes["forecast"]["beyond_staged"],2)
        compare(votes,json.loads(json.dumps(votes)))
        results["extend"] = dict(proven,same=False)
        self.assertEqual(guide.counts({"a":row},{"x":results})["forecast"]["beyond_staged"],1)

    def test_proven_loss_is_a_negative_control(self):
        row = dict(case="x",group="negative",depth=2,proof="longest_defense")
        with self.assertRaises(ValueError):
            guide.counts({"a":row},{"x":{"wide":dict(work=9,proof="test",steps=1,same=True)}})


if __name__=="__main__": unittest.main()
