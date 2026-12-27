"""Keep attack cost, tactical eligibility and root comparisons separate."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import check_dupre_deflection as defend
from check_dupre_quarterly_defense import bounds,choices
from dupre_report_stamp import plain,stamp
from dupre_supplement import digest,read,sha
import review_dupre_reach as reach


def mark(depth,work,audit,us):
    return dict(depth=depth,work=work,audit=audit,total_us=us)


class ReportStamp(unittest.TestCase):
    def test_nested_evidence_round_trip(self):
        proof = Counter({"split":1,"placement":0})
        data = dict(answers=[dict(proofs=proof)],prompts=(Counter(),))
        with TemporaryDirectory() as folder:
            dest = Path(folder)/"report.json"
            stamp(dest,data,True)
            stamp(dest,data,False)
            self.assertEqual(sha(data),sha(read(dest)))
            self.assertIs(type(plain(data)["answers"][0]["proofs"]),dict)
            self.assertIs(data["answers"][0]["proofs"],proof)
            proof["split"] = True
            with self.assertRaisesRegex(ValueError,"type mismatch"):
                stamp(dest,data,True)
            self.assertIs(type(read(dest)["answers"][0]["proofs"]["split"]),int)


class StageCosts(unittest.TestCase):
    def setUp(self):
        self.spec = read(reach.study.PLAN)
        self.row = dict(status="completed",before=[mark(3,5,2,10),mark(5,15,2,30),mark(7,35,2,80)],
                        work=60,audit=12,total_us=125)

    def test_just_before_winning_stage(self):
        # The forecast failed first. Discovery then won at seven.
        case = dict(hp=2,forecast=True)
        compare = lambda policy: reach.cutoff(self.row,case,policy)
        self.assertEqual((7,10,False),compare("forecast"))
        self.assertEqual((7,10,False),compare("one_hp"))
        self.assertEqual((17,30,False),compare("other_three"))
        self.assertEqual((37,80,False),compare("other_five"))
        for key in ("other_seven","other_nine","all"):
            self.assertEqual((72,125,True),compare(key))

    def test_any_king_with_one_hit_point(self):
        case = dict(hp=1,forecast=False)
        self.assertEqual((0,0,False),reach.cutoff(self.row,case,"forecast"))
        self.assertEqual((72,125,True),reach.cutoff(self.row,case,"one_hp"))
        self.assertEqual((72,125,True),reach.cutoff(self.row,case,"other_three"))

    def test_early_exit_and_bad_instrumentation(self):
        case = dict(hp=2,forecast=False)
        early = dict(status="open",confirmed=False,before=[mark(3,0,0,1)],work=5,audit=0,total_us=4)
        self.assertIsNone(reach.inspect(early,case,self.spec))
        self.assertEqual((5,4,False),reach.cutoff(early,case,"other_three"))
        self.assertEqual((0,0,False),reach.cutoff(early,case,"one_hp"))
        for broken in [dict(early,before=[mark(5,0,0,0)]),dict(early,before=[mark(3,0,0,5)]),
                       dict(early,work=63489),dict(early,confirmed=True)]:
            with self.assertRaises(ValueError): reach.inspect(broken,case,self.spec)

    def test_availability(self):
        info = dict(book={},depth_cap=9,target=1500000)
        row = dict(status="completed",stop="target",depth=7,verification="none",line=[{}],value=0)
        t = dict(forecast=row,actual="worker",calls=1,details=info,commit_us=6400000)
        self.assertEqual("eligible",reach.category(t,self.spec))
        self.assertEqual("close",reach.category(dict(t,commit_us=6400001),self.spec))
        self.assertEqual("book",reach.category(dict(t,details=dict(info,book={"proposed":{"kind":1}})),self.spec))
        self.assertEqual("verified",reach.category(dict(t,forecast=dict(row,verification="strategy_win")),self.spec))
        self.assertEqual("partial",reach.category(dict(t,forecast=dict(row,stop="clock")),self.spec))
        self.assertEqual("emergency",reach.category(dict(t,forecast={},actual="emergency"),self.spec))


class DefensiveReview(unittest.TestCase):
    def test_independent_defenses_and_refutation_agree(self):
        # Three independently run analyses must refer to the very same
        # position, proof of loss and replacement, even after a rebuild.
        path = defend.ROOT/"refutations-original.json"
        proposals = read(path)
        all_moves = read(defend.ROOT/"defenders-checked.json")
        worker = read(defend.ROOT/"deflect-checked.json")
        for report in (proposals,all_moves,worker):
            self.assertEqual(report.pop("check"),sha(report))
        self.assertEqual(digest(path),worker["prior"])
        event = proposals["events"]["quiet-quarterly_initiative-white.64"]
        refutation = proposals["results"][event["case"]]["1000000"]
        first = all_moves["outcomes"][event["move"]]
        self.assertEqual(first["position"],event["after"])
        self.assertEqual(first["position"],worker["proofs"]["against"]["after"])
        self.assertEqual("won",first["result"])
        self.assertEqual(event["answer"],first["proof"]["answer"]["first"])
        self.assertEqual(refutation["proof"],worker["proofs"]["against"]["tokens"])
        rows = all_moves["scores"]["comparison"]
        self.assertEqual(55,len(rows))
        self.assertEqual(57,len(all_moves["outcomes"]))
        tied = [r for r in rows if r["observed"]==event["score"] and r["bound"]=="upper"]
        held = {k for k,v in all_moves["outcomes"].items() if v["result"]=="survives"}
        self.assertEqual({"h2g1","h2g2","e2h5"},held)
        self.assertEqual(6,len(tied))
        self.assertEqual(held,{r["move"] for r in tied if r["exact"]>0})
        replacement = worker["controls"][0]["after"]
        self.assertIn(replacement,held)
        self.assertEqual(replacement,max(tied,key=lambda r:r["exact"])["move"])

    def test_fixed_allowance_and_cancellation(self):
        result = read(defend.ROOT/"deflect-checked.json")
        self.assertEqual(12,result["checks"])
        choice,*rejected = result["controls"]
        self.assertTrue(choice["changed"])
        self.assertLess(result["base"]+choice["work"],1500000)
        self.assertEqual(choice["attack"]+choice["second"]+choice["compare"]+2+
                         sum(result["proofs"]["against"][k] for k in ("actions","prompts")),choice["work"])
        self.assertTrue(all(not c["changed"] and c["after"]==choice["before"] for c in rejected))
        self.assertEqual(choice["work"],rejected[-1]["work"])

    def test_cutoff_tie_does_not_get_an_exact_score(self):
        route = dict(piece_id="a",kind=0,target=[0,2],path=[[0,2]],promotion="queen")
        route["from"] = [1,2]
        row = dict(action=route,value=30,bound="upper")
        exact = dict(action=dict(route,promotion="knight"),value=-10,bound="exact")
        result = dict(tables=[[row,row]])
        compare = dict(tables=[[exact,exact]])
        self.assertEqual([-10,-10],[x["exact"] for x in bounds(result,compare)])
        self.assertEqual(4,len(choices([row,row])))
        for false in [dict(row,bound="exact"),dict(row,value=-11)]:
            with self.assertRaises(ValueError): bounds(dict(tables=[[false]]),compare)


if __name__=="__main__": unittest.main()
