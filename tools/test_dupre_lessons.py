"""Fitting, symmetry, reserved graphs and quiet-only ordering for Dupré."""
from copy import deepcopy
from math import exp
import unittest

import dupre_lessons as model
from dupre_lessons_transfer import DRIVER, FAMILIES, STRIP, decode, encode, instantiate, signature
from check_dupre_lessons import primary, reordered


def move(piece,r,c,**kwargs):
    return dict(piece_id=piece["id"],kind=0,target=[r,c],path=[[r,c]],
                **{"from":piece["coordinate"]},**kwargs)


class Fit(unittest.TestCase):
    def test_uncertain_pairs(self):
        options = [(0,[-1,1]),(1,[0,1]),(2,[-1,0]),(3,[-1,-1]),(4,[1,1])]
        features = [(0,),(1,),(2,),(3,),(4,)]
        # A zero-width overlap matters. A draw cannot beat a possible draw.
        self.assertCountEqual([(-2,),(2,),(1,)],model.pairs(options,features))
        self.assertCountEqual([(-2,),(2,),(1,)],model.pairs(options[::-1],features))

    def test_equal_weight_per_position(self):
        blocks = [[(1,),(1,),(1,)],[(-1,)],[(1,)]]
        a,weights,iterations = model.fit(blocks,[1])
        b,fixed,_ = model.fit([[(-1,)]*22,[(1,)],[(1,)]],[1])
        self.assertEqual(weights,fixed)
        self.assertAlmostEqual(a[0],b[0])
        self.assertGreater(weights[0],0)
        self.assertLess(iterations,20)
        self.assertAlmostEqual(0.0,model.RIDGE*a[0]+1/(1+exp(-a[0]))-2/3,places=9)
        self.assertLessEqual(abs(a[0]-fixed[0]/model.PRECISION),0.5/model.PRECISION)
        cases = [[(1,)],[(0,),(-1,),(1,)],[(-1,)]]
        self.assertEqual(0.5,model.metrics(cases,weights,model.PRECISION)["balanced"])
        self.assertEqual(10000.0,model.metrics([[(-1,)]],[10000])["loss"])

    def test_no_silent_fit(self):
        for blocks in ([],[[]],[[(0,)]],[[(1,)], [(-1,)]]):
            with self.assertRaises(ValueError): model.fit(blocks,[1])

    def test_oriented(self):
        keys = []
        for flip in (False,True):
            p,side = decode("bd",11*STRIP+2*(63*64+7),flip)
            king, = [m for m in p["pieces"] if m["color"]==side and m["type"]=="classic_king"]
            m = move(king,1 if flip else 6,6)
            sig = model.place(p,m)
            self.assertEqual(54,sig[0])
            keys.append(sig)
            self.assertIsNone(model.place(p,dict(m,grant="test")))
            self.assertIsNone(model.place(p,dict(m,promotion="queen")))
            self.assertIsNone(model.place(p,dict(m,kind=1)))
            self.assertIsNone(model.place(p,move(king,4,4)))
            king["has_moved"] = False
            with self.assertRaises(ValueError): model.place(p,m)
        self.assertEqual(*keys)

    def test_keep_captures_promotions_and_ties(self):
        # White Kb7 Pa7 against Black Kb8 Pb6. King captures are legal.
        p,side = decode("ab",6*STRIP+2*(9*64+1),False)
        king,pawn = [next(m for m in p["pieces"] if m["color"]==side and m["type"]==t)
                     for t in ("classic_king","pawn")]
        a,b,c = (move(king,r,col) for r,col in ((2,2),(1,2),(0,2)))
        capture = move(king,2,1)
        promote = move(pawn,0,0,promotion="rook")
        rows = [dict(action=m) for m in (a,capture,b,promote,c)]
        scores = {model.place(p,m):score for m,score in ((a,-3),(b,5),(c,5))}
        self.assertEqual(list(map(primary,(b,capture,c,promote,a))),reordered(p,rows,scores))
        for m in (capture,promote,move(pawn,0,0)): self.assertIsNone(model.place(p,m))


class Challenge(unittest.TestCase):
    def test_reversible(self):
        for tag in FAMILIES:
            i = (33 if tag[0]=="R" else 11)*STRIP+(62*64+1)*2+1
            x,a = decode(tag,i,False)
            y,b = decode(tag,i,True)
            self.assertEqual(i,encode(x,a,tag))
            self.assertEqual(i,encode(y,b,tag))
            self.assertEqual(signature(x),signature(y))
            flipped = deepcopy(x)
            for m in flipped["pieces"]: m["coordinate"][1] ^= 7
            self.assertEqual(signature(x),signature(flipped))
            self.assertNotEqual(signature(x),signature(dict(x,current_turn=a)))

    def test_pawn_files_and_enemy_type(self):
        cpp = DRIVER.read_text()
        self.assertEqual(cpp,instantiate(cpp,"RB"))
        self.assertEqual(2,instantiate(cpp,"RN").count("own==Type::rook ? Type::knight : Type::pawn"))
        for tag in FAMILIES:
            if tag.startswith("R"): continue
            new = instantiate(cpp,tag)
            x,y = (ord(q)-97 for q in tag)
            self.assertIn(f"x%8=={x} && y%8=={y}",new)
            self.assertIn(f"y={8+y}+(k/strip/6)*8;",new)
            self.assertIn(f"x={8+x}+(k/strip%6)*8;",new)
        with self.assertRaises(ValueError): instantiate(cpp,"RA")


if __name__=="__main__":
    unittest.main()
