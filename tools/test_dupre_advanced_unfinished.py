"""A quiet or repeatedly visited board cannot determine a winner by itself."""
from check_dupre_pairs import repetition
from review_dupre_advanced_unfinished import assess,closing_loop,tail,repeated
import unittest


class FinalPosition(unittest.TestCase):
    def test_late_cycle_hidden_by_earlier_repetition(self):
        states = list("ababababcdeabcdabcdabcd")
        self.assertTrue(repetition(states)["at_end"])
        self.assertEqual(repetition(states),closing_loop(states))
        states = list("ab"*8+"abcdexyxyx")
        self.assertFalse(repetition(states)["at_end"])
        self.assertEqual(closing_loop(states)["period"],2)
        self.assertIsNone(closing_loop(states[:-1]))

    def test_retain_quarter_and_reaction_eligibility(self):
        states = list("abcdabcda")
        t = dict(engine="advanced",public=dict(autonomous_entities=[]),
                 details=dict(tried=["old"]),forecast=dict(depth=7,variation=dict(limited=True)))
        other = dict(engine="openings")
        hazard = dict(t,public=dict(autonomous_entities=["wraith"]))
        with self.assertRaises(ValueError): repeated([t,other,hazard,other]*2,states,closing_loop(states))
        counts = repeated([t,other,dict(hazard,details={}),other]*2,states,closing_loop(states))
        self.assertEqual([counts[k] for k in ("advanced","history","effects","attempts","limited")],[2,1,1,1,1])

    def test_health_grant_identity_and_pawn_movement(self):
        def piece(**kw):
            return dict(pieces=[dict(dict(id="a",color="black",type="rook",coordinate=[4,4],
                                          current_hp=1,granted_movement_types=[]),**kw)])
        self.assertEqual(tail([piece(),piece(coordinate=[4,3]),piece()]),2)
        for change in (dict(current_hp=2),dict(id="b"),dict(color="white"),dict(granted_movement_types=["rook"])):
            self.assertEqual(tail([piece(),piece(**change)]),0)
        self.assertEqual(tail([piece(type="slime_pawn"),piece(type="slime_pawn",coordinate=[5,4])]),0)

    def test_limit_unresolved_and_no_contradictory_proofs(self):
        sides = ("white","black")
        p = dict(panel="a",questions=dict(zip(sides,sides)),players=dict(zip(sides,("advanced","regular"))),
                 tail=40,original=False,cycle=None,memory={},side="white",exact=None,final="last")
        answers = {c:dict(status="open",board="last",target=c,depth=4) for c in sides}
        self.assertEqual(assess({"g":p},answers)["a"]["results"]["unknown"],1)
        answers["black"]["status"]="won"
        self.assertEqual(assess({"g":p},answers)["a"]["results"]["force.regular"],1)
        answers["white"]["status"]="won"
        with self.assertRaises(ValueError): assess({"g":p},answers)
        answers["black"]["status"]="survives"
        with self.assertRaises(ValueError): assess({"g":dict(p,exact=5)},answers)
        self.assertEqual(assess({"g":dict(p,exact=3)},answers)["a"]["results"]["force.advanced"],1)
