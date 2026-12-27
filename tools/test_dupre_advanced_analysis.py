"""Tests of the offline review. Only an explicit, public question list can reach the engine."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from analyze_dupre_advanced_records import (answer, difference, index, publish, questions,
                                            recorded_move, recorded_source)
from check_dupre_advanced_cutoffs import verify as verify_pair
from dupre_native_coverage import request
from dupre_supplement import read,save,sha
from review_dupre_advanced_records import PUBLIC


class Analysis(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.board = dict(random_states=PUBLIC,current_turn="white")
        self.key = sha(self.board)
        self.job = request(self.key,self.board,depth=7)
        self.first = dict(piece_id="king",kind=0,target=[4,4],path=[[4,4]],**{"from":[4,3]})
        self.blind = dict(line=[self.first],choices=[],move="d4e4",depth=7)
        self.live = dict(case=self.key,action=self.first,side="white",selections=[],move="d4e4",
                         source="worker",book=False,depth=8)

    def test_input_is_unassisted_and_unique(self):
        path = self.root/"blind.json"
        save(path,[self.job])
        self.assertEqual(questions(self.root),{self.key:self.job})
        secret = dict(self.board,random_states=dict(PUBLIC,lunacy="secret"))
        for rows in ([],[self.job,self.job],[dict(self.job,opening={})],[dict(self.job,depth=9)],
                     [dict(self.job,id="other")],[request(sha(secret),secret,depth=7)]):
            save(path,rows)
            with self.assertRaises(ValueError): questions(self.root)

    def test_resumption_and_cache_identity(self):
        with patch("analyze_dupre_advanced_records.subprocess.run") as run:
            run.return_value.stdout = '[{"status":"completed","line":[{}],"clock_us":1}]'
            run.return_value.stderr = ""
            first = answer("exe","a",self.job,self.root)
            self.assertNotIn("clock_us",first)
            self.assertEqual(first,answer("exe","a",self.job,self.root))
            self.assertEqual(run.call_count,1)
            k = next(self.root.glob("*.json"))
            publish(k,read(k))
            with self.assertRaises(ValueError): publish(k,{})
            r = read(k)
            r["answer"]["depth"] = 2
            save(k,r)
            with self.assertRaises(ValueError): answer("exe","a",self.job,self.root)
            answer("exe","b",self.job,self.root)
            self.assertEqual(run.call_count,2)

    def test_compare_route_and_first_prompt_owner(self):
        self.assertEqual(difference(self.live,self.blind),"same")
        changed = dict(self.first,path=[[5,4],[4,4]])
        self.assertEqual(difference(dict(self.live,action=changed),self.blind),"primary")
        for side,label in (("white","own answer"),("black","opponent answer")):
            actual = dict(owner=side,kind="split",option=[3,1],controller="human")
            assumed = dict(owner=side,kind="split",option=[2,1],searched=False)
            self.assertEqual(difference(dict(self.live,selections=[actual]),
                                        dict(self.blind,choices=[assumed])),label)
            with self.assertRaises(ValueError):
                difference(self.live,dict(self.blind,choices=[assumed]))

    def test_repeated_board_retains_both_frames(self):
        save(self.root/"blind.json",[self.job])
        receipt = dict(release="version")
        link = dict(receipt,blind=sha([self.job]))
        save(self.root/"first-pass.json",dict(link,rows={self.key:self.blind}))
        game = dict(turns={"2":self.live,"8":self.live},flags=[8])
        save(self.root/"played.json",dict(link,summary=dict(decisions=2),recordings={"record":game}))
        self.assertEqual(index(self.root,receipt),{"same":2})
        r = read(self.root/"differences.json")["recordings"]["record"]
        self.assertEqual([v["flagged"] for v in r.values()],[False,True])
        with self.assertRaises(ValueError): index(self.root,dict(release="other"))

    def test_replay_requires_the_actual_command_and_position(self):
        piece = dict(id="king",type="classic_king",color="white",coordinate=[4,3])
        p = dict(self.board,battle=dict(over=False,result=""),pieces=[piece])
        action = dict(self.first,piece_type=piece["type"],color="white")
        ai = dict(native_preview=dict(player="worker"),
                  selected={k:v for k,v in action.items() if k not in ("color","piece_id")})
        f = dict(action=action,ai=ai,position=dict(p,current_turn="black"))
        replies = [dict(owner="black",kind="raise_dead",option=[1,2])]
        played = recorded_move(p,f,replies)["played"]
        self.assertEqual(played,dict(self.first,color="white",next="black",winner="",choices=replies))
        for error in (dict(color="black"),dict(piece_type="pawn"),dict(path=[]),dict(piece_id="other")):
            with self.assertRaises(ValueError):
                recorded_move(p,dict(f,action=dict(action,**error)),replies)
        with self.assertRaises(ValueError):
            recorded_move(dict(p,battle=dict(over=True)),f,replies)
        self.assertEqual(recorded_source(f),"worker")
        self.assertEqual(recorded_source(dict(f,ai={})),"unattributed")
        self.assertEqual(recorded_source(dict(f,ai={},context=dict(ai_sides=dict(white=False)))),"human")
        self.assertEqual(recorded_source(dict(f,ai=dict(brain_id="dupre"))),"dupre")

    def test_finishing_a_partial_pair_can_reveal_a_third_move(self):
        second = dict(self.first,target=[4,2],path=[[4,2]])
        third = dict(self.first,target=[3,3],path=[[3,3]])
        exact = [dict(action=a,value=v,bound="exact")
                 for a,v in zip((self.first,second,third),(-40,-30,-10))]
        pair = dict(prior=exact[0],alternative=exact[1],completed_roots=2)
        samples = {"turn":dict(pair=pair)}
        search = dict(depth=7,resolutions=19,value=-10,verification="none",tables=[exact],
                      line=[third],iterations=[dict(line=[third]),{},dict(score=-10)])
        study = verify_pair(samples,search,search)
        self.assertEqual([study[k] for k in ("roots","score","rank","five_at_seven")],[3,-10,3,-10])
        for broken in (dict(pair,completed_roots=1),dict(pair,alternative=dict(exact[1],value=-20))):
            with self.assertRaises(ValueError):
                verify_pair({"turn":dict(pair=broken)},search,search)
        for bad in (exact[:2],exact[:2]+[dict(exact[-1],bound="upper")]):
            with self.assertRaises(ValueError): verify_pair(samples,search,dict(search,tables=[bad]))
