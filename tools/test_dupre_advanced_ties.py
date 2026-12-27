"""Reject a claimed tie unless ordinary work, bounds and prior visits agree."""
import copy
import unittest

from dupre_advanced_ties import inspect,normal,same
from dupre_advanced_package import configure
from dupre_supplement import sha
from review_dupre_advanced_preferences import confirmed


def sample():
    a = dict(piece_id="1",kind=0,**{"from":[1,0]},target=[2,0],path=[[2,0]])
    b = dict(a,target=[3,0],path=[[3,0]])
    rows = [dict(action=a,value=10,bound="exact"),dict(action=b,value=10,bound="upper")]
    history = [dict(action=dict(a,color="white"))]
    before = dict(line=[a],value=10,depth=7,attempted=7,status="completed",stop="target",
                  verification="none",resolutions=200,estimated_work=510,
                  tables=[rows]*7,root_rows=rows,
                  iterations=[dict(score=10,line=[a],resolutions=20*(i+1)) for i in range(7)])
    after = dict(copy.deepcopy(before),line=[b],resolutions=221,
                 variation=dict(probes=1,changed=True,limited=False,work=21))
    return before,after,history


class Confirmation(unittest.TestCase):
    def test_live_change_requires_the_right_ply_and_completed_probe(self):
        _,after,history = sample()
        f = dict(after,depth=6,attempted=6,iterations=after["iterations"][:6])
        t = dict(id="decision",actual="worker",reason="",details=dict(tried=[]),forecast=f)
        self.assertEqual(confirmed(t),"development")
        with self.assertRaises(ValueError): confirmed(dict(t,details=dict(tried=history)))
        self.assertEqual(confirmed(dict(t,details=dict(tried=history),forecast=after)),"repetition")
        for change in (dict(depth=5,attempted=5),dict(stop="clock"),dict(attempted=7),
                       dict(variation=dict(f["variation"],limited=True))):
            with self.assertRaises(ValueError): confirmed(dict(t,forecast=dict(f,**change)))

    def test_same_depth_same_root_with_unmodified_record(self):
        before,after,history = sample()
        keep = copy.deepcopy(after)
        same(before,after,history)
        self.assertEqual(keep,after)
        self.assertEqual(before["line"],normal(after)["line"])
        self.assertNotEqual(after["line"],normal(after)["line"])
        with self.assertRaises(ValueError): same(before,after,history+[{"action":after["line"][0]}])

    def test_no_fake_confirmations(self):
        for changes in (dict(work=-2),dict(work=True),dict(work=101),dict(probes=0),
                        dict(changed=False),dict(limited=True),dict(changed=1)):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                _,after,history = sample()
                after["variation"].update(changes)
                inspect(after,history)

    def test_reject_bad_bound_earlier_changes_or_more_time(self):
        for field,value in (("value",-10),("bound","lower")):
            _,after,history = sample()
            after["root_rows"][1][field] = value
            with self.assertRaises(ValueError): inspect(after,history)
        before,after,history = sample()
        for field,value in (("estimated_work",509),("resolutions",222),("depth",6),("stop","work")):
            with self.assertRaises(ValueError): same(before,dict(after,**{field:value}),history)
        after["iterations"][0]["score"] = 0
        with self.assertRaises(ValueError): same(before,after,history)

    def test_completing_the_last_check_is_required(self):
        before,after,history = sample()
        after.update(stop="work",status="last_completed",line=before["line"])
        after["variation"]["changed"] = False
        same(before,after,history)
        after.update(stop="target",status="completed",resolutions=300,
                     assumptions=dict(choices={}),grant_work=dict(prompts=2,choices=5,pruned=1))
        after["variation"].update(work=100,limited=True)
        same(before,after,history)
        after["grant_work"]["pruned"] = 4
        with self.assertRaises(ValueError): inspect(after,history)

    def test_confirmation_needs_history(self):
        options = ("book","both","retained","classic","rescue","split","defense","paced","confirmed")
        stamp = dict(components=dict.fromkeys(options,{}),source=sha({}),files={})
        with self.assertRaises(ValueError): configure(stamp,"test",dict(maximum=9,balanced=9))
