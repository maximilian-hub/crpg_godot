"""Keep response order, color and target eligibility explicit."""
import unittest

from check_dupre_raise import STOP, examples, flip, notation, pick, responses, trace, walk
from dupre_rescue import controls, line_source, randomized
from dupre_supplement import read
from review_dupre_raise import scores,summarize


def node(owner,options,children,chosen=0):
    return dict(state=dict(choice=dict(owner=owner,kind="raise_dead",options=options)),
                children=children,ordinary=options[chosen],live=options[-1])


class Responses(unittest.TestCase):
    def test_mirrors(self):
        tasks = examples()+controls()+randomized()
        self.assertEqual(140,len({v["id"] for v in tasks}))
        self.assertEqual(randomized(),randomized())
        for task in tasks:
            self.assertEqual(task,flip(flip(task)))
            p = task["position"]
            self.assertEqual(p["current_turn"],task["move"]["color"])
            self.assertEqual(len(p["pieces"]),len({tuple(a["coordinate"]) for a in p["pieces"]}))
        item = read(STOP)["diagnosis"]["observed"]
        self.assertEqual((item["position"],item["move"]),(tasks[0]["position"],tasks[0]["move"]))
        self.assertEqual(["d5","f3"],[notation(item[k]) for k in ("expected","actual")])

    def test_renewal(self):
        text = line_source()
        self.assertEqual(2,text.count("Shield.forecast("))
        self.assertNotIn("Backend.policy_option(",text)

    def test_reply_minimum(self):
        turns = ("white","white","black","black")
        ends = [dict(position=dict(current_turn=v)) for v in turns]
        t = node("white",[[3,3],[5,5]],[node("black",[[2,3],[4,4]],ends[:2]),
                                      node("black",[[2,3],[4,4]],ends[2:])])
        self.assertEqual("f3 e4",trace(t,pick(t,"live")))
        self.assertEqual(["white","black"],[r["owner"] for r in responses(t,pick(t,"ordinary"))])
        self.assertEqual(7,len(list(walk(t))))
        links = {("k",divmod(i,2)):i for i in range(4)}
        results = {i:dict(iterations=[dict(score=v)]) for i,v in enumerate([20,-30,-5,-10])}
        values = scores(t,"k",links,results,5)
        self.assertEqual([20,-30,5,10],list(values.values()))
        evidence = summarize(t,values)
        self.assertEqual(["f3"],evidence["best"])
        self.assertEqual(5,evidence["score"])
        self.assertEqual(-30,evidence["choices"]["ordinary"]["minimum"])
        self.assertEqual(10,evidence["choices"]["live"]["value"])


if __name__=="__main__":
    unittest.main()
