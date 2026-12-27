"""Make an exit earn its true score and survive an actual reply."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import review_dupre_advanced_exits as exits
import probe_dupre_advanced_exits as probes
import probe_dupre_advanced_reuse as reuse
import review_dupre_advanced_consequences as consequences
import review_dupre_advanced_counterplay as counterplay
import review_dupre_advanced_forks as forks
from test_dupre_advanced_ties import sample


class Departures(unittest.TestCase):
    def test_an_isolated_probe_uses_the_actual_slot_and_visit_count(self):
        _,f,_ = sample()
        rows = f["root_rows"]
        exact = [dict(v,bound="exact") for v in reversed(rows)]
        def item(i,seen):
            return dict(move=exits.name(rows[i]["action"]),cost=0,outside=True,seen=seen,
                        prompts=0,over=False,risk=dict(safe=1,hp=0))
        options = [item(1,0),item(0,1)]
        self.assertEqual(probes.first_choices(exact,options,rows,1),{2:rows[1]["action"]})
        self.assertEqual(probes.first_choices(exact,options,rows,0),{})
        with self.assertRaises(ValueError):
            probes.first_choices(exact,options,[rows[0],dict(rows[1],value=12)],1)

    def test_cost_of_a_first_probe_is_separate_from_changing_within_cycle(self):
        r = dict(continued=dict(changed=False),first={})
        self.assertEqual(probes.evaluate(r,set(),{},{}),"no_eligible_exit")
        p = dict(global_turn_number=8,pieces=[],autonomous_entities=[],battle=dict(over=False))
        risks = {"candidate":dict(hp=0,safe=1)}
        r["first"]["3"] = dict(check="candidate",changed=True,fits=False)
        self.assertEqual(probes.evaluate(r,set(),risks,{"candidate":p}),"first_too_costly")
        r["first"]["3"]["fits"] = True
        self.assertEqual(probes.evaluate(r,set(),risks,{"candidate":p}),"can_fit_first")
        with self.assertRaises(ValueError):
            probes.evaluate(r,{exits.state(p)},risks,{"candidate":p})

    def test_exact_value_must_hold_for_both_submitted_choices(self):
        _,f,_ = sample()
        roots = [dict(v,bound="exact") for v in f["root_rows"]]
        r = dict(f,stop="",tables=[roots]*7)
        self.assertEqual(exits.verify(f,r),roots)
        for item in (dict(value=9),dict(bound="upper"),dict(value=12)):
            altered = [roots[0],dict(roots[1],**item)]
            with self.assertRaises(ValueError):
                exits.verify(f,dict(r,tables=[roots]*6+[altered]))

    def test_a_different_route_can_return_to_the_same_cycle(self):
        a = dict(move="a2a3",outside=True,over=False,prompts=0,cost=0,
                 risk=dict(hp=0,safe=1),seen=0)
        b = dict(a,move="a2a4",cost=10)
        for change in (dict(outside=False),dict(over=True),dict(prompts=1),
                       dict(risk=dict(hp=-1,safe=1)),dict(risk=dict(hp=0,safe=0))):
            r = exits.assess([dict(a,**change),b],1)
            self.assertEqual((r["exits"],r["gap"],r["example"]),(0,10,"a2a4"))
        for n in (0,1):
            r = exits.assess([a,b],n)
            self.assertEqual((r["exits"],r["gap"],r["less_used"]),(1,0,n))
        self.assertIsNone(exits.assess([dict(a,prompts=1)],1)["gap"])

    def test_keep_incomplete_and_proved_cases_separate(self):
        _,f,_ = sample()
        t = dict(actual="worker",reason="",forecast=f)
        self.assertEqual(exits.exclusion(t),"")
        for field,v,result in (("stop","clock","incomplete"),("stop","book","book"),
                ("status","partial_comparison","incomplete"),("verification","tablebase","tablebase")):
            self.assertEqual(exits.exclusion(dict(t,forecast=dict(f,**{field:v}))),result)
        self.assertEqual(exits.exclusion(dict(t,actual="emergency",forecast={})),"delivery")


class TwoVisits(unittest.TestCase):
    def test_reuse_needs_the_same_ordinary_comparison(self):
        before,after,_ = sample()
        t = dict(forecast=after)
        reuse.recorded(t,dict(after,measured_us=500))
        for edit in (dict(verification="forced"),dict(status="last_completed"),
                     dict(line=before["line"]),dict(resolutions=200),dict(root_rows=[]),
                     dict(value=11),dict(variation={}),dict(iterations=[])):
            with self.subTest(edit=edit),self.assertRaises(ValueError):
                reuse.recorded(t,dict(after,**edit))

    def test_reuse_charges_new_work_only_and_keeps_the_total_limit(self):
        first,_,visited = sample()
        full = dict(first,resolutions=300,variation=dict(limited=True,changed=False,work=100))
        exact = [dict(r,bound="exact") for r in first["root_rows"]]
        answer = dict(first,tables=[exact]*7,stop="")
        pair = dict(ordinary=200,budget=100,questions=[{},dict(tried=visited)],
                    exact=dict(answer=reuse.sha(answer)))
        def actual(credit=200,extra=260,**changes):
            b = dict(full,credit=credit,storage=0,resolutions=credit+extra,
                     variation=dict(full["variation"],work=extra))
            b.update(changes)
            with patch.object(reuse,"run",return_value=(dict(first,storage=1024,credit=0),b)):
                return reuse.measure({"root":"driver"},pair,[first,full],answer,{},{})["root"]
        row = actual()
        self.assertEqual((row["cost"],row["reused"],row["bytes"]),(260,200,1024))
        for edit in (dict(extra=301),dict(extra=0),dict(credit=201),dict(value=0),
                     dict(iterations=[]),dict(tables=[]),dict(storage=1024)):
            with self.subTest(edit=edit),self.assertRaises(ValueError):
                actual(**edit)

    def test_replay_rotates_the_clock_and_counts_late_and_changed_answers(self):
        calls = []
        questions = [dict(depth=9),dict(depth=9,tried=[{}])]
        case = dict(game="g",later=13,questions=questions)
        a,b = dict(stop="target",resolutions=500),dict(stop="target",resolutions=700)
        def controlled(arm,queries):
            self.assertEqual(queries,[dict(q,ms=6700) for q in questions])
            calls.append(arm)
            return (dict(a,measured_us=10),
                    dict(b,measured_us=6700000+int(arm=="root"),resolutions=700+int(arm=="order")))
        drivers = {arm:arm for arm in reuse.ARMS}
        record = dict(first=reuse.sha(a),second=reuse.sha(b))
        entry = dict(game="g",later=13,inputs=reuse.sha(questions),arms={arm:record for arm in drivers})
        with TemporaryDirectory() as tmp,patch.object(reuse,"run",controlled), \
                patch.object(reuse,"samples",return_value=({"inputs":"id"},{"case":case})), \
                patch("builtins.print"):
            out = Path(tmp)
            reuse.save(out/"reuse-mini.json",dict(code="same",inputs="id",positions={"case":entry}))
            with self.assertRaises(ValueError):
                reuse.timed(out,out,"mini",drivers,"stale")
            self.assertFalse(calls)
            reuse.timed(out,out,"mini",drivers,"same")
            data = reuse.read(out/"reuse-clock-mini.json")
            with self.assertRaises(ValueError):
                reuse.timed(out,out,"mini",drivers,"same")
        self.assertEqual(calls,["control","root","order","root","order","control","order","control","root"])
        summary = data["summary"]
        self.assertEqual([(summary[k]["late"],summary[k]["changed"]) for k in drivers],
                         [(0,0),(3,0),(0,3)])
        self.assertEqual(summary["control"]["pair"]["total"],3*6700010)


class FollowingADeparture(unittest.TestCase):
    def test_bound_to_actual_board_and_legal_route(self):
        f,after,_ = sample()
        move = after["line"][0]
        p = dict(current_turn="black")
        proposal = dict(move=exits.name(move),cost=20,change=True,left=True,check=reuse.sha([p,move]))
        t = dict(public=p,forecast=f)
        def test(turn,**changes):
            return consequences.options(turn,dict(control=dict(move=exits.name(f["line"][0]),cost=200),
                                                  root=dict(proposal,**changes)))
        self.assertEqual(test(t)["departure"],move)
        self.assertIsNone(test(t,left=False))
        with self.assertRaises(ValueError):
            test(dict(t,public=dict(current_turn="white")))
        with self.assertRaises(ValueError):
            test(t,cost=201)

    def test_return_and_reentry_are_distinct_from_progress(self):
        def position(n,pawn=False):
            piece = dict(id=1,color="white",type="pawn" if pawn else "rook",current_hp=1,
                         granted_movement_types=[],coordinate=[n,3])
            return dict(global_turn_number=15,autonomous_entities=[],pieces=[piece],battle=dict(over=False))
        a,b,c = [position(i) for i in range(3)]
        r = consequences.summary([a,b,a,b,a],"black",{exits.state(a)})
        self.assertEqual((r["first_in_cycle"],r["end_in_cycle"],r["first_change"],r["closing"]["period"]),
                         (2,True,None,2))
        r = consequences.summary([a,b,c,position(3,True)],"black",{exits.state(a)})
        self.assertEqual((r["first_in_cycle"],r["first_change"],r["material"]),(None,3,[-5,-1]))
        rows = dict(second=dict(game="one",start=10),first=dict(game="one",start=6),b=dict(game="two",start=7))
        self.assertEqual(consequences.first_cases(rows),dict(one="first",two="b"))

    def test_history_belongs_to_advanced_even_as_black(self):
        f,_,_ = sample()
        p = dict(current_turn="black",pieces=[],autonomous_entities=[],global_turn_number=33)
        def turn(s):
            return dict(actual="worker",engine="advanced" if s=="black" else "openings",
                        public=dict(p,current_turn=s),played=dict(f["line"][0],color=s))
        memory = consequences.previous([turn("white"),turn("black")],"black")
        self.assertEqual(len(memory.records),1)
        q = consequences.question(dict(p,global_turn_number=37),"maximum","black",memory)
        self.assertEqual((q["depth"],q["pace_from"],q["tried"][0]["action"]["color"]),(9,7,"black"))
        q = consequences.question(dict(p,current_turn="white"),"maximum","black",memory)
        self.assertEqual(q["depth"],7)
        self.assertNotIn("tried",q)

    def test_a_control_change_must_be_explained_by_the_clock(self):
        f,_,_ = sample()
        p = dict(current_turn="white",random_states={"a":1})
        t = dict(public=p,played=dict(color="white"),forecast=f,settled=p)
        r = dict(p=p,move=f["line"][0],next=dict(p,random_states={"a":2}))
        self.assertIsNone(consequences.original(r,t,4))
        r["move"] = f["root_rows"][1]["action"]
        with self.assertRaises(ValueError):
            consequences.original(r,t,4)
        self.assertEqual(consequences.original(r,dict(t,forecast=dict(f,stop="clock")),4),4)


class ForcedFinishes(unittest.TestCase):
    def test_keep_either_finish_and_charge_the_first_action(self):
        a = dict(result="white",plies=7)
        b = dict(result="black",plies=8)
        self.assertEqual(forks.deadlines(dict(branches=dict(control=a,departure=b))),
                         [("black",8),("white",7)])
        self.assertEqual(forks.deadlines(dict(branches=dict(control=a,departure=dict(a,result="draw")))),
                         [("white",7)])
        p = dict(battle=dict(over=False))
        branch = dict(past=[{},p],steps=[dict(check=i) for i in range(9)])
        moves = {i:dict(moves=[i]) for i in range(9)}
        q = forks.request(branch,moves,"white",7)
        self.assertEqual((q["position"],q["depth"],q["guide"]),(p,6,[1,2,3,4,5,6]))
        with self.assertRaises(ValueError):
            forks.request(branch,moves,"white",1)

    def test_a_partial_survival_tree_is_inconclusive(self):
        edges = [dict(child=k) for k in ("one","two","one")]
        for state in ("open","survives"):
            self.assertEqual(counterplay.outcome(edges,{"one":dict(status=state)}),"open")
        held = {k:dict(status="survives") for k in ("one","two")}
        self.assertEqual(counterplay.needed(edges,held),["one","two"])
        self.assertEqual(counterplay.outcome(edges,held),"survives")
        with self.assertRaises(ValueError):
            counterplay.outcome(edges,{"different":dict(status="won")})

    def test_one_verified_win_is_enough_even_with_an_incomplete_sibling(self):
        edges = [dict(child=k) for k in ("a","b","c")]
        candidates = dict(a=dict(status="limit"),b=dict(status="won",commands=30),
                          c=dict(status="won",commands=25))
        self.assertEqual(counterplay.needed(edges,candidates),["c"])
        self.assertEqual(counterplay.outcome(edges,{}),"open")
        self.assertEqual(counterplay.outcome(edges,{"c":dict(status="won")}),"won")
        candidates.update(b=dict(status="survives"),c=dict(status="survives"))
        self.assertEqual(counterplay.needed(edges,candidates),[])
        del candidates["a"]
        with self.assertRaises(ValueError):
            counterplay.needed(edges,candidates)

    def test_a_fast_screen_has_no_authority_to_award_survival(self):
        with patch.object(counterplay,"propose",side_effect=lambda _,jobs:{
                k:dict(status="unknown",work=3,tokens=[]) for k in jobs}):
            result = counterplay.attack(None,None,None,dict(win=True),100)
        self.assertEqual((result["status"],result["search"]),("open","unknown"))
