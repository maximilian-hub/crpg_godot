"""Ownership, prompt accounting, bounded comparisons and the independent grant outcomes."""
from copy import deepcopy
from pathlib import Path
import unittest

from check_dupre_grant_clock import PRIOR, REPORT, objective
from check_dupre_grants import controls, studies
from dupre_grants import BRANCH, CONTROLLER, LINES, check_prompt, extra
from dupre_supplement import digest, read, sha
from find_dupre_grant_defenses import defenses
from find_dupre_grants import ARCHIVE, OPTIONS, ROOT, selected
from time_dupre_grants import PROFILES


class Grant(unittest.TestCase):
    def test_ownership(self):
        move = dict(kind=1,grant="rook")
        first = dict(owner="white",kind="movement_type_grant",option="rook",searched=True)
        check_prompt(move,dict(actor="white",answers=[first]))
        for corrupt in (dict(owner="black"),dict(option="bishop"),dict(kind="promotion"),dict(searched=False)):
            with self.assertRaises(ValueError): check_prompt(move,dict(actor="white",answers=[dict(first,**corrupt)]))
        for change in (dict(kind=0),dict(grant="queen"),dict(promotion="knight")):
            with self.assertRaises(ValueError): check_prompt(dict(move,**change),dict(actor="white",answers=[first]))

    def test_accounts(self):
        row = dict(grant_work=dict(prompts=3,choices=8,pruned=4),assumptions=dict(choices={}),stop="")
        extra(row)
        for n in (-2,0,5,10):
            with self.assertRaises(ValueError): extra(dict(row,grant_work=dict(row["grant_work"],pruned=n)))
        row["grant_work"]["pruned"] = 3
        for stop in ("clock","work"): extra(dict(row,stop=stop))
        row["assumptions"]["choices"]["black/movement_type_grant"] = 1
        with self.assertRaises(ValueError): extra(dict(row,stop="work"))

    def test_selected(self):
        data = selected()
        self.assertEqual(7,len(data))
        self.assertEqual(240,len(read(ARCHIVE)["proofs"]))
        self.assertEqual({"white","black"},{t["position"]["current_turn"] for t in data.values()})
        self.assertEqual([3]*3+[5]*4,sorted(t["depth"] for t in data.values()))
        self.assertTrue(all(t["name"].split("/")[-1] in OPTIONS for t in data.values()))
        self.assertEqual(20,len(controls()))
        self.assertEqual(7,len(defenses()))
        self.assertEqual(56,read(ROOT/"defenses.json")["verified"])

    def test_outcome_uses_settled_board(self):
        grant = studies()["grant.0"]
        proofs = read(PRIOR)["trees"]
        command = grant["name"]
        with self.assertRaises(ValueError):
            objective("grant.0",grant,grant["position"],command,proofs)
        board = deepcopy(grant["position"])
        trials = {"grant.0/"+command:dict(board=sha(board),win=True)}
        self.assertTrue(objective("grant.0",grant,board,command,trials))
        board["current_turn"] = "white" if board["current_turn"]=="black" else "black"
        with self.assertRaises(ValueError): objective("grant.0",grant,board,command,trials)


class Records(unittest.TestCase):
    def test_exact(self):
        a = read(ROOT/"checks.json")
        self.assertEqual(digest(ARCHIVE),a["selection"])
        self.assertEqual(digest(BRANCH),a["source"]["patch"])
        self.assertEqual(digest(LINES),a["oracle"])
        self.assertEqual(digest(Path("tools/dupre_grants.py")),a["tools"])
        b = a["exhaustive"]
        self.assertEqual([56,1230,240,8027],[b[k] for k in ("comparisons","roots","options","work")])
        arms = a["studies"]["choices"]
        self.assertEqual(set(studies()),set(arms))
        self.assertEqual({"grant.0","choice.43","choice.105"},{k for k,r in arms.items() if not r["control"]["solves"]})
        for r in arms.values():
            self.assertTrue(r["choices"]["solves"])
            self.assertEqual(r["expected"],r["choices"]["move"])

    def test_bound(self):
        q = read(ROOT/"quiet.json")
        self.assertEqual(digest(ROOT/"quiet.patch"),q["version"]["quiet"])
        self.assertEqual(digest(ROOT/"leaf.patch"),q["version"]["bound"])
        self.assertEqual(digest(ROOT/"costs.json"),q["reference"])
        self.assertEqual(read(ROOT/"checks.json")["exhaustive"]["pure"],q["short"]["pure"])
        self.assertEqual(111727,sum(t["tables"] for t in q["results"].values()))
        self.assertEqual([34237141,29946925],q["results"]["maximum"]["work"])

    def test_deliveries(self):
        r = read(REPORT)
        self.assertEqual(digest(CONTROLLER),r["seals"]["initial"]["sources"][CONTROLLER.name])
        self.assertEqual(digest(Path("tools/check_dupre_grant_clock.py")),r["script"])
        for arm,values in (("policy",[15,18]),("search",[24,21])):
            for mode in PROFILES:
                t = r["results"][arm+"/"+mode]
                self.assertEqual(values,[t[k]["valid"] for k in ("win","survive")])
            m = r["checks"]["players"][arm]
            self.assertEqual([145,145,0],[m[k] for k in ("n","timely","late_choices")])
        self.assertEqual([615,2201],[r["checks"]["lines"][k] for k in ("lines","commands")])

    def test_shared_error(self):
        r = read(REPORT)
        before,after = (r["batches"][k+"/forward/maximum"]["resist.choice.105"] for k in ("policy","search"))
        self.assertEqual(["c8b8",False,True],[before["primary"]["move"],before["proved"],before["achieved"]])
        self.assertEqual(["c8d7",True,True],[after["primary"]["move"],after["proved"],after["achieved"]])


if __name__=="__main__":
    unittest.main()
