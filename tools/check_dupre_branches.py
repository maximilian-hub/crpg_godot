"""Control the shared-branch proof against ordinary game replay, then revisit two deadlines."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_resistance import layout
import check_dupre_forcing as tactical
from check_dupre_native import compare
from dupre_advanced_arena import ROOT as ADV, batch
import dupre_branch_proof as proof
from dupre_classic_pawns import questions as en_passant
from dupre_forcing import ROOT, clean
from dupre_grants import name
from dupre_proofs import goal
from dupre_supplement import digest, read, require, sha
import review_dupre_advanced_defenses as defense
import review_dupre_advanced_quarterly as quarterly
from time_dupre_advanced_regular import stamp

STUDY = ROOT/"games-checked.json"


def cannon(root):
    tested = read(STUDY)
    grade = read(ADV/"games-checked.json")
    plan = read(proof.PLAN)
    tag = plan["source"]
    log = read(root/"play-games/complete.json")
    compare([False,sha(log),digest(ADV/"games-checked.json"),digest(STUDY)],
            [tested["reset"],grade["inputs"],tested["source"],digest(root/"forcing"/STUDY.name)])
    signed,(game,) = batch(root/"play-games",tag,read(root/"play-games"/tag/"in.json"))
    compare(signed,log["marks"][tag])
    seq = game["turns"]
    compare([110,"black",tag,grade["results"]["games"][tag]["signal"]],
            [len(seq),seq[-1]["settled"]["battle"]["result"],game["id"],sha([t["played"] for t in seq])])
    problems = {}
    for event in tested["events"].values():
        if event["tag"]!=tag or event["observed"]=="won": continue
        n = event["index"]
        t = seq[n-1]
        before,after = map(clean,[t["public"],t["settled"]])
        compare(["black","advanced",sha(before),9,name(t["selected"]),"c3d4",[]],
                [*(event[f] for f in ("side","player","board","steps","played","first")),t["played"]["choices"]])
        compare(after,clean(seq[n]["public"]))
        problems[n] = (before,after)
    compare(sorted(problems),plan["turns"])
    return problems


def tasks(root,series):
    cap = read(proof.PLAN)["budget"]
    jobs = {}
    if series=="cannon":
        for n,(before,after) in cannon(root).items():
            for label,b,d in (("attack",before,9),("played",after,8),("earlier",before,8)):
                jobs[str(n)+"-"+label] = goal(b,"black",True,d,limit=cap)
    elif series=="quarterly":
        games,_ = quarterly.sources(root)
        for tag,seq in games.items():
            side = seq[-1]["settled"]["battle"]["result"]
            b = clean(seq[-10]["public"])
            jobs[tag] = goal(b,side,True,10,limit=cap)
    return jobs


def damage(godot,out,questions,results):
    k = "raise.white"
    base = proof.claim(k,questions[k],results[k])
    a = base["tokens"]
    first = next(i for i,n in enumerate(a) if n < -1)
    bad = {"empty":[],"short":a[:-1],"long":a+[1],"prefix":[0]+a[1:],
           "unproved":a[:first]+[0]+a[first+1:],"omit":a[:first]+[a[first]+1]+a[first+1:],
           "nonintegral":[0.25]+a[1:],"prompt":a[:first]+[1]+a[first+1:]}
    rows = [dict(base,id=k,tokens=seq) for k,seq in bad.items()]
    rows.append(dict(base,id="side",side="black"))
    rows.append(dict(base,id="different",position=questions["bare.white"]["position"]))
    for side in ("white","black"):
        for old,new in (("fresh","missing"),("missing","fresh")):
            key = f"{side}-{old}-3"
            case = proof.claim(key,questions[key],results[key])
            rows.append(dict(case,position=questions[f"{side}-{new}-3"]["position"]))
    denied = {k:v["error"] for k,v in proof.review(godot,out,rows).items()}
    require(all(denied.values()),"False claim accepted "+str(denied))
    return denied


def controls(godot,out,root,finder,resist):
    version = proof.setup(godot,out)
    jobs = {k:dict(v,limit=2000000) for k,v in tactical.jobs().items()}
    jobs.update(en_passant())
    for n,pair in cannon(root).items():
        for b in pair:
            turn = b["current_turn"]
            for d in (1,2,3):
                key = f"cannon-{n}-{turn}-{d}"
                jobs[key] = goal(b,"black",True,d,limit=2000000)
    proposals = proof.proposal(out,jobs)
    require(all(r["status"] in proof.EXACT for r in proposals.values()),"Short controls inconclusive")
    print("Controls",len(jobs),Counter(r["status"] for r in proposals.values()),flush=True)
    verdict = proof.verify(godot,out,jobs,proposals)
    ordinary,work = defense.resolve(godot,resist,out,jobs)
    compare({k:v["status"] for k,v in ordinary.items()},{k:v["result"] for k,v in verdict.items()})
    no = {"empty":dict(jobs["bare.white"],limit=0)}
    compare("limit",proof.proposal(out,no)["empty"]["status"])
    invalid = damage(godot,out,jobs,proposals)
    totals = {k:sum(d[k] for d in verdict.values()) for k in ("references","actions","prompts","leaves")}
    require(totals["references"]>0,"No sharing tested")
    print("Replayed",totals,"ordinary",dict(work),"rejected",len(invalid),flush=True)
    record = dict(version,checks=digest(Path(__file__)),driver=digest(Path(defense.__file__)),
                  solver=layout(finder,resist)["version"],questions=sha(jobs),old=sha(ordinary),ordinary=dict(work),
                  proposals=sha(proposals),summary=totals,verdict=verdict,bad=invalid)
    stamp(out/"branch-controls.json",record,True)


def check(godot,out,root,series):
    version = proof.setup(godot,out)
    path = out/"branch-controls.json"
    controls = read(path)
    compare({k:controls[k] for k in version},version)
    compare([digest(Path(__file__)),digest(ROOT/path.name)],[controls["checks"],digest(path)])
    jobs = tasks(root,series)
    linked = dict(version,checks=digest(Path(__file__)),controls=digest(path),series=series,jobs=sha(jobs),
                  games=digest(STUDY) if series=="cannon" else digest(ADV/"quiet-checked.json"))
    answers = {}
    for k,q in jobs.items():
        where = out/(k+"-verified.json")
        header = dict(branch=sha(linked),question=sha(q))
        if not where.exists():
            print("Checking",k,flush=True)
            rows = proof.proposal(out,{k:q})
            costs = proof.costs(rows[k])
            print(k,costs,flush=True)
            verified = proof.verify(godot,out,{k:q},rows)
            stamp(where,dict(header,costs=costs,answer=verified.get(k)),True)
        result = read(where)
        compare(header,{f:result[f] for f in header})
        answers[k] = result
        print(k,result["answer"],flush=True)
    stamp(out/("branches-"+series+".json"),dict(linked,answers=answers),True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series",choices=("controls","cannon","quarterly"))
    for k in ("godot","out","root","finder","resist"):
        parser.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = parser.parse_args()
    if args.series=="controls": controls(args.godot,args.out,args.root,args.finder,args.resist)
    else: check(args.godot,args.out,args.root,args.series)
