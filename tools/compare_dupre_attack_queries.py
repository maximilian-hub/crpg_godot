"""Run serially from project root. Fixed-work geometry gates before timed decisions."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import median
from math import ceil

from compare_dupre_completion import BOUND_CASES, CASES, load_case, read_trial
from review_dupre_matches import fixture, key

CASES_BY_ID = {c[0]: c for c in CASES + BOUND_CASES}
DIAGNOSTICS = ("necro42", "wraith", "slime43")


def run(godot, out):
    out.mkdir(parents=True, exist_ok=False)

    def inputs(name):
        if name != "holdout":
            fx = load_case(*CASES_BY_ID[name])
        else:
            stem = "laptop_player_wraith_v_dupre_minotaur"
            fx = fixture(json.loads(Path(f"saved_matches/{stem}.crpggame").read_text()), stem, 44)
            digest = hashlib.sha256(json.dumps(fx["position"],sort_keys=True,separators=(",", ":")).encode()).hexdigest()
            assert digest == "3ccb5e8d870c406e6acdb693b99a428854761f8228a441a8c2df36b10f71187d"
        path = out / (name + ".fixture.json")
        path.write_text(json.dumps(fx))
        return [godot, "--headless", "--path", ".", "--log-file", str(out / "engine.log"),
                "--script", "res://tools/benchmark_dupre_fixture.gd", "--", "--fixture=" + str(path)]

    def trial(cmd, label, options):
        result = read_trial(cmd + options)
        (out / (label + ".json")).write_text(json.dumps(result))
        return result

    def verify(result, arm):
        assert result["attack_query"] == arm and result["restored_rng"] and not result["book_enabled"]
        assert result["performance"]["backend"] == "classic_core" and not result["performance"]["book_hit"]
        assert result["performance"]["invalid_root_candidates"] == 0
        assert key(result["selected"]) in {key(x) for x in result["legal"]}

    cmds = {name: inputs(name) for name in DIAGNOSTICS}
    costs = {"flat": [], "mask": []}
    fixed = ["--mode=schedule", "--schedule=breadth", "--reply-budget=24"]
    for name, cmd in cmds.items():
        rows = []
        for arm in ("off", "scan", "flat", "mask"):
            opts = fixed + ["--reference-roots=1", "--trace=1", "--attack-query=" + arm]
            r = trial(cmd, name + ".parity." + arm, opts + ([] if arm == "off" else ["--query-counts=on"]))
            verify(r,arm)
            assert r["performance"]["covered_reply_count"] == 24
            if rows:
                for field in ("legal","selected","candidates","reference_roots","trace","quiescence_nodes"):
                    assert r[field] == rows[0][field], (name, arm, field)
                for field in ("core_resolution_count","state_copy_count","legal_action_generation_count"):
                    assert r["performance"][field] == rows[0]["performance"][field], field
            if len(rows) >= 2:
                for field in ("batches","positions","queries","distinct_position_targets"):
                    assert r["query_counts"][field] == rows[1]["query_counts"][field]
            rows.append(r)
        print(name, "parity passed; measured scan:", rows[1]["query_counts"], flush=True)
        arms = ["off","flat","mask"]
        samples = {arm: [] for arm in arms}
        for i in range(3):
            for arm in arms[i:] + arms[:i]:
                r = trial(cmd, f"{name}.fixed{i}.{arm}", fixed + ["--attack-query=" + arm])
                verify(r,arm)
                assert r["candidates"] == rows[0]["candidates"] and r["selected"] == rows[0]["selected"]
                samples[arm].append(r["elapsed_usec"] - r["cost"]["cooperative_wait_usec"])
        for arm in costs: costs[arm].append(median(samples[arm])/median(samples["off"]))
        print(name, "fixed active us", samples, flush=True)
    # Choose before touching the held-back recording. Equal weight per position.
    winner = min(costs, key=lambda k: median(costs[k]))
    (out/"choice.json").write_text(json.dumps({"winner":winner, "ratios":costs}))
    print("locked geometry:",winner,costs,flush=True)
    cmds["holdout"] = inputs("holdout")
    for name, cmd in cmds.items():
        choices = {}
        for i in range(3):
            for arm in (["off",winner] if i % 2 == 0 else [winner,"off"]):
                r = trial(cmd, f"{name}.timed{i}.{arm}", ["--mode=recorded","--budget-ms=7000","--attack-query="+arm])
                verify(r,arm)
                assert r["performance"]["budget_usec"] == 7_000_000
                choices[key(r["selected"])] = r["selected"]
                print(name, i, arm, r["performance"]["covered_reply_count"], r["performance"]["selected_status"], flush=True)
        path = out / (name + ".choices.json")
        path.write_text(json.dumps(list(choices.values())))
        audit = trial(cmd, name+".audit", ["--mode=audit","--audit-choices="+str(path)])["audit"]
        assert {key(a) for a in audit} == choices.keys() and not any(a["unsettled"] for a in audit)

def summarize(out):
    """Small shareable rows; keep large traces and all ordered scores in the run directory."""
    counts = []
    decisions = []
    for name in (*DIAGNOSTICS, "holdout"):
        audit = {key(r): r for r in json.loads((out / (name + ".audit.json")).read_text())["audit"]}
        for p in sorted(out.glob(name + ".*.*.json")):
            r = json.loads(p.read_text())
            assert r["performance"]["backend"] == "classic_core" and not r["performance"]["book_hit"]
            arm = r["attack_query"]
            group = p.name.split(".")[1]
            if group == "parity" and arm != "off":
                counts.append(dict(case=name, arm=arm, **r["query_counts"], active_us=r["elapsed_usec"]-r["cost"]["cooperative_wait_usec"]))
            if not group.startswith(("timed","fixed")): continue
            perf = r["performance"]
            a = r["selected"]
            verdict = audit.get(key(a),{}) if group.startswith("timed") else {}
            decisions.append(dict(case=name,group=group,arm=arm,wall_us=r["elapsed_usec"],
                active_us=r["elapsed_usec"]-r["cost"]["cooperative_wait_usec"],replies=perf["covered_reply_count"],
                first_reply_us=r["first_reply_usec"],max_slice_us=perf["maximum_uninterrupted_usec"],
                exact=perf["exact_root_candidates"],status=perf["selected_status"],
                piece=a["piece_type"],origin=a["from"],target=a["target"],
                one_reply_loss=verdict.get("loss"),floor=verdict.get("floor")))
    for file, rows in [("counts",counts),("decisions",decisions)]:
        with (out / (file + ".csv")).open("w",newline="") as f:
            writer = csv.DictWriter(f,fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    for name in (*DIAGNOSTICS,"holdout"):
        for arm in ("off", json.loads((out/"choice.json").read_text())["winner"]):
            group = [r for r in decisions if r["case"] == name and r["group"].startswith("timed") and r["arm"] == arm]
            if len(group) != 3: raise ValueError("Incomplete paired seven-second trials")
            print(name,arm,"replies",[r["replies"] for r in group],"first reply ms",round(median(r["first_reply_us"] for r in group)/1000),
                  "status",[r["status"] for r in group],"lost immediately",sum(bool(r["one_reply_loss"]) for r in group))


def summarize_frames(log):
    from summarize_dupre_trace import summarize as trace_summary
    rows = []
    data = log.read_text()
    if "SCRIPT ERROR:" in data: raise ValueError("Script error in rendered trial")
    for line in data.splitlines():
        if not line.startswith("TRACE "): continue
        trace = json.loads(line[6:])
        assert trace["display"] != "headless" and trace["gpu"] and trace["budget_msec"] == 7000 and trace["invalid"] == 0
        start,end = trace["events"][0][0],trace["events"][-1][0]
        intervals = sorted((b-a)/1000 for a,b in zip(trace["frames"],trace["frames"][1:]) if b > start and a < end)
        p95,p99 = (intervals[ceil(len(intervals)*p)-1] for p in (.95,.99))
        r = trace_summary(trace)
        rows.append((r["attack_arm"],r["display"],r["gpu"],p95,p99,max(intervals),r["longest_slice"],r["covered"]))
    if len(rows) != 9 or sum(r[0]=="idle" for r in rows) != 3:
        raise ValueError("Expected nine rotated trials, including three idle")
    arms = sorted({r[0] for r in rows})
    if len(arms) != 3 or "off" not in arms: raise ValueError("Expected two AI arms and idle")
    for arm in arms:
        group = [r for r in rows if r[0] == arm]
        assert len(group) == 3
        print(arm,group[0][1:3],"p95/p99/peak/longest slice ms, replies (per-run medians)",
              [round(median(r[i] for r in group),2) if group[0][i] is not None else None for i in range(3,8)],
              "worst frame",max(r[5] for r in group))

def audit_rendered(godot, log, out):
    """Frame trace stores Godot's Vector2i string; normalize the full path for the audit."""
    import re
    out.mkdir(parents=True, exist_ok=False)
    traces = [json.loads(l[6:]) for l in log.read_text().splitlines() if l.startswith("TRACE ")]
    name = traces[0]["fixture"]
    assert name in ("wraith42","necro42") and all(t["fixture"] == name for t in traces)
    fx = load_case(*CASES_BY_ID["necro42"])
    if name == "wraith42":
        fx["position"] = json.loads(Path("tests/fixtures/dupre_replay/wraith_collateral_frame42.json").read_text())
    fx["source"] = {"rendered":name}
    def sq(s):
        m = re.fullmatch(r"\((\d), (\d)\)",s)
        if not m: raise ValueError(s)
        return list(map(int,m.groups()))
    choices = {}
    for r in traces:
        if not r["action"]: continue
        kind,src,dst,path = r["action"]
        action = dict(kind=kind, target=sq(dst), path=[sq(s) for s in path])
        action["from"] = sq(src)
        choices[key(action)] = action
    fp, cp = out/"fixture.json",out/"choices.json"
    fp.write_text(json.dumps(fx))
    cp.write_text(json.dumps(list(choices.values())))
    result = read_trial([godot,"--headless","--path",".","--log-file",str(out/"game.log"),"--script",
                         "res://tools/benchmark_dupre_fixture.gd","--","--fixture="+str(fp),"--mode=audit","--audit-choices="+str(cp)])
    assert choices.keys() == {key(r) for r in result["audit"]} and not any(r["unsettled"] for r in result["audit"])
    (out/"audit.json").write_text(json.dumps(result))
    print([(r["from"],r["target"],r["floor"],r["loss"],r["reply_count"]) for r in result["audit"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot")
    p.add_argument("--out", type=Path)
    p.add_argument("--frames", type=Path)
    args = p.parse_args()
    if args.frames:
        summarize_frames(args.frames)
        if args.godot:
            if not args.out: p.error("Provide a new --out directory for the frame choice audit")
            audit_rendered(args.godot,args.frames,args.out.resolve())
    elif args.out:
        if args.godot: run(args.godot,args.out.resolve())
        summarize(args.out.resolve())
    else: p.error("Supply --out or --frames")
