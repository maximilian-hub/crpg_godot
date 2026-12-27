"""Check submissions against public states, including combined reaction and proof paths."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import check_dupre_delay as loss
import check_dupre_ending_trial as solved
from check_dupre_endings import decisions,ORACLE
from check_dupre_extended_depth import strategy,validate
from check_dupre_native import compare
import check_dupre_planned as planned
from check_dupre_root_order import inspect
from dupre_advanced import ROOT
import dupre_advanced_ties as ties
from dupre_combined import attest
from dupre_engine_cases import group,resource
from dupre_grants import LINES,advance as opening_lines,check_prompt
from dupre_lab_play import replay as reply_certificates
from dupre_match_safety import risks
from dupre_proofs import verified
from dupre_raise_observer import substitute
from dupre_strategy import LABEL as WIN
from dupre_supplement import digest,read,require,sha
from run_dupre_wraith_targets import integers
from solve_dupre_endings import ARCHIVE as TABLE,table

POLICY = ROOT/"response.gd"
CONTROLLER = ROOT/"controller.patch"


def line_source():
    text = substitute(LINES.read_text(),"var old_policy := false",
                      'const Response := preload("'+resource(POLICY)+'")\nvar old_policy := false')
    for call in ("s,c","next.state,next.state.pending_choice"):
        text = substitute(text,"Backend.policy_option("+call+")","Response.forecast("+call+")")
    return text


def advance(godot,folder,jobs):
    folder.mkdir(exist_ok=True)
    path = folder/"lines.gd"
    path.write_text(line_source())
    rows = []
    for i in range(0,len(jobs),80):
        rows.extend(integers(group(godot,folder/str(i),jobs[i:i+80],str(path))))
    compare([q["id"] for q in jobs],[r["id"] for r in rows])
    for q,r in zip(jobs,rows):
        compare(len(q["moves"]),len(r["turns"]))
        for m,t in zip(q["moves"],r["turns"]): check_prompt(m,t)
        compare(r["position"]["battle"]["result"],r["result"])
        compare(q["position"]["random_states"],r["position"]["random_states"])
    return rows


def play_lines(godot,folder,lines,forced,*,control=False):
    jobs = [dict(id=k,position=p,moves=it["line"],cost=50) for k,(p,it) in lines.items()]
    folder.mkdir(exist_ok=True)
    rows = (opening_lines if control else advance)(godot,folder,jobs)
    prompts = Counter()
    for row in rows:
        k = row["id"]
        p,it = lines[k]
        compare(int(it["score"]),row["score"],k)
        prompts.update(a["kind"] for t in row["turns"] for a in t["answers"])
        if k in forced:
            compare(p["current_turn"],row["result"])
            require(all(t["actor"]==p["current_turn"] and not t["answers"] for t in row["turns"]),
                    "Opponent intervened in a retained win")
    info = dict(n=len(rows),commands=sum(r["work"] for r in rows),prompts=prompts,forced=len(forced),
                 inputs=sha(jobs),outputs=sha(rows),source=sha(LINES.read_text() if control else line_source()))
    return {r["id"]:r for r in rows},info


def classic(godot,folder,source,cases):
    if not cases: return dict(n=0)
    folder.mkdir()
    path = source/"classic.bin"
    compare(read(TABLE)["table"]["values"],digest(path))
    cells = table(path)
    jobs = [dict(id=k,position=p,lines={}) for k,(p,_) in cases.items()]
    rows = []
    for i in range(0,len(jobs),64):
        rows.extend(group(godot,folder/str(i),jobs[i:i+64],resource(ORACLE)))
    compare(list(cases),[v["id"] for v in rows])
    counts = Counter()
    for r in rows:
        p,result = cases[r["id"]]
        d,options = decisions(r,cells)
        observed = solved.inspect(result,cells,p,options)
        compare(d,observed["distance"])
        counts[solved.identify(d)] += 1
        counts["options"] += len(options)
    return dict(n=len(cases),counts=counts,source=digest(TABLE),inputs=sha(jobs),outputs=sha(rows))


def book(q,r):
    require("opening" in q and len(q["position"]["pieces"])==32,"Book outside ordinary opening")
    d = r["depth"]
    require(d in (5,6) and r["attempted"]==d and r["status"]=="completed" and
            r["verification"]=="none" and r["stop"]=="book","Invalid book stop")
    hint = dict(q["opening"]["action"])
    compare(q["position"]["current_turn"],hint.pop("color"))
    compare(hint,r["line"][0])
    for i in (d-2,d-1):
        first = r["tables"][i][0]
        compare(["exact",hint],[first["bound"],first["action"]])
        gap = r["iterations"][i]["score"]-first["value"]
        require(0<=gap<=(10 if i==d-2 else 0),"Book veto ignored")


def inspect_search(q,r):
    if r["status"]=="unsupported":
        compare({"status":"unsupported"},r)
        return
    p = q["position"]
    require(q["work"]<0 or r["resolutions"]<=q["work"],"Exceeded work")
    if "variation" in r:
        require(not q.get("exact"),"Conflicting search advice")
        if "tried" in q:
            require("opening" not in q,"Concurrent visit and book")
            ties.inspect(r,q["tried"])
        elif "opening" in q:
            from dupre_declined_rook import inspect as declined
            declined(q,r)
        else:
            from dupre_after_rook import inspect as development
            development(q,r)
        r = ties.normal(r)
    if r["verification"]=="tablebase":
        require(not r.get("defense_work") and not r.get("strategy_work") and
                "opening" not in q and not q.get("exact"),"Overlapping proofs")
        return
    d = r["depth"]
    require(d<=q["depth"] and d==len(r["iterations"]),"Invalid completed depth")
    if not d:
        require(r["verification"]=="none" and r["status"] in ("unverified_fallback","all_refuted")
                and r["stop"]=="work" and r["value"] is None,"Invalid unscored decision")
        return
    if r["stop"]=="book":
        book(q,r)
        validate(p,dict(r,stop=""),d)
    elif r["stop"]=="target":
        from check_dupre_delay_clock import paced
        require(q["target"]>0 and q.get("pace_from",5)<=d<q["depth"] and r["verification"]=="none",
                "Target outside pace")
        paced(r,q["target"])
        validate(p,dict(r,stop=""),d)
    else:
        validate(p,r,d if r["verification"]==loss.LABEL else q["depth"])
    legal = None
    for i,it in enumerate(r["iterations"]):
        roots = inspect(r["tables"][i],it)
        if legal is None: legal = roots
        require(legal==roots,"Root options changed across iterations")


def proofs(godot,folder,source,jobs,results,*,control=False):
    compare(list(jobs),list(results))
    lines,forced,choices,goals,answers,short,solutions = {},set(),{},{},{},{},{}
    for k,q in jobs.items():
        r = results[k]
        inspect_search(q,r)
        if r["status"]=="unsupported": continue
        p = q["position"]
        label = r["verification"]
        if control:
            require(label not in (loss.LABEL,"tablebase") and not (label==WIN and r["depth"]==2),
                    "Advanced proof in Openings")
        if label=="tablebase":
            solutions[k] = p,r
            continue
        for it in r["iterations"]:
            h = sha([p,it["line"],it["score"]])
            lines[h] = p,it
        if r.get("variation",{}).get("changed"):
            alternative = dict(line=r["line"],score=r["value"])
            lines[sha([p,r["line"],r["value"]])] = p,alternative
        if label in ("won","retained_win"): forced.add(h)
        if label=="reply_win": short[k] = p,r
        if label==WIN and r["depth"]==2:
            goals[k],answers[k] = planned.claim(p,r)
            choices[k] = h
        elif label!=loss.LABEL and r["depth"]:
            plan = strategy(p,r,q["depth"])
            if plan: goals[k],answers[k] = plan
    with TemporaryDirectory(dir=folder) as tmp:
        root = Path(tmp)
        trees = verified(godot,root/"wins",goals,answers) if goals else {}
        claims = loss.replay_certificates(godot,root/"loss",jobs,results,last=True)
        replay,info = play_lines(godot,root/"lines",lines,forced,control=control)
        for k,tree in trees.items():
            if k in choices: planned.confirm(jobs[k]["position"],results[k],tree,replay[choices[k]])
            else: attest(results[k],tree)
        replies = reply_certificates(godot,root,short,{})
        exact = classic(godot,root/"ends",source,solutions)
    return dict(lines=info,strategies=len(trees),choices=len(choices),wins=sha(trees),delays=claims,
                short=replies,solved=exact)


def safety(godot,folder,starts):
    """Replay the move with the new player's responses, then try every opposing reply."""
    with TemporaryDirectory(dir=folder) as tmp:
        root = Path(tmp)
        rows = advance(godot,root/"first",list(starts.values()))
        items,positions = {},{}
        for r in rows:
            k = r["id"]
            q = starts[k]
            p = q["position"]
            t, = r["turns"]
            m, = q["moves"]
            compare(p["current_turn"],t["actor"])
            choices = [{a:b for a,b in v.items() if a!="searched"} for v in t["answers"]]
            child = positions[k] = r["position"]
            played = {a:b for a,b in m.items() if a not in ("promotion","grant")}
            played.update(color=t["actor"],choices=choices,winner=r["result"],next=child["current_turn"])
            items[k] = p,dict(played=played,settled=child),0
        facts,record = risks(godot,root,items)
    return facts,record,positions
