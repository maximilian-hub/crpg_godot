"""Protect the distinction between an outcome, a guess, and an untested defense."""
from copy import deepcopy
from collections import Counter
import unittest

from build_dupre_resistance import analyze,program
from check_dupre_endings import encode
from check_dupre_journeys import analyze as track
from check_dupre_resistance import agenda,controls
from check_dupre_split_escape import choose,collapse,contact
from dupre_supplement import read
from prove_dupre_pairs import ARCHIVE
from review_dupre_alternatives import distinct
from time_dupre_extended_depth import MODES


class Resistance(unittest.TestCase):
    def test_owner_changes_at_prompt(self):
        self.assertEqual("won",choose("white","white",["open","won"]))
        self.assertEqual("survives",choose("black","white",["open","survives"]))
        self.assertEqual("open",choose("black","white",["open","won"]))
        with self.assertRaises(ValueError): choose("white","white",[])
        with self.assertRaises(ValueError): choose("white","white",["limit"])
        with self.assertRaises(ValueError): choose("unknown","white",["won"])
        results = {"a":dict(status="won"),"b":dict(status="survives")}
        node = dict(owner="black",ordinary=[[3,4],[5,6]],options=[
            dict(owner="black",options=[dict(position="a",answers=[[3,4],[5,6]]),
                                        dict(position="b",answers=[[3,4],[5,5]])])])
        self.assertEqual("survives",collapse(node,results))
        self.assertEqual("won",contact(node,results)["policy"])
        node["options"][0]["owner"] = "white"
        self.assertEqual("won",collapse(node,results))

    def test_both_actors_at_boundary(self):
        qs,labels = controls()
        self.assertEqual({"won":4,"survives":4},dict(Counter(labels.values())))
        actors = Counter()
        for k,q in qs.items():
            self.assertEqual(int(k.split("/")[0]),encode(q["position"]))
            actors[q["side"],q["position"]["current_turn"]] += 1
            self.assertTrue(q["win"])
        self.assertEqual([2]*4,list(actors.values()))
        self.assertIn("throw Unresolved",program())
        with self.assertRaises(ValueError): analyze(None,{"bad":dict(q,win=False)})
        with self.assertRaises(ValueError): analyze(None,{"bad":dict(q,first=0)})

    def test_selection(self):
        studies = read(ARCHIVE)["games"]
        self.assertEqual(7,len(studies))
        total = Counter()
        for data in studies.values():
            last = max(x["n"] for x in data["cases"].values())
            r = next(iter(data["cases"].values()))
            side = r["attacker"]
            other = "black" if side=="white" else "white"
            turns = [dict(played=dict(color=side),settled=dict(battle=dict(result=side))) for _ in range(last)]
            # Alternate only after the attacker has made two extra moves.
            turns[-11]["played"]["color"] = other
            choices = agenda(data,turns)
            total.update(choices.values())
            if "new" in choices.values():
                self.assertEqual("new",choices[last-10])
                self.assertEqual("new",choices[last-8])
        self.assertEqual(dict(won=50,open=6,new=9),dict(total))


def event(kind,**fields):
    return dict(kind=kind,data=dict(entity_id="w",**fields))


class Journeys(unittest.TestCase):
    def setUp(self):
        target = dict(id="p",type="rook",color="black")
        self.p = dict(pieces=[target],autonomous_entities=[])
        self.add = event("autonomous_entity_added",type_id="wraith",owner_color="white",target_piece_id="p",
                         coordinate=[2,3])
        self.hit = event("piece_damaged",piece_id="p",amount=1,current_hp=0)
        self.exit = event("autonomous_entity_removed",reason="target_destroyed")
        self.mark = event("tile_effect_added",spawn_reason="wraith_projectile_capture",owner_color="white",
                          coordinate=[2,3])

    def report(self,*edits):
        return track(self.p,[dict(settled=dict(pieces=[],autonomous_entities=[]),events=[self.add,*edits])])

    def test_other_killer(self):
        r = self.report(self.hit,self.exit)
        self.assertEqual(1,r["totals"]["other_capture"])
        self.assertNotIn("hits",r["totals"])
        self.assertIsNone(r["entities"]["w"]["hit"])
        with self.assertRaises(ValueError): self.report(self.exit,self.mark)

    def test_contact(self):
        r = self.report(self.hit,self.exit,self.mark)
        self.assertEqual(1,r["totals"]["hits"])
        self.assertEqual(1,r["totals"]["contact"])
        self.assertTrue(r["entities"]["w"]["hit"]["kill"])

    def test_fatal_last_step(self):
        def step(x,y):
            return event("autonomous_entity_moved",to=[2,y],**{"from":[2,x]})
        self.mark["data"]["coordinate"] = [2,5]
        r = self.report(step(3,4),step(4,5),self.hit,self.exit,self.mark)
        self.assertEqual(2,r["totals"]["steps"])
        self.assertEqual(1,r["totals"]["hits"])
        self.assertEqual(0,r["totals"]["contact"])
        with self.assertRaises(ValueError): self.report(step(4,5),self.hit,self.exit,self.mark)

    def test_nonlethal(self):
        self.hit["data"]["current_hp"] = 1
        self.exit["data"]["reason"] = "reached_target"
        r = self.report(self.hit,self.exit)
        self.assertEqual(1,r["totals"]["hits"])
        self.assertEqual(0,r["totals"]["captures"])


class TimedPairs(unittest.TestCase):
    def setUp(self):
        self.roots = {"r":{"current_turn":"black"}}
        self.rows = {}
        for mode in MODES:
            for player,choices in (("seven","aab"),("twenty","bbc")):
                for i,move in enumerate(choices):
                    row = dict(key="r",pace=mode,player=player,action=move,move=move,board=move,risks={},
                               us=i,depth=7,attempted=8,work=500,value=0,verified="none",
                               actual="worker",error="",stop="clock",status="last_completed")
                    self.rows[f"{mode}/{player}/{i}"] = row

    def test_avoid_double_credit(self):
        before = deepcopy(self.rows)
        pairs,observed = distinct(self.rows,self.roots)
        self.assertEqual(before,self.rows)
        self.assertEqual(3,len(pairs))
        for v in observed.values():
            self.assertEqual(["b"],v["common"])
            self.assertEqual(sorted(pairs),sorted(v["pairs"]))
        for c in pairs.values():
            self.assertEqual("black",c["actor"])
            self.assertEqual(2,len(c["samples"]))
            for r in c["players"].values():
                self.assertEqual(list(MODES),list(r["samples"]))
                self.assertEqual(len(r["samples"][MODES[0]]),len(r["samples"][MODES[1]]))

    def test_require_match(self):
        next(iter(self.rows.values()))["risks"] = {"safe":True}
        with self.assertRaises(ValueError): distinct(self.rows,self.roots)
        self.rows.popitem()
        with self.assertRaises(ValueError): distinct(self.rows,self.roots)


if __name__=="__main__":
    unittest.main()
