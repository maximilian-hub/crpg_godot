"""Offline hindsight diagnostic. Run from project root with --godot PATH --out NEW_DIR."""
import argparse
from pathlib import Path
from statistics import median

from grade_dupre_m4 import helper
from run_dupre_depth_exam import fixture, notation, read, run, save, sha
from run_dupre_m4 import initialize, verify_inputs


def decision(out, godot, name, offered, depth, ms=-1, work=-1):
    mode = "offered-root" if offered else "trial"
    return run(out, godot, name, mode, "cheap", "tactical", depth, ms, work,
               "--distance", "--sibling-first")


def controls(out, godot):
    base = read(out/"race.json")["position"]
    poison = fixture(base, [("white", "classic_king", "a1", 0), ("black", "classic_king", "h8", 0),
                            ("white", "rook", "d4", 0), ("black", "pawn", "d5", 0), ("black", "bishop", "e6", 0)])
    save(out/"bait.json", poison)
    truth = run(out, godot, "bait", "exact-roots", "cheap", "tactical", 2, -1, -1, "--distance")
    assert all(r["bound"]=="exact" for r in truth["root_rows"])
    bait = next(r for r in truth["root_rows"] if notation(r["action"])=="d4-d5")
    assert bait["value"] < truth["value"]
    save(out/"bait_offer.json", dict(position=poison["position"], offered_root=bait["action"]))
    assisted = decision(out, godot, "bait_offer", True, 2)
    assert assisted["value"]==truth["value"] and assisted["line"][0]!=bait["action"]
    assert assisted["root_rows"][0]["action"]==bait["action"]
    interrupted = decision(out, godot, "bait_offer", True, 2, work=1)
    assert interrupted["value"] is None and interrupted["depth"]==0 and interrupted["status"]=="unverified_fallback"
    prior = decision(out, godot, "bait_offer", True, 2, work=assisted["iterations"][0]["resolutions"]+1)
    assert prior["depth"]==1 and prior["status"]=="last_completed" and len(prior["iterations"])==1
    # Correct squares but wrong path must NOT match. Rejection must come from our guard.
    stale = dict(bait["action"], path=[[7, 7], [4, 3]])
    save(out/"stale.json", dict(position=poison["position"], offered_root=stale))
    try:
        decision(out, godot, "stale", True, 2)
    except RuntimeError as error:
        if "offered root absent, ambiguous or unsettled" not in str(error): raise
    else:
        raise AssertionError("accepted wrong-path hint")


def row(result, target):
    at_depth = next((i for i in result["iterations"] if i["depth"]==target["depth"]), None)
    if at_depth: assert at_depth["score"]==target["value"]
    return dict(depth=result["depth"], attempted=result["attempted"], status=result["status"],
                elapsed_us=result["elapsed_us"], transitions=result["resolutions"], value=result["value"],
                selected=notation(result["line"][0]), selected_target=result["line"][0]==target["root"],
                proved_target=bool(at_depth and at_depth["line"][0]==target["root"]),
                proof_us=at_depth["elapsed_us"] if at_depth else None,
                original_ranks=result.get("offered_original_ranks", []), stop=result["stop"])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--godot", required=True)
    args=p.parse_args(); out=args.out.resolve(); godot=args.godot
    initialize(out, godot); verify_inputs(out)
    ref=read("tools/dupre_sibling_order_results.json")
    req=out/"qb8.request.json"
    save(req,dict(prefix=[ref["matched"]["cannon158"]["sibling"]["root"]], challenge="Qb8"))
    branch=helper(godot,out,"dupre_m4_branch.gd","BRANCH ",out/"cannon158.json",req)
    assert notation(branch["challenge"])=="b6-b8"
    save(out/"qb8.json",dict(position=branch["position"]))
    controls(out, godot)
    print("Wrong-answer, wrong-path and partial-proof controls passed.", flush=True)
    names=["cannon158","wraith42","qb8"]; arms=["unassisted","offered"]
    build=read(out/"build.json")
    report=dict(build={k:build[k] for k in ("godot","host","head","inputs_sha256")},
                sources={p:sha(Path(p).read_text()) for p in ("tools/dupre_depth_exam.gd","tools/dupre_depth_ladder.gd",
                         "tools/study_dupre_root_ceiling.py","tools/dupre_sibling_order_results.json")},
                positions={}, runs=[], summary={})
    for name in names:
        position=read(out/(name+".json"))["position"]
        assert sha(position)==ref["positions"][name]
        t=ref["matched"][name]["sibling"]
        report["positions"][name]=dict(sha256=sha(position), target=t["root"], depth=t["depth"], value=t["value"])
        for arm in arms:
            doc={"position":position}
            if arm=="offered": doc["offered_root"]=t["root"]
            save(out/f"{name}.{arm}.json",doc)
    # One Godot process at a time; switch arm and board order across repetitions.
    for mode,reps in (("matched",2),("7s",3)):
        for rep in range(reps):
            for idx in range(len(names)):
                name=names[(idx+rep)%len(names)]; t=ref["matched"][name]["sibling"]
                seq=arms[::-1] if (rep+names.index(name))%2 else arms
                pair={}; orders={}
                for arm in seq:
                    r=decision(out,godot,name+"."+arm,arm=="offered",
                               t["depth"] if mode=="matched" else 4, -1 if mode=="matched" else 7000)
                    assert r["stop"] in ("","clock") and r["sibling_first"] and not r["previous_line_first"]
                    completed=r["iterations"][:t["depth"]]
                    assert [i["score"] for i in completed]==[i["score"] for i in t["iterations"][:len(completed)]]
                    rec=row(r,t); pair[arm]=rec
                    if arm=="offered":
                        ranks=rec["original_ranks"]
                        assert ranks and min(ranks)==max(ranks) and min(ranks)>0
                    if mode=="matched":
                        assert r["status"]=="completed" and rec["proved_target"] and rec["selected_target"]
                        if arm=="unassisted": assert rec["transitions"]==t["resolutions"]
                        orders[arm]=[a["action"] for a in r["root_rows"]]
                    save(out/f"{name}.{mode}.{rep}.{arm}.raw.json",r)
                    print(mode, rep, name, arm, rec["depth"], rec["selected"], rec["transitions"],
                          round(rec["elapsed_us"]/1e6,2), flush=True)
                if orders:
                    legal=orders["unassisted"]
                    assert legal.count(t["root"])==1 and orders["offered"]==[t["root"]]+[a for a in legal if a!=t["root"]]
                    assert pair["offered"]["original_ranks"][0]==legal.index(t["root"])+1
                report["runs"].append(dict(mode=mode,rep=rep,name=name,sequence=seq,results=pair))
    for name in names:
        summary={}
        for arm in arms:
            full=[r["results"][arm] for r in report["runs"] if (r["name"],r["mode"])==(name,"matched")]
            timed=[r["results"][arm] for r in report["runs"] if (r["name"],r["mode"])==(name,"7s")]
            assert len({r["transitions"] for r in full})==1
            summary[arm]=dict(transitions=full[0]["transitions"], median_proof_us=median(r["proof_us"] for r in full),
                              timed_proved=sum(r["proved_target"] for r in timed), timed_selected=sum(r["selected_target"] for r in timed))
        report["summary"][name]=summary
    save(out/"scorecard.json",report)


if __name__=="__main__":
    main()
