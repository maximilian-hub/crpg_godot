"""Cover the predeclared pairing, scoring and pace comparisons without launching Godot."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_dupre_advanced_regular import summary
import dupre_advanced_quiet as quiet
from dupre_supplement import read
from review_dupre_advanced_paces import compare_arms,describe
from time_dupre_advanced_regular import PLAN,STARTS,line,schedule,script


class Regular(unittest.TestCase):
    def setUp(self):
        plan = read(PLAN)
        self.starts = {k+"."+phase:dict(id=k,start=phase,battle=dict(over=False))
                       for k in plan["quiet"] for phase in STARTS}
        self.schedule = dict(schedule(self.starts))

    def test_colors_seeds_and_development(self):
        keys = list(self.schedule)
        self.assertEqual(len(keys),32)
        self.assertEqual(len(set(t["context"]["seed"] for t in self.schedule.values())),16)
        self.assertEqual(len({t["position"]["id"] for t in self.schedule.values()}),8)
        for i in range(0,32,2):
            a,b = (self.schedule[k] for k in keys[i:i+2])
            self.assertEqual(a["position"],b["position"])
            self.assertEqual(a["context"],b["context"])
            for job in (a,b):
                self.assertEqual((job["length"],job["ms"],job["pace"]),(120,7000,"maximum"))
                self.assertEqual(set(job["players"].values()),{"advanced","regular"})
                self.assertEqual(job["players"][job["id"].split(".")[-1]],"advanced")
                self.assertEqual(set(job["book"].values()),{job["position"]["start"]=="start"})
            self.assertEqual(a["players"]["white"],b["players"]["black"])
        for sequence in read(PLAN)["quiet"].values():
            moves = line(sequence).split()
            self.assertEqual(len(moves),16)
            for a,b in zip(moves[::2],moves[1::2]):
                self.assertEqual(a[::2],b[::2])
                self.assertEqual([int(x)+int(y)for x,y in zip(a[1::2],b[1::2])],[9,9])

    def test_quiet_controls_share_inputs_and_detect_one_divergence(self):
        games = {}
        for tag,job in quiet.schedule(self.starts):
            _,king,side = tag.split("-")
            old = self.schedule[king+".quiet."+side]
            self.assertEqual((old["position"],old["context"]),(job["position"],job["context"]))
            self.assertEqual(set(job["book"].values()),{False})
            self.assertEqual(job["players"][side],"advanced")
            games[tag] = dict(players=job["players"],seed=job["context"]["seed"],initial=king,
                length=120,winner="unfinished",result="unfinished",moves=["same"]*120,pace="maximum",
                signal="shared",first16="opening")
        self.assertEqual(len(games),16)
        self.assertFalse(any(p["first_difference"] for p in quiet.paired(games).values()))
        g = games["quiet-classic-white"]
        g["moves"][16] = "other"
        g["signal"] = "different"
        self.assertEqual(quiet.paired(games)["classic"]["first_difference"],17)
        g["moves"][15] = "earlier"
        with self.assertRaises(ValueError): quiet.paired(games)
        g["first16"] = "new"
        self.assertEqual(quiet.paired(games)["classic"]["first_difference"],16)
        g["seed"] += 1
        with self.assertRaises(ValueError): quiet.paired(games)

    def test_capped_and_drawn_games_remain_separate(self):
        games,rows = {},{}
        for k,q in self.schedule.items():
            outcome = "draw" if q["position"]["start"]=="start" else "unfinished"
            n = 2 if outcome=="draw" else 120
            games[k] = dict(initial=q["position"],seed=q["context"]["seed"],players=q["players"],
                            winner=outcome,result=outcome,length=n,cycle=False)
            for turn in range(n):
                rows[k+str(turn)] = dict(case=k,player=("advanced","regular")[turn%2],
                    us=42,think=20,answer_times=[],status="complete",hit=False,proof="",safe=True)
        totals = summary(games,rows,False)
        self.assertEqual(totals["count"],{"draw":16,"unfinished":16})
        self.assertEqual(totals["panels"]["quiet"]["results"],{"unfinished":16})
        key = next(k for k in games if ".quiet." in k)
        games[key]["length"] -= 1
        with self.assertRaises(ValueError): summary(games,rows,False)

    def test_unchanged_signed_parent(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(script(root,root/"preview"),script(root,root/"preview"))
            self.assertNotIn('who=="regular"',(root/"advanced.gd").read_text())
            self.assertIn('who=="regular"',(root/"regular_base.gd").read_text())
            (root/"duel.gd").write_text("unexpected")
            with self.assertRaises(ValueError): script(root,root/"preview")


class Paces(unittest.TestCase):
    def test_alternate_at_the_cutoff(self):
        def move(tag):
            return dict(case="game",side="black",us=3,depth=6,action=tag,move=tag,board=tag,status="completed",
                        safe=True,winner="",retained=False,hp=0,material=0)
        a,b,c = (move(k) for k in ("bishop","grant","capture"))
        tests = {}
        compare_arms(tests,"game",a,b,"without graphics")
        cases = describe(tests,{"game":dict(balanced=[a,a,a],maximum=[b,b,c])},"display")
        self.assertEqual(len(tests),2)
        self.assertEqual(len(cases["game"]["pairs"]),2)
        self.assertEqual(list(tests.values())[0]["samples"],["without graphics","display"])
        with self.assertRaises(ValueError):
            describe(tests,{"game":dict(balanced=[a,a,a],maximum=[b,b,dict(a,board="different")])},"bad")
