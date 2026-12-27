"""Audit the repertoire archives without timing or opening a game window."""
from collections import Counter
from pathlib import Path
import unittest

from build_dupre_book import PATCH, PLAN
from check_dupre_book import ARCHIVE as SCREEN, compare_iteration, compare_strategies, decision
from check_dupre_book_safety import ARCHIVE as SAFETY, check_stop
from check_dupre_book_games import PRESSURE, groups, reversal, tally
from check_dupre_book_play import summary
from check_dupre_book_preparation import GRANT, PATCH as MEMO, REPORT as PREP, SCRIPT, compare_veto, piece_order
from dupre_book_defenses import TRIAL
from dupre_book_play import ARCHIVE as OWNERS, DRIVER
from dupre_repertoire import BOOK, REPORT, ROOT, children, jobs
from dupre_supplement import digest, read, sha
from time_dupre_book import CLOCK, PROFILES, schedule
from time_dupre_book_games import CLOCK as MATCHES, PLAN as GAMES, schedule as games


class Source(unittest.TestCase):
    def test_labels(self):
        q = read(REPORT)
        for k,d in q["scripts"].items(): self.assertEqual(d,digest(Path(k)))
        defenses = read(TRIAL)
        self.assertEqual(digest(REPORT),defenses["report"])
        self.assertEqual(digest(Path("tools/dupre_book_defenses.py")),defenses["script"])
        test = read(SCREEN)
        self.assertEqual(digest(TRIAL),test["trial"])
        self.assertEqual(digest(Path("tools/check_dupre_book.py")),test["tool"])
        self.assertEqual(q["build"]["source"],test["build"]["parent"])
        self.assertEqual(digest(PATCH),test["build"]["patch"])
        self.assertEqual(digest(PLAN),test["build"]["plan"])
        self.assertNotEqual(digest(PATCH),digest(ROOT/"early.diff"))
        guard = read(SAFETY)
        self.assertEqual(digest(Path("tools/check_dupre_book_safety.py")),guard["script"])
        self.assertEqual(test["build"],guard["build"])
        owners = read(OWNERS)
        self.assertEqual(test["build"],owners["player"])
        self.assertEqual(digest(DRIVER),owners["driver"])
        self.assertEqual(digest(Path("tools/dupre_book_play.py")),owners["tool"])
        for n in PROFILES:
            staged = owners["staged"][n]
            self.assertEqual(guard["build"]["library"],staged["library"])
            self.assertIn("opening.gd",staged["controller"])

    def test_probabilities(self):
        book = read(BOOK)
        panels = read(REPORT)["panels"]
        cases = list(jobs(book))
        self.assertEqual(197,len(panels))
        self.assertEqual(set(panels),{t["id"] for t in cases})
        self.assertEqual(64,sum(not t["opening"] for t in cases))
        self.assertEqual(24,sum(t["why"]=="wraith_king_pressure" for t in panels.values()))
        for case in cases:
            eligible = children(book,case["opening"])
            t = panels[case["id"]]
            self.assertIn(t["family"],eligible)
            moves = set(m for opts in eligible.values() for m in opts)
            for v in t["caps"].values():
                self.assertEqual(moves,set(v["gaps"]))
            if not case["sweep"]: continue
            actual = t["original"]
            self.assertEqual(set(eligible),set(actual["passed"]))
            chance = Counter()
            for k,accepted in actual["passed"].items():
                self.assertTrue(set(accepted)<=set(eligible[k]))
                for u in accepted: chance[u] += 1/(len(eligible)*len(accepted))
            self.assertEqual({u:round(v,7) for u,v in chance.items()},actual["chance"])
        self.assertEqual(0.5,panels["classic.classic.e2e4"]["original"]["chance"]["e7e5"])

    def test_no_dropped_cases(self):
        rows = read(REPORT)["panels"]
        seen = Counter()
        for label,pace,ids,on in schedule(rows):
            for k in ids:
                self.assertIn(k,rows)
                seen[pace,on,k] += 1
        self.assertEqual(418,len(seen))
        self.assertEqual({1},set(seen.values()))
        study = list(games(read(GAMES)))
        self.assertEqual(38,len(study))
        self.assertEqual(len(study),len({t[0] for t in study}))
        groups = Counter((p,a,b) for _,p,_,_,a,b,g in study if g=="paired")
        self.assertEqual(10,len(groups))
        self.assertEqual({2},set(groups.values()))


class Tactics(unittest.TestCase):
    def test_wrong_window(self):
        def entry(i,v,kind="exact"):
            m = dict(piece_id=str(i),kind=0,path=[[0,i]],target=[0,i],**{"from":[0,7]})
            return dict(action=m,value=v,bound=kind)
        a,b = entry(1,20),entry(2,10)
        it = dict(score=20,line=[a["action"]])
        compare_iteration([a,entry(2,20,"upper")],[a,b],it)
        for broken in ([a,entry(2,20)],[a,entry(2,5,"upper")],[a],[a,entry(3,0,"upper")]):
            with self.assertRaises(ValueError): compare_iteration(broken,[a,b],it)

    def test_admission(self):
        self.assertEqual(5,decision({4:10,5:0,6:50}))
        self.assertEqual(6,decision({4:0,5:10,6:0}))
        self.assertEqual(0,decision({4:20,5:0,6:10}))
        self.assertEqual(0,decision({4:0,5:20,6:0}))
        self.assertEqual(0,decision({4:0,5:10,6:10}))

    def test_recommendations(self):
        data = read(SCREEN)
        reference = read(REPORT)
        panels = reference["panels"]
        self.assertEqual(set(panels),set(data["cases"]))
        codes = Counter()
        for k,entries in data["cases"].items():
            self.assertEqual(set(entries),set(panels[k]["caps"]["4"]["gaps"]))
            for u,t in entries.items():
                self.assertEqual([panels[k]["caps"][d]["gaps"][u] for d in ("4","5")],t["gaps"][:2])
                self.assertEqual(t["hit"],decision(dict(enumerate(t["gaps"],4))))
                if t["hit"]: self.assertEqual(u,t["chosen"])
                codes[t["hit"]] += 1
        self.assertEqual({5:1096,6:495,0:177},dict(codes))
        self.assertEqual(214747,data["summary"]["rows"])
        self.assertEqual(4412,data["replay"]["lines"])
        for d in ("4","5"):
            counts = reference["summary"]["comparison"][d]
            self.assertEqual(1768,counts["direct"])
            mistaken = sum(1 for r in panels.values() for m,b in r["caps"][d]["bounds"].items()
                           if b==0 and r["caps"][d]["gaps"][m]>0)
            self.assertEqual(counts["false_ties"],mistaken)

    def test_conditional(self):
        defense = read(TRIAL)
        view = read(SCREEN)["variants"]
        self.assertEqual([77,109],[defense["actions"],defense["replies"]])
        controls = compare_strategies(read(REPORT)["panels"],defense["scores"])
        for t in controls.values():
            t["challenge"] = {str(k):v for k,v in t["challenge"].items()}
        self.assertEqual(view,controls)
        self.assertEqual(55,view["screen"]["accepted"])
        self.assertEqual(7,len(view["screen"]["remaining"]["classic.classic.start"]["moves"]))
        self.assertNotIn("b7b5",view["screen"]["remaining"]["classic.classic.c2c4"]["moves"])
        self.assertIn("b7b5",view["four"]["remaining"]["classic.classic.c2c4"]["moves"])

    def test_evidence(self):
        g = read(SAFETY)
        self.assertEqual(23,g["faults"]["invalid"])
        self.assertEqual(37,sum(g["faults"]["stops"].values()))
        self.assertEqual(55,g["challenges"]["tested"])
        for k,r in g["challenges"]["examples"].items():
            if r["prior"]>=999990:
                self.assertEqual(r["prior"],r["actual"],k)
                self.assertFalse(r["hit"])
        t = g["challenges"]["examples"]["engulf.4"]
        self.assertEqual(999993,t["actual"])
        self.assertEqual([1,1],t["proposed"]["from"])
        self.assertNotEqual(t["proposed"],t["played"])
        early = read(ROOT/"early.json")
        self.assertEqual(digest(SAFETY),early["control"])
        self.assertEqual(sha(read(SCREEN)["cases"]),early["cases"])
        self.assertEqual(digest(ROOT/"early.diff"),early["build"]["patch"])
        self.assertEqual([260,"book",5,t["proposed"]],
                         [early["value"],early["stop"],early["depth"],early["line"][0]])
        with self.assertRaises(ValueError):
            check_stop(dict(resolutions=20),dict(stop="book",resolutions=10),10)

    def test_ownership(self):
        v = read(OWNERS)["results"]
        self.assertEqual(v["balanced"],v["maximum"])
        self.assertEqual([24,2,4],[v["maximum"][k] for k in ("held","during","submitted")])

    def test_first_moves(self):
        results = read(CLOCK)
        self.assertEqual(digest(Path("tools/check_dupre_book_play.py")),results["tool"])
        self.assertEqual(digest(SCREEN),results["scores"])
        self.assertEqual(read(SAFETY)["build"],results["player"])
        panels = read(REPORT)["panels"]
        events = results["cases"]
        self.assertEqual({p+("/on/" if enabled else "/off/")+k for _,p,keys,enabled in schedule(panels)
                          for k in keys},set(events))
        self.assertEqual([410,1120,5715],[results["verified"]["questions"],results["verified"]["replay"]["lines"],
                                         results["safety"]["outcomes"]])
        for pace in PROFILES:
            on = [events[pace+"/on/"+k] for k in panels]
            self.assertEqual(summary(on),results["summary"][pace]["on"])
            self.assertEqual({5:112,6:59},dict(Counter(r["comparison"] for r in on if r["hit"])))
            self.assertEqual(24,sum(r["reason"]=="wraith_king_pressure" for r in on))
            self.assertEqual({"a7a6","e7e6"},{r["move"] for r in on if r["proposed"] and not r["hit"]})
            for k,r in zip(panels,on):
                self.assertEqual((panels[k]["family"],panels[k]["ordinary"] or ""),(r["family"],r["proposed"]))
                if r["hit"]:
                    self.assertEqual((0,"book",r["proposed"]),(r["depth"],r["stop"],r["move"]))
        for r in events.values():
            self.assertLessEqual(r["us"],7000000)
            self.assertTrue(r["risks"]["safe"] and r["risks"]["hp"]==0)
            self.assertEqual("worker",r["actual"])

    def test_reversal(self):
        a = {"piece_id":"black_rook","kind":0,"from":[0,0],"target":[0,1]}
        b = {**a,"from":[0,1],"target":[0,0]}
        self.assertTrue(reversal(a,b))
        for old in (None,b,dict(a,kind=1),dict(a,piece_id="second"),dict(a,target=[0,2])):
            self.assertFalse(reversal(old,b))


class Openings(unittest.TestCase):
    def test_coverage(self):
        experiment = read(MATCHES)
        self.assertEqual(digest(Path("tools/check_dupre_book_games.py")),experiment["verifier"])
        self.assertEqual(digest(Path("tools/time_dupre_book_games.py")),experiment["driver"])
        self.assertEqual(digest(Path("tools/time_dupre_book.py")),experiment["inputs"]["tool"])
        self.assertEqual(digest(GAMES),experiment["study"])
        self.assertEqual(digest(PRESSURE),experiment["mechanics"])
        self.assertEqual(read(OWNERS)["staged"],experiment["inputs"]["config"])
        self.assertEqual(read(SCREEN)["build"],experiment["player"])
        records = experiment["results"]
        self.assertEqual(38,len(records))
        for label,pace,enabled,seed,a,b,group in games(read(GAMES)):
            row = records[label]
            self.assertEqual([pace,enabled,seed,a,b,group],
                             [row[k] for k in ("pace","enabled","seed","white","black","group")])
            self.assertEqual(16,len(row["rows"]))
            for color in ("white","black"):
                visits = [r for r in row["rows"] if r["color"]==color]
                self.assertEqual(1,len({r["family"] for r in visits}))
                self.assertEqual(enabled,bool(visits[0]["family"]))
                previous = 0
                for v in visits:
                    previous += int(v["matched"])
                    self.assertEqual(previous,v["count"])
                    self.assertLessEqual(previous,7)
                    self.assertTrue(v["risks"]["safe"])
                    if v["hit"]:
                        self.assertTrue(v["matched"])
                        self.assertEqual((v["move"],0,0),(v["proposed"],v["depth"],v["risks"]["hp"]))
                    self.assertEqual("worker",v["actual"])
        self.assertEqual({k:tally(v) for k,v in groups(records)},experiment["summary"])
        safe = experiment["safety"]
        self.assertEqual([558,20314,24135],[safe["tests"],safe["replies"],safe["outcomes"]])

    def test_keep_failures(self):
        data = read(MATCHES)
        enabled = tally([g for g in data["results"].values() if g["enabled"]])
        self.assertEqual([448,136,160,98,1,1],[enabled[k] for k in ("n","hits","matched","recovery","late","shuffles")])
        slow = data["results"]["maximum-quarterly_initiative-on"]["rows"][12]
        self.assertEqual((7135009,"clock",6,False),(slow["us"],slow["stop"],slow["depth"],slow["hit"]))
        rook = data["results"]["more-classic-19"]["rows"][13]
        self.assertEqual(("g8h8",True,[],7),(rook["move"],rook["reversed"],rook["attacks"],rook["depth"]))
        for side in ("classic","quarterly_initiative"):
            self.assertEqual(7,len(data["summary"][side]["four"]))
            self.assertEqual(7,len(data["summary"][side]["eight"]))

    def test_proposals(self):
        results = read(PREP)
        self.assertEqual(read(MATCHES)["seal"],results["games"])
        self.assertEqual(read(CLOCK)["sealed"],results["starts"])
        self.assertEqual(read(OWNERS)["staged"],results["staged"]["old"])
        self.assertEqual([645,693,27],[results["examples"],results["samples"],len(results["vetoes"])])
        for k,p in dict(script=SCRIPT,patch=MEMO,grant=GRANT,tool=Path("tools/check_dupre_book_preparation.py")).items():
            self.assertEqual(digest(p),results[k])
        a,b = (results["timing"][k] for k in ("old","new"))
        self.assertEqual([91,3],[r["wraith_starts"]["scans"]["median"] for r in (a,b)])
        for k,v in a.items():
            self.assertEqual(v["n"],b[k]["n"])
            self.assertEqual(v["calls"],b[k]["calls"])
        # Only a free grant with an existing override can change the explanation.
        p = dict(global_turn_number=4,current_turn="black",pieces=[dict(type="quarterly_initiative_king",color="black")])
        old = dict(reason="tactical_override",family="test",recovery=False,proposed={})
        new = dict(old,reason="quarterly_free_grant")
        item = dict(position=p,id="test")
        self.assertTrue(compare_veto(old,new,item))
        for broken in (dict(old,reason=""),dict(old,family="different"),dict(old,proposed={"action":True})):
            with self.assertRaises(ValueError): compare_veto(broken,new,item)
        with self.assertRaises(ValueError): compare_veto(old,new,dict(item,position=dict(p,global_turn_number=2)))

    def test_live_piece_order(self):
        old = ["piece_2","piece_5","piece_1"]
        p = dict(pieces=[dict(id="piece_"+str(i)) for i in (10,1,2,9)])
        self.assertEqual(["piece_2","piece_1","piece_9","piece_10"],piece_order(old,p))


class Handoff(unittest.TestCase):
    def test_split_clock(self):
        from check_dupre_book_handoff import ARCHIVE, PATCH, PLAN, STALL
        data = read(ARCHIVE)
        mark = data["mark"]
        for k,path in (("plan",PLAN),("patch",PATCH),("late",STALL),
                       ("tool",Path("tools/check_dupre_book_handoff.py"))):
            self.assertEqual(digest(path),mark[k])
        self.assertEqual(read(SCREEN)["build"],mark["player"])
        self.assertEqual(read(MATCHES)["seal"],mark["source"])
        self.assertEqual(248,data["safety"]["outcomes"])
        self.assertEqual(24,data["verified"]["questions"])
        for arm in ("control","buffered"):
            rows = [v for k,v in data["cases"].items() if k.startswith(arm+"/")]
            self.assertEqual(12,len(rows))
            self.assertEqual({"clock"},{r["stop"] for r in rows})
            self.assertEqual({6},{r["depth"] for r in rows})
            self.assertTrue(all(r["depth"]>=r["prior_depth"] for r in rows))
            for k,v in summary(rows).items(): self.assertEqual(v,data["comparison"][arm][k])
            self.assertLessEqual(max(r["us"] for r in rows),7_000_000)
        for i,group in enumerate(read(PLAN)["trials"]):
            for frame in group:
                x,y = [data["cases"][k+"/test"+str(i)+"."+str(frame)] for k in ("control","buffered")]
                for k in ("move","depth","prior","proposed","risks"): self.assertEqual(x[k],y[k])
        self.assertLess(data["comparison"]["buffered"]["max"],data["comparison"]["control"]["max"])

    def test_delayed_frame(self):
        from check_dupre_book_handoff import ARCHIVE
        from dupre_supplement import move
        delays = read(ARCHIVE)["late"]
        for arm,player,action in (("control","emergency","a2a3"),("buffered","worker","d2d4")):
            ready,seed,cancel = delays[arm]
            self.assertEqual([True,False,False],[v["accepted"] for v in (ready,seed,cancel)])
            self.assertEqual((player,action),(ready["actual"],move(ready["played"])))
            self.assertEqual(["ready","seed","cancel"],[v["id"] for v in delays[arm]])


class Revisit(unittest.TestCase):
    def test_games(self):
        from check_dupre_book_history import LATE, REPORT, HISTORY, PLAN
        data = read(REPORT)
        header = data["header"]
        for k,path in (("release",LATE),("history",HISTORY),("study",PLAN),("controls",MATCHES),
                       ("script",Path("tools/check_dupre_book_history.py"))):
            self.assertEqual(digest(path),header[k])
        self.assertEqual(read(SCREEN)["build"],header["player"])
        self.assertEqual(70,header["replay"]["n"])
        self.assertEqual(108,data["verified"]["questions"])
        self.assertEqual([99,3970,170,4484],[data["safety"][k] for k in ("tests","replies","prompts","outcomes")])
        cases = data["cases"]
        self.assertEqual(194,len(cases))
        self.assertTrue(all(r["risks"]["safe"] and not r["risks"]["hp"] for r in cases.values()))
        for category,count,prior in (("on",55,7),("off",55,9),("extra",84,42)):
            rows = [v for k,v in cases.items() if ("extra" if k.startswith("seed") else k.split("/")[0])==category]
            self.assertEqual(count,len(rows))
            self.assertEqual(prior,sum(v["prior_match"] for v in rows))
            self.assertEqual(summary(rows),data["stats"][category])
            self.assertTrue(all(r["actual"]=="worker" and r["us"]<=7_000_000 for r in rows))
            if category=="off": self.assertFalse(any(r["family"] or r["proposed"] or r["hit"] for r in rows))
        for k,v in cases.items():
            frame = k.split("/")[1]
            self.assertEqual(int(frame.split(".")[1]),v["frame"])
            self.assertEqual(cases["off/"+frame]["recorded"],v["recorded"])
            if v["frame"]==2: self.assertTrue(v["prior_match"])
            if frame in ("1.4","3.4","4.4","5.4"):
                self.assertEqual("a8b8",v["recorded"])
                self.assertNotEqual("a8b8",v["move"])
        starts = [v["move"] for k,v in cases.items() if v["frame"]==2 and not k.startswith("off/")]
        self.assertEqual((49,9),(len(starts),len(set(starts))))
        self.assertNotIn("b8c6",starts)
        for k in ("on","off"):
            self.assertEqual("b4c2",cases[k+"/1.12"]["move"])
            self.assertEqual("b8c8",cases[k+"/4.22"]["move"])
            self.assertEqual("c8b8",cases[k+"/4.24"]["move"])
        self.assertEqual(18,sum(v["move"]!=cases["off/"+k.split("/")[1]]["move"]
                                for k,v in cases.items() if k.startswith("on/")))

    def test_history_response_scores(self):
        from review_dupre_recording_defense import GAMES, PLAN, REPORT, differences, grade
        data = read(REPORT)
        self.assertEqual(digest(GAMES),data["input"])
        self.assertEqual(digest(PLAN),data["plan"])
        self.assertEqual(digest(Path("tools/review_dupre_recording_defense.py")),data["script"])
        self.assertEqual(digest(Path("tools/dupre_book_defenses.py")),data["method"])
        self.assertEqual(read(SCREEN)["build"],data["player"])
        self.assertEqual([18,66,105],[len(data["choices"]),len(data["defenses"]),data["replies"]])
        self.assertEqual(105,sum(map(len,data["defenses"].values())))
        self.assertEqual([1127,4898],[data["replay"][k] for k in ("lines","commands")])
        renewed = {t["code"]:t["fresh"] for replies in data["defenses"].values() for t in replies.values()}
        scores = grade(data["defenses"],renewed)
        self.assertEqual(scores,data["scores"])
        self.assertEqual(differences(data["choices"],scores),data["change"])
        changes = data["change"]
        self.assertEqual(Counter({-10:3,0:14,10:1}),Counter(c["on"][-1] for c in changes.values()))
        self.assertEqual([0,-10,0,0],changes["6.4"]["on"])
        self.assertEqual([-10]*4,changes["1.4"]["on"])
        self.assertEqual([-10]*4,changes["4.4"]["seed88"])
        original = read(GAMES)["cases"]
        for frame,worse in ((2,0),(4,17)):
            trials = {s+"/"+k:v for k,c in changes.items() for s,v in c.items()
                      if s!="off" and int(k.split(".")[1])==frame}
            self.assertEqual(49,len(trials))
            self.assertEqual(worse,sum(v[-1]<0 for v in trials.values()))
            for k,v in trials.items():
                if v[-1]<0:
                    self.assertTrue(original[k]["recovery"])
                    self.assertFalse(original[k]["prior_match"])

    def test_exact_rook_choices(self):
        from review_dupre_book_rook import PLAN, REPORT
        trial = read(REPORT)
        self.assertEqual(read(SCREEN)["build"],trial["player"])
        self.assertEqual(digest(MATCHES),trial["input"])
        self.assertEqual(digest(PLAN),trial["protocol"])
        self.assertEqual(digest(Path("tools/review_dupre_book_rook.py")),trial["tool"])
        self.assertEqual(38,len(trial["games"]))
        for frame,leaders,retained in zip(read(PLAN)["primaries"],(7,12,12,7),(3,8,9,4)):
            root = trial["roots"][str(frame)]
            action = root["play"]["line"][0]
            self.assertEqual({action},{root[key]["line"][0] for key in ("control","full","play")})
            self.assertEqual(7,len(root["scores"]))
            for t in root["scores"]:
                self.assertEqual(max(t["scores"].values()),t["best"])
                self.assertEqual({k for k,v in t["scores"].items() if v==t["best"]},set(t["leaders"]))
            best = root["scores"][-1]
            self.assertEqual(leaders,len(best["leaders"]))
            self.assertLess(best["scores"][root["proposed"]],best["best"])
            rows = {k:trial["games"][str(frame)+"/"+k] for k in best["leaders"]}
            for v in rows.values():
                self.assertEqual(best["best"],-v["control"]["value"])
                self.assertEqual({"black":1,"white":1},v["hp"])
                self.assertFalse(v["winner"])
                self.assertEqual(v["black"],-v["renewed"]["value"])
            top = max(r["black"] for r in rows.values())
            self.assertEqual(retained,sum(r["black"]==top for r in rows.values()))
            self.assertEqual(top,rows[action]["black"])
            self.assertEqual(top,rows["e7e6"]["black"])


if __name__=="__main__":
    unittest.main()
