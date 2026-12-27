"""Keep an ordinary playtest distinct from blind matches, puzzles, and scripted controls."""
import unittest

from dupre_supplement import read
from review_dupre_advanced_pair import controls,examine,fixture
from dupre_sandbox_starts import REPORT
from test_dupre_advanced_reset import pair


def finish(side="black"):
    _,p = pair()
    frames = [dict(position=p)]
    turns = {}
    for i,actor in enumerate(("white","black","white","black"),1):
        worker = actor==side
        context = dict(ai_mode=1,ai_sides={s:s==side for s in ("white","black")},seed=83)
        info = dict(pace="maximum",book_enabled=True,player="worker",fallback="",depth=7 if i>2 else 0,
                    elapsed_us=125000,book={"hit":i<=2})
        ai = dict(native_preview=info,performance=dict(budget_usec=7_000_000)) if worker else {}
        result = dict(over=i==4,result="black" if i==4 else "")
        frames.append(dict(index=i,context=context,kind="gameplay",transition="action",
                           action=dict(color=actor),ai=ai,selections=[],position=dict(battle=result)))
        turns[str(i)] = dict(side=actor,source="worker" if worker else "human",prompts=[])
    return frames,dict(turns=turns,edits=[],final=result)


class ColorSwap(unittest.TestCase):
    def setUp(self):
        self.model = read(REPORT)

    def check(self,side):
        return examine(*finish(side),self.model)

    def test_exact_starts_and_color_swap(self):
        old,reset = pair()
        self.assertEqual(fixture(old,self.model),"")
        self.assertEqual(fixture(reset,self.model),"reset")
        self.assertEqual(fixture(dict(reset,random_states={}),self.model),"reset")
        reset["pieces"][0]["current_hp"] += 1
        self.assertEqual(fixture(reset,self.model),"")
        first,second = self.check("white"),self.check("black")
        self.assertEqual((first["advanced"],second["advanced"]),("white","black"))
        self.assertEqual((first["book"],first["searched"],first["total_us"]),(1,[3],250000))
        self.assertTrue(controls(dict(a=first,b=second))["complete_development_pair"])
        for edit in (dict(seed=84),dict(advanced="white"),dict(warnings=["fork_or_study"]),
                     dict(result="unfinished"),dict(searched=[])):
            self.assertFalse(controls(dict(a=first,b=dict(second,**edit)))["complete_development_pair"])

    def test_the_seed_before_gameplay_need_not_match(self):
        frames,record = finish()
        frames[0].update(context={"seed":591})
        self.assertEqual(examine(frames,record,self.model)["warnings"],[])
        frames[1]["context"]["seed"] = 591
        self.assertIn("inconsistent_seed",examine(frames,record,self.model)["warnings"])

    def test_never_select_two_from_a_mixed_set_or_treat_book_only_as_search(self):
        a,b = self.check("white"),self.check("black")
        self.assertFalse(controls(dict(a=a,b=b,c=b))["same_conditions"])
        self.assertFalse(controls({})["completed"])
        short = controls(dict(a=a,b=dict(b,searched=[])))
        self.assertTrue(short["same_conditions"])
        self.assertFalse(short["search_in_each"])

    def test_control_changes_and_answers(self):
        frames,record = finish()
        p = dict(owner="white",controller="dupre_experimental",pace="maximum")
        record["turns"]["4"]["prompts"] = frames[4]["selections"] = [p]
        self.assertIn("response_control",examine(frames,record,self.model)["warnings"])
        p["controller"] = "human"
        self.assertEqual(examine(frames,record,self.model)["warnings"],[])
        frames[4]["context"]["ai_mode"] = 2
        self.assertIn("outside_auto",examine(frames,record,self.model)["warnings"])
        record["edits"].append(2)
        self.assertIn("edited",examine(frames,record,self.model)["warnings"])

    def test_report_settings_failures_and_keep_the_turn(self):
        frames,record = finish()
        info = frames[2]["ai"]["native_preview"]
        record["turns"]["2"]["source"] = "emergency"
        info.update(player="emergency",fallback="deadline",book_enabled=False,
                    pace="balanced",elapsed_us=7_000_001)
        frames[4]["ai"]["performance"]["budget_usec"] = 5_000_000
        row = examine(frames,record,self.model)
        self.assertEqual(row["late"],[2])
        self.assertEqual(row["fallback"],[2])
        self.assertEqual(row["decisions"],2)
        self.assertEqual(row["warnings"],["advice_off","budget","fallback","over_seven","pace"])
