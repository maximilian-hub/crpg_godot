"""Guard distinctions between exact outcomes, estimates, clocks and full-game effects."""
from collections import Counter
from copy import deepcopy
import unittest

from check_dupre_entry_cases import best
from check_dupre_conversion import ARCHIVE as PROMOTION
from check_dupre_conversion_branch import ARCHIVE as FINISH
from check_dupre_center import ARCHIVE as ORDERED
from check_dupre_ending_games import ARCHIVE as PLAYED
from check_dupre_last_defenses import summarize
from check_dupre_split_segment import ARCHIVE as SEGMENT
from time_dupre_last_defenses import ARCHIVE as CLOCK
from check_dupre_entry_limits import ARCHIVE as LIMITS
from check_dupre_entry_search import confirm
from check_dupre_flight_alternatives import ARCHIVE as OPTIONS
from check_dupre_four import ARCHIVE as DECISIONS
from check_dupre_four_misses import ARCHIVE as MISSED
from check_dupre_late_memory import ARCHIVE as LATE
from check_dupre_late_opposition import ARCHIVE as REPLY
from check_dupre_loop_pairs import ARCHIVE as GAMES
from check_dupre_slime_shelter import ARCHIVE as SHELTER
from check_dupre_ties import analyze, central, preference
from check_dupre_trade_proof import ARCHIVE as TRADES, key
from check_dupre_four_transfer import disposition
from dupre_cannon_games import edit, order as defender_order
from dupre_cost import ARCHIVE as COST
from dupre_nodes import ARCHIVE as NODES
from dupre_entry import adjusted, cases, encode
from dupre_four import STRIP, bounds, decode
import dupre_four_transfer as reserved
from dupre_supplement import digest, read
from time_dupre_cost import PLAYERS, schedule
from time_dupre_cost import ARCHIVE as PRICE, summary


class Exchanges(unittest.TestCase):
    def test_signed_distance(self):
        for d in (-23,0,6):
            for actor in ("white","black"):
                for ply in (1,2,5):
                    v = d if actor=="white" else -d
                    want = (1000000-ply-abs(d))*((v>0)-(v<0))
                    self.assertEqual(want,adjusted(d,actor,"white",ply))

    def test_no_spurious_lookup(self):
        p = cases()["white/race"]
        r = dict(id="unknown",position=p,score=10)
        self.assertFalse(confirm({},p,dict(depth=1,line=[{}],score=10),r,True))
        for it in (dict(depth=2,line=[{}],score=10),dict(depth=1,line=[{}],score=10,ending_distance=0)):
            with self.assertRaises(ValueError): confirm({},p,it,r,True)
        p = deepcopy(p)
        p["pieces"].pop(next(i for i,m in enumerate(p["pieces"]) if m["type"]=="pawn"))
        r["position"] = p
        it = dict(depth=7,line=[{}],score=0,ending_distance=0)
        self.assertTrue(confirm({encode(p):0},p,it,r,True))
        with self.assertRaises(ValueError): confirm({encode(p):0},p,it,r,False)

    def test_prompt_ties_preserve_offer_order(self):
        moves = [dict(piece_id="w",kind=0,target=[0,0],path=[[0,0]],promotion=k,**{"from":[1,0]})
                 for k in ("queen","rook","bishop","knight")]
        candidates = [dict(action=m,scores=s) for m,s in zip(moves,([9,1],[5,8],[3,8],[3,2]))]
        self.assertEqual([moves[0],moves[1]],[next(iter(best(candidates,d).values()))["action"] for d in (1,2)])

    def test_clock_credit(self):
        guard = read(LIMITS)
        self.assertEqual(296,guard["sample"]["positions"])
        self.assertEqual(587,guard["controls"]["n"])
        for r in guard["controls"]["changes"].values():
            self.assertEqual(*r["moves"])
            self.assertEqual(*r["depths"])
        self.assertGreater(guard["prefixes"]["pairs"],0)
        r = guard["clock"]["entry-cuts.cpp"]["counts"]
        self.assertEqual(r["cancellations"],r["ticks"])
        self.assertGreater(min(r[k] for k in ("probed","last","tagged","unscored")),0)


class Decisions(unittest.TestCase):
    def test_file_mapping(self):
        for file in reserved.FILES:
            body = reserved.instantiate(reserved.DRIVER.read_text(),reserved.FILES.index(file))
            self.assertNotIn("y%8==4",body)
            for kind,band in (("bishop",16),("knight",45),("pawn",3)):
                for turn in (0,1):
                    k = band*STRIP+(63*64+6)*2+turn
                    for flip in (True,False):
                        p,side = reserved.decode(kind,file,k,flip)
                        self.assertEqual(k,reserved.encode(p,side,kind,file))
                        self.assertEqual({reserved.FILES.index(file)},
                             {m["coordinate"][1] for m in p["pieces"] if m["type"]=="pawn"})

    def test_rook_equivalence(self):
        k = 28*STRIP+(58*64+2)*2+1
        p,_ = decode("rook",k,False)
        signature = reserved.rook_signature(p)
        for u in p["pieces"]:
            a,b = u["coordinate"]
            u["coordinate"] = [b,7-a]
        self.assertEqual(signature,reserved.rook_signature(p))
        self.assertNotEqual(signature,reserved.rook_signature(dict(p,current_turn="white")))

    def test_improvement_from_uncertainty_separate(self):
        p = {"x":dict(group="g",root=1,good=["new"])}
        old = {"x":dict(status="unknown",move="old",bounds=[-1,1],score=0)}
        current = {"x":dict(status="kept",move="new",bounds=[1,1],score=0)}
        self.assertEqual([],disposition(p,old,current)["recovered"])
        self.assertEqual({},disposition(p,current,old)["known_deteriorations"])

    def test_color_and_actor(self):
        for kind,band in (("pawn",3),("knight",16),("bishop",9),("rook",28)):
            for turn in (0,1):
                i = band*STRIP+(58*64+2)*2+turn
                p,a = decode(kind,i,False)
                q,b = decode(kind,i,True)
                self.assertEqual((kind,i),key(q,b))
                self.assertEqual(key(p,a),key(q,b))
                self.assertNotEqual(a,b)
                self.assertEqual(preference(p,a),preference(q,b))
                self.assertEqual(preference(p,a),{k:-v for k,v in preference(p,b).items()})
        self.assertEqual([3,1,0,0],[central(p) for p in ((7,0),(2,3),(4,3),(3,4))])

    def test_bound_polarity(self):
        self.assertEqual([-1,0],bounds([-1,1,0,-1],0))
        self.assertEqual([-1,1],bounds([-1,1,0,-1],1))
        with self.assertRaises(ValueError): bounds([-128,-128],0)

    def test_monotone_proof(self):
        study = read(TRADES)
        self.assertEqual(Counter(hold=11,faster=3),Counter(v["result"] for v in study["cases"].values()))
        for k,case in study["cases"].items():
            for arm in ("previous","trial"):
                a,b = study["before"][k][arm]["bounds"]
                c,d = case[arm]["bounds"]
                self.assertTrue(a<=c<=d<=b)
                self.assertEqual(c,d)
            if case["result"]=="faster":
                self.assertEqual(2,case["previous"]["distance"]-case["trial"]["distance"])

    def test_no_rating_credit_for_uncertainty(self):
        v = read(DECISIONS)
        self.assertEqual(186,len(v["cases"]))
        self.assertEqual(4,len(v["changes"]["regressions"]))
        for case in v["cases"].values():
            for player in case["players"].values():
                l,h = player["bounds"]
                self.assertLessEqual(l,h)
                self.assertLessEqual(h,case["root"])
                expected = "kept" if l==case["root"] else "miss" if h<case["root"] else "unknown"
                self.assertEqual(expected,player["status"])
        errors = read(MISSED)
        self.assertEqual(digest(DECISIONS),errors["source"])
        self.assertEqual(11,len(errors["cases"]))
        for k,c in errors["cases"].items():
            self.assertGreater(c["trial"]["leaders"]["kept"],0)
            self.assertGreater(c["trial"]["leaders"]["miss"],0)
            self.assertEqual("kept" if k.startswith("pawn.") else "miss",c["longer"]["outcome"])

    def test_first_on_preference_tie(self):
        moves = [dict(result=r,features=dict(center=0,pawns=i,combined=i,pieces=-i))
                 for i,r in enumerate(("kept","miss"))]
        result = analyze({"example":dict(leaders=moves)})
        self.assertEqual(1,result["mixed"])
        self.assertEqual(0,result["summary"]["center"]["n"])
        self.assertEqual(["example"],result["summary"]["pawns"]["lost"])


class Reactions(unittest.TestCase):
    def test_defender_assignments(self):
        code = "const MAX_DEPTH := 7\n\tside = cpu.controlled_color\n\trequest(MAX_DEPTH,MAX_DEPTH)\n"
        self.assertEqual(8,len(set(defender_order())))
        for w,b,m in defender_order():
            self.assertIn(m,("balanced","maximum"))
            patch = edit(code,w,b)
            self.assertIn('search_depth = %d if side=="white" else %d'%(w,b),patch)
            self.assertIn("request(search_depth,search_depth)",patch)
        with self.assertRaises(ValueError): edit(code,7,70)

    def test_pawn_breakthrough(self):
        study = read(FINISH)
        self.assertEqual(digest(PROMOTION),study["study"])
        self.assertEqual("won",study["status"])
        self.assertEqual(set(study["cases"]),set(study["verified"]))
        self.assertEqual(49,len(study["cases"]))
        self.assertEqual(40,len({t["move"] for t in study["cases"].values()}))
        self.assertEqual(Counter(pawn=3,rook=3,bishop=3,knight=3),
                       Counter(x for t in study["cases"].values() for x in t["choices"]))
        for k,v in study["verified"].items():
            self.assertEqual("won",v["status"])
            x = v["summary"]
            self.assertLessEqual(x["latest"],9)
            self.assertEqual({"black":x["leaves"]},x["results"])
            self.assertEqual(study["screen"][k]["commands"],x["actions"]+x["prompts"])

    def test_fixed_cost_parity(self):
        report = read(COST)
        ref = report["results"]["geometry"]
        self.assertEqual([587,57],[ref[k]["tests"] for k in ("regression","work")])
        self.assertTrue(all(t==ref for t in report["results"].values()))
        self.assertEqual(31580160,report["record"]["geometry"]["n"])

    def test_split_outcomes(self):
        study = read(OPTIONS)["results"]
        self.assertEqual(2,study["2"]["failures"]["avoidable"])
        self.assertEqual({"forced":4},study["4"]["failures"])
        self.assertEqual({"won to survives":15,"won to won":4,"survives to survives":23},
                         study["4"]["transitions"])
        cases = read(SHELTER)["decisions"]
        self.assertEqual(2,len(cases))
        for v in cases.values():
            self.assertIn("survives",v["2"].values())
            self.assertEqual({"won"},set(v["4"].values()))

    def test_late_priorities(self):
        case = read(LATE)
        reply = read(REPLY)
        self.assertEqual(digest(LATE),reply["trial"])
        self.assertEqual(334,len(case["cases"]))
        for v in case["cases"].values():
            x,y = v["players"].values()
            self.assertEqual(x["depth"],y["depth"])
            if x["depth"]<7: self.assertEqual(x,y)
        self.assertEqual(0,reply["results"]["summary"]["new_loss"])
        self.assertEqual(19,len(case["changed"]))

    def test_finished_games_only(self):
        r = read(GAMES)["totals"]
        self.assertEqual([6,1],[r[k]["repeated"]["through_end"] for k in ("before","after")])
        for k in ("before","after"):
            self.assertEqual(24,sum(r[k]["winners"].values()))
            self.assertGreater(r[k]["winners"]["unfinished"],12)
            self.assertEqual(0,r[k]["late"]+r[k]["missed"]+r[k]["error"])

    def test_rotated_order(self):
        rows = list(schedule(["one","two","three"]))
        for group in ("one","two","three"):
            blocks = [[arm for c,k,arm in rows if k==group and c==i] for i in range(8)]
            for block in blocks: self.assertCountEqual(PLAYERS,block)
            for position in zip(*blocks): self.assertEqual(Counter(PLAYERS*2),Counter(position))
            pairs = Counter(pair for block in blocks for pair in zip(block,block[1:]))
            self.assertEqual({2},set(pairs.values()))


class WorkerOutcomes(unittest.TestCase):
    def test_replay_is_not_ordinary_depth(self):
        report = read(PLAYED)
        self.assertEqual(28,len(report["games"]))
        self.assertEqual(1584,report["actual"])
        for name,values in report["results"].items():
            if not name.startswith("lookup/"): continue
            self.assertEqual({"0":values["n"]},values["depths"])
            self.assertEqual({"tablebase":values["n"]},values["stops"])
            self.assertEqual(0,values["late"]+values["alarms"])
        for k,r in report["games"].items():
            self.assertEqual(r["plies"],len(r["moves"]))
            self.assertEqual(r["signal"],report["games"][k.replace("/maximum/","/balanced/")]["signal"])

    def test_defense_requires_a_timely_worker(self):
        proof = read(CLOCK)
        rows = proof["tests"]
        self.assertEqual(48,len(rows))
        self.assertEqual(proof["decisions"],summarize(rows))
        for r in rows.values():
            self.assertEqual(proof["resistance"][r["evidence"]]["status"],r["verdict"])
        # Even a verified survival is not a played save on a missed clock.
        candidate = next(r for r in rows.values() if r["verdict"]=="survives")
        for changes in (dict(error="alarm"),dict(us=7000001),dict(actual="fallback"),dict(verdict="open")):
            sample = {str(i):dict(candidate,**changes) for i in range(3)}
            values = summarize(sample)[candidate["key"]][candidate["pace"]][candidate["player"]]
            self.assertEqual(0,values["defenses"])

    def test_delayed_defeat_is_not_a_victory(self):
        cases = read(SEGMENT)["games"]
        self.assertEqual(8,len(cases))
        for k,v in cases.items():
            if "/flight/" in k:
                self.assertEqual([24,True,"unfinished",[]],[v[a] for a in ("length","survived","winner","exposure")])
            else:
                self.assertEqual(6,v["length"])
                self.assertNotIn(v["winner"],("unfinished",v["defender"]))
                self.assertFalse(v["survived"])

    def test_center_does_not_consume_uncertainty(self):
        result = read(ORDERED)
        self.assertEqual({"kept":175,"miss":2,"unknown":9},result["summary"]["status"])
        for k in ("ordinary","lookup"):
            v = result[k]
            self.assertEqual(v["swings"]["miss to kept"],len(v["recovered"]))
            self.assertGreater(v["swings"]["kept to unknown"],0)
        self.assertEqual({},result["regression"]["changes"])

    def test_cost_and_parity(self):
        r = read(PRICE)
        self.assertEqual(r["summary"],summary(r["runs"],r["groups"]))
        self.assertEqual(digest(COST),r["header"]["qualified"])
        for row in r["runs"]:
            self.assertEqual(r["reference"][row["group"]],[row["results"],row["transitions"]])
        comparisons = read(NODES)
        self.assertEqual(digest(PRICE),comparisons["record"]["header"]["timing"])
        for results in comparisons["results"].values():
            self.assertEqual(read(COST)["results"]["both"],results)


if __name__=="__main__":
    unittest.main()
