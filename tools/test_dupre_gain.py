"""Check the historical timing denominator and ensure weak answers cannot earn a speedup."""
from copy import deepcopy
import unittest

from check_dupre_gain import metrics, report, result, ROOT
from dupre_supplement import read


class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ROOT/"diagnostic.json")

    def test_old_and_new(self):
        self.assertEqual(report(),self.data)
        for key,r in self.data["trials"].items():
            d = r["scores"]
            self.assertEqual(4,d["eligible"])
            self.assertEqual([3,4],d["solved"])
            self.assertEqual(["race","win44","quarterly100"],d["both"])
            self.assertEqual(["cannon158"],d["gained"])
            self.assertEqual([],d["lost"])
            self.assertEqual(749805,d["total_us"][0])
            self.assertEqual(key.endswith("/4"),d["tenfold"])
            self.assertIsNone(r["rows"]["wraith42"]["verified"])
            self.assertEqual(0,r["rows"]["wraith42"]["queen"])
            self.assertEqual(0,r["rows"]["cannon34"]["shots"])
            self.assertLess(d["ratios"]["race"],10)

    def test_quality_before_clock(self):
        earlier = self.data["incumbent"]
        now = deepcopy(self.data["trials"]["repeat/4"]["rows"])
        now["race"]["verified"] = False
        data = metrics(earlier,now)
        self.assertEqual(["race"],data["lost"])
        self.assertFalse(data["tenfold"])
        now["cannon34"]["verified"] = True
        with self.assertRaises(ValueError): metrics(earlier,now)
        self.assertFalse(result("quarterly100",dict(safe=True,on_time=True,immediate_loss=False,survival=-1)))
        with self.assertRaises(ValueError): result("quarterly100",dict(safe=True,on_time=False,survival=1))


if __name__=="__main__": unittest.main()
