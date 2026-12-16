"""Summarize rendered Wraith windows and replay captured evaluator inputs."""
import argparse
import hashlib
import json
from math import ceil
from pathlib import Path
from statistics import median
import subprocess

from summarize_dupre_trace import summarize


def q(values, p):
    return sorted(values)[ceil(len(values)*p)-1]


def records(path, prefix):
    raw = path.read_text()
    if "SCRIPT ERROR" in raw:
        raise ValueError(f"{path}: script error")
    return [json.loads(line[len(prefix):]) for line in raw.splitlines() if line.startswith(prefix)]

def verify_watch(history, logs):
    old, = [t for t in records(history,"TRACE ") if t["run"]==2 and t["pair_screen"]]
    def through(t):
        labels = [s for _,s in t["events"] if s not in ("suspend","resume")]
        cuts = [i for i,s in enumerate(labels) if s=="extension_static"]
        return labels[:cuts[165]+1]
    old_intervals = [b-a for (a,s),(b,e) in zip(old["events"],old["events"][1:]) if s=="extension_static" and e=="extension_bookkeeping"]
    assert old_intervals.index(max(old_intervals))==165
    matched = 0
    for log in logs:
        rendered = {t["run"]:t for t in records(log,"TRACE ")}
        for p in records(log,"LEAVES "):
            if "watch" not in p["data"]["fixtures"]: continue
            assert through(old)==through(rendered[p["run"]])
            matched += 1
    assert matched
    print("Historical evaluation 166:",max(old_intervals)/1000,"ms;",matched,"reconstructed phase prefixes match (not a historical board hash)")

def analyze(path, fixtures):
    traces = records(path, "TRACE ")
    profiles = {r["run"]:r["data"] for r in records(path, "LEAVES ")}
    if not traces or len(traces)%4 or [t["run"] for t in traces] != list(range(len(traces))):
        raise ValueError("Incomplete comparison")
    if profiles and set(profiles) != set(range(len(traces))):
        raise ValueError("Missing profiles")
    # Check that the balanced run order was followed (either starting arm).
    start = traces[0]["pair_screen"]
    result = []
    for t in traces:
        assert t["pair_screen"] == (start ^ (t["run"]%4 in (1,2)))
        assert t["fixture"]=="wraith42" and t["budget_msec"]==7000 and t["attack_masks"]
        assert t["display"] != "headless" and t["gpu"] and not t["book_hit"] and t["invalid"]==0
        times = [b-a for (a,s),(b,e) in zip(t["events"],t["events"][1:]) if s=="extension_static" and e=="extension_bookkeeping"]
        if not times: raise ValueError("No evaluated follow-ups")
        r = summarize(t)
        result.append(r)
        phase = r["max_phase_segment_ms"]
        print(path.name,r["run"],"pair" if r["pair_screen"] else "ref",r["action"][2],
              "replies",r["covered"],"p95/p99/slice ms",r["p95_ms"],r["p99_ms"],r["longest_slice"],
              "worst leaf ms/ordinal",max(times)/1000,times.index(max(times))+1,
              "largest phase",max(phase,key=phase.get))
        if profiles:
            prof = profiles[r["run"]]
            rows = prof["rows"]
            if len(rows) != len(times): raise ValueError("Intervals and profile calls differ")
            for i,row in enumerate(rows):
                assert row["ordinal"] == i+1 and sum(row["stages"].values()) <= row["total"] <= times[i]
            for tag,f in prof["fixtures"].items():
                digest = hashlib.sha256(json.dumps([f["perspective"],f["position"]],sort_keys=True,separators=(",",":")).encode()).hexdigest()
                if digest in fixtures:
                    assert fixtures[digest]["sample"]["actions"]==f["sample"]["actions"] and fixtures[digest]["sample"]["score"]==f["sample"]["score"]
                fixtures[digest] = f
                print(" ",tag,digest[:12],f["sample"])
            print(" action generation share",round(sum(row["stages"].get(k,0) for row in rows for k in ("own_mobility","enemy_mobility"))/sum(row["total"] for row in rows),3))
    for armed in (False,True):
        rows = [r for r in result if r["pair_screen"]==armed]
        print(" ",path.name, "pair" if armed else "ref","medians",*[round(median(r[k] for r in rows),2) for k in ("p95_ms","p99_ms","longest_slice","covered")])
    return result


def replay(fixtures, folder, godot):
    folder.mkdir(parents=True,exist_ok=False)
    source = folder/"fixtures.json"
    source.write_text(json.dumps(fixtures))
    run = subprocess.run([godot,"--headless","--path",".","--log-file",str(folder/"engine.log"),"--script",
                          "res://tools/replay_dupre_leaf.gd","--",str(source)],capture_output=True,text=True,check=True,timeout=120)
    if "SCRIPT ERROR" in run.stdout+run.stderr: raise ValueError(run.stderr[-2000:])
    rows, = records(folder/"engine.log","REPLAY ")
    assert rows.keys()==fixtures.keys()
    for id,rr in rows.items():
        assert len(rr)==25
        t = [r["total"]/1000 for r in rr]
        print(" cold-position replay",id[:12],"median/p95/max ms",median(t),q(t,.95),max(t))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("logs",nargs="+",type=Path)
    p.add_argument("--godot")
    p.add_argument("--replay-out",type=Path)
    p.add_argument("--historical",type=Path,help="Optional original window.log with the 109-ms run 2")
    args = p.parse_args()
    fixtures = {}
    if args.historical: verify_watch(args.historical,args.logs)
    clean = []
    for path in args.logs:
        rows = analyze(path,fixtures)
        if not records(path,"LEAVES "): clean.extend(rows)
    if clean:
        for armed in (False,True):
            rr = [r for r in clean if r["pair_screen"]==armed]
            print("clean pooled", "pair" if armed else "ref", len(rr),"trials; median p95/p99/slice/replies",
                  *[round(median(r[k] for r in rr),2) for k in ("p95_ms","p99_ms","longest_slice","covered")],
                  "saved queen",sum(r["action"][1:3]==["(2, 4)","(4, 6)"] for r in rr))
    if args.godot or args.replay_out:
        if not (args.godot and args.replay_out and fixtures): p.error("Replay needs a profiled log, --godot and a new --replay-out directory")
        replay(fixtures,args.replay_out.resolve(),args.godot)
