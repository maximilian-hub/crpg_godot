"""Verify first-turn parity without rewriting IDs or clocks on existing positions."""
from copy import deepcopy
import unittest

from check_dupre_advanced_example import SAMPLE
from dupre_advanced_reset import comparison, pilot
from dupre_sandbox_starts import REPORT, entered, identities, availability
from dupre_supplement import read


def pair():
    old = read(SAMPLE)["frames"][0]["position"]
    current = deepcopy(old)
    king, = (p for p in current["pieces"] if p["color"]=="white" and p["type"]=="classic_king")
    king["initial_cooldown_turn_pending"] = False
    return old,current


class Starts(unittest.TestCase):
    def test_only_white_entry_flag_changes(self):
        old,now = pair()
        a,b = deepcopy(old),deepcopy(now)
        self.assertEqual(now,entered(old,now))
        self.assertEqual((old,now),(a,b))
        with self.assertRaises(ValueError):
            entered(now,old)
        for field,value in (("current_cooldown",1),("has_moved",True),("initial_cooldown_turn_pending",False)):
            changed = deepcopy(now)
            changed["pieces"][4][field] = value
            with self.assertRaises(ValueError):
                entered(old,changed)

    def test_fresh_and_reset_are_isomorphic_only_on_real_initial_ids(self):
        _,a = pair()
        b = deepcopy(a)
        for i,p in enumerate(b["pieces"],1): p["id"] = "piece_"+str(i)
        self.assertEqual(identities(a,b),30)
        b["pieces"][1]["id"] = b["pieces"][0]["id"]
        with self.assertRaises(ValueError):
            identities(a,b)
        with self.assertRaises(ValueError):
            identities(a,dict(a,last_move={"target":[1,1]}))

    def test_quiet_endpoints_and_route_multiplicities_matter(self):
        route = {"path":[[1,1],[1,2]]}
        entry = lambda s:dict(side=s,cooldown=1,legal=[route])
        a = dict(moves=list(range(16)),entries=[entry(s) for s in ("white","black")*8],position={"id":"x"})
        b = deepcopy(a)
        b["entries"][2].update(cooldown=0,legal=[route,route,{"path":[[2,2],[1,2]]}])
        delta = availability(a,b,a["position"])["changes"]
        self.assertEqual((list(delta),delta["3"]["added"],delta["3"]["removed"]),(["3"],2,0))
        with self.assertRaises(ValueError):
            availability(a,b,{"id":"y"})
        with self.assertRaises(ValueError):
            availability(a,dict(b,moves=a["moves"][::-1]),a["position"])
        b["entries"][5]["cooldown"] = 0
        with self.assertRaises(ValueError):
            availability(a,b,a["position"])

    def test_all_64_fresh_and_reset_boards_are_accounted_for(self):
        stamp = read(REPORT)
        self.assertEqual((len(stamp["model"]),len(stamp["mirrors"])),(64,8))
        for mode in ("fresh","reset"):
            self.assertEqual(len({r[mode] for r in stamp["model"].values()}),64)
        self.assertEqual(stamp["id_changes"],{"30":64})
        self.assertEqual(stamp["mirrors"]["cannon"]["changes"]["9"]["added"],35)
        self.assertFalse(stamp["mirrors"]["classic"]["changes"])

    def test_comparison_binds_the_entire_submitted_action(self):
        old,now = pair()
        old["current_turn"] = now["current_turn"] = "black"
        p = dict(played={"choices":[]},engine="advanced",settled=old,commit_us=7)
        q = dict(p,settled=now)
        self.assertIsNone(comparison([p],[q])["first"])
        changed = dict(q,played={"choices":[{"owner":"black"}]})
        self.assertEqual(comparison([p],[changed])["first"],1)
        with self.assertRaises(ValueError):
            comparison([p,p],[q])
        with self.assertRaises(ValueError):
            comparison([p,p],[q,q])

    def test_first_black_reply_preserves_only_the_cooldown_difference(self):
        _,board = pair()
        king, = [p for p in board["pieces"] if p["type"]=="classic_king" and p["color"]=="white"]
        before = dict(played={},engine="advanced",settled=board,commit_us=7)
        self.assertIsNone(comparison([before],[before])["first"])
        king.update(type="quarterly_initiative_king",current_cooldown=2)
        after = deepcopy(before)
        changed = after["settled"]["pieces"][board["pieces"].index(king)]
        changed["current_cooldown"] = 1
        self.assertIsNone(comparison([before],[after])["first"])
        self.assertEqual(king["current_cooldown"],2)
        with self.assertRaises(ValueError):
            comparison([before],[before])
        for field,value in (("current_cooldown",0),("initial_cooldown_turn_pending",True),("current_hp",2)):
            saved = changed.copy()
            changed[field] = value
            with self.assertRaises(ValueError):
                comparison([before],[after])
            changed.update(saved)

    def test_pilot_cannot_shorten_the_original_schedule(self):
        jobs = {"start":[{"length":120}],"short":[{"length":1}],"last":[{"length":20}]}
        self.assertEqual(pilot(jobs),{"start":[{"length":2}],"short":[{"length":1}]})
        self.assertEqual(jobs["start"][0]["length"],120)
