"""Live-default breadth vs post-screen incumbent. Run serially from the game root."""
import argparse
from collections import Counter
import gzip
import json
from math import isfinite
from pathlib import Path
from statistics import median

from compare_dupre_completion import BOUND_CASES, CASES, PACK, load_case, read_trial
from compare_dupre_quiescence_bounds import reject_partial_as_exact
from review_dupre_matches import fixture, key


# One frame per recording. The two new frames are midpoint Dupre turns, not
# selected by the outcomes of either schedule.
MIDGAMES = [("arakne68", "laptop_player_rhetorician_v_dupre_arakne_fullgame", 68),
            ("quarterly50", "laptop_player_necro_v_dupre_QI", 50)]
PANEL = [c for c in BOUND_CASES + CASES if c[0] in ("cannon", "charge", "wraith", "rhetorician", "necro42")] + MIDGAMES
ARMS = ["breadth", "incumbent"]


def full_roots(r):
    rows, perf = r["reference_roots"], r["performance"]
    roots = {key(c["action"]): c for c in rows}
    if (not rows or len(roots) != len(rows) or len(rows) != perf["prepared_root_candidates"]
            or r["root_pruning"] or perf["quiescence_bounds_enabled"] or r["limits"][:2] != [-1, -1]
            or any(perf[k] for k in ("incomplete_root_candidates","invalid_root_candidates","pruned_root_candidates"))
            or key(r["selected"]) not in roots):
        raise ValueError("Reference did not settle the whole shortlist")
    for c in rows:
        if (c["status"] not in ("complete", "refuted") or not isfinite(c["score"])
                or (c["status"] == "complete" and c["covered"] != c["available"])):
            raise ValueError("Partial/invalid reference root")
    return roots


def sample(t, arm, full, roots, audit, fx):
    k = key(t["selected"])
    p = t["performance"]
    if (t["mode"] != "recorded" or p["backend"] != "classic_core" or p["invalid_root_candidates"]
            or p["budget_usec"] != 5_000_000 or t["limits"] != [5000,-1 if fx["review_context"]["settings"]["unlimited_replies"] else 4096,6]
            or t["completion_schedule"] != ARMS.index(arm) or not t["root_pruning"] or p["quiescence_bounds_enabled"]
            or t["reply_batch"] != 4 or t["summon_facts"] != "on" or not t["restored_rng"] or t["book_enabled"]
            or t["source"] != full["source"] or t["source"] != fx["source"] or t["seed"] != fx["review_context"]["seed"]
            or t["legal"] != full["legal"] or k not in audit):
        raise ValueError("Mismatched settings, illegal choice or invalid search")
    reject_partial_as_exact(t)
    chosen, = [c for c in t["candidates"] if c["selected"]]
    ref = roots.get(k)
    if (key(chosen["action"]) != k or (not p["unverified"] and (
            not ref or ref["status"] != "complete" or ref["score"] != chosen["search_score"]))):
        raise ValueError("Selected action or verified score disagrees with reference")
    a = audit[k]
    return dict(action=t["selected"], verified=not p["unverified"], focused=t["cost"]["incumbent_completion_attempted"],
                attempts=p["evaluated_reply_count"], exact_roots=p["exact_root_candidates"],
                forced_screen_complete=p["forcing_coverage_complete"], prepared=p["prepared_root_candidates"],
                covered=p["covered_reply_count"], first_exact_ms=round(t["cost"]["time_to_first_completed_usec"]/1000)
                if p["exact_root_candidates"] else None, matches_reference=k==key(full["selected"]),
                reference_score=ref["score"] if ref else None, immediate_win=a["win"], immediate_loss=a["loss"],
                unsettled=a["unsettled"], floor=a["floor"])


def compare_moves(b, f):
    # Component-wise floors, NOT one predicted board or a weighted evaluation.
    if b["unsettled"] or f["unsettled"]: return "unknown"
    if key(b["action"]) == key(f["action"]): return "same_move"
    def terminal(r): return (int(r["immediate_win"]), -int(r["immediate_loss"]))
    if terminal(b) != terminal(f): return "focus_better" if terminal(f)>terminal(b) else "breadth_better"
    def metrics(r): return [*r["floor"], -r["enemy_hp_ceiling"]]
    bf, ff = metrics(b), metrics(f)
    if bf == ff: return "equal_floors"
    if all(x >= y for x,y in zip(ff,bf)): return "focus_better"
    if all(x >= y for x,y in zip(bf,ff)): return "breadth_better"
    return "tradeoff"


def summarize(out, repeats):
    pairs = []
    for name,stem,frame in PANEL:
        def read(tag): return json.loads((out/f"{name}.{tag}.json").read_text())
        fx, ref, checks, chosen_checks = [read(t) for t in ("fixture","full","audit","chosen-audit")]
        roots = full_roots(ref)
        legal = {key(a) for a in ref["legal"]}
        audit = {key(a):a for a in checks["audit"] if "path" in a}
        if (ref["source"] != {"record":stem,"frame":frame} or fx != load_case(name,stem,frame)
                or checks["source"] != ref["source"] or len(ref["legal"]) != len(legal)
                or ref["completion_schedule"] != 0 or ref["reply_batch"] != 4 or ref["summon_facts"] != "on"
                or ref["book_enabled"] or not ref["restored_rng"] or ref["seed"] != fx["review_context"]["seed"]
                or audit.keys() != legal or len(audit) != len(checks["audit"]) or not roots.keys() <= legal):
            raise ValueError("Reference and independent audit do not cover the same legal position")
        details = {key(a):a for a in chosen_checks["audit"]}
        if (chosen_checks["source"] != fx["source"] or len(details) != len(chosen_checks["audit"])
                or any(k not in audit or any(a[field] != audit[k][field] for field in audit[k]) for k,a in details.items())):
            raise ValueError("Selected-action replays disagree with full immediate audit")
        for i in range(repeats):
            b,f = [sample(read(f"{arm}.{i}"),arm,ref,roots,audit,fx) for arm in ARMS]
            for row in (b,f):
                a = details[key(row["action"])]
                row.update({field:a[field] for field in ("enemy_hp_after","enemy_hp_ceiling","material_reply")})
            pairs.append(dict(case=name,repeat=i,breadth=b,incumbent=f,floors=compare_moves(b,f),
                              reference_action=ref["selected"]))
    return pairs


def explain(out, godot, repeats):
    # Outside the timed runs: find the opponent's actual worst material reply
    # and distinguish trading a piece for king damage from simply dropping it.
    for name,_,_ in PANEL:
        choices = {}
        for arm in ARMS:
            for i in range(repeats):
                action = json.loads((out/f"{name}.{arm}.{i}.json").read_text())["selected"]
                choices[key(action)] = action
        selected = out/f"{name}.selected.json"
        selected.write_text(json.dumps(list(choices.values())))
        r = read_trial([godot,"--headless","--path",".","--log-file",str(out/"explain.log"),
                        "--script","res://tools/benchmark_dupre_fixture.gd","--","--mode=audit",
                        "--fixture="+str(out/f"{name}.fixture.json"),"--audit-choices="+str(selected)])
        if {key(a) for a in r["audit"]} != choices.keys():
            raise ValueError("Selected-action explanation lost a path")
        (out/f"{name}.chosen-audit.json").write_text(json.dumps(r))


def print_report(pairs):
    print("Case             verified B/F   full choice B/F   median coverage B/F   immediate outcomes")
    for name,_,_ in PANEL:
        rows = [p for p in pairs if p["case"] == name]
        def both(fn):
            return "/".join(str(fn([p[arm] for p in rows])) for arm in ARMS)
        verified = both(lambda rs: sum(r["verified"] for r in rs))
        agreement = both(lambda rs: sum(r["matches_reference"] for r in rs))
        coverage = both(lambda rs: median(r["covered"] for r in rs))
        print(f"{name:<16} {verified:14} {agreement:17} {coverage:21}",dict(Counter(p["floors"] for p in rows)))


def check_divergences(out, godot, pairs):
    """Replay the first divergent pair per position that actually used focus."""
    checks = []
    seen = set()
    for p in pairs:
        name = p["case"]
        b,f = p["breadth"],p["incumbent"]
        if name in seen or key(b["action"]) == key(f["action"]) or not f["focused"]: continue
        seen.add(name)
        for cap in sorted({b["attempts"], f["attempts"]} - {0}):
            actions = []
            for arm in ARMS:
                r = read_trial([godot,"--headless","--path",".","--log-file",str(out/"explain.log"),
                                "--script","res://tools/benchmark_dupre_fixture.gd","--",
                                "--fixture="+str(out/f"{name}.fixture.json"),"--mode=schedule","--schedule=breadth",
                                "--completion="+arm,"--quiescence-bounds=off","--reply-budget="+str(cap)])
                (out/f"{name}.edge.{cap}.{arm}.json").write_text(json.dumps(r))
                reject_partial_as_exact(r)
                if r["performance"]["invalid_root_candidates"] or r["performance"]["evaluated_reply_count"] > cap:
                    raise ValueError("Invalid matched reply-budget comparison")
                actions.append(r["selected"])
            checks.append(dict(case=name, repeat=p["repeat"], cap=cap, breadth=actions[0],incumbent=actions[1],
                               reproduced=key(actions[0])==key(b["action"]) and key(actions[1])==key(f["action"])))
    (out/"edges.json").write_text(json.dumps(checks,indent=2))


def run(args):
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if (any(out.iterdir()) and not args.resume) or args.repeats < 1:
        raise ValueError("Use an empty directory (or --resume same run) and a positive repeat count")
    for idx, (name, stem, frame) in enumerate(PANEL):
        fx = out/f"{name}.fixture.json"
        source = load_case(name, stem, frame)
        if args.resume and fx.exists() and json.loads(fx.read_text()) != source:
            raise ValueError("Cannot resume with a different source position")
        if not fx.exists(): fx.write_text(json.dumps(source))
        def trial(tag, mode, *options):
            path = out/f"{name}.{tag}.json"
            if args.resume and path.exists(): return
            r = read_trial([args.godot, "--headless", "--path", ".", "--log-file", str(out/"engine.log"),
                            "--script", "res://tools/benchmark_dupre_fixture.gd", "--", "--fixture="+str(fx),
                            "--reply-batch=4", "--summon-facts=on", "--quiescence-bounds=off", "--mode="+mode, *options])
            path.write_text(json.dumps(r))
            print(name, tag, r.get("performance", {}).get("selected_status",""), flush=True)
        trial("audit","audit")
        trial("full","schedule","--schedule=breadth","--completion=breadth","--reply-budget=1000000",
              "--root-pruning=off","--reference-roots=1")
        for i in range(args.repeats):
            for arm in ARMS if (idx+i)%2 == 0 else reversed(ARMS):
                trial(f"{arm}.{i}", "recorded", "--budget-ms=5000", "--completion="+arm)


def refresh():
    for name, stem, frame in MIDGAMES:
        record = json.loads((Path("saved_matches")/(stem+".crpggame")).read_text())
        data = json.dumps(fixture(record,stem,frame),separators=(",",":")).encode()
        with (PACK/(name+".json.gz")).open("wb") as f:
            with gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as gz:
                gz.write(data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot")
    p.add_argument("--out", type=Path)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--resume", action="store_true", help="Continue missing trials in the same build and directory")
    p.add_argument("--refresh-midgames", action="store_true")
    p.add_argument("--summarize", action="store_true", help="Revalidate an existing complete output directory")
    p.add_argument("--explain-only", action="store_true", help="Run only the selected-action replays and summary")
    args = p.parse_args()
    if args.refresh_midgames: refresh()
    elif args.out and (args.godot or args.summarize):
        if not args.summarize:
            if not args.explain_only: run(args)
            explain(args.out.resolve(),args.godot,args.repeats)
        pairs = summarize(args.out, args.repeats)
        (args.out/"summary.json").write_text(json.dumps(pairs,indent=2))
        print_report(pairs)
        if not args.summarize: check_divergences(args.out.resolve(),args.godot,pairs)
        print("Validated",len(pairs),"paired decisions")
    else: p.error("Supply --godot and --out, or --refresh-midgames")
