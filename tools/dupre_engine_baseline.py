"""Reconstruct the last search research build separately from the editable engine.

The historical patch stack is only needed to reproduce an earlier experiment.
Normal development compiles the C++ sources in tools/dupre_engine/src directly.
"""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import ROOT, build, checked, files
from check_dupre_native import compare
from dupre_deeper import ROOT as DEPTH, apply, fingerprint, inputs, source, stage
from dupre_deeper_order import ROOT as ORDER, VARIANTS, long_jobs, run, trial
from dupre_deeper_timed import W, prior
from dupre_pace import ROOT as PACE, TARGETS, WORK
from dupre_supplement import digest, read, save, sha

LOCK = ROOT/"baseline.json"


def engine(folder):
    """Apply the exact previous experiments in a clean temporary tree.
    Each checkpoint must match before another change is allowed."""
    folder.mkdir()
    source(folder/"five")
    src = stage(folder)
    expected = read(DEPTH/"checks.json")["equivalent"]
    compare(expected["source"],fingerprint(src))
    for patch in VARIANTS["pv"]: apply(src,ORDER/(patch+".patch"))
    compare(read(ORDER/"work.json")["builds"]["pv"]["source"],fingerprint(src))
    pace = read(WORK)
    selected = [(pace["parent"],pace["arm"])]
    while selected[-1][0]!="order":
        rule = read(DEPTH/selected[-1][0]/"protocol.json")
        selected.append((rule["parent"],rule["reference"]))
    compare(("order","pv"),selected.pop())
    for name,arm in reversed(selected):
        base = DEPTH/name
        for patch in read(base/"protocol.json")["arms"][arm]: apply(src,base/patch)
        compare(read(base/"work.json")["builds"][arm]["source"],fingerprint(src))
    apply(src,PACE/"pace.patch")
    compare(pace["build"]["source"],fingerprint(src))
    dst = folder/"standalone"
    dst.mkdir()
    for name in files(src): shutil.copyfile(src/name,dst/name)
    shutil.copyfile(W/"worker.hpp",dst/"worker.hpp")
    prior.substitute(W/"worker.cpp",dst/"worker.cpp",[("&job->searched);","&job->searched, true, true);")])
    compare(read(PACE/"clock.json")["builds"]["maximum"]["worker"],digest(dst/"worker.cpp"))
    return dst


def qualify(godot,out):
    """Prove a clean rebuild from the editable layout, including the real worker."""
    src = engine(out)
    folder = out/"build"
    build(folder,src,godot=godot)
    info = checked(folder,src)
    parent = read(WORK)
    clock = read(PACE/"clock.json")
    compare(parent["build"]["compiler"],info["drivers"]["checks"])
    compare(clock["builds"]["maximum"]["library"],info["worker"]["library"])
    _,boards = inputs(godot,out)
    compare(read(DEPTH/"baseline.json")["inputs"],sha(boards))
    before = trial(folder/"checks",boards)
    compare(parent["shallow"],sha(before))
    requests = {t["id"]:t for t in long_jobs(boards)}
    compare(sha(requests),parent["inputs"])
    profiles = {}
    for label,target in TARGETS.items():
        rows = run(folder,[dict(t,target=target) for t in requests.values()])
        result = dict(zip(requests,rows))
        compare(parent["profiles"][label]["rows"],sha(result))
        profiles[label] = sha(result)
        save(out/(label+".json"),result)
    save(out/"five.json",before)
    evidence = dict(phase="3d.3f.5",parent=digest(WORK),clock=digest(PACE/"clock.json"),
                    inputs=sha(boards),shallow=sha(before),profiles=profiles,build=info)
    if LOCK.exists(): compare(read(LOCK),evidence)
    save(out/"baseline.json",evidence)
    return evidence


def verified(out):
    known = read(LOCK)
    compare(known,read(out/"baseline.json"))
    compare(known["build"],checked(out/"build",out/"standalone"))
    compare(known["inputs"],sha(read(out/"boards.json")))
    compare(known["shallow"],sha(read(out/"five.json")))
    for name,h in known["profiles"].items(): compare(h,sha(read(out/(name+".json"))))
    return known


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--godot",required=True,type=Path)
    args = parser.parse_args()
    print(qualify(args.godot.resolve(),args.out.resolve())["build"]["source"])
