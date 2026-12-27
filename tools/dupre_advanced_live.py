"""Check live Advanced decisions through their submitted primary, prompts and search."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_advanced import calculate
from check_dupre_book_play import inspect_book,question
from check_dupre_delay_clock import paced
from check_dupre_grant_clock import submitted
from check_dupre_native import compare
from dupre_advanced_budget import settings
from dupre_advanced_replay import advance,opening_lines,proofs
import dupre_advanced_ties as ties
from dupre_loops import Memory,frequency,hinted
from dupre_match_safety import risks
from dupre_supplement import digest,read,require,sha
from run_dupre_deeper_timed import check_clock,committed
from run_dupre_wraith_worker import check_row


def clean(positions):
    return {k:v for k,v in positions.items() if k!="random_states"}


def new_memory():
    return {s:Memory() for s in ("white","black")}


def profile(info,caps):
    name = info["pace"]
    spec = settings()[name]
    compare([spec["depth"],spec["depth"],spec["target"],spec["pace_from"]],
            [caps[name],info["depth_cap"],info["target"],info["pace_from"]])
    return spec


def request(t,caps,memory):
    info,f = t["details"],t["forecast"]
    limits = profile(info,caps)
    q = dict(question(t,limits["target"],limits["depth"]),pace_from=limits["pace_from"])
    if memory is not None:
        store = memory[t["played"]["color"]]
        prior = store.earlier(t["public"],"opening" in q)
        compare(prior,info["tried"])
        store.submit(t)
        q = hinted(q,prior)
    else:
        require("tried" not in info,"Unexpected memory")
    if t["actual"]=="emergency":
        require(t["reason"]=="deadline" and not f,"Unknown emergency")
        return None
    require(t["actual"]=="worker" and not (t["reason"] and t["reason"]!="unverified_fallback"),
            "Unexpected controller")
    if t.get("work")==0: q = dict(q,work=0,id="")
    q["id"] = sha(dict(q,id=""))
    return q


def delivered(p,t,q,r):
    """The game gets the chosen move and a compact description of its proof."""
    s = submitted(t)
    committed(s,p)
    if q is None:
        check_row(s,p,None,"deadline")
        return
    f = s["forecast"]
    compare(t["details"]["depth"],0 if f.get("stop")=="book" else f["depth"])
    if f["stop"]=="clock":
        check_clock(s,q["depth"],r)
        return
    if f["stop"]=="book":
        inspect_book(p,t,q,r)
        return
    compare(f["stop"],r["stop"])
    if f["stop"]=="target":
        require(q.get("pace_from",5)<=f["depth"]<q["depth"],"Pacing outside profile")
        paced(ties.normal(f),q["target"])
        s,r = dict(s,forecast=dict(f,stop="")),dict(r,stop="")
    elif f["verification"]=="tablebase":
        exact = dict(r["tablebase"])
        require(exact.pop("routes") and "routes" not in f["tablebase"],"Invalid exact result")
        r = dict(r,tablebase=exact)
    else:
        omit = {"longest_defense":("force","delay"),"strategy_win":("strategy",),
                "reply_win":("proof",)}.get(f["verification"],())
        for key in omit:
            require(key not in f and r[key],"Invalid proof payload")
        r = {k:v for k,v in r.items() if k not in omit}
    check_row(s,p,r)


def compare_start(p,t,r):
    """The first action may come from the unfinished iteration or an exact lookup."""
    compare(p["current_turn"],t["played"]["color"])
    compare(clean(r["position"]),clean(t["settled"]))
    turn, = r["turns"]
    selected = [{k:v for k,v in a.items() if k!="searched"} for a in turn["answers"]]
    compare(selected,t["played"]["choices"])


def duel_start(p,t,r):
    """Check every answer up to and including the first genuine divergence.

    Past that point the new game may create different prompts. The pure
    command replay checks the full resulting position on the actual choices.
    """
    turn, = r["turns"]
    projected = [{k:v for k,v in a.items() if k!="searched"} for a in turn["answers"]]
    actual = t["played"]["choices"]
    if projected==actual:
        compare_start(p,t,r)
        return None
    for i,(a,b) in enumerate(zip(projected,actual)):
        if a==b: continue
        compare([a["owner"],a["kind"]],[b["owner"],b["kind"]])
        require(a["kind"] in ("raise_dead","split"),"Divergence on a searched choice")
        same = [e for e in t["policies"] if e["kind"]==a["kind"] and e["owner"]==a["owner"]]
        e = same[sum(q["kind"]==a["kind"] and q["owner"]==a["owner"] for q in actual[:i])]
        compare([a["option"],b["option"]],[e[t["engine"]],e["actual"]])
        require((a["owner"]!=p["current_turn"] and e["player"]!=t["engine"]) or
                (a["kind"]=="raise_dead" and e["player"]=="openings"),"Own answer mismatch")
        return dict(index=i,prompt=e)
    raise ValueError("Missing or extra answer before a policy difference")


def audit(godot,build,table,folder,items,*,control=False,arena=False):
    # Each item is (authoritative position, live decision, checked request).
    jobs,lookup = {},{}
    for k,(p,t,q) in items.items():
        if not q: continue
        lookup[k] = q["id"]
        compare(q,jobs.setdefault(q["id"],q))
    cache = folder/"search"
    confirmed = not control and "confirmed" in read(build/"expected.json")["components"]
    cache.mkdir(exist_ok=True)
    answers = dict(zip(jobs,calculate(build/"engine/checks",list(jobs.values()),cache,"work")))
    compare(len(jobs),len(answers))
    starts,live = {},{}
    for k,(p,t,q) in items.items():
        r = answers[lookup[k]] if q else None
        delivered(p,t,q,r)
        if not q or not (r["depth"] or r["verification"]=="tablebase"): continue
        if "tried" in q and not confirmed:
            for rows in r["tables"][6:]:
                freq = [frequency(q["tried"],v["action"]) for v in rows]
                compare(sorted(freq),freq)
        starts[q["id"]] = dict(id=q["id"],position=q["position"],moves=r["line"][:1],cost=50)
        live[k] = p,t,0
    evidence = proofs(godot,folder,table,jobs,answers,control=control)
    differences = {}
    with TemporaryDirectory(dir=folder) as tmp:
        root = Path(tmp)
        (root/"starts").mkdir()
        replay = opening_lines if control else advance
        expected = {row["id"]:row for row in replay(godot,root/"starts",list(starts.values()))}
        for k,(p,t,_) in live.items():
            check = duel_start if arena else compare_start
            change = check(p,t,expected[lookup[k]])
            if change: differences[k] = change
        facts,info = risks(godot,root,live)
    trace = dict(requests=len(jobs),choices=len(live),packets=sha(jobs),results=sha(answers),
                 linking=sha(lookup),starts=sha(expected),claims=evidence,safety=info,
                 proof=Counter(r["verification"] for r in answers.values()),script=digest(Path(__file__)))
    if arena: trace["different_answers"] = differences
    return trace,facts,answers
