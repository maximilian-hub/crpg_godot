import unittest
from study_dupre_repeats import analyze


def row(key,ply,left,end,work,us,value,leaf=False,a=None,b=None):
    return [key,ply,left,end,work,us,a,b,value,leaf]


def study(rows):
    return analyze(rows,[[-1]+r[1:] for r in rows])


class RepeatTests(unittest.TestCase):
    def test_nested_is_not_double_counted(self):
        rows=[row(0,0,2,5,4,100,8), row(1,1,1,3,1,30,8),row(2,2,0,3,0,10,8,True),
              row(1,1,1,5,1,40,8),row(2,2,0,5,0,15,8,True)]
        r=study(rows)
        self.assertEqual((r["repeat_internal"],r["repeat_leaves"]),(1,1))
        self.assertEqual(r["usable_ceiling"],dict(hits=1,internal=1,leaves=0,descendant_transitions=1,body_us=40))

    def test_bounds_need_to_close_new_window(self):
        # Lower bound 4 cannot answer a full window; attained exact value 6 can.
        rows=[row(7,1,1,1,0,10,4,b=3),row(7,1,1,2,0,10,6),row(7,1,1,3,0,10,6)]
        self.assertEqual(study(rows)["unusable_bounds"],1)
        for x,y in ((row(7,1,1,1,0,10,4,b=3),row(7,1,1,2,0,10,4,b=4)),
                    (row(7,1,1,1,0,10,-4,a=-3),row(7,1,1,2,0,10,-4,a=-4))):
            self.assertEqual(study([x,y])["cutoff_compatible"],1)

    def test_ply_and_horizon_are_not_interchangeable(self):
        r=study([row(1,0,3,1,0,10,4),row(1,0,4,2,0,10,7),row(1,2,3,3,0,10,6)])
        self.assertEqual((r["different_context_repeats"],r["compatible"]),(2,0))

    def test_contradictory_bounds_are_rejected(self):
        with self.assertRaises(AssertionError):
            study([row(7,1,1,1,0,10,4,b=3),row(7,1,1,2,0,10,2)])


if __name__=="__main__":
    unittest.main()
