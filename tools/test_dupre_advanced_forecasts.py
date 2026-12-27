"""Agreement with played replies is descriptive. Keep changes and exclusions visible."""
import unittest

from review_dupre_advanced_forecasts import classify,eligible,summarize


class Forecast(unittest.TestCase):
    def setUp(self):
        p = dict(current_turn="white")
        moves = [dict(path=[[x,1]],target=[x,1]) for x in range(3)]
        self.q = dict(id="question",position=p,moves=moves)
        turns = [dict(actor=s,passes=0,answers=[]) for s in ("white","black","white")]
        self.expected = dict(id="question",turns=turns,position=dict(current_turn="black",random_states={}))
        self.real = [dict(played=dict(move,color=step["actor"],choices=[])) for move,step in zip(moves,turns)]
        self.real[-1]["settled"] = dict(current_turn="black",random_states={"hidden":1})

    def result(self):
        return classify(self.q,self.expected,self.real)

    def test_reply_and_followup(self):
        self.assertEqual(self.result(),"followed")
        self.real[2]["played"]["path"] = [[2,2],[2,1]]
        self.assertEqual(self.result(),"follow_route")
        self.real[1]["played"]["target"] = [1,2]
        self.assertEqual(self.result(),"reply_route")
        self.real[0]["played"]["kind"] = 1
        with self.assertRaises(ValueError): self.result()

    def test_prompts_can_diverge_before_either_turn(self):
        answer = dict(option=[2,3],kind="split",owner="black")
        for i,label in reversed(list(enumerate(("setup_answer","reply_answer","follow_answer")))):
            self.expected["turns"][i]["answers"] = [dict(answer,searched=False)]
            self.real[i]["played"]["choices"] = [dict(answer,owner="white")]
            self.assertEqual(self.result(),label)
            self.real[i]["played"]["choices"] = [answer]
            self.assertEqual(self.result(),"followed")

    def test_ownership_passes_and_settled_game(self):
        self.real[-1]["settled"]["current_turn"] = "white"
        with self.assertRaises(ValueError): self.result()
        self.expected["turns"][1]["passes"] = 1
        self.assertEqual(self.result(),"retained")
        self.expected["turns"][1].update(actor="white",passes=0)
        self.assertEqual(self.result(),"retained")

    def test_exclusions_and_totals(self):
        base = dict(timely=True,ordinary=True,hit=False,proof="none",depth=6,status="last_completed")
        f = dict(line=[{}, {}, {}],legal=2)
        self.assertEqual(eligible(base,f,False,3),"")
        self.assertEqual(eligible(base,f,True,3),"visited")
        self.assertEqual(eligible(base,f,False,2),"end")
        self.assertEqual(eligible(dict(base,status="partial_comparison"),f,False,3),"switched")
        self.assertEqual(eligible(dict(base,hit=True),f,False,3),"book")
        self.assertEqual(eligible(base,dict(f,legal=1),False,3),"only_route")
        for player in ("advanced","openings"):
            g = dict(player=player,n=7,total=12_000_000,long=1,counts=dict(visited=1,book=1,retained=1,
                        followed=1,reply_route=1,follow_answer=1,setup_answer=1))
            reply = summarize([dict(players=dict(white=g)),dict(players=dict(black=g))])[player]
            self.assertEqual((reply["eligible"],reply["reply"],reply["follow"]),(8,4,2))
            self.assertNotIn("late",reply["waits"])
            self.assertEqual(reply["long"],2)
