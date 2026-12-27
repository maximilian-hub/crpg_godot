"""Compare primary choices before and after changing one response policy."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_book_play import question
from check_dupre_extended_clock import soft
from check_dupre_extended_depth import validate
from check_dupre_horizon import inputs
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as GAMES
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_engine_baseline import verified
from dupre_grants import name
from dupre_lab_play import replay as certificates
from dupre_match_safety import risks
from dupre_native_depth import run_search
from dupre_pace import TARGETS
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import PACE,restore,series
from play_dupre_response_pairs import HERE,RESPONSES,participants


def plan(arm):
    return RESPONSES[arm].study.parent/"search.json"


def archive(arm):
    return plan(arm).parent/"search-checked.json"


def uses(row,cfg):
    return sum(v for k,v in row.get("assumptions",{}).get("choices",{}).items() if k.endswith("/"+cfg.kind))


def different(q,a,b,cfg):
    if a==b: return False
    require(any(p["type"]==cfg.king+"_king" for p in q["position"]["pieces"]) and
            uses(a,cfg) and uses(b,cfg),"Change without a "+cfg.kind+" decision "+q["id"])
    compare(a["legal"] if "legal" in a else len(a["tables"][0]),b["legal"] if "legal" in b else len(b["tables"][0]))
    return True


def inspect(q,r,lines,proofs,short):
    p = q["position"]
    key = sha(q)
    if r["stop"]=="target":
        soft(r,q["depth"],q["target"])
        validate(p,dict(r,stop=""),r["depth"])
    elif r["stop"]=="book":
        d = r["depth"]
        require(d in (5,6) and r["verification"]=="none","Unexpected opening approval")
        action = dict(q["opening"]["action"])
        compare(p["current_turn"],action.pop("color"))
        compare(action,r["line"][0])
        for i in (d-2,d-1):
            best = r["tables"][i][0]
            compare([action,"exact"],[best["action"],best["bound"]])
            require(0<=r["iterations"][i]["score"]-best["value"]<=(0 if i==d-1 else 10),"Unqualified opening")
        validate(p,dict(r,stop=""),d)
    elif r["depth"]: validate(p,r,q["depth"])
    else:
        compare("work",r["stop"])
        require(not r["iterations"],"Incomplete iteration published")
    for it in r["iterations"]: lines[sha([p,it["line"],it["score"]])] = p,it,False
    if r["verification"]!="none": proofs[key] = p,r
    if r["verification"]=="reply_win": short[key] = p,r


def regression(baseline,direct,engines,checks,cfg):
    verified(baseline)
    jobs = list(inputs(read(baseline/"boards.json"),direct))
    compare(587,len(jobs))
    altered,traces,seen = [],[],0
    for i in range(0,len(jobs),16):
        block = jobs[i:i+16]
        a,b = [run_search(e/"checks",block) for e in engines]
        traces.append([sha(a),sha(b)])
        compare([len(block)]*2,[len(a),len(b)])
        for j,(q,x,y) in enumerate(zip(block,a,b)):
            seen += bool(uses(x,cfg))
            if different(q,x,y,cfg):
                inspect(q,y,*checks)
                altered.append(dict(index=i+j,position=q["id"],limit=q["work"],old=x["depth"],new=y["depth"],
                            same=x["line"][:1]==y["line"][:1],scores=[x["value"],y["value"]]))
    return dict(controls=len(jobs),uses=seen,inputs=sha(jobs),outputs=sha(traces),differences=altered)


def records(book,direct,source,arm):
    stamp,jobs = series(book,direct,source)
    compare(read(GAMES)["series"],stamp)
    inputs = {}
    for k in participants(arm):
        _,turns = restore(source,k,jobs[k])
        p = jobs[k]["position"]
        for n,t in enumerate(turns,1):
            require(t["actual"]=="worker","Account separately for emergency")
            label = k+"/"+str(n)
            inputs[label] = p,t,question(t,TARGETS[PACE])
            p = t["settled"]
    return stamp,inputs


def trial(godot,folder,engines,items,checks,arm):
    # Use a fresh native search on the exact public view. For the
    # first action compare the two *executed* reactions, so a forecast
    # error in the control does not change the original outcome.
    qs = {q["id"]:q for _,_,q in items.values()}
    results = [dict(zip(qs,run(e,list(qs.values())))) for e in engines]
    cfg = RESPONSES[arm]
    selected,pairs = {},{}
    for key,q in qs.items():
        a,b = [m[key] for m in results]
        different(q,a,b,cfg)
        inspect(q,b,*checks)
        selected[key] = dict(id=key,position=q["position"],moves=[b["line"][0]],cost=50)
    turns = cfg.policy.advance(godot,folder/"first",list(selected.values()))
    settled = {t["id"]:t for t in turns}
    safety,rows,positions = {},{},{}
    for label,(p,t,q) in items.items():
        key = q["id"]
        a,b = [m[key] for m in results]
        compare(a["line"],t["forecast"]["line"])
        r = settled[key]
        primary, = r["turns"]
        compare(primary["actor"],p["current_turn"])
        choices = [{k:v for k,v in ans.items() if k!="searched"} for ans in primary["answers"]]
        action = {k:v for k,v in b["line"][0].items() if k not in ("promotion","grant")}
        child = dict(r["position"],random_states=p["random_states"])
        action.update(color=p["current_turn"],winner=r["result"],next=child["current_turn"],choices=choices)
        def view(x,v):
            h = sha(v["settled"])
            positions[h] = v["settled"]
            return dict(move=name(x["line"][0]),board=h,value=x["value"],work=x["resolutions"],depth=x["depth"],
                        verified=x["verification"],status=x["status"],stop=x["stop"],answers=v["played"]["choices"])
        now = dict(played=action,settled=child)
        models = {"prior":view(a,t),arm:view(b,now)}
        if a["line"][0]==b["line"][0] and action["choices"]==t["played"]["choices"]:
            compare([action,child],[t["played"],t["settled"]])
        else:
            pairs[label] = dict(actor=p["current_turn"],players=models,samples=[label])
            for key2,v in (("prior",t),(arm,now)): safety[label+"/"+key2] = p,v,0
        rows[label] = dict(request=key,players=models,identical=a==b,
                          primary=a["line"][0]!=b["line"][0],reply=action["choices"]!=t["played"]["choices"])
    facts,coverage = risks(godot,folder,safety)
    for k,v in pairs.items():
        for player,item in v["players"].items(): item["risks"] = facts[k+"/"+player]
    unique = {}
    for k,c in pairs.items():
        tag = sha([c["actor"],[p["board"] for p in c["players"].values()]])
        if tag not in unique: unique[tag] = dict(c,samples=[])
        unique[tag]["samples"].append(k)
    used = {v["board"]:positions[v["board"]] for c in unique.values() for v in c["players"].values()}
    return rows,unique,used,dict(inputs=sha(qs),answers=sha(results),settled=sha(turns),safety=coverage)


def summary(cases,arm):
    rows = list(cases.values())
    same = [(v["players"]["prior"],v["players"][arm]) for v in rows]
    pairs = [(a,b) for a,b in same if "risks" in b]
    return dict(decisions=len(rows),identical=sum(c["identical"] for c in rows),
                uses=len(pairs),changed=sum(c["primary"] for c in rows),
                prompt_only=sum(c["reply"] and not c["primary"] for c in rows),
                changed_value=sum(a["value"]!=b["value"] for a,b in same),
                deeper=sum(a["depth"]<b["depth"] for a,b in same),
                shallower=sum(a["depth"]>b["depth"] for a,b in same),
                lost=sum(a["risks"]["safe"]>b["risks"]["safe"] for a,b in pairs),
                saved=sum(a["risks"]["safe"]<b["risks"]["safe"] for a,b in pairs),
                work=[sum(t[i]["work"] for t in same) for i in (0,1)])


def review(godot,baseline,book,direct,source,candidate,out,arm):
    cfg = RESPONSES[arm]
    version = cfg.checked(book,candidate)
    seal,items = records(book,direct,source,arm)
    engines = players(book)[0],candidate/"engine"
    lines,trees,short = {},{},{}
    checks = lines,trees,short
    controls = regression(baseline,direct,engines,checks,cfg)
    print("Fixed comparisons",len(controls["differences"]),flush=True)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        rows,changed,positions,meta = trial(godot,folder,engines,items,checks,arm)
        verified_trees = prove(godot,folder/"proofs",trees)
        certificate = certificates(godot,folder,short,{})
        audit = cfg.policy.replay(godot,folder/"audit",lines)
    save(out/"positions.json",positions)
    return dict(version=version,script=digest(Path(__file__)),source=digest(HERE),policy=digest(cfg.study),plan=digest(plan(arm)),
                series=sha(seal),controls=controls,cases=rows,changed=changed,positions=sha(positions),
                summary=summary(rows,arm),proofs=sha(verified_trees),short=certificate,replay=audit,**meta)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arm",choices=tuple(RESPONSES))
    paths = ("godot","baseline","book","direct","source","trial","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    report = review(*(getattr(args,k).resolve() for k in paths),args.arm)
    save(args.out/archive(args.arm).name,report)
    print(report["summary"],len(report["changed"]))
