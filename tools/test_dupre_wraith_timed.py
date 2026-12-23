"""Regression checks on the frozen trials. New runs retain their own timings."""
from collections import Counter
from itertools import permutations
import unittest

from dupre_supplement import read
from run_dupre_wraith_timed import (ARCHIVE, ARMS, BATCHES, COST, MAIN, PACKED,
                                    STRESS, jobs, sources)


class WraithTimed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read(ARCHIVE)
        cls.batches = cls.report["batches"]

    def test_inputs_and_controls(self):
        self.assertEqual(sources(),self.report["sources"])
        for arm in ARMS: self.assertEqual(read(COST)["builds"][arm],self.report["builds"][arm])
        self.assertEqual(70,self.report["requests"])
        self.assertEqual(304,self.report["replay"]["lines"])
        self.assertEqual(872,self.report["replay"]["actions"])
        panel = {k:{} for k in (*PACKED,*STRESS)}
        f,r = jobs(panel),jobs(panel,True)
        self.assertEqual(19,len(f))
        self.assertEqual(f[:9][::-1]+f[9:-2][::-1]+f[-2:][::-1],r)
        for t in f:
            self.assertEqual((7000,-1,5,90210),(t["ms"],t["work"],t["depth"],t["context"]["seed"]))
        for batch in BATCHES:
            self.assertEqual(self.batches[batch+"/pair"]["inputs"],self.batches[batch+"/risk"]["inputs"])

    def test_actual_decisions_and_deadlines(self):
        self.assertEqual(168,sum(len(g["rows"]) for k,g in self.batches.items() if k!="retained/risk"))
        for key,group in self.batches.items():
            rows = group["rows"]
            if key!="retained/risk":
                self.assertEqual(42,len(rows))
                self.assertEqual({4:2,5:40},Counter(r["depth"] for r in rows))
            for r in rows:
                self.assertEqual(("worker","",1),(r["player"],r["reason"],r["calls"]))
                self.assertEqual(r["forecast"][0],r["move"])
                self.assertEqual(r["depth"],len(r["iterations"]))
                self.assertTrue(0<r["call_us"]<=r["think_us"]<=r["commit_us"]<=7000000)
                self.assertTrue(0<=r["ticket_us"]<=r["submit_us"]<r["think_us"])
                if r["stop"]:
                    self.assertIn(r["case"],STRESS)
                    self.assertEqual(("clock","last_completed",4,5),
                                     (r["stop"],r["status"],r["depth"],r["attempted"]))
                    self.assertGreater(r["work"],r["iterations"][-1][0])
                    self.assertEqual(0,r["cutoffs"])
                else:
                    self.assertEqual("completed",r["status"])

    def test_packed_and_fresh_replies(self):
        check, = self.report["queen"].values()
        self.assertEqual((True,58,67,0,["g4e6"]),
            tuple(check[k] for k in ("queen","legal","outcomes","losses","captures")))
        for batch in BATCHES:
            for arm in ARMS:
                rows = self.batches[batch+"/"+arm]["rows"]
                for name,move in zip((*PACKED,"reply"),("a7f7","d8c7","b4e1","e1f1")):
                    observed = [r for r in rows if r["case"]==name]
                    self.assertEqual(3,len(observed))
                    for r in observed:
                        self.assertEqual((move,5),(r["move"],r["depth"]))
                        if name!="reply": self.assertTrue(r["safe"])
                        if name in ("wraith42","reply"): self.assertTrue(r["queen"])
                        if name=="wraith42":
                            self.assertEqual("d7a7",r["forecast"][1])
                            self.assertIn(r["safety_check"],self.report["queen"])
                            response, = [s for s in rows if s["id"]==r["id"]+"/reply"]
                            self.assertEqual("white",response["actor"])
                            self.assertNotEqual(r["forecast"][1],response["move"])

    def test_two_activation_defenses(self):
        for batch in BATCHES:
            for arm in ARMS:
                rows = self.batches[batch+"/"+arm]["rows"]
                for key in MAIN:
                    for suffix in ("",".queen"):
                        game = [r for r in rows if r["case"]==key+suffix]
                        self.assertEqual(int(key[0]),2*len(game))
                        self.assertTrue(all(r["depth"]==5 and "shuffle" in r for r in game))
                        lost = key.startswith("8.") and (arm=="pair" or bool(suffix))
                        self.assertEqual(lost,bool(game[-1]["result"]))
                        if lost: self.assertNotEqual(game[-1]["actor"],game[-1]["result"])

    def test_retained_decisions(self):
        for key in STRESS:
            game = [r for r in self.batches["retained/risk"]["rows"] if r["case"]==key]
            self.assertEqual([4,4,4,4,1],[r["depth"] for r in game])
            self.assertEqual([999995,999996,999997,999998,999999],[r["value"] for r in game])
            self.assertEqual([game[0]["actor"]]*5,[r["actor"] for r in game])
            self.assertEqual(game[0]["forecast"],[r["move"] for r in game])
            self.assertEqual(game[0]["actor"],game[-1]["winner"])
            for name,batch in self.batches.items():
                if name.startswith("retained"): continue
                root, = [r for r in batch["rows"] if r["case"]==key]
                self.assertTrue(root["safe"])
                self.assertEqual(game[0]["forecast"],root["forecast"])

    def test_adjacent_pairs(self):
        self.assertEqual(6,len(self.report["latency"]))
        for i,(pair,order) in enumerate(zip(self.report["latency"],permutations(PACKED))):
            self.assertEqual(ARMS[::-1] if i%2 else ARMS,tuple(pair))
            for item in pair.values():
                self.assertEqual(order,tuple(item["roots"]))
                self.assertEqual(1,len(item["replies"]))
                self.assertGreater(item["cpu_us"],0)
                self.assertTrue(all(0<t<=7000000 for t in (*item["roots"].values(),*item["replies"])))


if __name__=="__main__":
    unittest.main()
