"""Keep development separate from book advice, repeated visits and tactical play."""
import copy
import unittest

from dupre_after_rook import ARCHIVE,inspect,same
import dupre_declined_rook as declined
from dupre_advanced_package import configure
from dupre_advanced_scene import cases,DEVELOPMENT
from dupre_supplement import read,sha
from qualify_dupre_advanced import opening_choices
from play_dupre_declined_rook import declines


def example():
    def piece(target,kind,coord):
        return dict(id=target,type=kind,coordinate=coord,color="white",has_moved=False,
                    granted_movement_types=[])
    rook = piece("r","rook",[7,0])
    knight = piece("n","knight",[7,1])
    fillers = [piece(str(i),"pawn",list(divmod(i,8))) for i in range(22)]
    p = dict(global_turn_number=5,pieces=[rook,knight]+fillers,current_turn="white")
    def action(u,to):
        return dict(piece_id=u["id"],kind=0,target=to,path=[to],**{"from":u["coordinate"]})
    a = action(rook,[6,0])
    b = action(knight,[5,2])
    rows = [dict(action=a,value=50,bound="exact"),dict(action=b,value=50,bound="upper")]
    x = dict(line=[a],root_rows=rows,depth=6,attempted=6,stop="target",status="completed",
             value=50,verification="none",resolutions=200,estimated_work=920,tables=[rows]*6,
             iterations=[dict(line=[a],score=50,resolutions=25*(i+1)) for i in range(6)])
    y = dict(copy.deepcopy(x),line=[b],resolutions=295,
             variation=dict(work=95,limited=False,changed=True,probes=1))
    return dict(position=p),x,y


class Development(unittest.TestCase):
    def test_only_one_development_method(self):
        base = ("book","both","retained","classic","rescue","split")
        suffix = ("memory","defense","paced","confirmed","development")
        def candidate(options):
            stamp = dict(components=dict.fromkeys(options,{}),source=sha({}),files={})
            return configure(stamp,"test",dict(maximum=9,balanced=9))
        self.assertEqual(candidate(base+suffix)["components"],list(base+suffix))
        self.assertEqual(candidate(base+suffix+("declined",))["components"],list(base+suffix)+["declined"])
        for extras in (("leader",)+suffix,("bishop",)+suffix,suffix[:-2]+("development",),suffix[:-1]+("declined",)):
            with self.subTest(extras=extras),self.assertRaises(ValueError):
                candidate(base+extras)

    def test_fresh_review_must_agree_with_candidate(self):
        r = read(ARCHIVE)
        self.assertEqual(opening_choices(r)["changes"],len(r["changes"]))
        k = next(iter(r["changes"]))
        for path,field,value in (
                (["exact",k],"alternatives",1),
                (["changes",k,"players","after","risks"],"hp",-1),
                (["changes",k,"players","prior"],"score",None),
                (["interruptions"],"cuts",0),
                (["opposition","summary"],"n",0),
                (["after"],"depths",{})):
            changed = copy.deepcopy(r)
            item = changed
            for key in path: item = item[key]
            item[field] = value
            with self.subTest(path=path,field=field),self.assertRaises(ValueError):
                opening_choices(changed)

    def test_checked_proposal_cannot_match_either_move(self):
        r = read(declined.COMBINED)
        self.assertEqual(opening_choices(r,declined)["changes"],5)
        k = next(iter(r["changes"]))
        for field in ("original","selected"):
            copy_of = copy.deepcopy(r)
            changed = copy_of["changes"][k]
            target = r["exact"][k][field]
            def coord(square):
                return [8-int(square[1]),ord(square[0])-ord("a")]
            changed["proposal"].update({"from":coord(target[:2]),"target":coord(target[2:]),
                                        "path":[coord(target[2:])]})
            with self.subTest(move=target),self.assertRaises(ValueError):
                opening_choices(copy_of,declined)

    def test_completed_lead(self):
        q,x,y = example()
        same(q,x,y)
        with self.assertRaises(ValueError): same(q,x,dict(y,estimated_work=925))
        with self.assertRaises(ValueError): same(q,x,dict(y,stop="work"))
        y["root_rows"][1]["value"] -= 1
        with self.assertRaises(ValueError): inspect(q,y)

    def test_eligibility(self):
        q,x,y = example()
        for advice in ("tried","opening","exact"):
            with self.subTest(advice=advice),self.assertRaises(ValueError):
                inspect(dict(q,**{advice:True}),y)
        for field,value in (("global_turn_number",9),("autonomous_entities",[{}])):
            with self.assertRaises(ValueError):
                inspect(dict(position=dict(q["position"],**{field:value})),y)
        for field,value in (("has_moved",True),("granted_movement_types",["rook"]),("type","queen")):
            q,x,y = example()
            q["position"]["pieces"][1][field] = value
            with self.assertRaises(ValueError): inspect(q,y)

    def test_declined_advice(self):
        q,x,y = example()
        a = x["line"][0]
        b = y["line"][0]
        c = dict(a,target=[5,0],path=[[5,0]])
        advised = dict(q,opening=dict(action=c))
        declined.same(advised,x,y)
        for wrong in (q,dict(advised,tried=[c]),dict(q,opening=dict(action=a)),dict(q,opening=dict(action=b))):
            with self.subTest(wrong=wrong.get("opening")),self.assertRaises(ValueError):
                declined.inspect(wrong,y)

    def test_decline_in_game(self):
        q,x,y = example()
        a = x["line"][0]
        b = y["line"][0]
        c = dict(a,target=[5,0],path=[[5,0]])
        def playback(**changes):
            book = dict(dict(proposed=c,hit=False,matched=False,reason="search_preferred_other"),**changes)
            t = dict(forecast=y,details=dict(book=book),played=b)
            return declines({"sample":dict(turns=[t])})
        self.assertEqual(playback()["sample/1"],dict(original="a1a2",selected="b1c3",proposal="a1a3"))
        for wrong in (dict(hit=True),dict(matched=True),dict(proposed=a),dict(proposed=b),dict(reason="other")):
            with self.subTest(wrong=wrong),self.assertRaises(ValueError):
                playback(**wrong)

    def test_interruption_is_ordinary(self):
        q,x,y = example()
        y.update(status="last_completed",stop="work",line=x["line"])
        y["variation"]["changed"] = False
        same(q,x,y)
        y["variation"]["limited"] = True
        with self.assertRaises(ValueError): same(q,x,y)

    def test_sandbox_probes_use_no_opening_advice(self):
        plain,_ = cases({},"tactics")
        proposed,settings = cases({},"tactics",True)
        self.assertEqual(set(DEVELOPMENT),set(proposed)-set(plain))
        for k in DEVELOPMENT:
            self.assertEqual(set(settings["skip"][k]),{"white","black"})
            self.assertEqual(set(settings["balanced"][k]),{"white","black"})
