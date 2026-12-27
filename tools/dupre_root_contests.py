"""Hold each different first move fixed while exchanging the players on the continuation."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_engine_advance import advance
from dupre_lab_play import replay
from dupre_native_coverage import notation, request
from dupre_pace import TARGETS
from dupre_root_order import ARMS, CONTROL, ROOT, engines, load, positions
from dupre_supplement import digest, read, require, save, sha
from review_dupre_corner import material
from review_dupre_offense import transcript

POLICY = ROOT/"contests.json"


def select(ps,groups,sweep):
    samples = {}
    for key in (*TARGETS,"rook","public"):
        runs = {a:load(sweep,key,a) for a in (CONTROL,*ARMS)}
        def disagreement(k):
            r = runs[CONTROL][k]
            return "line" in r and any(r["line"][0]!=runs[a][k]["line"][0] for a in ARMS)
        keys = [k for k in ps[key] if disagreement(k)]
        if key=="public":
            keys = [next(k for k in g if k in keys) for g in groups.values() if set(g).intersection(keys)]
        if key=="rook": keys = list(ps[key])
        for k in keys:
            p = ps[key][k]
            tag = sha(p)
            record = samples.setdefault(tag,dict(position=p,examples={},moves=[],arms=[]))
            decision = {a:r[k]["line"][0] for a,r in runs.items()}
            for a in ARMS:
                if (decision[a]!=decision[CONTROL] or key=="rook") and a not in record["arms"]:
                    record["arms"].append(a)
            for move in decision.values():
                if move not in record["moves"]: record["moves"].append(move)
            record["examples"][key+"/"+k] = {a:record["moves"].index(m) for a,m in decision.items()}
    return samples


def plan(samples):
    trials = {}
    for tag,s in samples.items():
        for i,m in enumerate(s["moves"]):
            for name in s["arms"]:
                for first,reply in ((CONTROL,name),(name,CONTROL)):
                    record = dict(board=tag,action=i,start=first,opponent=reply,actor=s["position"]["current_turn"])
                    trials[sha(record)] = record
    return trials


def search(players,branches,trials,target,proofs,lines):
    jobs = {}
    mapping = {}
    for k,p in branches.items():
        t = trials[k]
        name = CONTROL if not target else t["start" if t["actor"]==p["current_turn"] else "opponent"]
        tag = sha([p,name,target])
        jobs.setdefault(name,{})[tag] = dict(request(tag,p,7),target=target)
        mapping[k] = tag
    answers = {}
    for name,batch in jobs.items():
        found = run(players[name],list(batch.values()))
        for (tag,t),r in zip(batch.items(),found):
            require(r["status"]=="completed" and r["stop"] in ("","target"),"Incomplete "+tag)
            p = t["position"]
            if r["verification"]=="reply_win":
                proofs[sha([p,r["line"],r["proof"]])] = (p,r)
            it = r["iterations"][-1]
            compare([r["value"],r["line"]],[it["score"],it["line"]])
            lines[sha([p,it["line"],it["score"]])] = (p,it)
            answers[tag] = r
    return {k:answers[tag] for k,tag in mapping.items()}


def settle(godot,out,trials,steps):
    unique,mapping = {},{}
    for k,job in steps.items():
        tag = sha(job)
        unique[tag] = job
        mapping[k] = tag
    states = advance(godot,out,unique)
    live = {}
    for k,(p,moves) in steps.items():
        row = states[mapping[k]]
        t = trials[k]
        t["turns"].append(dict(actor=p["current_turn"],**transcript(p,row,moves[0])))
        if row["result"]: t.update(winner=row["result"],end=material(row["position"]))
        else: live[k] = row["position"]
    return live


def run_trials(godot,out,samples,players,spec):
    trials = plan(samples)
    steps = {}
    for k,t in trials.items():
        sample = samples[t["board"]]
        steps[k] = sample["position"],[sample["moves"][t["action"]]]
        t.update(turns=[],winner="")
    active = settle(godot,out/"initial",trials,steps)
    lines,proofs = {},{}
    for i in range(spec["turns"]):
        if not active: break
        rows = search(players,active,trials,spec["target"],proofs,lines)
        actions = {k:(active[k],r["line"][:1]) for k,r in rows.items()}
        active = settle(godot,out/("turn"+str(i)),trials,actions)
        for k,r in rows.items():
            trials[k]["turns"][-1].update(depth=r["depth"],work=r["resolutions"],
                                          value=int(r["value"]),verification=r["verification"])
        print("Turn",i+1,len(active),"live",len(lines),"lines",flush=True)
    endpoints = search(players,active,trials,0,proofs,lines)
    for k,r in endpoints.items():
        t,p = trials[k],active[k]
        value = int(r["value"])*(1 if t["actor"]==p["current_turn"] else -1)
        t.update(end=material(p),next=p["current_turn"],assessment=value,depth=r["depth"],
                 forecast=[notation(m) for m in r["line"]],effects=p["autonomous_entities"])
    return trials,replay(godot,out,proofs,lines)


def contrast(samples,trials):
    table = {(t["board"],t["action"],t["start"],t["opponent"]):t for t in trials.values()}
    compare(len(table),len(trials))
    results = []
    for tag,r in samples.items():
        for name in r["arms"]:
            differences = {}
            for label,indices in r["examples"].items():
                a,b = indices[CONTROL],indices[name]
                if a!=b: differences.setdefault((a,b),[]).append(label)
            for (a,b),sources in differences.items():
                rows = []
                for first,second in ((CONTROL,name),(name,CONTROL)):
                    turns = [table[tag,i,first,second] for i in (a,b)]
                    rows.append(dict(start=first,results=[t["winner"] for t in turns],
                            value=[t.get("assessment") for t in turns],
                            pending=[len(t.get("effects",[])) for t in turns]))
                results.append(dict(board=tag,actor=r["position"]["current_turn"],arm=name,cases=sources,
                                    moves=[notation(r["moves"][i]) for i in (a,b)],outcomes=rows))
    return results


def collect(godot,base,arms,baseline,corner,public,sweep,out):
    ps,groups = positions(baseline,corner,public)
    players = engines(base,arms)
    spec = read(POLICY)
    compare(TARGETS["balanced"],spec["target"])
    index = read(sweep/"index.json")
    compare([read(arms/"arms.json"),{k:sha(v) for k,v in ps.items()}],[index["arms"],index["cases"]])
    samples = select(ps,groups,sweep)
    out.mkdir()
    stamp = dict(index=sha(index),script=digest(Path(__file__)),protocol=digest(POLICY),starts=sha(samples),
                 games=sha(plan(samples)))
    save(out/"scheduled.json",stamp)
    print(len(samples),"positions",len(plan(samples)),"trials",flush=True)
    trials,proof = run_trials(godot,out,samples,players,spec)
    compare(stamp,read(out/"scheduled.json"))
    data = dict(seal=stamp,starts={k:dict(moves=[notation(m) for m in s["moves"]],origins=s["examples"],
                initial=material(s["position"])) for k,s in samples.items()},
                games=trials,checks=proof,comparisons=contrast(samples,trials))
    save(out/"games.json",data)
    print(proof)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","base","arms","baseline","corner","public","sweep","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    collect(*(getattr(args,k).resolve() for k in keys))
