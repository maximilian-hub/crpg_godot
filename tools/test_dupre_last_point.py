"""The pacing experiment changes only the soft goal on a damaged king."""
import unittest

from check_dupre_last_point import additional,danger,schedule,QUARTERLY,verdicts
from dupre_forcing import clean
from dupre_supplement import sha
from review_dupre_advanced_records import PUBLIC


def position(current,health=1,maximum=4):
    pieces = [dict(type="quarterly_initiative_king",color="black",current_hp=health,max_hp=maximum),
              dict(type="classic_king",color="white",current_hp=1,max_hp=1)]
    return dict(pieces=pieces,current_turn=current,battle=dict(over=False,result=""),random_states=PUBLIC.copy())


def stop(used,guess,previous=3,before=5):
    return dict(stop="target",estimated_work=guess,resolutions=used,
                iterations=[dict(resolutions=n) for n in (1,1,1,1,previous,before,used)])


class Work(unittest.TestCase):
    def test_qualification_requires_lost_health_on_acting_king(self):
        self.assertTrue(danger(position("black")))
        self.assertFalse(danger(position("white")))
        self.assertFalse(danger(position("black",2)))
        self.assertFalse(danger(position("black",1,1)))

    def test_used_work_and_estimate_boundaries(self):
        cfg = dict(current=10,trial=20,cap=9,pace_from=7)
        self.assertTrue(additional(stop(12,12),cfg))
        tied = dict(stop(12,12),resolutions=19,variation=dict(work=7))
        self.assertTrue(additional(tied,cfg))
        self.assertFalse(additional(stop(13,13),cfg))
        self.assertTrue(additional(stop(9,15),cfg))
        self.assertTrue(additional(stop(8,14),cfg))
        self.assertFalse(additional(stop(20,20,4,4),cfg))
        self.assertFalse(additional(dict(stop="clock"),cfg))
        with self.assertRaises(ValueError): additional(stop(8,13),cfg)

    def test_paired_rotations_keep_every_clock_and_board(self):
        b = position("black")
        items = {k:dict(position=b,board=sha(b)) for k in QUARTERLY}
        jobs = list(schedule(items,False,False))
        self.assertEqual(len(jobs),12)
        for (a,cycle,k,x),(c,d,j,y) in zip(jobs[::2],jobs[1::2]):
            self.assertNotEqual(a,c)
            self.assertEqual([cycle,k,x],[d,j,y])
            self.assertEqual([x["position"],x["ms"],x["pace"]],[b,7000,"maximum"])
        for k in QUARTERLY:
            lead = [a for a,_,j,_ in jobs[::2] if j==k]
            self.assertEqual(lead,[lead[0],lead[1],lead[0]])
            self.assertNotEqual(*lead[:2])

    def test_retained_turn_keeps_original_opponent_as_threat(self):
        b = clean(position("black"))
        e = clean(position("white"))
        pair = dict(side="black",current=dict(position=sha(b),action="attack"),
                    trial=dict(position=sha(e),action="move"))
        cases = verdicts({"id":pair},{"current/id":b,"trial/id":e},dict(limit=1000,horizon=3))
        self.assertEqual(len(cases),2)
        self.assertEqual({v["side"] for v in cases.values()},{"white"})


if __name__=="__main__": unittest.main()
