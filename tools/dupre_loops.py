"""Reconstruct a player's prior use of routes from submitted primary decisions only."""
from collections import Counter, deque
from pathlib import Path

from check_dupre_book_play import question
from check_dupre_native import compare
from check_dupre_root_order import inspect
from dupre_grants import extra, name, primary
from dupre_supplement import require, sha

SCRIPT = Path(__file__)
FIELDS = ("piece_id","kind","from","target","path","color")
CAPACITY = 12


def signature(p):
    if not p or p.get("autonomous_entities"): return ""
    public = {k:v for k,v in p.items() if k not in ("global_turn_number","random_states")}
    if any(a["type"]=="quarterly_initiative_king" for a in p["pieces"]):
        public["quarter"] = p["global_turn_number"] % 4
    return sha(public)


def command(played):
    return dict(action={k:played[k] for k in FIELDS})


class Memory:
    def __init__(self):
        self.records = deque(maxlen=CAPACITY)

    def earlier(self,p,proposed=False):
        key = signature(p)
        if proposed or not key: return []
        return [move for tag,move in self.records if tag==key]

    def submit(self,row):
        p,played = row["public"],row["played"]
        compare(p["current_turn"],played["color"])
        self.records.append((signature(p) if row["actual"]=="worker" else "",command(played)))


def hinted(q,previous):
    if not previous: return q
    require("opening" not in q and len(previous)<=CAPACITY and signature(q["position"]),"Conflicting history")
    task = dict(q,id="",tried=previous)
    task["id"] = sha(task)
    return task


def history(turns,target,*,live):
    memory = {s:Memory() for s in ("white","black")}
    for i,t in enumerate(turns):
        store = memory[t["played"]["color"]]
        base = question(t,target)
        previous = store.earlier(t["public"],"opening" in base)
        if live:
            compare(previous,t["details"]["tried"],t["id"])
        yield i,t,base,hinted(base,previous)
        store.submit(t)


def frequency(tried,move):
    return sum(primary(h["action"])==primary(move) for h in tried)


def assess(q,r,lines,*,verify_order=False):
    extra(r)
    d = r["depth"]
    compare(d,len(r["iterations"]))
    require(0<d<=q["depth"] and d<=r["attempted"]<=min(q["depth"],d+1),"Invalid depth")
    require(r["status"] in ("last_completed","partial_comparison","completed"),"Fallback on repeated position")
    if q["work"]>=0: require(r["resolutions"]<=q["work"],"Work overrun")
    if r["stop"]=="work":
        require(q["work"]==r["resolutions"] and r["status"]!="completed","Bad interruption")
    else:
        require(r["stop"] in ("","target") and d==r["attempted"] and r["status"]=="completed","Unexpected stop")
    if r["stop"]=="target":
        require(q["target"] and d in (5,6),"Unexpected pace")
    if not r["stop"] and d<q["depth"]:
        require(r["verification"] in ("retained_win","reply_win","strategy_win","won"),"Unverified early stop")
    actions = None
    for i,it in enumerate(r["iterations"]):
        roots = r["tables"][i]
        moves = inspect(roots,it)
        if actions is None: actions = moves
        require(actions==moves,"Altered legal routes")
        if verify_order and i>=3:
            sequence = [frequency(q["tried"],row["action"]) for row in roots]
            compare(sorted(sequence),sequence)
        p = q["position"]
        lines[sha([p,it["score"],it["line"]])] = p,it,False
    last = r["iterations"][-1]
    if r["status"]=="partial_comparison":
        pair = r["pair"]
        a,b = pair["prior"],pair["alternative"]
        compare([d+1,"exact","exact",None],[pair["depth"],a["bound"],b["bound"],r["value"]])
        compare([last["line"][0],[b["action"]]],[a["action"],r["line"]])
        require(b["value"]>a["value"] and a in r["tables"][d] and b in r["tables"][d],"Unverified comparison")
    else: compare([last["score"],last["line"]],[r["value"],r["line"]])
    return actions


def compare_decisions(q,before,after,lines):
    # A timed cutoff can affect the last attempted depth but never
    # the minimax value of an iteration that both players completed.
    a = assess(q,before,lines)
    b = assess(q,after,lines,verify_order=True)
    compare(before["iterations"][:3],after["iterations"][:3])
    compare(before["tables"][:3],after["tables"][:3])
    require(a==b,"Changed legal actions")
    for x,y in zip(before["iterations"],after["iterations"]): compare(x["score"],y["score"])
    def view(r):
        move = r["line"][0]
        return dict(move=name(move),board=sha([q["position"],move]),value=r["value"],depth=r["depth"],
                    visits=frequency(q["tried"],move),selection=r["status"],verified=r["verification"],
                    work=r["resolutions"],stop=r["stop"] or r["status"],line=sha(r["line"]))
    return dict(prior=view(before),experiment=view(after))


def counts(cases):
    rows = [(v["players"]["prior"],v["players"]["experiment"]) for v in cases]
    changes = [(a,b) for a,b in rows if a["board"]!=b["board"]]
    return dict(n=len(rows),changed=len(changes),new=sum(not b["visits"] for a,b in changes),
                already_tried=sum(bool(a["visits"]) for a,b in rows),
                fewer=sum(a["visits"]>b["visits"] for a,b in rows),
                more=sum(a["visits"]<b["visits"] for a,b in rows),
                deeper=sum(a["depth"]<b["depth"] for a,b in rows),shallower=sum(a["depth"]>b["depth"] for a,b in rows),
                different_horizon=sum(a["depth"]!=b["depth"] for a,b in changes),
                weaker=sum(a["risks"]["safe"]>b["risks"]["safe"] for a,b in changes),
                damage=sum(a["risks"]["hp"]>b["risks"]["hp"] for a,b in changes),
                work=[sum(r[i]["work"] for r in rows) for i in (0,1)],
                depths=[dict(Counter(str(r[i]["depth"]) for r in rows)) for i in (0,1)])
