"""Exercise the Advanced comparison and its independence from the human reserve."""
from collections import Counter, defaultdict
import itertools
import unittest

from check_dupre_advanced_targets import inspect_pair, questions
from check_dupre_advanced_visits import requests
import dupre_advanced_middles as middles
from dupre_advanced_live import duel_start
from dupre_advanced_scores import mirror_pairs, reliable, time_stats, variations
from dupre_advanced_visits import PAWN, load
from dupre_loops import signature
from dupre_supplement import read, sha
from review_dupre_advanced_opposition import contests
from review_dupre_advanced_defenses import evaluate
from time_dupre_advanced import HISTORICAL, PAIRS, PLAN, clock, mirrors, pinned, plans, returns, roster, solo
from time_dupre_advanced_search import ARMS, compare_decisions, order


class Series(unittest.TestCase):
    def test_pinned_boards_are_separate_from_clock(self):
        panel = read(HISTORICAL)["inputs"]["positions"]
        earlier = set(panel["groups"]["audit"]) & set(panel["supported"])
        controls = {q["id"] for _,rows in clock(read(PLAN)) for q in rows}
        self.assertFalse(earlier & controls)
        self.assertEqual(len(earlier),3)
        self.assertEqual(len(set(panel["supported"]) & controls),8)
        leaders,subjects = Counter(),Counter()
        for _,rows in pinned(read(PLAN)):
            self.assertEqual({q["id"] for q in rows},earlier)
            for j,q in enumerate(rows):
                self.assertEqual(sha(q["position"]),panel["digest"][q["id"]])
                self.assertFalse(any(q["book"].values()))
                key = (q["id"],q["pace"],q["players"]["white"])
                subjects[key] += 1
                if j==0: leaders[key] += 1
        self.assertEqual(sorted(leader for leader in leaders.values()),[1]*12)
        self.assertEqual(sorted(subjects.values()),[3]*12)

    def test_all_ordered_pairings_receive_matched_seeds(self):
        kings = read(PAIRS)["mirrors"]
        starts = {a+"."+b+".start":dict(current_turn="white",battle=dict(over=False),kings=[a,b])
                  for a in kings for b in kings}
        tasks = list(roster(read(PLAN),starts))
        self.assertEqual(128,len(tasks))
        seeds,firsts = set(),Counter()
        for (a,[x]),(b,[y]) in zip(tasks[::2],tasks[1::2]):
            self.assertEqual(x["position"],starts[x["id"]+".start"])
            self.assertEqual({a,b},{x["id"]+"-"+e for e in ("openings","advanced")})
            self.assertEqual(dict(x,players=y["players"]),y)
            self.assertEqual((x["length"],x["pace"],x["ms"]),(16,"maximum",7000))
            self.assertTrue(all(x["book"].values()))
            self.assertEqual(set(x["players"].values())|set(y["players"].values()),{"advanced","openings"})
            self.assertTrue(set(x["players"].values()).isdisjoint(y["players"].values()))
            seeds.add(x["context"]["seed"])
            firsts[x["players"]["white"]] += 1
        self.assertEqual(len(seeds),64)
        self.assertEqual(firsts,{"advanced":32,"openings":32})

    def test_classic_color_swap_counts_duplicate_games(self):
        p = dict(current_turn="white",battle=dict(over=False))
        plan = read(PLAN)
        games = {}
        first = Counter()
        for i,(tag,[q]) in enumerate(mirrors(plan,{"classic.classic.start":p})):
            if i%2==0: first[q["players"]["white"]] += 1
            self.assertEqual((q["length"],q["ms"]),(120,7000))
            self.assertEqual(tag,q["id"])
            games[tag] = dict(players=q["players"],seed=q["context"]["seed"],pace=q["pace"],advice=q["book"],
                              start_hash=sha(p),moves=["a"]*23,length=23,signal="example",first16="common",
                              result=q["players"]["white"],winner="white")
        self.assertEqual(first,{"advanced":4,"openings":4})
        baseline = mirror_pairs(plan,games)
        for row in baseline.values():
            self.assertEqual(row,dict(white="advanced",black="openings",first_difference=None))
        seed = next(iter(baseline))
        b = games[f"mirror-{seed}-black"]
        b["moves"][18] = "b"
        b["signal"] = "other"
        self.assertEqual(mirror_pairs(plan,games)[seed]["first_difference"],19)
        for key,wrong in (("seed",0),("first16","other"),("winner","unfinished"),("result","advanced")):
            old,b[key] = b[key],wrong
            with self.subTest(key=key),self.assertRaises(ValueError):
                mirror_pairs(plan,games)
            b[key] = old

    def test_credit_only_completed_switches(self):
        def row(name,completed):
            return dict(variation=dict(reason=name,changed=completed,limited=not completed,probes=2,work=125))
        observed = variations([{},row("repetition",False),row("development",True),row("development",False)])
        self.assertEqual(observed["repetition"]["changed"],0)
        self.assertEqual(observed["development"],dict(attempts=2,changed=1,limited=1,probes=4,work=250))

    def test_middle_positions_keep_all_kings_and_both_sides(self):
        data = middles.load()
        self.assertEqual({"white":24,"black":24},Counter(t["actor"] for t in data.values()))
        self.assertEqual([6]*8,sorted(Counter(t["king"] for t in data.values()).values()))
        self.assertEqual(48,len({sha(dict(t["position"],random_states={})) for t in data.values()}))
        schedule = dict(clock(middles.plan(),middle=True))
        self.assertEqual(96,len(schedule))
        counts = Counter()
        for group in schedule.values():
            self.assertEqual(6,len(group))
            for q in group:
                self.assertEqual(set(q["players"].values()),{q["players"]["white"]})
                self.assertEqual({"white":False,"black":False},q["book"])
                self.assertEqual(data[q["id"]]["position"],q["position"])
                counts[q["id"],q["players"]["white"],q["pace"]] += 1
        self.assertEqual([3]*192,sorted(counts.values()))
        turns = [dict(played=dict(color=k)) for k in ("white","black","black","black","white")]
        self.assertEqual(4,middles.pick(turns,"white",2))
        self.assertEqual(2,middles.pick(turns,"black",2))

    def test_opposition_tests_all_distinct_submissions(self):
        rows = {}
        for pace in ("balanced","maximum"):
            for arm,side in (("openings","aab"),("advanced","abc")):
                for i,move in enumerate(side):
                    rows[arm+pace+str(i)] = dict(case="sample",player=arm,pace=pace,action=move,
                        move=move,side="black",board="same",safe=1,material=0,hp=0,winner="",retained=True)
        data = dict(rows=rows,verified=sha(rows))
        cases = contests(data,"clock")
        self.assertEqual({("a","b"),("a","c"),("b","a"),("b","c")},
                         {tuple(t["move"] for t in v["players"].values()) for v in cases.values()})
        for q in cases.values():
            self.assertEqual("black",q["actor"])
            self.assertEqual(["balanced","maximum"],q["samples"])
        rows["openingsbalanced0"]["board"] = "different"
        with self.assertRaises(ValueError): contests(data,"clock")
        with self.assertRaises(ValueError): contests(dict(rows=rows,verified=sha(rows)),"opening")

    def test_forced_defeat_is_not_a_missed_defense(self):
        def turn(k): return dict(player="advanced",test=k)
        alarms = {k:turn(k) for k in ("lost","survived","unknown","")}
        games = {"a":[turn(k) for k in ("unknown","survived","lost","lost")]}
        results = dict(unknown=dict(status="open"),lost=dict(status="won"),
                       survived=dict(status="survives",first="e3e2"))
        counts,window = evaluate(alarms,games,results)
        self.assertEqual({"advanced."+k:1 for k in ("escape","forced_loss","open","timing_or_missed")},counts)
        self.assertEqual({"advanced.unknown":1,"advanced.exposed":1,"advanced.forced":2},window)
        self.assertEqual("e3e2",games["a"][1]["alternative"])
        self.assertNotIn("alternative",games["a"][0])

    def test_rotations(self):
        groups = [["a","b","c","d"] for i in range(4)]
        for n in range(4):
            for i in range(4):
                groups[i] = [k.rsplit("-",1)[0] for k,_ in solo([],0,4*n+i+1,1,"order")]
            self.assertEqual(4,len(set(groups[0])))
            for slot in zip(*groups): self.assertEqual(set(slot),set(groups[0]))
            pairs = Counter(p for line in groups for p in zip(line,line[1:]))
            self.assertEqual(Counter(itertools.permutations(groups[0],2)),pairs)

    def test_cpu_orders(self):
        for k in "abcdefg":
            orders = defaultdict(list)
            for i,g,v in order("abcdefg"):
                if k==g: orders[i].append(v)
            self.assertEqual(set(itertools.permutations(ARMS)),{tuple(v) for v in orders.values()})

    def test_cases(self):
        plan = read(PLAN)
        for gen,n in ((clock,732),(plans,432),(returns,56)):
            entries = list(gen(plan))
            self.assertEqual(len(entries),len(dict(entries)))
            tasks = [q for k,group in entries for q in group]
            self.assertEqual(n,len(tasks))
            for q in tasks:
                self.assertEqual((7000,-1),(q["ms"],q["work"]))
                self.assertFalse(any(q["book"].values()))
            if gen is clock:
                counts = Counter((q["id"],q["players"]["white"],q["pace"]) for q in tasks)
                self.assertEqual({3},set(counts.values()))
                self.assertEqual(244,len(counts))

    def test_committed_visits(self):
        cases = load()
        target = questions()
        jobs,index = requests(cases)
        self.assertEqual(744,len(jobs))
        self.assertEqual(38,len(index["maximum"]))
        for rows in cases.values():
            previous = rows[PAWN][1]
            for pace in ("maximum","balanced"):
                q = target[pace+"/returning"]
                self.assertEqual(signature(previous["position"]),signature(q["position"]))
                self.assertEqual(previous["tried"],q["tried"])
                self.assertNotIn("tried",target[pace+"/cold"])
        self.assertEqual(2,sum(q["work"]!=-1 and "tried" in q and q["pace_from"]==5 for q in jobs.values()))

    def test_memory_cannot_corrupt_an_equal_depth_score(self):
        sample = dict(attempted=7,iterations=[dict(score=0) for i in range(7)],tables=[[]]*7)
        altered = dict(sample,iterations=sample["iterations"][:-1]+[dict(score=1)])
        with self.assertRaises(ValueError): inspect_pair(sample,altered,[])

    def test_solved_and_book_moves_never_earn_depth(self):
        answer = reliable(dict(test=[dict(ordinary=b,depth=9) for b in (False,False,True)]))
        self.assertFalse(any(answer.values()))
        answer = reliable(dict(test=[dict(ordinary=True,depth=n) for n in (5,7,9)]))
        self.assertEqual((1,0),(answer["7"],answer["8"]))
        self.assertEqual(1,time_stats([1,2,7_000_000,7_000_001])["late"])

    def test_equal_leaders_are_insufficient(self):
        row = dict(depth=1,status="completed",stop="",verification="none",value=1,resolutions=9,
                   line=[dict(kind=0,path=[],**{"from":[1,0]},target=[2,0])],
                   iterations=[dict(score=1,line=[1])])
        def excluded(r,child):
            return compare_decisions(dict(depth=1),[row,row,r],[1,1,child])["excluded"]
        self.assertEqual("",excluded(row,1))
        self.assertEqual("answer",excluded(row,2))
        self.assertEqual("incomplete",excluded(dict(row,stop="work"),1))
        self.assertEqual("line",excluded(dict(row,iterations=[dict(score=1,line=[2])]),1))
        self.assertEqual("proof",excluded(dict(row,verification="won"),1))

    def test_forecast_difference_requires_opponent(self):
        p = dict(current_turn="white")
        def attempt(side,engine,kind):
            option = dict(owner=side,kind=kind,option=2)
            answer = dict(option,option=1)
            decision = dict(option,player=engine,actual=1,advanced=2)
            live = dict(engine="advanced",policies=[decision],played=dict(choices=[answer]))
            return duel_start(p,live,dict(turns=[dict(answers=[option])]))
        self.assertEqual(0,attempt("black","openings","split")["index"])
        for side,engine,kind in (("black","advanced","split"),("white","advanced","raise_dead"),
                                 ("black","openings","promotion")):
            with self.assertRaises(ValueError): attempt(side,engine,kind)


if __name__=="__main__":
    unittest.main()
