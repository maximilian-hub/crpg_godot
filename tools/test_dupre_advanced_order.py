"""The seventh-ply comparison counts bad switches even when the pooled score improves."""
import unittest

from check_dupre_advanced_order import bounds, comparison, exact_value, truth
from probe_dupre_advanced_order import panels


class SeventhPly(unittest.TestCase):
    def test_sample_includes_clock_stops_with_no_switch(self):
        boards,cuts = panels()
        self.assertEqual(len(boards),17)
        self.assertEqual(sum(len(t) for t in cuts.values()),74)
        self.assertEqual(sum(t["status"]=="partial_comparison" for c in cuts.values() for t in c.values()),19)
        # One previously studied position plus three additional Wraith mirrors.
        untouched = {k for k,p in boards.items()
                     if any(w["type"]=="wraith" for w in p["autonomous_entities"])}
        self.assertIn("fork14",untouched)
        self.assertEqual((len(untouched),sum(len(cuts[k]) for k in untouched)),(4,21))

    def test_compare_primary_bounds_and_actual_prompt_answers_separately(self):
        a = dict(kind=1,piece_id="piece_0",**{"from":[4,0]},path=[],target=[4,2],grant="rook")
        b = dict(a,target=[3,0],grant="knight")
        rows = [dict(action=a,bound="exact",value=10),dict(action=b,bound="exact",value=-10)]
        oracle = dict(depth=7,status="completed",verification="none",attempted=7,value=10,
                      tables=[rows]*7,iterations=[dict(score=10,line=[a])]*7)
        ref = truth(oracle)
        sample = dict(oracle,depth=6,iterations=oracle["iterations"][:6])
        for val,valid in ((0,True),(-10,True),(-20,False)):
            other = dict(rows[1],bound="upper",value=val)
            sample["tables"] = [rows]*6+[[other]]
            if valid: bounds(ref,sample)
            else:
                with self.assertRaisesRegex(ValueError,"Unsound bound"): bounds(ref,sample)
            with self.assertRaisesRegex(ValueError,"Missing"): exact_value([other],b)
        with self.assertRaisesRegex(ValueError,"Missing"): exact_value(rows,dict(a,grant="bishop"))
        sample["tables"] = [rows]*6+[[rows[0]]*2]
        with self.assertRaisesRegex(ValueError,"duplicated"): bounds(ref,sample)
        with self.assertRaisesRegex(ValueError,"Lost legal"): bounds(ref,dict(sample,tables=[[rows[0]]]*7))

    def test_keep_lost_positions_distinct_from_lost_points(self):
        good = dict(key="a",work=100,cost=0,depth=7,status="completed")
        bad = dict(good,key="b",cost=10,depth=6,status="last_completed")
        prior = dict(good,key="c",cost=20,depth=6,status="partial_comparison")
        risks = dict(a=dict(hp=0,safe=1),b=dict(hp=-1,safe=0),c=dict(hp=0,safe=1))
        def entry(x,y):
            return dict(players=dict(standard=dict(seven=good,cuts={"trial":x}),
                                     experiment=dict(seven=good,cuts={"trial":y})))
        result = comparison({"x":entry(prior,good),"y":entry(good,bad)},"experiment",risks)
        for k in ("correct","lost_best","lost_depth","less_hp","new_loss","worse_boards","better_boards"):
            self.assertEqual(result[k],1,k)
        self.assertEqual(result["missed_points"],10)
