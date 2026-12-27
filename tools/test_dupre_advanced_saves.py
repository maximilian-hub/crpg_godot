"""Protect the deadline, choice owner and order of the last-chance comparison."""
import unittest
from collections import Counter
import review_dupre_advanced_saves as study
import review_dupre_advanced_quarterly as quarterly
from dupre_supplement import sha


def track(side="black"):
    return {d:dict(question=study.before(dict(current_turn=side),"white",d),number=15-d,player="regular",
                   action="e2e4",choices=[]) for d in (4,3,2,1)}


def answers(t,results):
    return {sha(t[d]["question"]):dict(status=result) for d,result in enumerate(results,1)}


class Defenses(unittest.TestCase):
    def test_do_not_skip_an_earlier_unknown(self):
        t = track()
        proved = answers(t,["won","won","open","survives"])
        row,pending = study.boundary(t,proved)
        self.assertIsNone(pending)
        self.assertEqual((row["kind"],row["depth"],len(row["forced"])),("unresolved",3,2))
        del proved[sha(t[3]["question"])]
        self.assertEqual(study.boundary(t,proved),(None,t[3]["question"]))

    def test_a_position_can_require_a_reaction_on_the_other_players_turn(self):
        for side,kind in (("black","defense"),("white","response")):
            t = track(side)
            row,pending = study.boundary(t,answers(t,["won","won","survives","won"]))
            self.assertIsNone(pending)
            self.assertEqual((row["kind"],row["depth"],row["number"],len(row["forced"])),(kind,3,12,2))
            self.assertEqual(study.boundary(t,answers(t,["won"]*4))[0]["kind"],"already_forced")

    def test_no_reversal_past_the_end(self):
        p = dict(battle=dict(over=False))
        self.assertEqual(study.reply(p,"black",0),("survives",None))
        self.assertEqual(study.reply(p,"black",3),("",study.before(p,"black",3)))
        for result,label in (("black","won"),("white","survives"),("draw","survives")):
            self.assertEqual(study.reply(dict(battle=dict(over=True,result=result)),"black",3),(label,None))

    def test_credit_needs_a_timely_unconditional_defense(self):
        row = dict(timely=True,actual="worker",reason="",missed=False,after="survives",
                   side="black",choices=[dict(owner="black")])
        self.assertEqual(study.verdict(row),"held")
        for s in (dict(actual="emergency"),dict(timely=False),dict(missed=True),dict(reason="unverified_fallback")):
            self.assertEqual(study.verdict(dict(row,**s)),"uncredited")
        self.assertEqual(study.verdict(dict(row,choices=[dict(owner="black"),dict(owner="white")])),"conditional")
        self.assertEqual(study.verdict(dict(row,after="open")),"open")
        self.assertEqual(study.verdict(dict(row,after="won")),"lost")

    def test_schedule_gives_every_case_three_identical_questions_per_arm(self):
        cases = {str(i):study.before(dict(current_turn="black",battle=dict(over=False),n=i),"white",6)
                 for i in range(19)}
        jobs = list(study.schedule(cases))
        self.assertEqual(len(jobs),36)
        self.assertEqual(len({k for k,_ in jobs}),36)
        counts = Counter()
        for _,block in jobs:
            self.assertLessEqual(len(block),8)
            for q in block:
                self.assertEqual(cases[q["id"]]["position"],q["position"])
                self.assertEqual(q["players"]["white"],q["players"]["black"])
                self.assertEqual((q["ms"],q["length"],any(q["book"].values())),(7000,1,False))
                counts[q["id"],q["players"]["black"],q["pace"]]+=1
        self.assertEqual(len(counts),19*4)
        self.assertEqual(set(counts.values()),{3})


class Quarterly(unittest.TestCase):
    def test_two_exact_grants_are_required(self):
        a = dict(grant="bishop")
        b = dict(grant="rook")
        proposal = dict(depth=7,prior=dict(action=a,bound="exact"),alternative=dict(action=b,bound="exact"))
        f = dict(pair=proposal,line=[b],depth=6,stop="clock",status="partial_comparison",iterations=[dict(line=[a])])
        t = dict(engine="advanced",details=dict(tried=[],book={}),forecast=f)
        self.assertEqual(quarterly.partial(t),proposal)
        with self.assertRaises(ValueError):
            quarterly.partial(dict(t,forecast=dict(f,line=[a])))
        proposal["prior"]["bound"] = "upper"
        with self.assertRaises(ValueError):
            quarterly.partial(t)

    def test_extending_the_horizon_must_reproduce_the_completed_move(self):
        line = [dict(piece_id="1")]
        f = dict(depth=7,stop="target",verification="none",line=line,value=10,resolutions=70)
        t = dict(engine="advanced",details=dict(tried=[],book={}),forecast=f)
        r = dict(depth=8,status="completed",iterations=[
            dict(depth=i,line=line,score=10,resolutions=10*i) for i in range(1,9)])
        self.assertEqual(list(quarterly.horizon(t,r)),["7","8"])
        with self.assertRaises(ValueError):
            quarterly.horizon(t,dict(r,iterations=r["iterations"][:6]))
        r["iterations"][6]["score"]=0
        with self.assertRaises(ValueError):
            quarterly.horizon(t,r)
