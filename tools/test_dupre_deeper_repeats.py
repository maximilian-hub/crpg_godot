"""Check the deeper repetition census without a native build."""
import unittest

from dupre_deeper_order import PACKED
from dupre_supplement import read
from probe_dupre_deeper_repeats import ARCHIVE, DEPTH, METHODS, sources, totals


class RepeatStudy(unittest.TestCase):
    def test_exact_same_traversal(self):
        data = read(ARCHIVE)
        self.assertEqual(sources(),data["sources"])
        source = read(DEPTH/"tactics/work.json")
        self.assertEqual(27,data["build"]["mutations"])
        self.assertIn("-fsanitize=address,undefined",data["build"]["sanitizers"]["flags"])
        for label,d in data["levels"].items():
            control = source["levels"][label]["both"]["packed"]
            rows = d["rows"]
            self.assertEqual(set(PACKED),set(rows))
            self.assertEqual(d["summary"],totals(rows))
            for k,item in rows.items():
                self.assertEqual(control[k]["total"],item["work"])
                self.assertLessEqual(item["strict"][3],item["relaxed"][3])
                for method in METHODS:
                    m,u,c,w = item[method]
                    self.assertTrue(0<=c<=u<=m<=item["probes"]<=item["work"])
                    self.assertTrue(c<=w<=item["work"])

    def test_materiality(self):
        def case(amount):
            return dict(work=100,probes=40,strict=[20,10,2,0],relaxed=[30,20,4,amount])
        rows = {"italian":case(20),"gambit":case(20),"race":case(0),"promotion":case(0)}
        self.assertFalse(totals(rows)["relaxed"]["investigate"])
        rows["gambit"] = case(21)
        self.assertTrue(totals(rows)["relaxed"]["investigate"])
        rows.update({"m"+str(n):case(0) for n in range(10)})
        self.assertFalse(totals(rows)["relaxed"]["investigate"])
        rows["italian"] = case(21)
        self.assertTrue(totals(rows)["relaxed"]["investigate"])

    def test_work_in_compatible_subtrees(self):
        data = read(ARCHIVE)["levels"]
        for name,strict,relaxed in (("five",207865,266532),("seven",11075487,15100078)):
            t = data[name]["summary"]
            self.assertEqual(strict,t["strict"]["work"])
            self.assertEqual(relaxed,t["relaxed"]["work"])
            self.assertTrue(t["strict"]["investigate"])
        self.assertEqual(["bones24"],data["seven"]["summary"]["strict"]["middle"])
        self.assertEqual(12713984,data["seven"]["rows"]["wraith42"]["bytes"])


if __name__=="__main__":
    unittest.main()
