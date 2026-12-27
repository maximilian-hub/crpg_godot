"""Settle native forecasts through Godot, without giving a new decision the previous line."""
from build_dupre_engine import ROOT
from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_supplement import require
from run_dupre_wraith_targets import integers

SCRIPT = ROOT/"planning/advance.gd"


def advance(godot,out,actions,*,legal=False):
    """Each input is a named (public position, nonempty array of native commands) pair."""
    requests = [dict(id=k,position=p,moves=moves,cost=50,legal=legal) for k,(p,moves) in actions.items()]
    answers = integers(group(godot,out,requests,resource(SCRIPT)))
    compare(list(actions),[r["id"] for r in answers])
    for query,row in zip(requests,answers):
        p = query["position"]
        require(len(row["turns"])==len(query["moves"])>0,"Lost primary")
        compare(p["current_turn"],row["turns"][0]["actor"])
        compare(p["random_states"],row["position"]["random_states"])
        compare(row["result"],row["position"]["battle"]["result"])
    return {r["id"]:r for r in answers}
