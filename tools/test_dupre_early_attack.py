"""Regression tests for the cost and outcome accounting in 7n.1 and 7s."""
import unittest
from copy import deepcopy
from itertools import groupby

import check_dupre_later_finish as later
import time_dupre_early_attack as study


def short():
    return dict(current_turn="white",battle=dict(over=False,result=""))


def result(won,deadline=5,**fields):
    a = dict(win=won,decision="x",actor="worker",status="completed",us=100)
    if won: a["latest"] = deadline
    return dict(a,**fields)


class ExtraTurns(unittest.TestCase):
    def test_earliest_bound_is_binding(self):
        rec = dict(finding="beyond",bound=7,outcome="unfinished",actions=7,
                   claims=[dict(due=11),dict(due=9)],deadline=9)
        items = dict(results={"trial/a":rec,"installed/a":dict(finding="converted")})
        self.assertEqual(later.extensions(items),{"a":9})
        for bad in (dict(deadline=11),dict(bound=9,actions=9),dict(actions=5),dict(outcome="won")):
            with self.assertRaises(ValueError):
                later.extensions(dict(results={"trial/a":dict(rec,**bad)}))

    def test_prefix_preserves_choices_position_and_tokens(self):
        seq = [dict(played=dict(choices=["knight"]),settled=short(),
                    forecast=dict(extension_win=dict(tokens=[1,-2,3])),commit_us=23)]
        extra = deepcopy(seq+seq)
        extra[0]["commit_us"] = 45
        self.assertTrue(later.prefix(seq,extra)["matched"])
        for replacement in (dict(played=dict(choices=["bishop"])),dict(settled={}),
                            dict(forecast=dict(extension_win=dict(tokens=[1,-1,3])))):
            trial = deepcopy(extra)
            trial[0].update(replacement)
            self.assertFalse(later.prefix(seq,trial)["matched"])
        self.assertFalse(later.prefix(seq,[])["matched"])


class BeforeDeepening(unittest.TestCase):
    def test_one_position_per_pair_with_no_prior_material(self):
        cases = {name:dict(position=short(),first="x",line=[1]) for name in ("b","a")}
        jobs = list(study.orders(cases,["a"]))
        self.assertEqual(len(jobs),8)
        first = {}
        for tag,group in groupby(jobs,lambda x:x[3]["id"]):
            (a,k,n,q),(b,key,cycle,r) = group
            self.assertNotEqual(a,b)
            self.assertEqual((k,n,q),(key,cycle,r))
            self.assertEqual((q["pace"],q["ms"],q["work"]),("maximum",7000,-1))
            self.assertFalse(any(q["book"].values()))
            self.assertFalse({"hint","line","carry","first"} & set(q))
            self.assertEqual(q["position"],short())
            first[tag] = a
        self.assertEqual(first,{"a/0":"late","b/0":"early","a/1":"early","a/2":"late"})
        for bad in (["c"],["b","b"]):
            with self.assertRaises(ValueError): list(study.orders(cases,bad))

    def test_failures_are_bound_to_the_first_prediction(self):
        it = dict(depth=5,score=999997,line=[1,2,3])
        failed = dict(depth=5,search=5,audit=1,us=7)
        f = dict(early=failed,iterations=[it,dict(it,depth=6)])
        compare = lambda info,arm="early": study.attempt(arm,dict(forecast=info),dict(us=9))
        self.assertEqual(compare(f),dict(failed,success=False))
        for bad in (dict(depth=6),dict(search=63489),dict(audit=-1),dict(us=10)):
            with self.assertRaises(ValueError): compare(dict(f,early=dict(failed,**bad)))
        with self.assertRaises(ValueError): compare(f,"late")
        with self.assertRaises(ValueError): compare(dict(f,iterations=[dict(it,score=0)]))

    def test_verified_changes_do_not_count_as_new_wins(self):
        a = result(True,7)
        b = result(True,9,proof="tree",decision="y",early=dict(success=True))
        cases = {"a/0":dict(late=a,early=b),
                 "b/0":dict(late=result(False),early=b),
                 "c/0":dict(late=b,early=a),
                 "b/1":dict(late=b,early=result(False,actor="emergency",us=7000001))}
        r = study.totals(cases)
        main,again = r["first"],r["repeats"]
        self.assertEqual((main["pairs"],main["gains"],main["losses"]),(3,1,0))
        self.assertEqual((main["longer"],main["shorter"],main["changed"]),(1,1,3))
        self.assertEqual((main["early_wins"],main["early_extra"],main["early_proved"]),(3,2,2))
        self.assertEqual((again["losses"],again["early_late"],again["early_fallback"]),(1,1,1))


if __name__=="__main__": unittest.main()
