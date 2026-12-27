"""The four-piece study must preserve rights, choice and distance semantics."""
from copy import deepcopy
from random import Random
import unittest

import check_dupre_four_distances as study
import dupre_classic_four as graph
import dupre_four_answers as game
from dupre_native_controls import position,unit


class Domain(unittest.TestCase):
    def test_material_and_symmetry(self):
        seen = set()
        rng = Random(1729)
        for tag in graph.FAMILIES:
            size,n = graph.shape(tag)
            self.assertGreater(size,n)
            self.assertTrue(set(graph.dependencies(tag))<=seen)
            seen.add(tag)
            count = 0
            for _ in range(50):
                i = rng.randrange(size)
                try: p = game.decode(tag,i)
                except ValueError: continue
                self.assertEqual((tag,i),game.encode(p))
                self.assertEqual((tag,i),game.encode(dict(p,pieces=p["pieces"][::-1])))
                other = game.decode(tag,i,True)
                self.assertEqual(tag,game.encode(other)[0])
                if tag[0]!=tag[1]: self.assertEqual((tag,i),game.encode(other))
                count += 1
            self.assertGreater(count,30,tag)

    def test_file_and_rank_transform_for_pawns(self):
        for tag in graph.FAMILIES[10:]:
            p = study.promote(tag,False)
            self.assertEqual(tag,game.encode(p)[0])
            flipped = dict(p,pieces=[dict(u,coordinate=[u["coordinate"][0],7-u["coordinate"][1]])
                                      for u in p["pieces"]])
            self.assertEqual(game.encode(p),game.encode(flipped))
            other = dict(p,current_turn="white")
            self.assertEqual(game.encode(p)[1]^1,game.encode(other)[1])
            for u in p["pieces"]:
                if u["type"]!="pawn": continue
                bad = deepcopy(p)
                bad["pieces"][p["pieces"].index(u)]["has_moved"] = False
                self.assertIsNone(game.encode(bad))

    def test_special_features_must_decline(self):
        p = study.promote("RP",False)
        for field in [dict(stunned=True),dict(granted_movement_types=["rook"]),dict(current_hp=2),
                      dict(custom={"x":1}),dict(attack_power=3),dict(current_cooldown=4)]:
            data = deepcopy(p)
            data["pieces"][0].update(field)
            self.assertIsNone(game.encode(data))
        for t in [dict(tile_effects=[{}]),dict(autonomous_entities=[{}]),dict(pending_choice={"kind":"grant"}),
                  dict(current_turn="unknown"),dict(battle=dict(over=True)),dict(pieces=p["pieces"][:3])]:
            self.assertIsNone(game.encode(dict(p,**t)))
        k = next(x for x in p["pieces"] if x["type"]=="classic_king")
        k["has_moved"] = False
        self.assertIsNone(game.encode(p))

    def test_no_double_step_right(self):
        pieces = [unit("classic_king","white",7,4,has_moved=True),
                  unit("classic_king","black",0,4,has_moved=True),
                  unit("pawn","white",3,2,has_moved=True),unit("pawn","black",3,3,has_moved=True)]
        p = position("white",pieces)
        self.assertEqual("PP",game.encode(p)[0])
        last = {"from":[1,3],"to":[3,3],"piece_type":"pawn","piece_color":"black"}
        self.assertIsNone(game.encode(dict(p,last_move=last)))
        self.assertEqual(game.encode(p),game.encode(dict(p,last_move=dict(last,**{"from":[2,3]}))))

    def test_progress_and_adversarial_defense(self):
        order = sorted((-2,5,0,-8,3),key=game.three.rank,reverse=True)
        self.assertEqual(order,[3,5,0,-8,-2])
        self.assertEqual([game.three.back(v) for v in (0,1,-2,15,-22)],[0,-2,3,-16,23])

    def test_require_both_forward_passes(self):
        total = graph.shape("RB")[1]
        lines = [label+" "+str(total)+" 70000000 99 11 0 105" for label in ("solved","verified","reversed")]
        graph.parse("RB","\n".join(lines))
        for v in (lines[:2],lines+[lines[-1]],lines[:2]+[lines[-1]+"1"]):
            with self.assertRaises(ValueError): graph.parse("RB","\n".join(v))


if __name__=="__main__":
    unittest.main()
