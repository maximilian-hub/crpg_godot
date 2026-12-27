"""Qualify an integer quiet-move preference on the two completed development studies."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_engine import build, checked, compile_driver, files
from build_dupre_horizon import replace
import check_dupre_center as center
import check_dupre_four as four
from check_dupre_four_transfer import disposition
from check_dupre_horizon import inputs
from check_dupre_native import compare
from check_dupre_root_order import primary
from dupre_deeper_order import run
from dupre_native_coverage import request
import dupre_lessons as lessons
from dupre_lessons import ARCHIVE as FIT, ROOT
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"practice.json"


def weights(fit,entry_build):
    model = read(FIT)
    compare(model,read(fit/FIT.name))
    stamp = model["stamp"]
    for k,p in (("first",lessons.FIRST),("other",lessons.OTHER),("plan",lessons.PLAN),
                ("code",Path(lessons.__file__)),("header",lessons.HEADER),("driver",lessons.DRIVER),
                ("order",lessons.ORDER),("output",fit/"weights.hpp")):
        compare(stamp[k],digest(p))
    compare(stamp["parent"],sha(files(entry_build/"src")))
    values = model["report"]["all"]["weights"]
    compare(lessons.constants(values),(fit/"weights.hpp").read_text())
    return values


def prepare(entry_build,fit,dest):
    shutil.copytree(entry_build/"src",dest,ignore=shutil.ignore_patterns("*.orig","*.rej"))
    for file in (lessons.HEADER,lessons.ORDER,fit/"weights.hpp"):
        require(not (dest/file.name).exists(),"Unexpected header collision")
        shutil.copyfile(file,dest/file.name)
    path = dest/"search.cpp"
    cpp = replace(path.read_text(),'#include "lookup.hpp"','#include "lookup.hpp"\n#include "order.hpp"')
    point = "        for (const Ranked &r : ordered) {\n            poll();"
    path.write_text(replace(cpp,point,"        if (!ply && left==7 && !limits.opening) lesson::order(b,ordered);\n"+point))
    return sha(files(dest))


def layout(entry_build,fit,candidate,create=False):
    values = weights(fit,entry_build)
    src = candidate/"src"
    if create:
        candidate.mkdir(exist_ok=True)
        if not src.exists(): prepare(entry_build,fit,src)
    with TemporaryDirectory() as temp:
        expected = prepare(entry_build,fit,Path(temp)/"src")
    compare(expected,sha(files(src)))
    record = dict(weights=sha(values),fit=digest(FIT),source=expected,script=digest(Path(__file__)))
    for variant in ("engine","guard"):
        path = candidate/variant
        if create and not path.exists(): build(path,src,sanitize=variant=="guard")
        info = checked(path,src)
        compare(expected,info["source"])
        record[variant] = info["drivers"]["checks"]
    if create: save(candidate/"lesson.json",record)
    compare(record,read(candidate/"lesson.json"))
    return record


def scores(boards,entry_build,fit):
    values = weights(fit,entry_build)
    # No labels for control positions. The scorer only gets the board
    # and actions, even when proof intervals exist in a separate study.
    cells = {}
    for v in boards.values():
        for c in v["choices"]:
            cell = lessons.place(v["position"],c["action"])
            if cell is not None: cells.setdefault(cell,len(cells))
    with TemporaryDirectory() as tmp:
        exe,_ = compile_driver(Path(tmp),True,sources=["-I",entry_build/"src",lessons.DRIVER],name="read")
        scales,rows = lessons.read_features(exe,cells)
    compare(read(FIT)["scales"],list(scales))
    return {k:lessons.dot(values,rows[i]) for k,i in cells.items()}


def reordered(p,prior,values):
    items = [row["action"] for row in prior]
    projected = [(i,lessons.place(p,m)) for i,m in enumerate(items)]
    slots = [(i,s) for i,s in projected if s is not None]
    order = sorted(slots,key=lambda slot:-values[slot[1]])
    answer = list(map(primary,items))
    for (i,_),(j,_) in zip(slots,order): answer[i] = primary(items[j])
    return answer


def compare_order(boards,entry_build,fit,candidate,*,guard=False):
    current = scores(boards,entry_build,fit)
    tasks = [request(k,m["position"],7) for k,m in boards.items()]
    a,b = [run(path/"engine",tasks) for path in (entry_build,candidate)]
    changes = []
    for q,r,v in zip(tasks,a,b):
        compare(r["tables"][:6],v["tables"][:6])
        compare(r["iterations"][:6],v["iterations"][:6])
        if r["depth"]<7:
            compare(r,v)
            continue
        compare([7,r["value"],r["stop"]],[v["depth"],v["value"],v["stop"]])
        required = reordered(q["position"],r["tables"][6],current)
        compare(required,[primary(row["action"]) for row in v["tables"][6]],q["id"])
        if required!=[primary(row["action"]) for row in r["tables"][6]]: changes.append(q["id"])
    report = dict(n=len(tasks),changed=len(changes),inputs=sha(tasks),first=sha(a),second=sha(b))
    if guard:
        selected = [i for i,q in enumerate(tasks) if i%13==0 or q["id"]=="rook.all.1.2616706"]
        limited = {tasks[i]["id"]:tasks[i]["position"] for i in selected}
        report["interruptions"] = center.boundaries(limited,[b[i] for i in selected],
                                                    candidate/"engine",candidate/"guard")
    return report


def previous():
    original = read(lessons.FIRST)["cases"]
    pref = read(center.ARCHIVE)["cases"]
    extra = read(lessons.OTHER)["cases"]
    models = {}
    for arm in ("previous","lookup","center"):
        original_key = "trial" if arm=="lookup" else arm
        a = pref if arm=="center" else {k:v["players"][original_key] for k,v in original.items()}
        models[arm] = {**a,**{k:v["players"][arm] for k,v in extra.items()}}
    return models


def regression(godot,out,source,controls,entry_build,fit,candidate):
    a,b = [center.batches(d/"engine/checks",controls) for d in (entry_build,candidate)]
    compare(read(center.ARCHIVE)["regression"]["before"],sha(a))
    # The controls include eligible four-piece positions. Re-ordering
    # quiet moves there can change cutoffs, including the node count.
    changed,inputs_for_order,lines,detail = {},{},{},{}
    for i,(q,x,y) in enumerate(zip(controls,a,b)):
        if x==y: continue
        p = q["position"]
        require(len(p["pieces"])==4 and "opening" not in q and q["depth"]==7,"Change outside scope")
        compare([7,7,"",""],[x["depth"],y["depth"],x["stop"],y["stop"]])
        compare(x["tables"][:6],y["tables"][:6])
        compare(x["iterations"][:6],y["iterations"][:6])
        for field in ("line","value","verification","status"): compare(x[field],y[field],q["id"])
        for r in (x,y):
            center.validate(p,r,7)
            for it in r["iterations"]:
                h = sha([p,it["line"]])
                lines[h] = dict(id=h,position=p,moves=it["line"],cost=50)
                detail.setdefault(h,[]).append((p,it))
        inputs_for_order[i] = dict(position=p,choices=x["tables"][6])
        changed[str(i)] = dict(label=q["id"],move=center.name(y["line"][0]),score=y["value"],
                        work=[x["resolutions"],y["resolutions"]],nodes=[x["nodes"],y["nodes"]])
    if changed:
        values = scores(inputs_for_order,entry_build,fit)
        for i,record in inputs_for_order.items():
            order = reordered(record["position"],record["choices"],values)
            compare(order,[primary(v["action"]) for v in b[i]["tables"][6]])
    cells = four.four.table(source/"classic.bin")
    with TemporaryDirectory(dir=out) as temp:
        played = center.advance(godot,Path(temp),list(lines.values()))
        hits = sum(center.confirm(cells,p,it,r,True) for r in played for p,it in detail[r["id"]])
    return dict(n=len(controls),inputs=sha(controls),before=sha(a),after=sha(b),changed=changed,
                lines=len(played),endings=hits,replay=sha(played))


def check(godot,book,baseline,direct,source,trial,entry_build,panel,extra,fit,candidate,out):
    out.mkdir(exist_ok=True)
    parent = center.previous(book,trial,entry_build)
    compare(read(center.RULES)["version"],parent)
    four.four.verified(book,source)
    version = layout(entry_build,fit,candidate,True)
    boards = lessons.development(panel,extra)
    prior = previous()
    controls = list(inputs(read(baseline/"boards.json"),direct))
    compare(587,len(controls))
    guard = regression(godot,out,source,controls,entry_build,fit,candidate)
    print("Controls",guard["changed"],flush=True)
    checks = compare_order(boards,entry_build,fit,candidate,guard=True)
    model,evidence = four.grade(godot,out,four.four.table(source/"classic.bin"),boards,candidate/"engine")
    compare(evidence["decisions"],checks["second"])
    summary = {k:four.summary(boards,m) for k,m in {**prior,"learned":model}.items()}
    changes = {k:disposition(boards,m,model) for k,m in prior.items()}
    for k,v in summary.items(): print(k,v["status"],v["work"],flush=True)
    for k,v in changes.items(): print(k,v["swings"],flush=True)
    save(out/ARCHIVE.name,dict(version=version,panels=[digest(lessons.FIRST),digest(lessons.OTHER)],
        controls=guard,
        checks=checks,results=summary,changes=changes,choices=model,replay=evidence))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","baseline","direct","source","trial","entry_build","panel","extra","fit","candidate","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))
