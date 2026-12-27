"""A proved defeat requires both bounds, the actual defense and the full shared budget."""
import unittest
from copy import deepcopy

from check_dupre_delay import LABEL,bind,extract
from check_dupre_delay_clock import paced
from time_dupre_delay import schedule
from dupre_native_controls import position,unit


def proof():
    p = position("black",[unit("classic_king","black",0,0),unit("classic_king","white",2,2),
                          unit("queen","white",2,1)])
    def step(i,u):
        return dict(piece_id=p["pieces"][i]["id"],kind=0,target=u,path=[u],
                    **{"from":p["pieces"][i]["coordinate"]})
    actions = [step(0,x) for x in ([0,1],[1,0],[1,1])]
    q = dict(position=p,witness=True,depth=20)
    line = [actions[1],step(2,[1,0])]
    value = -999998
    rows = [dict(bound="exact",action=a,value=value) for a in actions]
    iteration = dict(line=line,score=value,resolutions=110)
    r = dict(status="completed",stop="",attempted=2,depth=2,verification=LABEL,line=line,
        iterations=[{},iteration],tables=[[],rows],value=value,resolutions=117,defense_work=7,
        force=[-3,1,1,1],delay=[2],force_size=4,delay_size=1,defeat_in=2)
    full = dict(answers={},latest=2,roots=[dict(action=a) for a in actions],all=1,selected=3)
    held = dict(answers={},latest=1,roots=[dict(action=actions[1])],all=0,selected=1,results=dict(live=1))
    trees = dict(force=dict(summary=full,side="white"),delay=dict(summary=held,side="black"))
    return q,r,trees


class Bounds(unittest.TestCase):
    def test_two_independent_questions(self):
        q,r,trees = proof()
        plans = extract(q,r)
        for k,who,win,n,work in (("force","white",True,2,6),("delay","black",False,1,1)):
            a,b = plans[k]
            self.assertEqual([who,win,n,work],[a["side"],a["win"],a["depth"],b["work"]])
        bind(r,trees)

    def test_missing_half_or_wrong_move(self):
        q,r,trees = proof()
        for patch in [dict(force=[3,1,1,1]),dict(delay=[-3]),dict(force_size=2),dict(delay=[]),
                      dict(attempted=3),dict(stop="clock"),dict(defeat_in=1),dict(strategy=[1]),
                      dict(defense_work=6,resolutions=116),dict(defense_work=65,resolutions=175),
                      dict(verification="none")]:
            with self.assertRaises(ValueError): extract(q,dict(r,**patch))
        with self.assertRaises(ValueError): extract(dict(q,exact=True),r)
        with self.assertRaises(ValueError): extract(dict(q,depth=2),r)
        with self.assertRaises(ValueError): bind(dict(r,delay=[3]),trees)
        for patch in (dict(latest=0),dict(results=dict(draw=1)),dict(answers={"black/grant":1})):
            other = deepcopy(trees)
            other["delay"]["summary"].update(patch)
            with self.assertRaises(ValueError): bind(r,other)

    def test_time_and_failed_attempt(self):
        t = dict(iterations=[dict(resolutions=n) for n in (1,3,6,12,110)],resolutions=115,
                 defense_work=5,estimated_work=115,status="completed",stop="target",depth=5,
                 attempted=5,verification="none")
        paced(t,114)
        with self.assertRaises(ValueError): paced(dict(t,defense_work=4),114)
        with self.assertRaises(ValueError): paced(dict(t,estimated_work=114),114)

    def test_expand_only_for_large_two_action_defenses(self):
        q,r,_ = proof()
        r["tables"][1] *= 17
        r.update(force=[-51]+[1]*51,force_size=52,defense_work=103,resolutions=213)
        with self.assertRaises(ValueError): extract(q,r)
        self.assertEqual(set(extract(q,r,last=True)),{"force","delay"})
        extract(q,dict(r,defense_work=205,resolutions=315),last=True)
        with self.assertRaises(ValueError):
            extract(q,dict(r,defense_work=206,resolutions=316),last=True)
        r["iterations"][1]["score"] = -999997
        with self.assertRaises(ValueError): extract(q,r,last=True)

    def test_balance_clocks(self):
        p = proof()[0]["position"]
        boards = {str(i):p for i in range(9)}
        groups = {}
        for arm,pace,tag,jobs in schedule(boards):
            for task in jobs:
                key = pace,task["id"]
                groups.setdefault(key,[]).append(arm)
                self.assertEqual([7000,-1],[task["ms"],task["work"]])
        self.assertEqual(18,len(groups))
        for a,b,c,d in groups.values():
            self.assertNotEqual(a,b)
            self.assertEqual([a,b],[d,c])


if __name__=="__main__":
    unittest.main()
