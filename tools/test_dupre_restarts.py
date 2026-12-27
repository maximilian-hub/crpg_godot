"""Preserve progress and identity when comparing repeated summons."""
import unittest
from copy import deepcopy

from dupre_native_controls import position,unit
from dupre_restarts import chase_state,deferred,track


class Pursuit(unittest.TestCase):
    def setUp(self):
        source = unit("wraith_king","white",7,4)
        target = unit("classic_king","black",0,4)
        rook = unit("rook","black",0,0)
        spare = unit("bishop","black",1,7)
        self.p = position("white",[rook,target,spare,source])
        def shot(piece,seq):
            return dict(type="wraith",owner_color="white",source_piece_id=source["id"],
                        target_piece_id=piece["id"],coordinate=[7,4],id="entity_"+str(seq),
                        custom=dict(next_move_turn=self.p["global_turn_number"]+seq))
        self.p["autonomous_entities"] = [shot(target,1),shot(rook,2)]
        self.cast = {"from":[7,4],"piece_id":source["id"],"color":"white","kind":1,"target":[0,4]}

    def test_eligibility(self):
        for arm in ("restart","dismiss"):
            self.assertTrue(deferred(arm,self.p,self.cast))
            self.assertFalse(deferred(arm,self.p,dict(self.cast,kind=0)))
            self.assertFalse(deferred(arm,dict(self.p,autonomous_entities=[]),self.cast))
        different = dict(self.cast,target=[1,7])
        self.assertFalse(deferred("restart",self.p,different))
        self.assertTrue(deferred("dismiss",self.p,different))
        self.p["autonomous_entities"][0]["coordinate"] = [6,3]
        self.assertFalse(deferred("restart",self.p,self.cast))
        self.assertTrue(deferred("dismiss",self.p,self.cast))

    def test_time_and_order(self):
        copy = deepcopy(self.p)
        copy["next_state_id"] += 2
        copy["global_turn_number"] += 2
        for a in copy["autonomous_entities"]:
            a["id"] += "a"
            a["custom"]["next_move_turn"] += 2
        self.assertEqual(chase_state(copy),chase_state(self.p))
        copy["autonomous_entities"].reverse()
        self.assertNotEqual(chase_state(copy),chase_state(self.p))
        copy["autonomous_entities"].reverse()
        copy["autonomous_entities"][0]["custom"]["next_move_turn"] -= 1
        self.assertNotEqual(chase_state(copy),chase_state(self.p))
        self.assertEqual(12,self.p["autonomous_entities"][0]["custom"]["next_move_turn"])

    def test_must_replace(self):
        with self.assertRaises(ValueError):
            track(self.p,[dict(played=self.cast,settled=self.p)])
        updated = deepcopy(self.p)
        updated["autonomous_entities"].pop(0)
        result = track(self.p,[dict(played=self.cast,settled=updated)])
        self.assertEqual(1,result["totals"]["restarts"])
        self.assertEqual(0,result["totals"]["restarts_before_step"])


if __name__=="__main__":
    unittest.main()
