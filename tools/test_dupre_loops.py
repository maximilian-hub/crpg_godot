"""Checks that can run without a native build or installed desktop player."""
from copy import deepcopy
import unittest

from check_dupre_loop_limits import sole
from check_dupre_native import compare
from check_dupre_pairs import comparable
from dupre_loops import CAPACITY, Memory, command, frequency, hinted, signature
from dupre_native_coverage import request
from dupre_supplement import sha
from dupre_trial_records import divergence


class Visits(unittest.TestCase):
    def setUp(self):
        self.board = sole("white")
        a, = [p for p in self.board["pieces"] if p["color"]=="white"]
        self.move = {"piece_id":a["id"],"color":a["color"],"from":a["coordinate"],"kind":0,
                     "target":[6,0],"path":[[6,0]],"choices":[],"next":"black","winner":""}
        self.t = dict(public=self.board,played=self.move,actual="worker")
        self.m = Memory()

    def test_memory(self):
        b,m = self.board,self.m
        self.assertEqual([],m.earlier(b))
        for i in range(CAPACITY+1): m.submit(self.t)
        action = command(self.move)
        self.assertEqual({"piece_id","color","kind","from","path","target"},set(action["action"]))
        visits = m.earlier(b)
        self.assertEqual([action]*CAPACITY,visits)
        self.assertEqual([],m.earlier(b,True))
        self.assertEqual(CAPACITY,frequency(visits,self.move))
        m.submit(dict(self.t,actual="emergency"))
        self.assertEqual(CAPACITY-1,len(m.earlier(b)))
        with self.assertRaises(ValueError): m.submit(dict(self.t,played=dict(self.move,color="black")))

    def test_query(self):
        q = request("old",self.board,7)
        prior = deepcopy(q)
        self.assertEqual(q,hinted(q,[]))
        action = command(self.move)
        member = hinted(q,[action])
        self.assertEqual(member["id"],sha(dict(member,id="")))
        self.assertEqual(prior,q)
        for p in (dict(q,opening=action),dict(q,position=dict(self.board,autonomous_entities=[{}]))):
            with self.assertRaises(ValueError): hinted(p,[action])
        with self.assertRaises(ValueError): hinted(q,[action]*(CAPACITY+1))

    def test_position(self):
        p = self.board
        before = deepcopy(p)
        self.assertEqual(signature(p),signature(dict(p,global_turn_number=9,random_states={})))
        self.assertNotEqual(signature(p),signature(dict(p,last_move={"to":[1,2]})))
        self.assertEqual("",signature(dict(p,autonomous_entities=[{}])))
        compare(before,p)

    def test_quarter_uses_either_king(self):
        for color in ("white","black"):
            p = deepcopy(self.board)
            for v in p["pieces"]:
                if v["type"]=="classic_king" and v["color"]==color:
                    v["type"] = "quarterly_initiative_king"
            for fn in (signature,comparable):
                self.assertNotEqual(fn(p),fn(dict(p,global_turn_number=12)))
                self.assertNotEqual(fn(p),fn(dict(p,global_turn_number=13)))
                self.assertEqual(fn(p),fn(dict(p,global_turn_number=15)))

    def test_difference(self):
        a = dict(self.t,forecast={},settled={})
        self.assertIsNone(divergence([a],[dict(a,forecast=dict(value=10))]))
        b = dict(a,played=dict(self.move,target=[6,1],path=[[6,1]]))
        self.assertEqual(2,divergence([a,a],[a,b])["turn"])
        with self.assertRaises(ValueError): divergence([a],[dict(a,settled={"id":1})])
        with self.assertRaises(ValueError): divergence([a],[dict(a,public=dict(self.board,last_move={}))])


if __name__=="__main__":
    unittest.main()
