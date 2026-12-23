"""Try the escape comparison only once the engine can use a partial pair."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import request
from dupre_native_depth import compile_checks, run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_limits import ROOT, positions, stage
from dupre_wraith_targets import apply, fingerprint
from probe_dupre_wraith_order import ARCHIVE as EARLY, CONTROL, compare_order, safety, variations
from run_dupre_wraith_limits import guard

PATCH = ROOT/"pair.patch"
ARCHIVE = ROOT/"pair.json"


def candidate(folder):
    src = stage(folder)
    compare(read(CONTROL)["build"]["source"],fingerprint(src))
    apply(src,PATCH)
    return src


def check(folder,control,compiler,boards,panel,truth,extra,before,after):
    old = read(EARLY)
    compare(old["extra"],sha(extra))
    truth.update({r["id"]:r for r in extra})
    variations_only = variations(panel)
    tasks = [request(k,p) for k,p in variations_only.items()]
    exe = folder/"checks"
    compare(compiler["compiler"]["binary"],digest(exe))
    before.update(zip(variations_only,run_search(control,tasks)))
    after.update(zip(variations_only,run_search(exe,tasks)))
    panel.update(variations_only)
    compare(old["inputs"],sha(panel))
    compare(old["before"],sha(before))
    changed = compare_order(control,exe,panel,truth,before,after)
    compare([after[k] for k in changed],run_search(folder/"sanitized",[request(k,panel[k]) for k in changed]))
    compare(read(CONTROL)["guard"],guard(exe,boards,truth))
    risk = safety(control,exe,panel,truth,before,after)
    data = dict(build=compiler,files={str(f):digest(f) for f in
                (PATCH,EARLY,Path("tools/probe_dupre_wraith_pair.py"))},
                inputs=sha(panel),positions=len(panel),after=sha(after),changed=changed,risk=risk)
    save(folder/"pair.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    print(sum(len(r["saves"]) for r in risk.values()),"new saves,",
          sum(len(r["losses"]) for r in risk.values()),"new losses")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",type=Path,required=True)
    base = parser.parse_args().build.resolve()
    require(Path.cwd() not in base.parents and base!=Path.cwd(),"Use the offline build")
    compare(read(EARLY),read(base/"ordering/order.json"))
    compare(read(CONTROL)["build"]["compiler"]["binary"],digest(base/"checks"))
    out = base/"pair"
    out.mkdir()
    src = candidate(out)
    exe,flags = compile_checks(out,src)
    compile_checks(out,src,True)
    boards = {r["id"]:r for r in read(base/"inventory/grade.out")}
    panel = positions(boards)
    truth = {r["id"]:r for r in read(base/"safety/grade.out")}
    compare(read(CONTROL)["reference"]["oracle"],sha(truth))
    extra = read(base/"ordering/safety/grade.out")
    trials = [request(k,p) for k,p in panel.items()]
    a,b = (dict(zip(panel,run_search(e,trials))) for e in (base/"checks",exe))
    check(out,base/"checks",dict(compiler=flags,source=fingerprint(src)),boards,panel,truth,extra,a,b)
