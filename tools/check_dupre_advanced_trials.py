"""Verify decisions from the desktop comparison with unmodified standalone engines."""
from collections import Counter, defaultdict
from pathlib import Path

from build_dupre_book import players
from check_dupre_book_play import question
from check_dupre_native import compare
import dupre_advanced_live as live
import dupre_advanced_replay as replay
import dupre_advanced_scores as scores
from dupre_advanced_arena import VERSIONS
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from time_dupre_advanced import DUELS, sealed, options


def inputs(job,turns,caps,enabled):
    memory = live.new_memory() if enabled else None
    seen = set()
    p = job["position"]
    for t in turns:
        who,side = t["engine"],p["current_turn"]
        if side not in seen:
            seen.add(side)
            compare(["not_started","",0],[t["before"][k] for k in ("exit_reason","family","book_moves_played")])
        if who=="advanced":
            q = live.request(t,caps,memory)
        else:
            info = t["details"]
            target = TARGETS[info["pace"]]
            compare([7,target,False,False],[info["depth_cap"],info["target"],"tried" in info,"pace_from" in info])
            q = question(t,target)
            if t["actual"]=="emergency":
                compare(["deadline",{}],[t["reason"],t["forecast"]])
                q = None
        if q is not None:
            compare(q["id"],sha(dict(q,id="")))
            compare(t["public"],q["position"])
            if "opening" in q: require(job["book"][side] and "tried" not in q,"Conflicting hints")
        yield p,t,q
        p = t["settled"]


def review(godot,book,table,build,package,direct,out,series,played):
    out.mkdir(exist_ok=True)
    engine,_,version = players(book)
    compare(book/"engine",engine)
    setup = read(played/"arena.json")
    cfg = setup["profile"]
    pending = {e:{} for e in VERSIONS}
    matches,results,appeal,checks = {},{},{},[]
    children = {}
    episodes = defaultdict(dict)
    def flush(e):
        items = pending[e]
        if not items: return
        control = e=="openings"
        print("Checking",e,len(items),flush=True)
        stamp,risks,_ = live.audit(godot,book if control else build,table,out,items,control=control,arena=True)
        for k,(p,t,q) in items.items():
            if k in risks:
                r = risks[k]
                compare(t["settled"]["battle"]["result"],r["winner"])
                results[k].update(safe=r["safe"],material=r["material"],hp=r["hp"],retained=r["retained"],
                                  winner=r["winner"])
                if series in ("clock","opening","middles"):
                    h = results[k]["board"] = sha(t["settled"])
                    compare(t["settled"],children.setdefault(h,t["settled"]))
            else:
                require(t["reason"]!="","Unexamined ordinary turn")
                results[k].update(safe=False,material=None,hp=None,retained=None)
            if not results[k]["safe"] or results[k]["missed"] or not results[k]["timely"]:
                appeal[k] = dict(board=sha(p),action=t["played"],reason=t["reason"],proof=results[k]["proof"],
                                 result=risks.get(k,{}),clock=t["commit_us"])
        checks.append(dict(player=e,observed=sha(list(items)),**stamp))
        items.clear()

    def observe(tag,jobs,records):
        first = True
        for job,record in zip(jobs,records):
            turns = record["turns"]
            if series in (*DUELS,"returns"): matches[tag] = scores.game(job,turns)
            if series=="mirrors":
                matches[tag].update(seed=job["context"]["seed"],start_hash=sha(job["position"]),
                                    advice=job["book"],moves=[sha(t["played"]) for t in turns])
            if series=="roster": matches[tag] = scores.early_game(job,turns)
            if series=="plans": episodes[tag.rsplit("-",1)[0]][job["id"]] = turns
            for p,t,q in inputs(job,turns,cfg["caps"],bool(cfg["memory"])):
                ident = tag+"/"+t["id"]
                require(ident not in results,"Duplicate turn "+ident)
                who = t["engine"]
                results[ident] = scores.move(job,t,first)
                first = False
                pending[who][ident] = p,t,q
                # Bound replay memory. Keep the three timed rounds together
                # so identical questions can share a verified search.
                if series in (*DUELS,"plans","returns","roster") and len(pending[who])>=180:
                    flush(who)
    header,seal = sealed(godot,book,table,build,package,direct,played,series,observer=observe)
    compare(header,setup)
    for e in pending: flush(e)
    if series=="plans": study = scores.plans(godot,out,episodes)
    elif series in ("clock","middles"): study = scores.timings(results,middle=series=="middles")
    elif series=="opening": study = scores.openings(results)
    elif series=="roster": study = scores.roster(results,matches)
    elif series=="games": study = scores.games(results,matches)
    elif series=="mirrors": study = scores.mirrors(results,matches)
    elif series=="returns": study = scores.returns(results,matches)
    else: study = scores.clock(list(results.values()))
    cases = len(results)
    compare(cases,sum(sum(v["lengths"]) for v in seal["marks"].values()))
    counts = Counter(t["kind"] for r in results.values() for t in r["choices"])
    overview = dict(positions=cases,alarms=len(appeal),commands=cases+sum(counts.values()),choices=counts,
                    differences=sum(len(t["different_answers"]) for t in checks),
                    lines=sum(t["claims"]["lines"]["n"] for t in checks),
                    replayed=sum(t["claims"]["lines"]["commands"] for t in checks),
                    peak_rss=max(v["rss"] for v in seal["marks"].values()))
    save(out/"rows.json",results)
    # Keep the large raw games in the experiment directory. Preserve all
    # exceptional rows, checked outcomes and comparable aggregates here.
    summary = dict(overview=overview,script=digest(Path(__file__)),scores=digest(Path(scores.__file__)),
                   variations=scores.variations(results.values()),
                   replay=digest(Path(replay.__file__)),series=series,inputs=sha(seal),arena=setup,
                   checks=checks,challenges=appeal,verified=sha(results),results=study,
                   baseline=version["source"])
    gaps = {k:v["gap_us"] for k,v in seal["marks"].items()}
    summary["wall"] = dict(limit_us=15_000_000,intervals=gaps,
                           flagged=[k for k,v in gaps.items() if abs(v)>15_000_000])
    if series in ("clock","opening","middles","smoke","pinned"):
        summary["rows"] = results
    if series in ("clock","opening","middles"):
        save(out/"positions.json",children)
        summary["positions"] = sha(children)
    save(out/(series+"-checked.json"),summary)
    print(series,overview,flush=True)
    return summary


if __name__=="__main__":
    review(*options(__doc__,review=True))
