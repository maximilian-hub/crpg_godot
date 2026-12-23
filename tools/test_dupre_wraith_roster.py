"""Frozen controls for the timed comparison on the six earlier kings."""
from collections import Counter
import unittest

from dupre_supplement import read
from run_dupre_wraith_roster import (ARCHIVE, ARMS, BATCHES, COST, MIXED, PLANNING, PLANS, ROOT,
                                     check_orders, compare_times, prior, schedule, sources)


class EarlierKings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.results = cls.data["decisions"]
        cls.pairs = cls.data["paired"]
        cls.keys = list(cls.pairs["six"][0])

    def test_controls_and_replay(self):
        self.assertEqual(self.data["sources"],sources())
        for arm,info in (("six",read(prior.MATERIAL)["build"]["control"]),("mixed",read(MIXED)["build"])):
            self.assertEqual(self.data["builds"][arm]["library"],info["library"])
            self.assertEqual(self.data["builds"][arm]["search"],info["compiler"]["binary"])
        for arm in ("risk","split"):
            lock = read(COST)["builds"][arm]
            for field in ("search","library"):
                self.assertEqual(lock[field],self.data["builds"][arm][field])
        self.assertEqual(38,len(self.results))
        self.assertEqual((186,522),tuple(self.data["replay"][k] for k in ("lines","actions")))
        self.assertEqual(1922267,sum(self.results[k]["work"] for k in self.keys))

    def test_balanced_per_position(self):
        tasks = [{"id":k} for k in self.keys]
        self.assertEqual(19,len(tasks))
        orders = {k:[] for k in self.keys}
        for i,t,order in schedule(tasks):
            k = t["id"].split("/")[0]
            self.assertEqual(len(orders[k]),i)
            orders[k].append(order)
        self.assertEqual(orders,self.data["orders"])
        check_orders(self.data["orders"])
        with self.assertRaises(ValueError):
            check_orders(read(ROOT/"pilot.json")["orders"])
        for group in orders.values():
            self.assertEqual(8,len(group))
            for slot in zip(*group): self.assertEqual({arm:2 for arm in ARMS},Counter(slot))
            counts = Counter((a,b) for o in group for a,b in zip(o,o[1:]))
            self.assertEqual({(a,b):2 for a in ARMS for b in ARMS if a!=b},counts)

    def test_measured_games(self):
        observations = []
        for arm in ARMS:
            self.assertEqual(8,len(self.pairs[arm]))
            for i,row in enumerate(self.pairs[arm]):
                self.assertEqual(list(row),self.keys if i<4 else self.keys[::-1])
                observations.extend(row.items())
            for group in (*BATCHES,"answers"):
                times = self.data["batches"][group+"/"+arm]["times"]
                self.assertEqual(4 if group=="answers" else (29 if arm=="six" else 46),len(times))
                for name,values in times.items():
                    k = name.split("/")[0]
                    observations.append((k+".answer" if group=="answers" else k,values))
        self.assertEqual(958,len(observations))
        self.assertEqual({5:902,1:56},Counter(self.results[k]["depth"] for k,_ in observations))
        for k,(commit,think,call,submit) in observations:
            self.assertTrue(0<=submit<submit+call<=think<=commit<=7000000,k)
            self.assertEqual(k=="race",self.results[k]["verification"]=="won",k)
        self.assertEqual(self.data["comparisons"],compare_times(self.pairs))

    def test_planning_and_spoilers(self):
        previous = read(PLANNING)
        for k in PLANS:
            for field in ("value","line","work"):
                self.assertEqual(previous["roots"][k][field],self.results[k][field])
        self.assertEqual(previous["alternatives"],self.data["planning"]["alternatives"])
        for k in ("promotion","cannon158"):
            info = self.data["planning"]["answers"][k]
            self.assertEqual(8,info["held"])
            self.assertNotEqual(info["forecast"],info["challenge"])
            self.assertEqual(info["shallow"][0],info["answer"])
            self.assertEqual(info["answer"],self.results[k+".answer"]["line"][0])
        self.assertEqual([dict(kind="promotion",option="queen",owner="white")],
                         self.results["promotion.answer"]["played"]["choices"])

    def test_mixed_reactions(self):
        for k,value,last in (("impact.sorted",-10,[4,5]),("impact.insertion",0,[5,4])):
            row = self.results[k]
            self.assertEqual(value,row["value"])
            choices = row["played"]["choices"]
            self.assertEqual([("white","split")]*2+[("black","raise_dead")]*2,
                             [(c["owner"],c["kind"]) for c in choices])
            self.assertEqual(last,choices[-1]["option"])
        pinned = [v for k,v in self.results.items() if k.startswith("pinned.")]
        self.assertEqual(5,len(pinned))
        for row in pinned:
            self.assertEqual(["split","split","raise_dead"],[c["kind"] for c in row["played"]["choices"]])


if __name__=="__main__":
    unittest.main()
