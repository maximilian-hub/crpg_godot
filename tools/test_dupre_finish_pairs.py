"""The paired replay scores the original target and common limit independently."""
import unittest

from check_dupre_finish_pairs import pairs,select


def entry(i,outcome="live",**more):
    r = dict(observed=outcome,steps=7,series="games",tag="game",index=i,board="b"+str(i),side="white")
    return dict(r,**more)


def played(arm,n,**more):
    elapsed = dict(late=0,emergency=0)
    r = dict(arm=arm,actor="white",pace="maximum",bound=11,actions=n,first="e2h5",fork="x",
             outcome="won",actor_times=elapsed,defense_times=elapsed)
    return dict(r,**more)


def summary(a,b):
    return pairs(dict(x=dict(group="missed",goal=5,old_board=False)),
                 {"installed/x.maximum":a,"trial/x.maximum":b})["missed"]


class Forks(unittest.TestCase):
    def test_selection_without_hindsight_on_the_trial(self):
        events = dict(later=entry(7),earlier=entry(4),before=entry(2,"won"),
                      censored=entry(3,"censored"),short=entry(8,"won",side="black",steps=3),
                      control=entry(10,"won",side="black"),extra=entry(14,"won",side="black"))
        selected,duplicate = select(events,3)
        self.assertEqual({k:v["group"] for k,v in selected.items()},
                         dict(earlier="missed",control="control"))
        self.assertFalse(duplicate)
        self.assertEqual(select(dict(reversed(list(events.items()))),3),(selected,duplicate))

    def test_repeated_board_and_unfinished_game(self):
        entries = dict(held=entry(2,"won"),miss=entry(4,board="b2",tag="another"),
                       already=entry(3,"censored",tag="separate"))
        picked,duplicate = select(entries,3)
        self.assertEqual(duplicate,dict(held="miss"))
        self.assertEqual(list(picked),["miss"])
        with self.assertRaises(ValueError): select(dict(x=entry(2,"error")),3)

    def test_longer_win_gets_no_credit_at_the_earlier_deadline(self):
        s = summary(played("installed",5),played("trial",7,finding="converted",claims=[dict(at=1,due=7)]))
        self.assertEqual((s["target_losses"],s["cap_losses"],s["cap_trial"]),(1,0,1))
        self.assertEqual((s["converted"],s["immediate_proof"]),(1,1))
        s = summary(played("installed",11,outcome="unfinished"),played("trial",3))
        self.assertEqual((s["target_gains"],s["cap_gains"],s["target_losses"]),(1,1,0))

    def test_a_proof_must_cover_the_actual_game(self):
        a = played("installed",3)
        with self.assertRaises(ValueError):
            summary(a,played("trial",9,finding="missed",claims=[dict(at=1,due=7)]))
        with self.assertRaises(ValueError): summary(a,played("trial",9,actor="black"))
        s = summary(a,played("trial",11,outcome="unfinished",finding="beyond",claims=[dict(at=5,due=13)]))
        self.assertEqual((s["later_proof"],s["beyond"],s["cap_losses"]),(1,1,1))


if __name__=="__main__": unittest.main()
