"""Keep a real CPU's visit memory local to its committed actions and game."""
from pathlib import Path

from build_dupre_loops import ROOT, MEMORY, layout
from check_dupre_loop_limits import ARCHIVE as LIMITS, sole
from check_dupre_native import compare
from dupre_book_play import args_of, arguments, launch, tasks
from dupre_loops import CAPACITY, SCRIPT, command, compare_decisions, hinted
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_pair_trial import MODULE, stage
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_wraith_targets import integers

DRIVER = ROOT/"ownership.gd.in"
ARCHIVE = ROOT/"ownership.json"


def exercise(godot,base,package,book,trial,out):
    cfg = stage(godot,base,package,book,trial,out,[MEMORY])
    results = {}
    for mode,c in cfg.items():
        jobs = tasks({s:sole(s) for s in ("white","black")},c)
        rows,_ = launch(godot,out,mode,"ownership",DRIVER,jobs)
        rows = stable(rows)
        compare([t["id"] for t in jobs],[r["id"] for r in rows])
        for r in rows:
            k = r["id"]
            one,two = r["commits"]
            compare(one,two)
            compare(k,one["color"])
            compare(True,r["cancel"])
            compare([command(one)]*CAPACITY,r["tried"])
            q = dict(request(k,r["public"],c["depth"]),target=c["target"])
            after = hinted(q,r["tried"])
            before,repeat = run_search(trial/"engine/checks",[q,after])
            for output,forecast in ((before,r["prior"]),(repeat,r["forecast"])):
                require(output["depth"]>=4 and not output["stop"] and output["value"]>-990000,
                        k+" failed defense")
                expected = dict(output,legal=len(output["tables"][0]))
                expected.pop("tables")
                compare(integers(expected),forecast)
                compare({v:t for v,t in command(one)["action"].items() if v!="color"},forecast["line"][0])
            compare_decisions(after,before,repeat,{})
        results[mode] = dict(inputs=sha(jobs),answers=sha(rows),played=len(rows)*2,
                             dropped=len(rows),remembered=len(rows)*CAPACITY)
    return results


def check(godot,base,package,book,trial,out):
    version = layout(book,trial)
    compare(version,read(LIMITS)["version"])
    results = exercise(godot,base,package,book,trial,out)
    record = dict(tool=digest(Path(__file__)),module=digest(MODULE),driver=digest(DRIVER),history=digest(SCRIPT),
                  limits=digest(LIMITS),version=version,results=results,stage=read(out/"builds.json"))
    save(out/ARCHIVE.name,record)
    print(results)


if __name__=="__main__":
    cli = arguments(__doc__)
    cli.add_argument("--trial",type=Path,required=True)
    args = cli.parse_args()
    godot,base,package,book,_,out = args_of(args)
    check(godot,base,package,book,args.trial.resolve(),out)
