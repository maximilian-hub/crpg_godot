"""Small, paired force-in-three examples. The attack works against a capture of the queen
because her supporting king can finish, except when another defender can take her."""

from build_dupre_engine import ROOT as ENGINE
from check_dupre_minotaur import PROOF
from check_dupre_native import compare
from dupre_engine_cases import group,resource
from dupre_native_controls import unit,position
from dupre_supplement import read,require
from time_dupre_minotaur import NEXT

ROOT = ENGINE/"finish"
JUDGE = ROOT/"judge.gd"
ARCHIVE = ROOT/"checks.json"
PUBLIC = "after_charge"


def controls():
    rows = {}
    for color,enemy in (("white","black"),("black","white")):
        def man(kind,r,c,side=color,**changes):
            return unit(kind,side,r if color=="white" else 7-r,c,has_moved=True,**changes)
        king = man("classic_king",2,5)
        queen = man("queen",4,6)
        rival = man("classic_king",0,7,enemy)

        def put(k,*extra,target=rival,ours=king,**opts):
            pieces = sorted([ours,queen,target,*extra],key=lambda p:p["coordinate"])
            p = position(color,pieces)
            rows[k+"."+color] = dict(p,**opts)

        put("bare")
        put("waiting",man("pawn",2,0,enemy))
        put("knight",man("knight",2,4,enemy))
        put("promote",man("pawn",6,0,enemy))
        put("grant",man("pawn",2,0,enemy),target=man("quarterly_initiative_king",0,7,enemy),
            global_turn_number=4 if color=="white" else 3)
        put("duplicate",man("rook",4,0,enemy,granted_movement_types=["rook"]))
        put("retained",target=dict(rival,stunned=True,stun_timer=2))
        put("mixed",ours=man("minotaur_king",2,5,current_hp=4,max_hp=4))
    return rows


def public(godot,out,boards):
    defense, = [r for r in read(PROOF)["roots"] if not r["immediate"]]
    compare("@h8b8",defense["first"])
    r, = group(godot,out,[dict(id=PUBLIC,position=boards["charge48"],moves=[defense["first"]])],resource(NEXT))
    return r["position"]


def evaluate(proof,oracle):
    """Every defense must be accounted for in core order, with repetitions."""
    compare("reply_win",proof["verification"])
    compare(["completed","",999997.0,3],[proof["status"],proof["stop"],proof["value"],len(proof["line"])])
    compare(proof["line"],proof["iterations"][-1]["line"])
    compare(oracle["first"],proof["line"][0])
    compare("normal",oracle["status"])
    replies = oracle["replies"]
    compare(len(replies),proof["verified_replies"])
    compare(len(replies),len(proof["proof"]))
    require(proof["depth"]>=3 and replies and not proof.get("pair"),"Incomplete search")
    require(any(r["action"]==proof["line"][0] and r["value"]==proof["value"] and
                r["bound"]=="exact" for r in proof["root_rows"]),"Missing exact root")
    require(all(v["root"]!=proof["line"][0] for v in proof["vetoes"]),"Refuted root")
    principal = False
    minimum = 1+len(replies)
    for a,b in zip(proof["proof"],replies):
        compare(b["reply"],a["reply"])
        if a["finish"] is None:
            compare(oracle["actor"],b["result"])
        else:
            compare("normal",b["result"])
            require(a["finish"] in b["wins"],"Unverified finish")
            minimum += 1
        if a["reply"]==proof["line"][1]:
            compare(proof["line"][2],a["finish"])
            principal = True
    cost = proof["resolutions"]-proof["iterations"][-1]["resolutions"]
    require(principal and minimum<=cost<=proof["replay_work"],"Missing or unpaid variation")
    return cost


def queen(p):
    queen, = [u for u in p["pieces"] if u["type"]=="queen"]
    to = [1 if p["current_turn"]=="white" else 6,6]
    return {"piece_id":queen["id"],"from":queen["coordinate"],"target":to,"kind":0,"path":[to]}
