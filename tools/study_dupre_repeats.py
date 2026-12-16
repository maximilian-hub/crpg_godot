"""Offline exact-state census. No scores are reused. Run from the game root."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from grade_dupre_m4 import helper
from profile_dupre_transitions import signature
from run_dupre_depth_exam import read, save, run, sha, notation
from run_dupre_m4 import initialize, verify_inputs


def analyze(keys, trace):
    # State IDs are per-root. Actor lives in the key; perspective, evaluator,
    # RNG/choice policy and book/history settings are fixed throughout a run.
    assert len(keys)==len(trace)
    seen=set(); proofs={}; compatible=set(); usable=set(); hits=Counter()
    for i,(k,t) in enumerate(zip(keys,trace)):
        assert k[1:5]==t[1:5] and k[6:]==t[6:] and t[0]==-1
        sid,ply,left,end,_,_,a,b,v,leaf=k
        assert v is not None and i<end<=len(keys)
        alpha=float("-inf") if a is None else a
        beta=float("inf") if b is None else b
        context=(sid,ply,left)
        old=proofs.get(context)
        if sid in seen: hits["state_repeats"]+=1
        seen.add(sid)
        if old is not None:
            # Equal ply and remaining depth imply the same iterative-deepening
            # iteration. No key can be its own ancestor. Therefore prior entries
            # here have actually completed before this node was entered.
            compatible.add(i)
            lo,hi=old
            assert lo<=hi
            if lo==hi or lo>=beta or hi<=alpha:
                usable.add(i)
                hits["usable_leaves" if leaf else "usable_internal"]+=1
            hits["repeat_leaves" if leaf else "repeat_internal"]+=1
        else:
            lo,hi=float("-inf"),float("inf")
        if leaf or alpha<v<beta:
            assert lo<=v<=hi
            lo=hi=v
        elif v<=alpha: hi=min(hi,v)
        elif v>=beta: lo=max(lo,v)
        assert lo<=hi, "conflicting proofs for an allegedly identical state"
        proofs[context]=lo,hi

    def union(indices):
        # Conservative about double counting, optimistic about availability:
        # populated from the whole observed traversal even if an ancestor
        # might have been skipped in a hypothetical table search.
        stats=dict(hits=0,leaves=0,internal=0,descendant_transitions=0,body_us=0)
        next_free=0
        for i in sorted(indices):
            if i<next_free: continue
            _,_,_,next_free,transitions,micros,_,_,_,leaf=trace[i]
            stats["hits"]+=1
            stats["leaves" if leaf else "internal"]+=1
            stats["descendant_transitions"]+=transitions
            stats["body_us"]+=micros
        return stats
    return dict(nodes=len(keys),unique_states=len(seen),different_context_repeats=hits["state_repeats"]-len(compatible),
                compatible=len(compatible),repeat_leaves=hits["repeat_leaves"],repeat_internal=hits["repeat_internal"],
                cutoff_compatible=len(usable),unusable_bounds=len(compatible-usable),
                any_repeat_ceiling=union(compatible),usable_ceiling=union(usable))


def final_root_work(r):
    rows=r["census"]["rows"]
    parent=next(i for i,v in enumerate(rows) if v[1]==0 and v[2]==r["depth"])
    i=parent+1; costs=[]
    for action in r["root_rows"]:
        row=rows[i]; assert row[1]==1 and row[8]==action["value"]
        costs.append(dict(move=notation(action["action"]),bound=action["bound"],score=row[8],
                          transitions=1+row[4])) # include the incoming root edge here
        i=row[3]
    assert i==rows[parent][3] and sum(x["transitions"] for x in costs)==rows[parent][4]
    return costs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True); ap.add_argument("--out",required=True,type=Path)
    a=ap.parse_args(); out=a.out.resolve()
    initialize(out,a.godot); verify_inputs(out)
    ref=read("tools/dupre_sibling_order_results.json")
    req=out/"qb8.request.json"
    save(req,dict(prefix=[ref["matched"]["cannon158"]["sibling"]["root"]],challenge="Qb8"))
    child=helper(a.godot,out,"dupre_m4_branch.gd","BRANCH ",out/"cannon158.json",req)
    save(out/"qb8.json",dict(position=child["position"]))
    build=read(out/"build.json")
    report=dict(build={k:build[k] for k in ("head","host","godot","inputs_sha256")},cases={})
    for rep in range(2):
        cases=[("cannon158",4),("wraith42",3),("qb8",4)]
        for name,d in (cases if rep==0 else reversed(cases)):
            pin=sha(read(out/(name+".json"))["position"])
            assert pin==ref["positions"][name]
            ex=ref["matched"][name]["sibling"]
            c=report["cases"].setdefault(name,dict(position_sha256=pin,depth=d,pairs=[]))
            batch={}
            for mode in (("trial","repeat-trace","repeat-census") if not rep else ("repeat-census","repeat-trace","trial")):
                r=run(out,a.godot,name,mode,"cheap","tactical",d,-1,-1,"--distance","--sibling-first")
                assert r["status"]=="completed" and r["depth"]==d and r["stop"]==""
                assert r["sibling_first"] and r["terminal_scoring"]=="distance" and not r["previous_line_first"]
                assert r["line"][0]==ex["root"] and [notation(m) for m in r["line"]]==ex["pv"]
                assert all(r[k]==ex[k] for k in ("resolutions","cutoffs","value"))
                sig=signature(r)
                assert c.setdefault("signature",sig)==sig
                save(out/f"{name}.{rep}.{mode}.json",r)
                batch[mode]=r
                print(name,rep,mode,r["resolutions"],round(r["elapsed_us"]/1e6,2),flush=True)
            t,k=(batch[m]["census"] for m in ("repeat-trace","repeat-census"))
            stats=analyze(k["rows"],t["rows"])
            assert k["unique"]==stats["unique_states"] and stats["nodes"]==batch["trial"]["nodes"]
            counts={a:b for a,b in stats.items() if not isinstance(b,dict)}
            assert c.setdefault("counts",counts)==counts
            costs=final_root_work(batch["repeat-trace"])
            assert c.setdefault("final_root_work",costs)==costs
            c["pairs"].append(dict(elapsed_us={m:r["elapsed_us"] for m,r in batch.items()},
                res=ex["resolutions"],timing={a:b for a,b in k.items() if a!="rows"},
                any_ceiling=stats["any_repeat_ceiling"],usable_ceiling=stats["usable_ceiling"]))
            save(out/"scorecard.json",report)
    for c in report["cases"].values():
        p=c["pairs"]
        c["median_base_us"]=median(x["elapsed_us"]["trial"] for x in p)
        c["median_key_and_intern_us"]=median(x["timing"]["key_us"]+x["timing"]["intern_us"] for x in p)
        c["median_usable_body_us"]=median(x["usable_ceiling"]["body_us"] for x in p)
    save(out/"scorecard.json",report)


if __name__=="__main__":
    main()
