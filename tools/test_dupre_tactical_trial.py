"""A proposed early finish must agree with the exact prompt and actual ticket."""
from copy import deepcopy
import unittest

from review_dupre_advanced_records import PUBLIC
import time_dupre_tactical_trial as trial
from test_dupre_guided_grants import grant


def input_and_receipt():
    move = grant()
    b = dict(random_states=dict(PUBLIC),current_turn="black",battle={"over":False})
    q = dict(position=b,pace="maximum")
    choice = dict(kind="movement_type_grant",owner="black",option="knight")
    profile = dict(value=999997,confirmed=True,line=[move,{},{}],work=413,depth=7)
    certificate = dict(ordinary=profile,tokens=[1,2,-1,2],audit=4,search=48,latest=3,depth=3,granted=1,
                       promoted=0,placed=0)
    f = dict(status="completed",depth=0,stop="extended_win",verification="extended_win",value=999997,
             iterations=[],line=[move],resolutions=465,extension_win=certificate)
    row = dict(public=b,engine="advanced",details=dict(book_enabled=False),calls=1,actual="worker",
               commit_us=234,answers_us=[265],reason="",played=dict(choices=[choice],winner=""),
               selected=move,forecast=f)
    return q,row


class Observations(unittest.TestCase):
    def test_confirmed_choice(self):
        q,t = input_and_receipt()
        row,proof = trial.validate(q,t)
        self.assertEqual(row["source"],"confirmed")
        self.assertFalse(row["changed"])
        self.assertEqual(row["settled"],265)
        self.assertEqual(row["normal"],7)
        self.assertEqual(proof["depth"],3)

    def test_changed_answer_cannot_claim_confirmation(self):
        q,t = input_and_receipt()
        for key,value in (("line",[grant("bishop"),{},{}]),("value",999995),("work",1)):
            altered = deepcopy(t)
            altered["forecast"]["extension_win"]["ordinary"][key] = value
            with self.assertRaises(ValueError):
                trial.validate(q,altered)
        for key,value in (("tokens",[1,1,-1,2]),("search",63489),("audit",63489)):
            altered = deepcopy(t)
            altered["forecast"]["extension_win"][key] = value
            with self.assertRaises(ValueError):
                trial.validate(q,altered)
        t["played"]["choices"][0]["option"] = "bishop"
        with self.assertRaises(ValueError):
            trial.validate(q,t)

    def test_declines_are_recorded(self):
        q,t = input_and_receipt()
        t.update(commit_us=7010000,actual="emergency",forecast=dict(verification="none"))
        decision,proof = trial.validate(q,t)
        self.assertIsNone(proof)
        grade = trial.totals({"game":dict(first="x",group="forecast")},{"game/maximum":decision})
        self.assertEqual([1,1,1],[grade["forecast/maximum"][k] for k in ("ordinary","late","fallback")])

    def test_empty_input_leaks_no_score_or_identifier_of_the_answer(self):
        q,_ = input_and_receipt()
        cases = {"one":dict(position=q["position"],first="secret")}
        jobs = trial.schedule(cases)
        self.assertEqual(["balanced","maximum"],[x["pace"] for x in jobs])
        self.assertNotIn("secret",str(jobs))
        for x in jobs:
            self.assertEqual(x["ms"],7000)
            self.assertFalse(any(x["book"].values()))


if __name__=="__main__": unittest.main()
