"""The Advanced recording review can run without opening any human game."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from dupre_supplement import read,save
from review_dupre_advanced_records import PUBLIC,survey

PROFILES = {"maximum":dict(depth=9,target=1500000,pace_from=7)}
TEST = dict(release="rev",rules="rules",worker="worker",version=dict(profiles=PROFILES))


def example():
    info = dict(study="development",release="rev",rules="rules",build="worker",pace="maximum",
                target=1500000,pace_from=7,depth_cap=9,depth=7,verification="none",stop="target",work=90211,
                book_enabled=True,book={"family":"secret"},checked_plies=0,elapsed_us=4012,player="worker",fallback="")
    p = dict(current_turn="white",random_states=dict.fromkeys(PUBLIC,"875310"))
    return dict(schema="crpg_chess_record",version=2,record_id="example",reports=[dict(flagged_frame=1,note="private")],
                frames=[dict(kind="baseline",position=p,index=0,ai={}),
                        dict(kind="gameplay",position=dict(p,current_turn="black"),index=1,selections=[],
                        action={"color":"white","kind":0,"from":[6,1],"target":[4,1],"path":[[4,1]]},
                        ai=dict(brain_id="dupre_experimental",native_preview=info,color="white"))])


class Records(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.full,self.copy = (root/(k+".crpggame") for k in ("first","second"))
        self.dest = root/"review"

    def test_training_example_matches_the_duel_and_is_excluded_from_human_review(self):
        from check_dupre_advanced_example import SAMPLE,ROOT,instructions
        study = read(SAMPLE)
        matches = read(ROOT/"mirrors-checked.json")
        self.assertEqual(instructions(study,matches),matches["arena"]["versions"]["advanced"])
        with self.assertRaisesRegex(ValueError,"No Advanced decisions"):
            self.review([SAMPLE])
        study["frames"][81]["action"]["piece_id"] = "other"
        with self.assertRaises(ValueError): instructions(study,matches)

    def test_secret_free_then_link_flags(self):
        d = example()
        save(self.copy,d)
        d["reports"] = [dict(flagged_frame=2,note="another secret")]
        d["frames"].append(dict(kind="gameplay",position=d["frames"][0]["position"],index=2,ai={}))
        save(self.full,d)
        self.review([self.copy,self.full])
        self.assertEqual(self.review([self.full,self.copy],True)["decisions"],1)
        game, = read(self.dest/"played.json")["recordings"].values()
        self.assertEqual(game["flags"],[1,2])
        self.assertNotIn("secret",str(game))
        self.assertNotIn("private",str(game))

    def review(self,paths,reveal=False):
        info = survey(paths,TEST,self.dest,reveal=reveal)
        q, = read(self.dest/"blind.json")
        self.assertEqual(set(q),{"id","position","depth","work","ms","witness"})
        self.assertEqual(q["position"],dict(current_turn="white",random_states=PUBLIC))
        self.assertFalse("875310" in str(q))
        self.assertEqual(q["depth"],7)
        self.assertEqual((self.dest/"played.json").exists(),reveal)
        return info

    def test_archived_annotations_excluded(self):
        d = dict(example(),build=dict(platform="Android"),created_utc="2026-12-20T20:00:00Z")
        save(self.full,d)
        self.review([self.full])
        self.review([self.full],True)
        item, = read(self.dest/"played.json")["recordings"].values()
        self.assertEqual(item["flags"],[])

    def test_conflicting_copies_and_versions_are_rejected(self):
        d = example()
        save(self.full,d)
        d["frames"][1]["action"]["target"] = [5,1]
        save(self.copy,d)
        with self.assertRaises(ValueError): self.review([self.full,self.copy])
        d["frames"][1]["ai"]["native_preview"]["release"] = "other"
        save(self.copy,d)
        with self.assertRaises(ValueError): self.review([self.copy])

    def test_position_cannot_change_at_reveal(self):
        d = example()
        save(self.full,d)
        self.review([self.full])
        d["frames"][0]["position"]["current_turn_number"] = 2
        save(self.full,d)
        with self.assertRaises(ValueError): self.review([self.full],True)

    def test_final_move_cannot_change_behind_identical_questions(self):
        d = example()
        save(self.full,d)
        self.review([self.full])
        d["frames"][1]["action"]["target"] = [5,1]
        save(self.full,d)
        with self.assertRaisesRegex(ValueError,"exports changed"):
            self.review([self.full],True)

    def test_unsupported_pair_is_identified_before_pace(self):
        d = example()
        info = d["frames"][1]["ai"]["native_preview"]
        info.update(player="regular",fallback="unsupported king")
        del info["pace"]
        save(self.full,d)
        with self.assertRaisesRegex(ValueError,"regular Dupré"):
            self.review([self.full])

    def test_lookups_are_not_counted_as_search(self):
        d = example()
        info = d["frames"][1]["ai"]["native_preview"]
        info["verification"] = "tablebase"
        save(self.full,d)
        with self.assertRaises(ValueError): self.review([self.full])
        info["depth"] = 0
        save(self.full,d)
        self.review([self.full])
        totals = self.review([self.full],True)
        self.assertEqual((totals["depths"],totals["solved"]),({},1))
