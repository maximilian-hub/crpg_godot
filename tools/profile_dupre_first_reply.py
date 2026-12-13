"""Profile the prefix of Dupre's ordinary breadth search. Run from the game root."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from compare_dupre_completion import load_case, read_trial
from compare_dupre_live_schedules import PANEL
from compare_dupre_quiescence_bounds import reject_partial_as_exact
from review_dupre_matches import key


CASES = [next(c for c in PANEL if c[0] == n) for n in ("quarterly50","necro42","wraith","charge")]
CAP = 24


def move(origin, target, kind=0):
    return dict(kind=kind, **{"from":origin}, target=target, path=[] if kind else [target])


WATCH = {"wraith":[move([0,4],[1,3]),move([0,3],[1,2])],
         "charge":[move([0,4],[6,4],1),move([0,4],[1,3])]}


def clocks(events):
    """Cumulative cooperative wait + exclusive wall/active per phase, in microseconds."""
    if not events or events[0] != [0,"clear_thought"] or events[-1][1] != "end_thought":
        raise ValueError("Missing think boundaries")
    wall, active, wait_at = Counter(), Counter(), [0]
    phase, waiting = "", False
    for (t,label),(end,_) in zip(events,events[1:]):
        if end < t: raise ValueError("Nonmonotonic clock")
        if label == "suspend":
            if waiting: raise ValueError("Nested suspension")
            waiting = True
        elif label == "resume":
            if not waiting: raise ValueError("Unmatched resume")
            waiting = False
        else:
            if waiting: raise ValueError("Computation during suspension")
            phase = label
        wall[phase] += end-t
        wait_at.append(wait_at[-1] + (end-t if waiting else 0))
        if not waiting: active[phase] += end-t
    if waiting: raise ValueError("Unclosed suspension")
    return wall,active,wait_at


def analyze(r):
    events,rows,windows = r["events"],r["trace"],r["windows"]
    wall,active,wait = clocks(events)
    p = r["performance"]
    good = lambda row: row["valid"] and row["complete"]
    if (len(rows) != len(windows) or len(rows) != p["evaluated_reply_count"]
            or sum(map(good,rows)) != p["covered_reply_count"] or not r["restored_rng"]
            or p["invalid_root_candidates"] or r["completion_schedule"] != 0 or r["reply_batch"] != 4
            or p["backend"] != "classic_core" or p["quiescence_bounds_enabled"] or r["book_enabled"]):
        raise ValueError("Reply counts or settings mismatch")
    reject_partial_as_exact(r)
    def stamp(i):
        t = events[i][0]
        return dict(wall=t, active=t-wait[i], wait=wait[i])
    samples = []
    previous = -1
    for row,(i,j,nodes) in zip(rows,windows):
        if (not previous < i < j or events[i][1] != "attempt" or events[j][1] != "between_replies"):
            raise ValueError("Bad reply window")
        a,b = stamp(i),stamp(j)
        samples.append(dict(row, start=a, end=b, work=b["active"]-a["active"],nodes=nodes))
        previous = j
    first = next((s for s in samples if good(s) and s["forcing"]),None)
    starts = {label:i for i,(_,label) in enumerate(events) if label in ("ranking","selection","root_setup","reply_search")}
    def period(start,end):
        a,b = stamp(starts[start]),stamp(starts[end])
        return {k:b[k]-a[k] for k in a}
    # The production finalize hook also runs when the screen times out.
    screen = r["forcing_end"]
    if events[screen["event"]][1] != "end_forcing_pass": raise ValueError("Missing screen boundary")
    in_screen = [s for s,(_,j,_) in zip(samples,windows) if j < screen["event"]]
    incomplete_roots = [c for c in screen["roots"] if not c["screen_complete"] and c["phase"] not in ("complete","refuted")]
    return dict(first=first, samples=samples, phases_active=dict(active), phases_wall=dict(wall),
                ranking=period("ranking","selection"), selection=period("selection","root_setup"),
                preparation=period("root_setup","reply_search"), start_search=stamp(starts["reply_search"]),
                screen_work=sum(s["work"] for s in in_screen), screen_attempts=len(in_screen),
                screen_unfinished_roots=len(incomplete_roots), screen_closed=not incomplete_roots,
                covered=p["covered_reply_count"], selected=r["selected"], verified=not p["unverified"])


def summarize(out, repeats):
    report = {}
    for name,stem,frame in CASES:
        def read(tag): return json.loads((out/f"{name}.{tag}.json").read_text())
        fixed,ref = read("fixed"),read("reference")
        for field in ("trace","selected","candidates","legal"):
            if fixed[field] != ref[field]: raise ValueError(f"{name}: instrumentation changed {field}")
        if len(fixed["trace"]) != CAP or not all(r["valid"] and r["complete"] for r in fixed["trace"]):
            raise ValueError("Incomplete fixed-work comparison")
        fixed_stats = analyze(fixed)
        audits = {}
        if name in WATCH:
            audit = read("audit")
            audits = {key(a):a for a in audit["audit"]}
            if (audits.keys() != {key(a) for a in WATCH[name]} or audit["source"] != fixed["source"]
                    or any(a["unsettled"] or a["loss"] for a in audits.values())):
                raise ValueError("Tactical control is missing, unsettled or losing")
            left,right = [audits[key(a)] for a in WATCH[name]]
            if name == "wraith":
                if (left["floor"][3] != 1 or right["floor"][3] != 2
                        or key(left["material_reply"]) != key(move([1,2],[0,0]))):
                    raise ValueError("The Wraith retreat no longer exposes the a8 rook")
            elif (left["floor"],right["floor"]) != ([2,1,4,2],[3,1,-5,2]):
                raise ValueError("Minotaur Charge/retreat immediate HP/material trade changed")
        cases = []
        for i in range(repeats):
            timed,plain = read(f"first-reply.{i}"),read(f"recorded.{i}")
            for t in (timed,plain):
                if (t["source"] != {"record":stem,"frame":frame} or t["legal"] != ref["legal"]
                        or t["limits"][0] != 5000 or t["performance"]["budget_usec"] != 5_000_000
                        or t["performance"]["invalid_root_candidates"] or t["completion_schedule"] != 0
                        or key(t["selected"]) not in {key(a) for a in ref["legal"]}):
                    raise ValueError("Not a comparable five-second run")
            if (timed["limits"] != plain["limits"] or timed["seed"] != ref["seed"]
                    or plain["seed"] != ref["seed"] or not plain["restored_rng"]):
                raise ValueError("Search limits or seed changed")
            stats = analyze(timed)
            completed = [r for r in timed["trace"] if r["valid"] and r["complete"]]
            n = min(CAP,len(completed))
            if completed[:n] != ref["trace"][:n]: raise ValueError("Timed trace diverged from fixed reference")
            stats["plain_covered"] = plain["performance"]["covered_reply_count"]
            stats["plain_selected"] = plain["selected"]
            stats["watched"] = []
            for k,a in audits.items():
                witness = a["material_reply"]
                mine = [s for s in stats["samples"] if key(s["root"])==k and s["valid"] and s["complete"]]
                found = next((s for s in mine if witness and s["piece"]==witness["piece_id"] and key(s)==key(witness)),None)
                stats["watched"].append(dict(action={f:a[f] for f in ("kind","from","target","path")},
                    first_completed=mine[0]["end"] if mine else None,
                    material_witness=found["end"] if found else None, selected=k==key(timed["selected"])))
            cases.append(stats)
        scan = read("threat-scan")
        ss = scan["rows"]
        if (scan["source"] != fixed["source"] or [r["reuse"] for r in ss] != [False,True,True,False]
                or not all(r["matches"] and r["scans"] == len(ref["legal"]) and r["checks"]==ss[0]["checks"]
                           and (r["wrappers"] <= r["scans"] if r["reuse"] else r["wrappers"] == r["checks"]) for r in ss)):
            raise ValueError("Threat counts, query coverage or conversion counts changed")
        report[name] = dict(trials=cases,fixed=fixed_stats,audit=list(audits.values()),scan=ss,
                            policy=fixed["policy_components"],candidate=fixed["candidate_components"])
        def med(fn):
            v = [fn(t) for t in cases if fn(t) is not None]
            return round(median(v)/1000) if v else None
        print(name, "first completed forcing ms (wall/active):",
              [med(lambda t:t["first"]["end"][k] if t["first"] else None) for k in ("wall","active")],
              "reached:",sum(t["first"] is not None for t in cases),"/",len(cases))
    return report


def scan_trials(out, godot):
    for name,_,_ in CASES:
        r = read_trial([godot,"--headless","--path",".","--log-file",str(out/"engine.log"),
                        "--script","res://tools/benchmark_dupre_fixture.gd","--","--fixture="+str(out/f"{name}.fixture.json"),
                        "--mode=threat-scan"])
        (out/f"{name}.threat-scan.json").write_text(json.dumps(r))

def run(args):
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if any(out.iterdir()) or args.repeats < 1:
        raise ValueError("Use an empty directory and a positive trial count")
    def trial(name, tag, mode, *opts):
        r = read_trial([args.godot,"--headless","--path",".","--log-file",str(out/"engine.log"),
                        "--script","res://tools/benchmark_dupre_fixture.gd","--","--fixture="+str(out/f"{name}.fixture.json"),
                        "--mode="+mode,"--completion=breadth","--quiescence-bounds=off",*opts])
        (out/f"{name}.{tag}.json").write_text(json.dumps(r,separators=(",",":")))
        print(name,tag,r.get("performance",{}).get("covered_reply_count",""),flush=True)
    for name,stem,frame in CASES:
        (out/f"{name}.fixture.json").write_text(json.dumps(load_case(name,stem,frame)))
        if name in WATCH:
            selected = out/f"{name}.choices.json"
            selected.write_text(json.dumps(WATCH[name]))
            trial(name,"audit","audit","--audit-choices="+str(selected))
        trial(name,"fixed","first-reply",f"--reply-budget={CAP}","--profile=1")
        trial(name,"reference","schedule",f"--reply-budget={CAP}","--schedule=breadth","--trace=1")
    for i in range(args.repeats):
        for j,(name,_,_) in enumerate(CASES[i%len(CASES):]+CASES[:i%len(CASES)]):
            modes = ["first-reply","recorded"]
            for mode in modes if (i+j)%2 == 0 else reversed(modes):
                trial(name,f"{mode}.{i}",mode,"--budget-ms=5000")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--godot")
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--summarize",action="store_true")
    p.add_argument("--scan-only",action="store_true",help="Add isolated threat scan measurements to an existing timing run")
    args = p.parse_args()
    if not args.summarize:
        if not args.godot: p.error("Supply --godot to run trials")
        if not args.scan_only: run(args)
        scan_trials(args.out.resolve(),args.godot)
    (args.out/"summary.json").write_text(json.dumps(summarize(args.out,args.repeats),indent=2))
