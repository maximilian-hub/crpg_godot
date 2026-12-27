"""Exercise the book and visit history on the same staged Advanced CPU, in both colors."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_horizon import replace
from check_dupre_advanced_targets import inspect_pair
from check_dupre_loop_limits import sole
from check_dupre_loop_memory import DRIVER as HISTORY
from check_dupre_native import compare
from dupre_advanced_arena import MODES,SIDES,driver,run,task
from dupre_advanced_budget import settings
from dupre_advanced_package import ROOT,attest
from dupre_book_play import DRIVER as BOOK,MODES as SWITCHES,REPORT,boards
from dupre_loops import CAPACITY,command,hinted
from dupre_native_controls import position,unit
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_supplement import digest,move,read,require,save,sha
from run_dupre_challenger import stable
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"ownership-checked.json"


def exercises(direct,pace):
    book,history = [],[]
    starts = boards(direct)
    for side in SIDES:
        label = "classic.classic."+("start" if side=="white" else "e2e4")
        q = task(label,starts[label],"advanced",pace,90210,book=True,length=2)
        compare(side,q["position"]["current_turn"])
        book.extend(dict(q,id=label+"."+s,trial=s) for s in SWITCHES)
        p = sole(side)
        # One safe move. Check both the solved endgame and the same
        # defense just beyond its boundary, with an extra enemy knight.
        white = side=="white"
        added = unit("knight","black" if white else "white",0 if white else 7,6,has_moved=True)
        extra = position(side,sorted(p["pieces"]+[added],key=lambda v:v["coordinate"]))
        for tag,state in (("exact",p),("play",extra)):
            history.append(task(tag+"."+side,state,"advanced",pace,90210,length=3))
    return book,history


def script(path,source):
    code = replace(source.read_text(),"<player>",str(path/"advanced.gd"))
    code = code.replace("Guard.Ticket","Advanced.Ticket")
    mark = "start: ChessCoreState) -> Dictionary:"
    code = replace(code,mark,mark+'\n\tcpu.set_random_seed(int(item.context.seed))')
    if source==BOOK:
        before = "\tvar initial: Dictionary"
        code = replace(code,before,"\tvar observed = cpu.brain\n"+before)
        before = "\t\t_damage(job,action)"
        code = replace(code,before,'\t\t_require(job.tried.is_empty() and observed.recent.is_empty(),"provisional history")\n'+before)
        before = "\t\t\tvar line := []"
        code = replace(code,before,'\t\t\t_require(observed.previous_routes(job.visit_key).size()==1,"book commitment lost")\n'+before)
        before = "\tresult.commits = recorded.size()"
        code = replace(code,before,'\t_require(observed.recent.is_empty(),"history survived cancel or reload")\n'+before)
    output = path/"exercise.gd"
    output.write_text(code)
    return output


def forecasts(exe,rows,pace,*,confirmed):
    for t in rows:
        k = t["id"]
        tag,side = k.split(".")
        first,last = t["commits"]
        compare([side,first,True,[command(first)]*CAPACITY],[first["color"],last,t["cancel"],t["tried"]])
        q = dict(request(k,t["public"]),**settings()[pace])
        plain,repeated = run_search(exe,[q,hinted(q,t["tried"])])
        # A sole defense can leave no alternative to probe. The chosen
        # algorithm comes from the worker, even when telemetry is absent.
        inspect_pair(plain,repeated,t["tried"],confirmed=confirmed)
        for r,f in ((plain,t["prior"]),(repeated,t["forecast"])):
            table = r.get("tablebase")
            compare(["completed","",tag=="exact",0 if tag=="exact" else 9],
                    [r["status"],r["stop"],bool(table),r["depth"]])
            legal = len(table["routes"]) if table else len(r["tables"][0])
            if table: table.pop("routes")
            expected = {k:v for k,v in r.items() if k!="tables"}
            compare(integers(dict(expected,legal=legal)),f)
            compare({k:v for k,v in command(first)["action"].items() if k!="color"},r["line"][0])


def check(godot,book,table,build,package,direct,out):
    manifest = attest(godot,book,table,build,package)
    require(manifest["tested"]["memory"],"This check requires visit history")
    out.mkdir(exist_ok=True)
    results = {}
    for pace in MODES:
        tests = {}
        for source,jobs in zip((BOOK,HISTORY),exercises(direct,pace)):
            with TemporaryDirectory(dir=out) as folder:
                path = Path(folder)
                rig = driver(path,"advanced",{"advanced":package})
                code = script(path,source)
                run(godot,code,jobs,path)
                rows = stable(integers(read(path/"out.json")))
            compare([q["id"] for q in jobs],[t["id"] for t in rows])
            stamp = dict(driver=digest(source),jobs=sha(jobs),answers=sha(rows),arena=rig)
            if source==BOOK:
                originals = read(REPORT)["panels"]
                for job,t in zip(jobs,rows):
                    s = job["trial"]
                    compare([s,int(s in ("normal","retry"))],[t["trial"],t["commits"]])
                    if s=="during": continue
                    ref = originals[job["id"].rsplit(".",1)[0]]
                    compare([ref["family"],ref["ordinary"]],[t["family"],move(t["chosen"])])
                    require(t["depth"] in (5,6),"Unexpected book credit")
                tests["book"] = dict(stamp,n=len(rows),executed=sum(t["commits"] for t in rows),
                                     depths=Counter(str(t["depth"]) for t in rows if "depth" in t))
            else:
                forecasts(build/"engine/checks",rows,pace,
                          confirmed="confirmed" in manifest["tested"]["components"])
                tests["history"] = dict(stamp,n=len(rows),executed=len(rows)*2,dropped=len(rows),
                                        remembered=sum(len(t["tried"]) for t in rows))
        results[pace] = tests
        print(pace,len(SWITCHES),"book states in each color",tests["history"]["n"],"revisits",flush=True)
    save(out/ARCHIVE.name,dict(script=digest(Path(__file__)),release=package.name,
                               controller=manifest["controller"],results=results))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","table","build","package","direct","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))
