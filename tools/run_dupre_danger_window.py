"""Post-trial work diagnostic. Reuse the locked reference and give no new timing credit."""
import argparse
from pathlib import Path

from dupre_supplement import digest, invoke, move, require, save, sha
from grade_dupre_danger import locked
from grade_dupre_m4 import write_scorecard
from run_dupre_challenger import stable
from run_dupre_danger import PROBE as UNFILTERED, check, protocol, schedule

PROBE = "res://tools/dupre_danger_window.gd"


def compare(a,b):
    x,y = a["search"],b["search"]
    before,after = x["extension"],y["extension"]
    require(a["played"]==b["played"],"Different played move")
    for field in ("legal","depth","attempted","verification","status","value","line","vetoes",
                  "cutoffs","nodes","leaves","promotion_work","policy_choices","assumptions"):
        require(x[field]==y[field],"Changed "+field)
    require(before["tested"]==after["tested"]+y["skipped"],"Missing leaf")
    saved = before["resolutions"]-after["resolutions"]
    require(saved==x["resolutions"]-y["resolutions"]>=0,"Different primary work")
    prior,now = x["root_rows"],y["root_rows"]
    require(len(prior)==len(now),"Missing roots")
    weaker = 0
    for u,v in zip(prior,now):
        if u!=v:
            require(u["bound"]==v["bound"]=="upper" and u["value"]<=v["value"]<=y["value"],
                    "Changed exact value or inconsistent bound")
            weaker += 1
    require(stable(x["iterations"][:2])==stable(y["iterations"][:2]),"Changed shallow result")
    result = dict(move=move(b["played"]),value=y["value"],depth=y["depth"],line=y["line"],
                  checked=before["tested"],skipped=y["skipped"],weaker=weaker,
                  work=x["resolutions"],window=y["resolutions"],tries=before["resolutions"],
                  remaining=after["resolutions"])
    if "follow" in a: result["follow"] = compare(a["follow"],b["follow"])
    return result


# Selected after seeing the work counts. Pair a new tactical save and the
# previous Cannon regression with two slower boards and two cost controls.
FOCUS = ("net_1_white","cannon158","wraith42","italian","giant22","block_2_white")


def timing(godot,folder,panel,full):
    trials = {}
    arms = [("danger",UNFILTERED),("window",PROBE)]
    for i,label in enumerate(("fixed1","fixed2","seven1","seven2","seven3")):
        ms,work = (-1,840) if i<2 else (7000,-1)
        trials[label] = {}
        names = FOCUS[i:]+FOCUS[:i]
        for arm,script in (arms if i%2==0 else arms[::-1]):
            dest = folder/(label+"."+arm)
            dest.mkdir()
            batch = [dict(panel[n],id=n+".danger",arm="danger",depth=3,staged=False,
                          work=work,ms=ms) for n in names]
            rows = invoke(godot,dest,"play",batch,script=script)
            check(rows,batch)
            samples = {}
            for n,r in zip(names,rows):
                s = r["search"]
                expected = full[r["id"]]["search"]
                for it,ref in zip(s["iterations"],expected["iterations"]):
                    require(it["line"]==ref["line"] and it["score"]==ref["score"],"Changed iteration")
                if "pair" in s:
                    for field in ("prior","alternative"):
                        require(s["pair"][field] in expected["root_rows"],"Changed partial score")
                samples[n] = dict(move=move(r["played"]),played=r["played"],elapsed_us=r["elapsed_us"],
                                  work=s["resolutions"],depth=s["depth"],status=s["status"],stop=s["stop"],
                                  checked=s["extension"]["tested"],skipped=s.get("skipped",0),
                                  stable=sha(stable(r)))
            if i==1:
                require(stable(samples)==stable(trials["fixed1"][arm]),"Changed fixed repeat")
            trials[label][arm] = samples
            print(label,arm,"checked",flush=True)
    return trials


def measure(godot,out,folder):
    spec,panel,runs,commits = locked(godot,out)
    folder.mkdir(parents=True)
    tasks = [r for r in schedule(panel,"full",-1,-1) if r["arm"]=="danger"]
    tools = {p.name:digest(p) for p in [Path(__file__),Path(PROBE[6:])]}
    save(folder/"protocol.json",dict(reference=sha(spec),tools=tools,focus=list(FOCUS),
         rule="Post-hoc cost pilot. Two fixed 840 repeats, three serial seven-second repeats "
              "with arm order reversed on the middle run. Compare completed lines against the full reference."))
    rows = invoke(godot,folder,"play",tasks,script=PROBE)
    check(rows,tasks)
    cases = {}
    for row in rows:
        name = row["id"].split(".")[0]
        result = compare(runs["full"][row["id"]],row)
        cases[name] = result
        print(name,result["work"],result["window"],result["skipped"],flush=True)
    trials = timing(godot,folder,panel,runs["full"])
    require(spec==protocol(godot,panel) and all(digest(Path("tools")/n)==v for n,v in tools.items()),
            "Changed diagnostic build")
    write_scorecard(folder/"window.json",dict(protocol=sha(spec),reference=commits["full"],tools=tools,
                    inputs=sha(tasks),outputs=sha(rows),comparison=cases,
                    cases={n:[dict(trial=label,arm=arm,**samples[n]) for label,both in trials.items()
                              for arm,samples in both.items()] for n in FOCUS}))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.out.resolve(),args.report.resolve())
