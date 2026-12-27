"""Keep depth claims, match counting and deadline handling separate."""
import unittest

from check_dupre_forcing import jobs
from dupre_forcing import settings, schedule, validate
from review_dupre_forcing import counts, observed, opportunities
from time_dupre_forcing import assess, indices, orders, stats


def reply(depth=3, work=9, status="candidate", tokens=None, **kw):
    attempt = dict(depth=depth,work=work,nodes=8,hits=1,prompts=1,examined=72,excluded=5,
                   deepest=depth,status=status)
    record = dict(attempts=[attempt],work=work,status=status,us=9,
                  tokens=([1,-2,2,3] if tokens is None else tokens))
    return dict(record,**kw)


class Forcing(unittest.TestCase):
    def setUp(self):
        self.g = jobs()
        self.q = self.g["bare.white"]
        self.p = settings()

    def test_public_questions(self):
        self.assertEqual(len(self.g),20)
        for v in self.g.values():
            q = schedule(self.p,v["position"])
            self.assertEqual(sum(s["limit"] for s in q["steps"]),q["limit"])
            self.assertEqual((q["depth"],q["side"],q["win"]),(11,v["position"]["current_turn"],True))
        with self.assertRaises(ValueError):
            schedule(self.p,dict(self.q["position"],random_states={}))

    def test_discard_every_partial_tree(self):
        validate(self.q,reply())
        for interrupted in ("limit","unknown","unsupported","interrupted"):
            with self.assertRaises(ValueError):
                validate(self.q,reply(work=self.q["limit"],status=interrupted))
        for r in (reply(tokens=[]),reply(tokens=[-2,1,1]),reply(work=2),reply(depth=5)):
            with self.assertRaises(ValueError): validate(self.q,r)
        with self.assertRaises(ValueError): validate(dict(self.q,usec=9),reply())

    def test_do_not_skip_the_next_attempt(self):
        q = schedule(self.p,self.q["position"])
        failed = reply(status="unknown",tokens=[])
        with self.assertRaises(ValueError): validate(q,failed)
        passed = reply(depth=5)
        passed["attempts"].insert(0,failed["attempts"][0])
        passed["work"] += failed["work"]
        validate(q,passed)
        passed["attempts"][0]["status"] = "candidate"
        with self.assertRaises(ValueError): validate(q,passed)

    def test_schedule_has_one_clock(self):
        keys = list("abcdefg")
        self.assertEqual(len(orders(keys)),3)
        for order in orders(keys): self.assertEqual(sorted(order),keys)
        self.assertEqual(indices(120),[20,60,100])
        self.assertEqual(indices(1),[0,0,0])
        baseline = dict(status="unknown",work=8,attempts=[])
        r = dict(baseline,tokens=[],us=17)
        timely = assess(r,baseline,20)
        late = assess(dict(r,us=21,status="interrupted"),baseline,20)
        for change in (dict(us=20),dict(work=7),dict(tokens=[1]),dict(status="interrupted")):
            with self.assertRaises(ValueError): assess(dict(r,**change),baseline,20)
        self.assertEqual(stats([timely,late]),dict(n=2,median=19,p95=21,maximum=21,
                                                   proved=0,returned=0,stopped=1,work=16))

    def test_match_cutoff_and_alternating_turns(self):
        line = [dict(side=s,winner="") for s in ("white","white","black")]
        self.assertEqual(observed(line,0,4),"censored")
        self.assertEqual(observed(line,0,3),"live")
        line[-1]["winner"] = "white"
        self.assertEqual(observed(line,0,2),"live")
        self.assertEqual(observed(line,1,2),"won")
        self.assertEqual(observed(line,2,1),"other")
        line[-1]["winner"] = "draw"
        self.assertEqual(observed(line,1,2),"other")

    def test_do_not_count_a_repeated_board_as_another_discovery(self):
        move = {"piece_id":"p","kind":1,"from":[7,0],"target":[5,2],"path":[[6,1],[5,2]]}
        proof = dict(action=move,first="test",latest=9,actions=20,prompts=7,leaves=10)
        records = dict(x=dict(proof=proof,status="candidate",work=100,attempts=[]))
        t = dict(key="k1",board="x",move="test",panel="maximum",player="advanced",side="black",
                 score=50,depth=7,choices=[{}],other=True,book=False,timely=True,fallback=False,
                 reported="none",winner="",route=move)
        games = {"a":[t],"b":[dict(t,key="k2",route=dict(move,path=[[6,0],[5,2]]))]}
        events = opportunities(games,records)
        self.assertTrue(events["k1"]["same_route"])
        self.assertFalse(events["k2"]["same_route"])
        self.assertEqual(events["k1"]["observed"],"censored")
        summary = counts(games,events,records)
        self.assertEqual((summary["turns"],summary["boards"],summary["checks"]["actions"]),(2,1,20))
        self.assertEqual(summary["players"]["maximum/advanced"]["with_win"],2)
        self.assertEqual(summary["players"]["maximum/advanced"]["same"],1)
