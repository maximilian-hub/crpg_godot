"""Guard exact values against orientation errors, lost rights and unsupported states."""
from copy import deepcopy
from pathlib import Path
import unittest

from check_dupre_endings import back,decode,encode,rank
from check_dupre_extended_clock import reliable,soft
from dupre_supplement import digest,read
from solve_dupre_endings import ARCHIVE,STRIP,VALID


class Endings(unittest.TestCase):
    def test_rights_both_sides(self):
        for black in (False,True):
            for band,other in ((313,121),(314,128),(305,297),(312,304)):
                index = (60*64+4)*2+int(black)
                p = decode(band*STRIP+index,black)
                self.assertEqual(band*STRIP+index,encode(p))
                extra, = [m for m in p["pieces"] if m["type"]!="classic_king"]
                extra["has_moved"] = True
                self.assertEqual(other*STRIP+index,encode(p))

    def test_no_aliases(self):
        p = decode(STRIP+(60*64+4)*2)
        for field,bad in (("granted_movement_types",["rook"]),("current_hp",2),("attack_power",2),
                          ("current_cooldown",2),("stun_timer",1),("type","quarterly_initiative_king")):
            q = deepcopy(p)
            q["pieces"][0][field] = bad
            self.assertIsNone(encode(q))
        for field in ("autonomous_entities","tile_effects"):
            self.assertIsNone(encode(dict(p,**{field:[{}]})))
        with self.assertRaises(ValueError): decode(STRIP+(60*64)*2)
        self.assertIsNone(encode(dict(p,pieces=p["pieces"]+[p["pieces"][0]])))

    def test_actor_distance(self):
        self.assertEqual([4,0,-6],[back(v) for v in (-3,0,5)])
        self.assertEqual([-2,-29,0,30,1],sorted([0,-2,-29,1,30],key=rank))


class ExtendedTiming(unittest.TestCase):
    def test_late_result_not_counted(self):
        good = dict(us=7000000,error="",actual="worker",depth=12)
        self.assertEqual(12,reliable([good,good,dict(good,depth=19)]))
        self.assertEqual(5,reliable([good,dict(good,us=7000001),dict(good,depth=5)]))
        self.assertEqual(0,reliable([good,dict(good,actual="emergency"),dict(good,error="deadline")]))

    def test_pacing_past_seven(self):
        it = [dict(resolutions=2**n) for n in range(8)]
        f = dict(depth=8,attempted=8,stop="target",verification="none",status="completed",
                 resolutions=130,iterations=it,estimated_work=260,strategy_work=2)
        soft(f,20,200)
        for k,v in (("strategy_work",1),("estimated_work",256),("attempted",9),("verification","won")):
            with self.assertRaises(ValueError): soft(dict(f,**{k:v}),20,200)
        with self.assertRaises(ValueError): soft(f,8,200)
        with self.assertRaises(ValueError): soft(f,20,260)


if __name__=="__main__":
    unittest.main()
