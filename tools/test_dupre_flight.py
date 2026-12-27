"""Guard the distinction between a forecast, a played choice and a verified defense."""
from collections import Counter
from copy import deepcopy
import unittest

from check_dupre_cannon_depth import ARCHIVE as CANNON
from check_dupre_flight import ARCHIVE as RESPONSES,reflected
from check_dupre_flight_transfer import KINGS,contacts,deeper,performance
from check_dupre_last_defenses import summarize
from check_dupre_resistance import ARCHIVE as HISTORY
from check_dupre_split_escape import ARCHIVE as ESCAPE
from compare_dupre_responses import different
from dupre_supplement import digest,read
from play_dupre_response_pairs import RESPONSES as CONFIG,participants
from play_dupre_split_segment import schedule


class Slime(unittest.TestCase):
    def test_only_exit(self):
        archive = read(ESCAPE)
        self.assertEqual(digest(HISTORY),archive["source"])
        self.assertEqual(Counter(won=6,survives=1),Counter(archive["defenses"].values()))
        self.assertEqual("survives",archive["defenses"]["a6a5"])
        pairs = archive["splits"]
        self.assertEqual(100,sum(len(v["outcomes"]) for v in pairs.values()))
        unique = {board for v in pairs.values() for board in v["evidence"].values()}
        self.assertEqual(98,len(unique))
        self.assertEqual(unique,set(archive["tests"]["split"]))
        for pair in pairs.values():
            self.assertEqual(pair["outcomes"],{k:archive["tests"]["split"][v]["status"]
                                              for k,v in pair["evidence"].items()})
        self.assertTrue(all(r["policy"]=="won" for r in pairs.values()))
        lifelines = [(k,r) for k,v in pairs.items() for r,status in v["outcomes"].items() if status=="survives"]
        self.assertEqual(4,len(lifelines))
        self.assertTrue(all(k=="a6a5/b6a5" and "a6" in r.split() for k,r in lifelines))

    def test_placement_affects_primary(self):
        data = read(RESPONSES)
        result = data["responses"]
        self.assertEqual(result["checks"][1],result["checks"][2])
        self.assertEqual({"escape":3,"escape.reversed":3},result["changes"])
        earlier,player = (data["searches"][k]["answers"] for k in ("ordinary","live"))
        for suffix,way in (("","a6a5"),(".reversed","a3a4")):
            key = "origin"+suffix
            self.assertEqual(way,player[key]["move"])
            self.assertNotEqual(way,earlier[key]["move"])
            for version in (earlier,player):
                self.assertEqual(version[key]["move"],version[key+".exact"]["move"])
                self.assertEqual(7,len(version[key+".exact"]["scores"]))
            lost = "lost"+suffix
            self.assertEqual(earlier[lost]["value"],player[lost]["value"])
        result = result["selected"]["escape"]
        outcomes = read(ESCAPE)["splits"]["a6a5/b6a5"]["outcomes"]
        self.assertEqual(["won","survives"],[outcomes[result[k]] for k in ("ordinary","live")])

    def test_case_generation(self):
        tasks = list(contacts())
        self.assertEqual(256,len({t["id"] for t in tasks}))
        self.assertEqual(set(KINGS),{t["id"].split(".")[1] for t in tasks})
        for a,b in zip(tasks[::2],tasks[1::2]):
            self.assertEqual(b,reflected(a))
            self.assertEqual(a,dict(reflected(b),id=a["id"]))
            bodies = a["position"]["pieces"]
            self.assertEqual(len(bodies),len({tuple(p["coordinate"]) for p in bodies}))
            self.assertEqual(2,sum(p["type"].endswith("_king") for p in bodies))
        sample = list(deeper([t["id"] for t in tasks]))
        self.assertEqual(24,len(sample))
        self.assertEqual(12,sum(k.endswith(".reversed") for k in sample))

    def test_interpretation(self):
        outcomes = {"1":("won","survives"),"2":("won","survives"),"4":("open","won")}
        cases = {"sample/"+side+"/"+depth:dict(status=v[i]) for i,side in enumerate(("old","new"))
                 for depth,v in outcomes.items()}
        self.assertEqual({"1":{"worse":["sample"]},"2":{"better":["sample"]},"4":{"unknown":["sample"]}},
                         performance(cases))

    def test_never_borrow_a_different_kind(self):
        cfg = CONFIG["flight"]
        q = dict(id="x",position=dict(pieces=[dict(type="slime_king")]))
        a = dict(assumptions=dict(choices={"black/split":1}),legal=3)
        b = dict(a,other=22)
        self.assertFalse(different(q,a,deepcopy(a),cfg))
        self.assertTrue(different(q,a,b,cfg))
        for bad in (dict(legal=1),dict(assumptions=dict(choices={"black/raise_dead":1})),
                    dict(assumptions=dict(choices={}))):
            with self.assertRaises(ValueError): different(q,a,dict(b,**bad),cfg)
        for key in CONFIG:
            self.assertEqual(4,len(participants(key)))
            self.assertTrue(all(CONFIG[key].king in s for s in participants(key)))

    def test_trial_order(self):
        tasks = list(contacts())[:2]
        jobs = list(schedule({t["id"]:t["position"] for t in tasks}))
        self.assertEqual(8,len(jobs))
        for first,second in zip(jobs[::2],jobs[1::2]):
            self.assertEqual({"prior","flight"},{first[0],second[0]})
            self.assertEqual(first[1:],second[1:])
            self.assertEqual([7000,False,False,24],[first[2][k] for k in ("ms","white","black","length")])


class Horizon(unittest.TestCase):
    def test_extra_ply(self):
        info = read(CANNON)
        self.assertEqual(digest(HISTORY),info["prior"])
        clean = info["checked"]["scores"]
        self.assertEqual(9,clean["normal"]["depth"])
        self.assertEqual(8,clean["all"]["depth"])
        self.assertEqual(clean["all"]["focused"]["8"]["b5b4"],clean["all"]["focused"]["8"]["b5b6"])
        sequence = clean["normal"]["horizons"][-3:]
        self.assertEqual(["won","won","survives"],[info["proof"][s["move"]]["status"] for s in sequence])

    def test_no_credit_for_late_emergency_or_unproven(self):
        t = dict(key="trial",pace="balanced",player="twenty",move="b5b6",depth=9,
                 actual="worker",us=7000000,verdict="survives",error="")
        sample = dict(a=t,b=dict(t,us=7000001),c=dict(t,actual="emergency"))
        row = summarize(sample)["trial"]["balanced"]["twenty"]
        self.assertEqual((1,1,0),(row["timely"],row["defenses"],row["reliable"]))
        sample["b"] = dict(t,verdict="open")
        row = summarize(sample)["trial"]["balanced"]["twenty"]
        self.assertEqual((2,1,9),(row["timely"],row["defenses"],row["reliable"]))


if __name__=="__main__":
    unittest.main()
