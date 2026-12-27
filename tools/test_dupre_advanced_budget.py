"""Settings, interruption ceilings and symptoms of an inconsistent package."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_dupre_advanced_package import FIXTURES, mutate, openings
from check_dupre_native import compare
from dupre_advanced_budget import CANNON, defenses, settings
from dupre_advanced_live import profile, request
from dupre_advanced_package import configure, responses, stage
from dupre_supplement import sha

CAPS = dict(maximum=9,balanced=9)


def inputs():
    selected = ("book","both","retained","classic","rescue","split","defense","paced")
    return dict(components=dict.fromkeys(selected,{}),source=sha({}),files={})


class Profiles(unittest.TestCase):
    def test_unchanged_defenses(self):
        rescue = defenses()
        self.assertEqual(len(rescue),4)
        self.assertIn(CANNON,{q["id"] for q in rescue})
        self.assertTrue(all((q["depth"],q["work"])==(9,6000000) for q in rescue))

    def test_independent_settings(self):
        for mode,floor in (("maximum",7),("balanced",5)):
            actual = dict(pace=mode,depth_cap=9,target=1500000,pace_from=floor)
            self.assertEqual(profile(actual,CAPS),settings()[mode])
            with self.assertRaises(ValueError): profile(dict(actual,pace_from=6),CAPS)
            with self.assertRaises(ValueError): profile(dict(actual,depth_cap=7),CAPS)
            with self.assertRaises(ValueError): profile(dict(actual,target=0),CAPS)
            with self.assertRaises(ValueError): profile(dict(actual,pace_from=True),CAPS)

    def test_hard_limit_reproduced(self):
        board = defenses()[0]["position"]
        requests = []
        for mode,fields in settings().items():
            details = dict(pace=mode,depth_cap=fields["depth"],pace_from=fields["pace_from"],
                           target=fields["target"],book={})
            row = dict(actual="worker",reason="",details=details,public=board,
                       forecast=dict(stop="clock",resolutions=5145))
            q = request(row,CAPS,None)
            self.assertEqual(q["id"],sha(dict(q,id="")))
            self.assertEqual(q["work"],5145)
            self.assertEqual(q["pace_from"],fields["pace_from"])
            requests.append(q)
        self.assertNotEqual(requests[0]["id"],requests[1]["id"])

    def test_rejected_settings(self):
        for wrong in (dict(maximum=20,balanced=9),dict(maximum=9,balanced=7),dict(maximum=9,balanced=True)):
            with self.assertRaises(ValueError): configure(inputs(),"worker",wrong)

    def test_generated_payload(self):
        meta = configure(inputs(),"worker",CAPS)
        with TemporaryDirectory() as tmp:
            for name,memory in (("plain",""),("memory","test")):
                folder = Path(tmp)/name
                stage(folder,dict(meta,memory=memory))
                code = (folder/"ordered/ticket.gd").read_text()
                self.assertIn('const MAXIMUM_FROM := 7',code)
                self.assertIn('const BALANCED_FROM := 5',code)
                self.assertIn('"target":%d,"pace_from":%d',code)
                self.assertEqual(2,code.count("BALANCED_FROM if balanced else MAXIMUM_FROM"))
                self.assertNotIn("BALANCED_WORK",code)
                self.assertIn("const HANDOFF_US := 300000",code)
                self.assertIn("clampi(brain.think_budget_msec,0,7000)",code)
                self.assertEqual(bool(memory),'"tried"' in code)

    def test_every_damaged_fixture_changes_an_input(self):
        initial = dict(tested=configure(inputs(),"worker",CAPS),inputs=responses())
        for key in FIXTURES.keys()-openings.FIXTURES.keys():
            other = copy.deepcopy(initial)
            mutate(other,key)
            with self.assertRaises(ValueError): compare(initial,other)


if __name__=="__main__":
    unittest.main()
