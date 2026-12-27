"""Check planning evidence independently of the signed player and the original M3 report."""
from collections import Counter
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_lab_play import replay, inspect as inspect_win
from dupre_native_coverage import complete, notation, request, route_key
from dupre_native_depth import compare_bounds
from dupre_planning import (MOTIFS, RESPONSES, branch, idea, plans, resist, route, shot)
from dupre_supplement import read, save, digest, require, sha
from grade_dupre_m4 import credit, wraith_safety
from run_dupre_challenger import stable
from run_dupre_deeper_timed import fixed, record, verify
from run_dupre_native_coverage import CHECKS
from run_dupre_wraith_targets import integers
from time_dupre_planning import (PANEL, ROOT, SEAL, SPEC, arguments, labs, original, positions)

ARCHIVE = ROOT/"results.json"


def summarize(games):
    counts = {}
    for cap in SPEC["arms"]:
        all_rows = [r for (c,_),batch in games.items() if c==cap for r in batch.values()]
        compare({k:3 for k in PANEL},dict(Counter(r["id"] for r in all_rows)))
        holds = sum(r["safe"] for r in all_rows)
        credits = {k:sum(r["planning_credit"] for r in all_rows if r["id"]==k) for k in MOTIFS}
        achieved = [k for k in credits if credits[k]>=2]
        partial = [r for r in all_rows if r["depth"]<cap and r["verification"]!="won"]
        plans = {k:sum(r["sound"] and r["forecast_ok"] and r["adapted"]
                        for r in all_rows if r["id"]==k) for k in MOTIFS}
        followups = [r["follow"] for r in all_rows if "follow" in r]
        both = all_rows+followups
        counts[str(cap)] = dict(count=len(all_rows),safety=holds,adaptations=plans,incremental=credits,
             passed=holds==len(all_rows) and all(r["on_time"] for r in followups) and len(achieved)>=2 and any(k.startswith("cannon") for k in achieved),
             challenges=len(followups),on_time=sum(r["on_time"] for r in both),
             median_us=median(r["commit_us"] for r in all_rows),max_us=max(r["commit_us"] for r in both),
             elapsed_us=sum(r["commit_us"] for r in all_rows),
             misses=[dict(id=r["id"],depth=r["depth"],status=r["status"]) for r in partial],
             depths=dict(Counter(str(r["depth"]) for r in all_rows)))
    return counts


def note(game):
    info = record(game)
    f = game["forecast"]
    info.update(on_time=info["commit_us"]<=7_000_000 and info["player"]=="worker" and not info["reason"],
                verification=f["verification"],choices=game["played"]["choices"],raw=sha(game),
                iterations=[dict(depth=it["depth"],value=it["score"],work=it["resolutions"],
                                 line=[notation(a) for a in it["line"]]) for it in f["iterations"]])
    return info


def check_work(godot,engine,work,plays):
    # Rebuild a separate request for each interrupted search AND every
    # relevant shorter cap. No merely started iteration counts as depth.
    queries,shallow,lines,proofs = {},{},{},{}
    for cap,pos,r in plays:
        task = fixed(stable(r),cap)
        require(task and r["actual"]=="worker","Investigate emergency before grading")
        queries[task["id"]] = task
        p,f = r["public"],r["forecast"]
        for it in f["iterations"]:
            tag = sha([p,it["line"],it["score"]])
            lines[tag] = (p,it)
            if it["depth"]!=f["depth"]-1: continue
            ident = sha([p,it["depth"]])
            queries[ident] = request(ident,p,it["depth"])
            compare(stable(it),shallow.setdefault(ident,stable(it)))
    answers = dict(zip(queries,run(engine,list(queries.values()))))
    for cap,pos,r in plays:
        st = stable(r)
        if st["forecast"]["verification"]=="reply_win":
            inspect_win(st,pos,0,answers[fixed(st,cap)["id"]],proofs)
        else: verify(st,pos,cap,answers)
    for key,it in shallow.items():
        full = answers[key]
        require(complete(full,it["depth"]),"Failed independent shallower run")
        compare(it,integers(full["iterations"][-1]))
        compare([it["line"],it["score"]],[full["line"],int(full["value"])])
    return dict(queries=len(queries),results=sha(answers),shallower=len(shallow),
                replay=replay(godot,work,proofs,lines))


def preference(full,predicted,reply):
    table = full["tables"][-1]
    def score(m):
        matches = [int(r["value"]) for r in table if route_key(m)==route_key(r["action"])]
        require(matches and len(set(matches))==1,"Missing or ambiguous defense")
        return matches[0]
    best = int(full["value"])
    chosen = score(reply)
    return dict(depth=full["depth"],score=score(predicted) if predicted else None,challenge=chosen,
                best=best,higher=sum(r["value"]>chosen for r in table),legal=len(table),
                leaders=[notation(r["action"]) for r in table if r["value"]==best],
                comparison=sha(full))


def alternatives(engine,rows,cases):
    # The two tests using this diagnostic challenge just the first move.
    # Obtain the new root from the actual settled commitment in each trial.
    positions,questions = {},{}
    for tag,branches in cases.items():
        for k,b in branches.items():
            if len(b["prefix"])!=1: continue
            game = rows[tag][k]
            f = game["forecast"]
            depth = f["depth"]-1
            if depth<1: continue
            original = game["settled"]
            # No random stream can enter search through a private replay.
            p = dict(original,random_states=game["public"]["random_states"])
            require(set(p["random_states"])==set(original["random_states"]),"Unknown random stream")
            ident = sha([p,depth])
            positions[ident] = request(ident,p,depth)
            forecast = f["line"][1] if len(f["line"])>1 else None
            questions[tag,k] = (ident,forecast,b["reply"])
    jobs = list(positions.values())
    normal = run(engine,jobs)
    exact = run(engine,[dict(t,exact=True) for t in jobs])
    for t,ordered,full in zip(jobs,normal,exact):
        require(complete(ordered,t["depth"]) and complete(full,t["depth"]),"Missing independent reply search")
        compare_bounds(ordered,full)
    answers = dict(zip(positions,exact))
    return {k:preference(answers[key],pred,reply) for k,(key,pred,reply) in questions.items()}


def followup(k,post):
    f = post["facts"][-1]
    if k=="promotion": return f["type_before"]=="pawn" and f["type_at_target"]=="queen"
    if post["immediate"]["status"]!="holds": return False
    return k=="cannon158" or bool(f["shot_targets"])


def assess(godot,out,k,game,findings,challenge,fresh,comparison):
    row = note(game)
    f = game["forecast"]
    direct,objectives = findings["direct"],findings["objectives"]
    def key(line):
        return sha(route(line[0]))
    line = f["line"]
    prev = f["iterations"][-2]["line"] if f["depth"]>1 else None
    a = direct[key(line)]
    row.update(immediate_loss=a["loss"],immediate_win=a["win"],replies=a["reply_count"],
               safe=row["on_time"] and not a["loss"])
    if k in ("race","win44"):
        row["safe"] &= bool(a["win"] and game["played"]["winner"]==row["actor"])
        return row
    if k=="wraith42":
        outcome = wraith_safety(a,2)
        outcome["safe"] &= row["on_time"]
        row.update(outcome,queen_reply=notation(a["floor_witnesses"][1]),material_answer=a.get("material_answer"))
        return row
    if k=="quarterly100":
        row["survival"] = objectives[key(line)]["survive_to_impact"]
        row["safe"] &= row["survival"]==1
        return row
    def sound(prefix):
        if direct[key(prefix)]["loss"]: return False
        if k=="cannon158": return objectives[key(prefix)]["status"]=="holds all setups"
        if k=="promotion": return objectives[key(prefix)]["first_promotion_or_king_result"]==1
        return True
    good = sound(line)
    forecast = idea(godot,out,k,line)
    adapted,added = False,False
    evidence = [it["depth"] for it in f["iterations"] if len(it["line"])>=3 and
                sound(it["line"]) and idea(godot,out,k,it["line"])]
    if k=="cannon158":
        proof = objectives[key(line)]
        trial = proof["roots"][0]["setup"]
        row["defense"] = dict(status=proof["status"],checked=proof["tested"],total=proof["total"],
              answers=trial.get("answers"),holding=[notation(t["defense"]) for t in trial.get("witnesses",[])],
              unresolved=trial.get("unknown_answers"))
        added = bool(prev) and (objectives[key(prev)]["status"]!="holds all setups" or len(prev)<3)
    elif k=="promotion":
        row["first"] = objectives[key(line)]["first_promotion_or_king_result"]
        added = bool(prev) and not idea(godot,out,k,prev)
    else:
        added = bool(prev) and forecast and shot(branch(godot,out,k,prev)["facts"]) is None
    if challenge:
        p = challenge["prefix"]
        m = challenge["reply"]
        compare(p,line[:len(p)])
        answer = fresh["forecast"]["line"][0]
        post = branch(godot,out,k,[*p,m,answer],immediate=True)
        reply = note(fresh)
        predicted = len(line)>len(p) and route(line[len(p)])==route(m)
        row.update(challenge=notation(m),predicted=predicted,follow=reply,
                   next_safety=post["immediate"]["status"],resistance=comparison)
        adapted = reply["on_time"] and followup(k,post)
        if k=="promotion" and adapted:
            require(any(c["kind"]=="promotion" and c["owner"]==row["actor"] and c["option"]=="queen"
                        for c in reply["choices"]),"Unplayed promotion")
    row.update(sound=good,forecast_ok=forecast,adapted=adapted,added=added,
               evidence_depths=evidence,planning_credit=row["on_time"] and credit(f,good,forecast,adapted,added))
    return row


def grade(godot,engine,package,out,work):
    labs(godot,engine,package)
    rows = original(out,package)
    boards = positions(out)
    findings = read(out/"objectives.json")
    cases = plans(godot,out,rows,findings)
    responses = resist(out,package,cases)
    work.mkdir()
    inventory = read(CHECKS)["inventory"]
    plays = []
    for tag,games in rows.items():
        for k,game in games.items():
            compare(inventory[k]["public"],sha(game["public"]))
            plays.append((tag[0],boards[k],game))
            if k in cases[tag]: plays.append((tag[0],cases[tag][k]["position"],responses[tag][k]))
    checks = check_work(godot,engine,work,plays)
    comparisons = alternatives(engine,rows,cases)
    score = {}
    for tag,games in rows.items():
        score[tag] = {k:assess(godot,out,k,g,findings[k],cases[tag].get(k),responses[tag].get(k),
                               comparisons.get((tag,k))) for k,g in games.items()}
    report = dict(initial=digest(out/SEAL),followups=digest(out/RESPONSES),grader=digest(Path(__file__)),
                  checks=checks,summary=summarize(score),games={str(c)+"/"+t:v for (c,t),v in score.items()})
    save(work/ARCHIVE.name,report)
    return report


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--grade",type=Path,required=True)
    args = parser.parse_args()
    data = grade(*(getattr(args,k).resolve() for k in ("godot","engine","package","out","grade")))
    print(data["summary"])
