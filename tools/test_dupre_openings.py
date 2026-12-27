"""Check the independent desktop openings build without running a game."""
from copy import deepcopy
from pathlib import Path
import unittest

from check_dupre_book_handoff import ARCHIVE as CLOCK
from check_dupre_opening_limits import LIMITS, compare_controls
from check_dupre_opening_package import FIXTURES
from dupre_lab_package import LAUNCH as OLD, TESTED as LAB
from dupre_opening_package import CACHE, LAUNCH, ROOT, controller
from dupre_repertoire import BOOK
from dupre_supplement import digest, read
from install_dupre_openings import approved
from qualify_dupre_openings import EVIDENCE, compare_runs


class OpeningsDesktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = approved()
        cls.data = [read(p) for p in EVIDENCE]

    def test_launcher(self):
        v = read(ROOT/"verified.json")
        release = self.receipt["release"]
        self.assertEqual([release]*3,[v[k] for k in ("rebuilt","active","release")])
        self.assertIn(str(CACHE/release/"preview.tscn"),LAUNCH.read_text())
        self.assertEqual(digest(LAUNCH),v["launcher"])
        self.assertEqual(digest(Path("tools/install_dupre_openings.py")),v["install"])
        self.assertEqual(read(LAB)["release"],v["lab"])
        self.assertEqual(digest(OLD),v["rollback"])
        self.assertEqual(digest(Path("Play Experimental Dupre.command")),v["original"])
        self.assertNotEqual(v["lab"],release)
        self.assertEqual(["DUPRE OPENINGS READY "+release]*2,[v["headless"],v["window"]])
        self.assertEqual(digest(BOOK),self.receipt["version"]["book"])

    def test_worker(self):
        expected = read(CLOCK)["mark"]["stage"]["buffered"]
        self.assertEqual(self.receipt["version"]["worker"],expected["maximum"]["library"])
        for pace in ("balanced","maximum"):
            self.assertEqual({"opening.gd","base.gd","slime.gd","ticket.gd","guard.gd"},
                             set(controller(expected[pace]["controller"])))
        self.assertEqual(controller(expected["balanced"]["controller"]),controller(expected["maximum"]["controller"]))

    def test_proof_and_choices(self):
        for k,d in zip(("headless","window"),self.data):
            measured = self.receipt["measured"][k]
            self.assertEqual([112,67],[d["decisions"],d["checked"]])
            self.assertEqual(64,measured["normal"]["count"])
            self.assertEqual(20,measured["book"]["count"])
            self.assertLessEqual(measured["normal"]["maximum_us"],7_000_000)
            self.assertEqual(1,d["answers"]["strategies"])
            self.assertEqual(23,d["answers"]["short"]["verified_replies"])
            self.assertEqual(1,d["answers"]["replay"]["grants"]["rook"])
            self.assertEqual("rook",d["batches"]["plans"]["rows"]["grant.0/0"]["choices"][0]["option"])
            self.assertEqual(2,measured["regular"]["count"])
            self.assertEqual({"expire":"emergency","late":"worker","zero":"worker"},measured["forced"])

    def test_menu_and_no_book(self):
        titles = {entry["id"]:entry["name"] for entry in read(BOOK)["families"]}
        for d in self.data[:2]:
            samples = [r for label in ("starts","contrast") for r in d["batches"][label]["rows"].values()]
            self.assertEqual(32,len(samples))
            self.assertEqual(8,sum(not r["book"]["enabled"] for r in samples))
            for r in samples:
                book = r["book"]
                if book["hit"]:
                    self.assertTrue(book["enabled"] and book["matched"])
                    self.assertEqual(0,r["depth"])
                    self.assertIn(book["checked"],(5,6))
                    self.assertEqual(titles[book["family"]],r["status_text"][1].split("\n")[-1])
                else:
                    self.assertGreaterEqual(r["depth"],6)
                    self.assertEqual(0,book["checked"])
                if not book["enabled"]:
                    self.assertFalse(book["family"] or book["proposed"])
            if d["rendered"]: self.assertTrue(all(s["images"] for s in d["batches"].values()))

    def test_reject_misleading_metrics(self):
        release = self.receipt["release"]
        for field,bad in (("depth",5),("commit_us",7_000_001),("move","a2a3"),("player","regular"),
                          ("fallback","deadline"),("pace","quick")):
            a,b,invalid = deepcopy(self.data)
            row = b["batches"]["starts"]["rows"]["start/classic/classic/0"]
            row[field] = bad
            with self.assertRaises(ValueError,msg=field): compare_runs(a,b,invalid,release)
        a,b,invalid = deepcopy(self.data)
        b["batches"]["starts"]["rows"]["start/classic/classic/0"]["book"]["checked"] = 1
        with self.assertRaises(ValueError): compare_runs(a,b,invalid,release)

    def test_reject_disabled_build(self):
        a,b,invalid = deepcopy(self.data)
        self.assertEqual(set(FIXTURES),{r["id"] for r in invalid["outcomes"]})
        self.assertEqual(11,len(FIXTURES))
        invalid["outcomes"][-1]["loaded"] = True
        with self.assertRaises(ValueError): compare_runs(a,b,invalid,self.receipt["release"])

    def test_interrupted_controls(self):
        a,b,_ = self.data
        limits = read(LIMITS)
        expected = {"controls/queued":[7,6],"controls/held":[6,6],"ownership/held":[7,6]}
        self.assertEqual(expected,compare_controls(a,b,limits))
        self.assertEqual(expected,self.receipt["measured"]["manual_depths"])
        self.assertEqual(13,limits["replay"]["lines"])
        for key in ("controls/held","controls/queued","ownership/held"):
            record = limits["window"][key]
            self.assertEqual("clock",record["stop"])
            self.assertIn(record["work_nodes"]-record["nodes"],(0,1))
            self.assertEqual("partial_comparison" if key=="controls/held" else "last_completed",
                             record["selection"])
        for field,value in (("stop","completed"),("depth",5),("elapsed_us",7_000_001),("raw",""),
                            ("complete",["x"]*6),("scores",[42]*6),("move","a2a4")):
            corrupt = deepcopy(limits)
            corrupt["window"]["controls/queued"][field] = value
            with self.assertRaises(ValueError,msg=field): compare_controls(a,b,corrupt)


if __name__=="__main__":
    unittest.main()
