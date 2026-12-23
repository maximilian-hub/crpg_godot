"""Fast regression checks for the Wraith decision comparison."""
from pathlib import Path
import tempfile
import unittest

from dupre_supplement import digest, read, sha
from dupre_wraith import PACKED
from dupre_wraith_play import ARMS, PREVIOUS, defenses, stage
from dupre_wraith_targets import fingerprint
from run_dupre_wraith_play import ARCHIVE, scores, sources
from probe_dupre_wraith_stops import ARCHIVE as STOPS


class WraithPlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ARCHIVE)
        cls.small = cls.data["small"]
        cls.cases = cls.small["decisions"]
        cls.examples = cls.data["lines"]["examples"]

    def test_rebuild(self):
        self.assertEqual(self.data["sources"],sources())
        info = self.data["build"]
        seen = []
        def verify(k,src):
            self.assertEqual(fingerprint(src),info[k]["source"])
            seen.append(k)
        with tempfile.TemporaryDirectory() as temp:
            src = stage(Path(temp),build_arm=verify)
            self.assertEqual(fingerprint(src),info["source"])
            self.assertEqual(info["source"],info["hints"]["source"])
        self.assertEqual(seen,list(ARMS))
        self.assertEqual(info["guarded"],read(PREVIOUS)["build"]["compiler"])
        self.assertIn("-fsanitize=address,undefined",info["sanitized"]["flags"])
        self.assertEqual(self.data["sanitized"]["requests"],124)

    def test_order_and_filter(self):
        for k,count,roots,wins in (("small",118,2890,34),("packed",3,840,0),("shifted",3,840,0)):
            panel = self.data[k]
            self.assertEqual(len(panel["decisions"]),count)
            for name in ARMS:
                arm = panel["arms"][name]
                self.assertEqual((arm["roots"],arm["wins"]),(roots,wins))
                self.assertLess(arm["work"],arm["wide_work"])
                self.assertEqual(arm["work"],sum(t["comparison"][name][0] for t in panel["decisions"].values()))
            for case in panel["decisions"].values():
                for name in ARMS[1:]:
                    self.assertEqual(case["comparison"][name][1],case["score"])
        self.assertEqual(self.small["changed"],{"delay.black":{"3":3},"delay.white":{"3":3}})
        self.assertEqual(self.data["packed"]["changed"],{"wraith43":{"4":36},"wraith42":{"4":1}})
        self.assertFalse(self.data["shifted"]["changed"])
        self.assertEqual([self.data["packed"]["arms"][k]["work"] for k in ARMS],
                         [665213,668859,623032,623027])
        self.assertEqual(sum(r["verification"]=="won" for r in self.cases.values()),34)

    def test_no_false_exact_scores(self):
        row = dict(action=dict(piece_id="pawn",target=[0,0]),value=0,bound="exact")
        with self.assertRaises(ValueError): scores([dict(row,bound="upper")])
        with self.assertRaises(ValueError): scores([row,dict(row,action=dict(row["action"],promotion="queen"))])

    def test_defense(self):
        self.assertEqual(set(self.data["proof"]),set(defenses()))
        for k,s in self.data["proof"].items():
            if k.startswith("delay."):
                self.assertEqual((s["old"],s["off"],s["enabled"]),(4,4,3))
                self.assertEqual(list(s["scores"].values()).count(-999996),3)
                self.assertEqual(s["scores"][s["prior"][2]],-999996)
            else:
                self.assertEqual((s["old"],s["off"],s["enabled"]),(2,2,2))
                self.assertEqual(list(s["scores"].values()).count(-999998),2)
            self.assertEqual(s["scores"][s["moves"][s["enabled"]-1]],max(s["scores"].values()))
        self.assertEqual(sum(s["work"] for s in self.data["proof"].values()),6412)

    def test_prompt_owners_and_control(self):
        for actor,other in (("white","black"),("black","white")):
            passes = self.examples["passes."+actor]["turns"]
            self.assertEqual(passes,[dict(actor=actor,answers=[],passes=2)])
            retained = self.examples["pass_"+actor]["turns"]
            self.assertEqual([t["actor"] for t in retained],[other]*3)
            for name,owner,searched,leaves in (("promotion",actor,True,4),("split",other,False,30)):
                k = name+"."+actor
                self.assertEqual(self.data["prompts"][k]["continuations"],leaves)
                self.assertEqual(self.cases[k]["depth"],3)
                self.assertEqual(self.examples[k]["result"],actor)
                answers = self.examples[k]["turns"][0]["answers"]
                self.assertEqual([(a["owner"],a["searched"]) for a in answers],
                                 [(owner,searched)]*(1 if searched else 2))
            self.assertEqual(self.cases["promotion."+actor]["promotions"],12)
            self.assertEqual(self.cases["split."+actor]["verification"],"rejected")
            self.assertEqual(self.cases["split."+actor]["policy"],30)
        for k,score in (("impact.insertion",0),("impact.sorted",-10)):
            self.assertEqual(self.cases[k]["score"],score)
            self.assertEqual([a["kind"] for a in self.examples[k]["turns"][0]["answers"]],
                             ["split","split","raise_dead","raise_dead"])

    def test_wraith42_and_pack(self):
        cases = self.data["packed"]["decisions"]
        self.assertEqual(set(cases),set(PACKED))
        self.assertTrue(all(s["depth"]==5 for s in cases.values()))
        self.assertEqual([cases[k]["line"][0] for k in PACKED],["a7f7","d8c7","b4e1"])
        safety = self.data["safety"]
        self.assertEqual((safety["replies"],safety["distinct"],safety["outcomes"],safety["losses"]),(58,56,67,0))
        self.assertTrue(safety["queen"])
        self.assertEqual(safety["captures"],["g4e6"])
        self.assertEqual(safety["forecasts"][3]["line"],cases["wraith42"]["line"][1:])
        self.assertEqual(safety["fresh"]["line"],["e1f1","e4g2","f1g2","e6g4","d7d8=queen"])
        self.assertGreater(cases["fork14"]["policy"],0)

    def test_defense_interruptions(self):
        data = read(STOPS)
        self.assertEqual(data["driver"],digest(Path("tools/probe_dupre_wraith_stops.py")))
        self.assertEqual(data["inputs"],sha(defenses()))
        self.assertEqual(data["play"],digest(ARCHIVE))
        cases = data["cases"]
        self.assertEqual(sum(s["limits"] for s in cases.values()),350)
        for k,s in cases.items():
            expected = (11,31) if k.startswith("escape.") else (86,111) if k=="delay.black" else (157,169)
            self.assertEqual((s["first_safe"],s["completed"]),expected)
            changes = {a["work"]:a["decision"] for a in s["changes"]}
            self.assertFalse(changes[0]["safe"])
            first = changes[s["first_safe"]]
            self.assertTrue(first["safe"])
            self.assertEqual(first["depth"],self.data["proof"][k]["enabled"]-1)
            self.assertEqual(first["status"],"unverified_fallback" if k.startswith("escape.") else "partial_comparison")
            self.assertEqual(changes[s["completed"]]["status"],"last_completed")

    def test_replay_and_guard(self):
        r = self.data["regression"]
        self.assertEqual((r["unchanged"],r["guarded"]),(24,122))
        self.assertEqual(r["unsupported"],["debate33","giant22","charge48","queen20","win44"])
        self.assertEqual(r["mixed"],read(PREVIOUS)["regression"]["mixed"])
        lines = self.data["lines"]
        self.assertEqual((lines["iterations"],lines["actions"],lines["passes"],lines["retained"]),(333,685,46,30))
        self.assertEqual(lines["answers"]["searched/promotion"],13)
        self.assertEqual(lines["answers"]["policy/promotion"],2)


if __name__=="__main__":
    unittest.main()
