"""The two clocks count primary actions. A choice can belong to the other side."""
import unittest

from review_dupre_advanced_chances import assess, opportunities, requests, summarize


def turn(board, side, **overrides):
    t = dict(board=board, side=side, panel="maximum", move="test",
             player="advanced" if side=="white" else "regular", winner="", choices=[], other=False)
    return dict(t, **overrides)


class Chances(unittest.TestCase):
    def setUp(self):
        self.boards = {k: dict(current_turn=side, id=k) for k,side in
                       zip("abcd", ("black","white","black","white"))}
        self.turns = [turn("a", "black"), turn("b", "white"), turn("c", "black"),
                      turn("d", "white", winner="white")]
        self.proved = dict(b={"status":"won"}, d={"status":"won"}, a={"status":"open"})

    def check(self, n=3):
        return opportunities(self.boards, {"t": self.turns}, n, self.proved, 300)

    def test_keep_the_same_finish_for_prior_and_followup(self):
        events, tests = self.check()
        r = events["t/2"]
        self.assertEqual(r["observed"], "win")
        self.assertEqual(set(events), {"t/2", "t/4"})
        for field, key, n in (("after", "c", 2), ("before", "a", 4)):
            q = tests[r[field]]
            self.assertEqual((q["position"]["id"], q["side"], q["depth"]), (key,"white",n))
        self.assertNotIn("after", events["t/4"])
        for after, verdict in (("won","kept"),("survives","released"),("open","unresolved")):
            answer = assess(r, {r["before"]:dict(status="survives"), r["after"]:dict(status=after)})
            self.assertEqual((answer["prior"], answer["conversion"]), ("could_hold", verdict))

    def test_the_immediate_and_longer_claims_are_distinct(self):
        events, tests = self.check(1)
        r = events["t/2"]
        self.assertNotIn("after", r)
        self.assertEqual(r["observed"], "live")
        current = {k:dict(status="won") for k in tests}
        self.assertEqual(assess(r, current)["conversion"], "released")
        self.assertEqual(assess(events["t/4"], current)["conversion"], "finished")
        self.assertEqual({q["depth"] for q in tests.values()}, {2})

    def test_unfinished_game_needs_the_live_successor(self):
        self.turns = self.turns[:2]
        self.turns[-1].update(live="c", choices=[dict(owner="black")], other=True)
        events, tests = self.check()
        r = events["t/2"]
        self.assertTrue(r["other"])
        self.assertEqual(tests[r["after"]]["position"]["id"], "c")
        self.assertEqual(r["observed"], "cap")
        record = assess(r, {k:dict(status="open") for k in tests})
        self.assertEqual((record["prior"], record["conversion"]), ("prior_open", "unresolved"))

    def test_retained_turn_never_credits_an_opponent(self):
        self.turns[0] = turn("a","white")
        event = self.check()[0]["t/2"]
        self.assertNotIn("before", event)
        self.assertNotIn("opponent", event)
        self.turns = self.turns[1:]
        self.assertNotIn("before", self.check()[0]["t/1"])

    def test_repeated_positions_count_once_for_proofs_and_once_per_visit_in_play(self):
        games = dict(one=self.turns, two=self.turns)
        self.assertEqual(len(requests(self.boards, games, 3, 300)), 4)
        events, tests = opportunities(self.boards, games, 3, self.proved, 300)
        answers = {k:dict(status="won") for k in tests}
        records = {k: assess(v, answers) for k,v in events.items()}
        results = summarize(games, records, self.proved)
        white = results["maximum/advanced"]
        black = results["maximum/regular"]
        self.assertEqual([white[k] for k in ("turns","won","finished","kept","games_with_win")],
                         [4,4,2,2,2])
        self.assertEqual([black[k] for k in ("turns","open","screen_only","games_with_win")],
                         [4,2,2,0])
