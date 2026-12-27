"""Regression tests for early stops with an independent strategy and the time comparison."""
from copy import deepcopy
from pathlib import Path
import unittest

from check_dupre_strategy import REPORT
from check_dupre_strategy_clock import ARCHIVE, comparison
from check_dupre_transfer import sources, summary
from dupre_strategy import LABEL, PARENT, PATCH, POLICY, ROOT, bind, evidence
from dupre_supplement import digest, read
from time_dupre_transfer import TIMED, panels, protocol


class Evidence(unittest.TestCase):
    def setUp(self):
        tree = read(REPORT)["strategies"]["test.promote.white"]
        self.tree = tree
        move = tree["summary"]["roots"][0]["action"]
        self.position = dict(current_turn=tree["side"])
        self.play = dict(status="completed",stop="",depth=3,attempted=3,verification=LABEL,value=999997,
                         resolutions=1200,strategy_work=tree["work"],strategy_size=len(tree["tokens"]),
                         line=[move,{},{}],strategy=tree["tokens"],iterations=[{},{},dict(score=999997,line=[move,{},{}])],
                         tables=[[],[],[dict(action=move,value=999997,bound="exact")]])

    def test_evidence(self):
        test,answer = evidence(self.position,self.play)
        self.assertEqual(self.tree["tokens"],answer["tokens"])
        self.assertEqual(self.tree["side"],test["side"])
        self.assertEqual(3,test["depth"])
        bind(self.play,self.tree)
        self.play["line"][0] = dict(self.play["line"][0],piece_id="wrong")
        with self.assertRaises(ValueError): bind(self.play,self.tree)

    def test_reject(self):
        for changes in [dict(status="last_completed"),dict(stop="clock"),dict(verification="none"),
                        dict(value=999996),dict(attempted=4),dict(strategy_work=301),dict(strategy_work=0),
                        dict(strategy_size=0),dict(proof=[{}])]:
            with self.assertRaises(ValueError): evidence(self.position,dict(self.play,**changes))
        self.play["tables"][-1][0]["bound"] = "upper"
        with self.assertRaises(ValueError): evidence(self.position,self.play)
        self.assertIsNone(evidence({},dict(verification="none",strategy_work=1,resolutions=10)))
        with self.assertRaises(ValueError): evidence({},dict(verification="none",strategy_work=65,resolutions=65))

    def test_claimant(self):
        self.tree["summary"]["answers"]["white/movement_type_grant"] = 1
        with self.assertRaises(ValueError): bind(self.play,self.tree)
        self.play["line"][0]["promotion"] = "queen"
        with self.assertRaises(ValueError): evidence(self.position,self.play)


class Results(unittest.TestCase):
    def test_interruptions(self):
        t = read(ROOT/"interrupt.json")
        self.assertEqual(digest(Path("tools/check_dupre_strategy_interrupt.py")),t["script"])
        self.assertEqual(digest(ROOT/"interrupt.cpp"),t["test"])
        self.assertEqual(read(REPORT)["source"],t["source"])
        self.assertIn("-fsanitize=address,undefined",t["flags"])
        self.assertEqual(dict(positions=8,adversarial=90,false_lines=2,clock=1340,cancel=1348,work=654),t["counts"])

    def test_paired_panels(self):
        before = read(TIMED)["games"]
        results = comparison(before,before,panels())
        self.assertEqual({},results["changes"])
        self.assertEqual(results["candidate"],results["prior"])
        self.assertEqual(93,results["prior"]["initial"]["primaries"])
        self.assertEqual(1,results["prior"]["all"]["emergencies"])
        bad = deepcopy(before)
        bad["forward"]["dev.297"]["initial"]["public"] = "wrong"
        with self.assertRaises(ValueError): comparison(before,bad,panels())
        bad = deepcopy(before)
        bad["forward"]["dev.297"]["initial"]["choices"].append({})
        self.assertIn("forward/dev.297",comparison(before,bad,panels())["changes"])

    def test_validation(self):
        r = read(REPORT)
        self.assertEqual(read(PARENT)["source"],r["parent"])
        self.assertEqual(protocol(),r["transfer"])
        for path,field in ((POLICY,"protocol"),(PATCH,"patch"),(Path("tools/check_dupre_strategy.py"),"script"),
                           (Path("tools/dupre_strategy.py"),"builder")):
            self.assertEqual(digest(path),r[field])
        self.assertEqual(237,r["checked"])
        self.assertEqual(["pass_split.white","pass_split.black"],r["comparison"]["changes"])
        self.assertEqual(23,len(r["strategies"]))
        self.assertEqual(23,r["stops"]["count"])
        self.assertEqual(92,r["damaged"]["n"])
        self.assertEqual([23]*4,list(r["damaged"]["reasons"].values()))
        for k,t in r["strategies"].items():
            rec = r["records"][k]
            self.assertEqual((LABEL,1000000-len(rec["line"])),(rec["verification"],rec["value"]))
            self.assertEqual(len(t["tokens"]),t["summary"]["all"]+t["summary"]["selected"])
            self.assertEqual(t["depth"],len(rec["line"]))
            self.assertEqual({t["side"]},set(t["summary"]["results"]))
            self.assertLessEqual(rec["extra"],max(64,min(65536,(rec["work"]-rec["extra"])//4)))
            self.assertFalse(any(name.startswith(t["side"]+"/") for name in t["summary"]["answers"]))
            if k.startswith("test.knight"): self.assertEqual(5,t["depth"])
        self.assertGreater(r["strategies"]["dev.296"]["summary"]["leaves"],10000)

    def test_clock(self):
        data = read(ARCHIVE)
        before = read(TIMED)
        self.assertEqual(digest(TIMED),data["reference"])
        self.assertEqual(sources(),data["sources"])
        self.assertEqual(digest(Path("tools/check_dupre_strategy_clock.py")),data["script"])
        test = data["stamps"]["candidate"]
        self.assertEqual(digest(REPORT),test["validation"])
        self.assertEqual(digest(Path("tools/time_dupre_strategy.py")),test["script"])
        items = panels()
        c = data["comparison"]
        self.assertEqual(c,comparison(before["games"],data["games"],items))
        self.assertEqual({"alternate/dev.297":["a8a7","d2e3"]},c["changes"])
        self.assertEqual(data["summary"],summary(items,data["games"]))
        self.assertEqual(672,c["candidate"]["all"]["on_time"])
        self.assertEqual(0,c["candidate"]["all"]["emergencies"])
        self.assertEqual((99344947,9107157),tuple(c[s]["initial"]["total_us"] for s in ("prior","candidate")))
        self.assertEqual(32,len(data["checks"]["strategies"]))
        self.assertEqual(569,data["checks"]["replay"]["lines"])
        self.assertEqual(110,data["verified"])
        for group in data["games"].values():
            self.assertEqual(30,sum(r["played"] and r["predicted"] and r["forced"] for r in group.values()))
            self.assertEqual(26,sum(r["all_conditions"] for r in group.values()))
            self.assertFalse(group["grant.0"]["forced"])


if __name__=="__main__":
    unittest.main()
