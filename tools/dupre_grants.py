"""Isolate grant search and the answer delivery test from the signed desktop installation."""
import argparse
from collections import Counter
from pathlib import Path
import shutil

from build_dupre_engine import LIB, SRC, build, checked, files
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_engine_cases import group, resource
from dupre_native_coverage import notation, route_key
from dupre_strategy import PARENT
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grants import OPTIONS, POLICY, ROOT
from run_dupre_wraith_targets import integers
from time_dupre_root_order import PROFILES, configure, stamp

BRANCH = ROOT/"branch.patch"
CONTROLLER = ROOT/"controller.patch"
OBSERVER = ROOT/"observer.patch"
LINES = ROOT/"lines.gd"


def prepare(parent,dest):
    compare(read(PARENT)["source"],sha(files(parent)))
    shutil.copytree(parent,dest)
    apply(dest,BRANCH)
    before,after = files(parent),files(dest)
    compare(["search.cpp","search.hpp","search_wire.cpp"],[k for k,v in after.items() if before.get(k)!=v])
    return sha(after)


def build_trial(godot,out,parent):
    out.mkdir()
    expected = prepare(parent,out/"src")
    a = build(out/"engine",out/"src",godot=godot)
    b = build(out/"guard",out/"src",sanitize=True)
    compare([expected]*2,[a["source"],b["source"]])
    report = dict(parent=read(PARENT)["source"],protocol=digest(POLICY),patch=digest(BRANCH),
                  source=expected,worker=a["worker"]["library"],binary=a["drivers"]["checks"]["binary"])
    save(out/"branch.json",report)
    return report


def engines(folder):
    engine,guard = folder/"engine",folder/"guard"
    data = read(folder/"branch.json")
    a,b = (checked(p,folder/"src") for p in (engine,guard))
    compare([read(PARENT)["source"],digest(POLICY),digest(BRANCH),a["source"],
             a["worker"]["library"],a["drivers"]["checks"]["binary"]],
            [data[k] for k in ("parent","protocol","patch","source","worker","binary")])
    compare(a["source"],b["source"])
    require("-fsanitize=address,undefined" in b["drivers"]["checks"]["flags"],"Missing sanitizer")
    return engine,guard


def stage(godot,out,base,package,engine):
    builds = configure(godot,out,base,package,engine)
    for mode,b in builds.items():
        path = out/mode
        apply(path/"ordered",CONTROLLER)
        apply(path,OBSERVER)
        for name in b["controller"]: b["controller"][name] = digest(path/"ordered"/name)
        b.update(driver=stamp(path),ticket=b["controller"]["ticket.gd"])
    save(out/"builds.json",builds)
    return builds


def confirm_stage(folder,engine,oracle):
    builds = read(folder/"builds.json")
    compare(set(PROFILES),set(builds))
    for mode,b in builds.items():
        target = folder/mode
        other = oracle/mode
        compare([digest(engine/LIB),b["library"]],[b["library"],digest(target/LIB)])
        compare(b["driver"],stamp(target))
        for name,h in b["controller"].items():
            compare([h,h],[digest(target/"ordered"/name),digest(other/"ordered"/name)])
        compare(stamp(other),b["driver"])
        compare(read(oracle/"builds.json")[mode],b)
    return builds


def name(move):
    return notation(move)+("/"+move["grant"] if "grant" in move else "")


def primary(move):
    return route_key(move)[:-1]


def check_prompt(move,t):
    require(not ("promotion" in move and "grant" in move),"Mutually exclusive prompt selections")
    if "grant" not in move: return
    require(move["grant"] in OPTIONS and move["kind"]==1,"Invalid grant")
    first = t["answers"][0]
    compare([t["actor"],"movement_type_grant",move["grant"],True],
            [first[k] for k in ("owner","kind","option","searched")])


def extra(r):
    if "grant_work" not in r: return
    data = r["grant_work"]
    issued = data["prompts"]
    left = issued*len(OPTIONS)-data["choices"]-data["pruned"]
    require(issued>0 and all(v>=0 for v in data.values()),"Invalid grant counts")
    require(left>=0 and (not left or r["stop"] in ("clock","work")),"Unaccounted grant")
    require(not any("movement_type_grant" in k for k in r["assumptions"]["choices"]),"Grant used policy")


def advance(godot,out,jobs):
    outputs = []
    for i in range(0,len(jobs),96):
        outputs.extend(integers(group(godot,out/("lines"+str(i)),jobs[i:i+96],resource(LINES))))
    compare([r["id"] for r in jobs],[r["id"] for r in outputs])
    for task,row in zip(jobs,outputs):
        compare(len(task["moves"]),len(row["turns"]))
        for m,t in zip(task["moves"],row["turns"]): check_prompt(m,t)
        compare(row["position"]["battle"]["result"],row["result"])
        compare(task["position"]["random_states"],row["position"]["random_states"])
    return outputs


def replay(godot,out,lines):
    jobs = [dict(id=k,position=p,moves=it["line"],cost=50,old=old) for k,(p,it,old) in lines.items()]
    rows = advance(godot,out,jobs)
    for row in rows:
        it = lines[row["id"]][1]
        compare(int(it["score"]),row["score"],row["id"])
    options = Counter(m["grant"] for req in jobs for m in req["moves"] if "grant" in m)
    return dict(lines=len(rows),commands=sum(r["work"] for r in rows),inputs=sha(jobs),grants=dict(options),
                outcomes=sha(rows))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--parent",type=Path,default=SRC)
    args = parser.parse_args()
    print(build_trial(args.godot.resolve(),args.out.resolve(),args.parent.resolve()))
