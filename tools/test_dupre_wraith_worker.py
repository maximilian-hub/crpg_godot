"""Fast integrity and negative tests for the Wraith worker comparison."""
from copy import deepcopy
import unittest

from dupre_supplement import read
from dupre_wraith_worker import ARMS, PAIR, W
from run_dupre_wraith_worker import ARCHIVE, changes, check_row, sources, verify_chase


class WraithWorker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read(ARCHIVE)
        cls.arms = cls.report["arms"]

    def test_frozen_search_and_private_switch(self):
        self.assertEqual(self.report["sources"],sources())
        self.assertIn("&job->searched);",(W/"worker.cpp").read_text())
        for key,(_,lock) in ARMS.items():
            info = self.arms[key]["build"]
            self.assertEqual(info["search"],read(lock)["build"]["compiler"]["binary"])
        old,new = (self.arms[k]["build"] for k in ARMS)
        for k in ("ticket","worker"): self.assertEqual(old[k],new[k])
        for k in ("search","library"): self.assertNotEqual(old[k],new[k])

    def test_all_jobs_accounted_for(self):
        for a in self.arms.values():
            stats = a["stats"]
            self.assertEqual((stats["executed"],stats["follow"],stats["comparisons"]),(2897,14,2771))
            counts = a["statuses"]
            self.assertEqual(sum(counts.values()),stats["executed"]+stats["follow"])
            self.assertEqual(counts["emergency.unsupported"],stats["rejected"])
            self.assertEqual(stats["rejected"],8)
            self.assertEqual(counts["emergency.deadline"],140)
            self.assertEqual(sum(a["prompts"].values()),143)
            self.assertEqual(set(a["prompts"]),{side+"/"+kind for side in ("white","black")
                for kind in ("promotion","split","raise_dead","engulf_release")})

    def test_interrupted_comparisons(self):
        old,new = (self.arms[k] for k in ARMS)
        self.assertEqual(changes(old,new),self.report["saved"])
        self.assertEqual(sorted(self.report["saved"].values()),[16,16,18,18])
        self.assertEqual(new["limits"],sum(v["limits"] for v in read(PAIR)["risk"].values()))
        self.assertEqual(new["limits"],2483)
        for a,first in ((old,157),(new,139)):
            self.assertEqual(a["unsafe"]["delay.white"],[0,first-1])
            for work,move,depth,status,safe in a["examples"]["delay.white"]:
                self.assertEqual((safe,depth),(work>=first,2))
                self.assertEqual((move,status),("h1g2","partial_comparison") if safe else ("a2b3","last_completed"))
            for side in ("white","black"):
                name = "engulf_loss."+side
                self.assertEqual(a["unsafe"][name],[10,32])
                self.assertEqual(a["unsafe"][name+".mirror"],[0,22])
                self.assertEqual([(r[0],r[-1]) for r in a["examples"][name]],[(9,True),(10,False),(32,False),(33,True)])

    def test_emergency_is_a_separate_decision(self):
        for a in self.arms.values():
            reserve,zero,fixed = (a["safety"][k] for k in ("reserve","0","840"))
            self.assertEqual((reserve["boards"],reserve["direct"],len(reserve["missed"])),(134,23,11))
            self.assertEqual((len(reserve["unsafe"]),len(zero["unsafe"])),(13,14))
            self.assertEqual(set(reserve["unsafe"])-set(zero["unsafe"]),{"wraith42","wraith42_due","ambush.white"})
            self.assertEqual(len(set(zero["unsafe"])-set(reserve["unsafe"])),4)
            self.assertEqual(zero["direct"],34)
            self.assertEqual(fixed,dict(boards=134,unsafe={},direct=34,missed={}))

    def test_no_stale_answers(self):
        for a in self.arms.values():
            faults = a["faults"]
            self.assertEqual((faults["cases"],faults["missing"]),(53,140))
            self.assertEqual(faults["coverage"]["unload"],1)
            for k in ("split_first","split_second","raise","replace","ready_cancel","ready_expire",
                      "disable_prompt","cancel_prompt","stale","auto_cancel","revision","drop"):
                self.assertEqual(faults["coverage"][k],2)
            self.assertEqual(len(a["stress"]["results"]),2)
            for r in a["stress"]["results"].values(): self.assertTrue(r.startswith("100 replacements"))

    def test_chase_and_order(self):
        for a in self.arms.values():
            x = a["execution"]
            self.assertEqual(x["orders"],{"impact.insertion":dict(last=[5,4],value=0),
                                          "impact.sorted":dict(last=[4,5],value=-10)})
            for side,r in x["chase"].items():
                self.assertTrue(r["first"].endswith("=knight"))
                self.assertEqual(r["win"],"b8a6" if side=="white" else "b1a3")

    def test_rejects_wrong_pursuit(self):
        first = dict(piece_id="pawn",kind=0,path=[[0,1]],target=[0,1],promotion="knight")
        first["from"] = [1,1]
        reply = dict(piece_id="new",kind=0,path=[[2,0]],target=[2,0])
        reply["from"] = [0,1]
        r = dict(selected=first,played=dict(color="white"),forecast=dict(line=[first,reply]),
                 settled=dict(autonomous_entities=[dict(target_piece_id="new")]),
                 follow=dict(selected=reply,forecast=dict(verification="won"),played=dict(winner="white")))
        self.assertEqual(verify_chase(r)["target"],"new")
        r["settled"]["autonomous_entities"][0]["target_piece_id"] = "pawn"
        with self.assertRaises(ValueError): verify_chase(r)

    def test_rejects_leaked_partial_score_and_wrong_controller(self):
        p = dict(current_turn="white",random_states={})
        move = dict(color="white",piece_id="x",kind=0,target=[0,1],path=[[0,1]])
        refusal = dict(status="unsupported")
        r = dict(id="refusal",public=p,selected=move,played=dict(move,choices=[],next="black",winner=""),
                 settled=dict(current_turn="black",battle=dict(result="")),forecast=deepcopy(refusal),
                 actual="emergency",calls=1,reason="unsupported")
        check_row(r,p,refusal,"unsupported")
        for patch in (dict(forecast=dict(refusal,value=10)),dict(actual="worker"),dict(calls=0),
                      dict(selected=dict(move,path=[[1,1],[0,1]]))):
            with self.assertRaises(ValueError): check_row(dict(r,**patch),p,refusal,"unsupported")


if __name__=="__main__":
    unittest.main()
