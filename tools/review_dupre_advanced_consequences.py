"""Follow one tied departure, then let both original players choose at their usual work targets."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import answer
from build_dupre_book import players
from check_dupre_native import compare
from check_dupre_pairs import balance
from dupre_advanced_arena import batch
from dupre_advanced_budget import settings
from dupre_advanced_live import clean
from dupre_advanced_replay import advance, proofs, safety
from dupre_grants import name
from dupre_loops import Memory, hinted
from dupre_native_coverage import request
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from probe_dupre_advanced_reuse import samples
from review_dupre_advanced_exits import ROOT, ARCHIVE, state
from review_dupre_advanced_unfinished import closing_loop, outline
from run_dupre_wraith_targets import integers

PLAN = ROOT/"exit-consequences.json"
BRANCHES = ("control", "departure")


def options(t,arms):
    """Identify the separately certified alternative by its full state and action."""
    base = t["forecast"]["line"][0]
    compare(arms["control"]["move"],name(base))
    proposal = arms["root"]
    if not proposal["change"] or not proposal["left"]:
        return None
    require(proposal["cost"]<=arms["control"]["cost"],"Departure exceeded the control budget")
    candidates = [r["action"] for r in t["forecast"]["root_rows"]
                  if sha([t["public"],r["action"]]) == proposal["check"]]
    require(len(candidates)==1 and candidates[0]!=base,"Unconfirmed departure")
    compare(proposal["move"],name(candidates[0]))
    return dict(control=base,departure=candidates[0])


def previous(turns,side):
    memory = Memory()
    for t in turns:
        if t["played"]["color"]==side:
            compare("advanced",t["engine"])
            memory.submit(t)
    return memory


def question(p,pace,actor,memory):
    if p["current_turn"]==actor:
        spec = settings()[pace]
        q = dict(request("",p,depth=spec["depth"]),target=spec["target"],pace_from=spec["pace_from"])
        q = hinted(q,memory.earlier(p))
    else:
        q = dict(request("",p,depth=7),target=TARGETS[pace])
    return dict(q,id=sha(dict(q,id="")))


def begin(root,series):
    path = root/"reuse-pairs"/("reuse-"+series+".json")
    study = read(path)
    compare(digest(ROOT/path.name),digest(path))
    header,observed = samples(root,series)
    compare([series,header["inputs"],header["excluded"],set(observed)],
            [study["series"],study["inputs"],study["excluded"],set(study["positions"])])
    source = root/("play-"+series)
    groups,skipped,starts = {},dict(header["excluded"]),{}
    for k,c in observed.items():
        sample = study["positions"][k]
        game,start = c["game"],c["later"]
        compare([game,start,sha(c["questions"])],[sample["game"],sample["later"],sample["inputs"]])
        t = c["observations"][1]
        actions = options(t,sample["arms"])
        if not actions:
            skipped[k] = "no_protected_departure"
            continue
        if game not in groups:
            jobs = read(source/game/"in.json")
            _,(item,) = batch(source,game,jobs)
            groups[game] = item["turns"]
        turns = groups[game]
        compare(turns[start-1],t)
        side = t["public"]["current_turn"]
        pace = t["details"]["pace"]
        require(all(r["engine"]==("advanced" if r["played"]["color"]==side else "openings")
                    and r["details"]["pace"]==pace and not r["details"]["book"].get("proposed")
                    and r["actual"]=="worker" for r in turns[start-1:]),"Incompatible continuation")
        starts[k] = dict(p=t["public"],side=side,pace=pace,cycle=set(c["states"]),actions=actions,
                         history=turns[:start-1],original=turns[start-1:],game=game,start=start)
    return starts,dict(inputs=digest(path),series=series,excluded=skipped)


def original(row,t,step):
    """Only the unmodified control has to reproduce the recorded game."""
    compare(clean(t["public"]),clean(row["p"]))
    compare(t["played"]["color"],row["p"]["current_turn"])
    if t["forecast"]["line"][0]!=row["move"] or clean(t["settled"])!=clean(row["next"]):
        require(t["forecast"]["stop"]=="clock","Untimed control differs from the recorded game")
        return step
    return None


def first_cases(rows):
    """Several starting points in one loop are related."""
    first = {}
    for k in sorted(rows,key=lambda key:rows[key]["start"]):
        first.setdefault(rows[k]["game"],k)
    return first


def summary(positions,side,cycle):
    first = positions[0]
    last = positions[-1]
    require(state(first) in cycle and len(positions)>=2,"Missing cycle or decision")
    states = list(map(state,positions))
    reentry = next((i for i in range(1,len(states)) if states[i] in cycle),None)
    changed = next((i for i in range(1,len(states)) if outline(positions[i])!=outline(first)),None)
    sign = 1 if side=="white" else -1
    material = [sign*balance(p)["material"] for p in (first,last)]
    return dict(plies=len(states)-1,first_in_cycle=reentry,end_in_cycle=states[-1] in cycle,
                first_change=changed,closing=closing_loop(states),material=material,
                result=last["battle"]["result"] if last["battle"]["over"] else "unfinished",
                boards=sha(states))


def totals(rows):
    result = {}
    for label in BRANCHES:
        c = Counter()
        for r in rows:
            a = r["branches"][label]
            c.update(cases=1,actions=a["plies"],contact=a["first_in_cycle"] is not None,
                     ended_inside=a["end_in_cycle"],change=a["first_change"] is not None,
                     loop=bool(a["closing"]),gained=a["material"][1]>a["material"][0],
                     lost=a["material"][1]<a["material"][0])
            outcome = a["result"]
            key = outcome if outcome in ("draw","unfinished") else "won" if outcome==r["side"] else "defeated"
            c[key]+=1
        result[label] = c
    return result

def play(godot,exe,hashes,out,starts,limit):
    states = {}
    for k,c in starts.items():
        for label in BRANCHES:
            memory = previous(c["history"],c["side"])
            compare(c["original"][0]["details"]["tried"],memory.earlier(c["p"]))
            states[k,label] = dict(past=[c["p"]],memory=memory,steps=[],same=0,clock=None)
    jobs = {k:{} for k in exe}
    answers = {k:{} for k in exe}
    all_moves = {}
    for step in range(1,limit+1):
        work = {}
        for (key,label),row in states.items():
            c = starts[key]
            p = row["past"][-1]
            if p["battle"]["over"]: continue
            side = p["current_turn"]
            who = "advanced" if side==c["side"] else "openings"
            entry = dict(actor=who)
            if step==1:
                move = c["actions"][label]
            else:
                q = question(p,c["pace"],c["side"],row["memory"])
                idx = q["id"]
                compare(q,jobs[who].setdefault(idx,q))
                if idx not in answers[who]:
                    # The proof checker compares the original driver JSON types.
                    # Convert only the copy used against the recorded game.
                    answers[who][idx] = answer(exe[who],hashes[who],q,out/"cache")
                r = integers(answers[who][idx])
                require(r["stop"] in ("target",""),"Unexpected cutoff")
                move = r["line"][0]
                entry.update(question=idx,depth=r["depth"],score=r["value"],verification=r["verification"],
                             work=r["resolutions"],history=len(q.get("tried",[])))
            if who=="advanced":
                row["memory"].submit(dict(actual="worker",public=p,played=dict(move,color=side)))
            idx = sha([p,move])
            item = dict(id=idx,position=p,moves=[move],cost=50)
            compare(item,all_moves.setdefault(idx,item))
            work[idx] = item
            row["steps"].append(dict(entry,action=name(move),check=idx))
        if not work: break
        with TemporaryDirectory(dir=out) as tmp:
            yielded = {r["id"]:r for r in advance(godot,Path(tmp),list(work.values()))}
        for (key,label),row in states.items():
            if len(row["steps"])!=step: continue
            c = starts[key]
            item = row["steps"][-1]
            idx = item["check"]
            pos = yielded[idx]["position"]
            before = row["past"][-1]
            m = work[idx]["moves"][0]
            if label=="control" and not row["clock"] and len(c["original"])>=step:
                expected = c["original"][step-1]
                row["clock"] = original(dict(move=m,p=before,next=pos),expected,step)
                if not row["clock"]:
                    answers_got = [{k:v for k,v in x.items() if k!="searched"}
                                   for x in yielded[idx]["turns"][0]["answers"]]
                    compare(expected["played"]["choices"],answers_got)
                    row["same"] += 1
            row["past"].append(pos)
        print("decision",step,len(work),"distinct moves",flush=True)
    return states,jobs,answers,all_moves


def review(godot,root,build,book,table,destination,series):
    spec = read(PLAN)
    compare([["games","mirrors","quiet"],16],[spec["panels"],spec["limit"]])
    directory = destination/series
    directory.mkdir(parents=True,exist_ok=True)
    (directory/"cache").mkdir(exist_ok=True)
    starts,report = begin(root,series)
    exe = dict(advanced=build/"engine/checks",openings=players(book)[0]/"checks")
    codes = {k:digest(v) for k,v in exe.items()}
    compare(read(ARCHIVE)["header"]["binary"],codes["advanced"])
    report.update(plan=digest(PLAN),script=digest(Path(__file__)),drivers=codes)
    states,jobs,answers,moves = play(godot,exe,codes,directory,starts,spec["limit"])
    claims = {}
    for who,qs in jobs.items():
        if qs:
            claims[who] = proofs(godot,directory,table,qs,answers[who],control=who=="openings")
    facts,scores,children = safety(godot,directory,moves) if moves else ({},{},{})
    rows = {}
    for k,c in starts.items():
        r = rows[k] = dict(game=c["game"],start=c["start"],side=c["side"],pace=c["pace"],branches={})
        for label in BRANCHES:
            branch = states[k,label]
            positions = branch["past"]
            compare(label=="control",state(positions[1]) in c["cycle"])
            details = branch["steps"]
            for i,line in enumerate(details):
                idx = line["check"]
                compare(positions[i+1],children[idx])
                line.update(safe=bool(facts[idx]["safe"]),hp=facts[idx]["hp"])
            r["branches"][label] = dict(summary(positions,c["side"],c["cycle"]),moves=details)
            if label=="control":
                r.update(reproduced=branch["same"],clock=branch["clock"],available=min(spec["limit"],len(c["original"])))
                if not r["clock"]: compare(r["available"],r["reproduced"])
    first = first_cases(rows)
    report.update(positions=rows,claims=claims,safety=scores,summary=totals(rows.values()),
                  first=first,by_game=totals([rows[k] for k in first.values()]))
    save(destination/("consequences-"+series+".json"),report)
    print(series,report["summary"],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","root","build","book","table","out"):
        parser.add_argument("--"+key,required=True,type=Path)
    parser.add_argument("--series",nargs="+",choices=read(PLAN)["panels"],required=True)
    args = parser.parse_args()
    for panel in args.series:
        review(*(getattr(args,k).resolve() for k in ("godot","root","build","book","table","out")),panel)
