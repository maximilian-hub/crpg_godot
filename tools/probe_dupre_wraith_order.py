"""Separate root ordering trial for interrupted defenses. Requires a completed limits build."""
import argparse
from copy import deepcopy
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_native_coverage import notation, request
from dupre_native_depth import compile_checks, run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_limits import ROOT, oracle, positions
from dupre_wraith_targets import apply, fingerprint
from run_dupre_native_search import group
from run_dupre_wraith_limits import ARCHIVE as CONTROL, exposed, grade, guard
from run_dupre_wraith_play import ORACLE, pair, scores

PATCH = ROOT/"escape.patch"
ARCHIVE = ROOT/"order.json"


def variations(panel):
    from dupre_wraith_play import defenses
    cases = {}
    for k in [*defenses(),"engulf_loss.white","engulf_loss.black"]:
        p = deepcopy(panel[k])
        for u in p["pieces"]+p["autonomous_entities"]:
            u["coordinate"][1] = 7-u["coordinate"][1]
        p["pieces"].sort(key=lambda u:u["coordinate"])
        cases[k+".mirror"] = p
        if k.startswith("delay."):
            for piece in ("bishop","rook"):
                q = deepcopy(panel[k])
                bait, = [u for u in q["pieces"] if u["type"]=="knight"]
                bait["type"] = piece
                cases[k+"."+piece] = q
    return cases


def build(folder,source):
    target = folder/"src"/ROOT.parents[1]
    shutil.copytree(source,target)
    compare(read(CONTROL)["build"]["source"],fingerprint(target))
    apply(target,PATCH)
    _,flags = compile_checks(folder,target)
    compile_checks(folder,target,True)
    return dict(compiler=flags,source=fingerprint(target))


def intervals(exe,k,p,ref,truth,limit):
    """Compare at identical budgets even when an iteration gets more expensive."""
    records = []
    for start in range(0,limit+1,48):
        tasks = [request(k,p,work=w) for w in range(start,min(start+48,limit+1))]
        for t,s in zip(tasks,run_search(exe,tasks)):
            compare(min(t["work"],ref["resolutions"]),s["resolutions"])
            plan = grade(s,ref,truth)
            records.append(plan["safe"])
    return records


def compare_order(control,trial,panel,truth,before,after):
    changes = {}
    for k,p in panel.items():
        a,b = before[k],after[k]
        require(grade(b,b,truth[k])["safe"],"Lost unrestricted defense "+k)
        compare([(i["score"],i["line"]) for i in a["iterations"]],
                [(i["score"],i["line"]) for i in b["iterations"]],k)
        if a==b: continue
        # Full-window every changed board, including each promotion.
        task = request(k,p)
        results = []
        for exe,prior in ((control,a),(trial,b)):
            ordered,wide,_ = pair(exe,[task])
            compare(prior,ordered[0])
            results.append([scores(tab) for tab in wide[0]["tables"]])
        compare(results[0],results[1],k)
        changes[k] = dict(roots=sum(map(len,results[0])),before=a["resolutions"],after=b["resolutions"])
    return changes


def safety(control,trial,panel,truth,before,after):
    report = {}
    for k,p in panel.items():
        if all(plan["safe"] for plan in truth[k]["plans"]): continue
        h = 3 if k.startswith("delay.") else 2
        last = max(s["iterations"][min(h,s["depth"])-1]["resolutions"]
                   for s in (before[k],after[k]))+1
        a = intervals(control,k,p,before[k],truth[k],last)
        b = intervals(trial,k,p,after[k],truth[k],last)
        compare(last+1,len(a))
        compare(len(a),len(b))
        report[k] = dict(limits=len(a),before=a.count(False),after=b.count(False),
            saves=[i for i,(x,y) in enumerate(zip(a,b)) if not x and y],
            losses=[i for i,(x,y) in enumerate(zip(a,b)) if x and not y])
    return report


def check(godot,folder,control,compiled,boards,panel,truth,before,after):
    info = read(CONTROL)
    compare(info["reference"]["full"],sha(before))
    compare(info["reference"]["oracle"],sha(truth))
    exe = folder/"checks"
    compare(compiled["compiler"]["binary"],digest(exe))
    extra = variations(panel)
    proof = oracle(godot,folder,extra)
    truth.update({r["id"]:r for r in proof})
    expansion = [request(k,p) for k,p in extra.items()]
    before.update(zip(extra,run_search(control,expansion)))
    after.update(zip(extra,run_search(exe,expansion)))
    panel.update(extra)
    changed = compare_order(control,exe,panel,truth,before,after)
    # Repeat every modified search under address and undefined-behavior checks.
    rerun = [request(k,panel[k]) for k in changed]
    compare([after[k] for k in changed],run_search(folder/"sanitized",rerun))
    compare(info["guard"],guard(exe,boards,truth))
    risk = safety(control,exe,panel,truth,before,after)
    # Examine two unusually large retained-turn trees with the real rules.
    stress = info["reference"]["stress"]
    tasks = [dict(id=k,position=panel[k],moves=before[k]["line"]) for k in stress]
    lines = group(godot,folder/"retained",tasks,ORACLE)
    preserved = {}
    for r in lines:
        k = r["id"]
        compare(r["score"],int(before[k]["value"]))
        compare([panel[k]["current_turn"]]*5,[a["actor"] for a in r["turns"]])
        preserved[k] = dict(cutoffs=before[k]["cutoffs"],actions=stress[k],
            nodes=before[k]["nodes"],turns=r["turns"],line=list(map(notation,before[k]["line"])))
    data = dict(compiler=compiled,files={str(f):digest(f) for f in
                (PATCH,CONTROL,Path("tools/probe_dupre_wraith_order.py"))},
                inputs=sha(panel),extra=sha(proof),positions=len(panel),before=sha(before),after=sha(after),
                changed=changed,risk=risk,retained=preserved)
    save(folder/"order.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    print(len(changed),"changed searches,",sum(len(r["saves"]) for r in risk.values()),
          "new saves,",sum(len(r["losses"]) for r in risk.values()),"new losses")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",type=Path,required=True)
    parser.add_argument("--godot",type=Path,required=True)
    args = parser.parse_args()
    base = args.build.resolve()
    require(Path.cwd() not in base.parents and base!=Path.cwd(),"Use the offline build")
    compare(read(CONTROL),read(base/"checks.json"))
    original = base/"checks"
    compare(read(CONTROL)["build"]["compiler"]["binary"],digest(original))
    out = base/"ordering"
    out.mkdir()
    info = build(out,base/"src"/ROOT.parents[1])
    boards = {r["id"]:r for r in read(base/"inventory/grade.out")}
    panel = positions(boards)
    truth = {r["id"]:r for r in read(base/"safety/grade.out")}
    trials = [request(k,p) for k,p in panel.items()]
    a,b = (dict(zip(panel,run_search(e,trials))) for e in (original,out/"checks"))
    check(str(args.godot.resolve()),out,original,info,boards,panel,truth,a,b)
