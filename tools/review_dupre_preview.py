"""Replay the seven December development exports separately from the sealed tests."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import check_play, complete, early_win, notation, request, route_key
from dupre_native_depth import compare_bounds, play_request, run_search
from dupre_native_exchange import search_chunks
from dupre_supplement import digest, read, require, sha
from probe_dupre_opening import ROOT, review, summarize
from run_dupre_native_search import group
from run_dupre_native_worker import LIMIT, WORKER, run

ORACLE = "res://tools/dupre_native/opening/review.gd"


def collect(records, protocol):
    # Input is explicitly supplied. Never scan the match archive recursively.
    require(records.name == "experimental_12_21", "Use only the December development folder")
    files = list(records.glob("*.crpggame"))
    require(len(files) == len(protocol["records"]), "Use a copy containing just the frozen exports")
    by_hash = {digest(p): p for p in files}
    compare(sorted(protocol["records"]), sorted(by_hash))
    rows, decisions, flags = [], {}, set()
    for i, fingerprint in enumerate(protocol["records"], 1):
        game = read(by_hash[fingerprint])
        frames = game["frames"]
        flags.update(f"{i}.{r['flagged_frame']}" for r in game["reports"])
        steps = []
        for n, frame in enumerate(frames[1:], 1):
            info = frame["ai"].get("native_preview")
            a = frame["action"]
            require(frame["index"] == n and frame["kind"] == "gameplay" and
                    bool(info) == (a["color"] == "black"), "Unexpected controller or frame")
            if info:
                require(info["study"] == "development" and info["build"] == protocol["old_build"]
                        and info["rules"] == protocol["old_rules"], "Changed preview")
                played = dict(a)
                for sel in frame["selections"]:
                    if sel["kind"] == "promotion":
                        played["promotion"] = sel["option"]
                decisions[f"{i}.{n}"] = info, played
            steps.append(dict(index=n, action=a, selections=frame["selections"],
                              position=frame["position"], search=bool(info)))
        rows.append(dict(id=str(i), start=frames[0]["position"], steps=steps))
    return rows, decisions, flags


def search(verified, worker, roots, protocol):
    # Worker sees only the public position and limits. No actions, flags or comments.
    def batch(folder, cap, exact=False):
        tasks = [request(k, p, work=cap) for k, p in roots.items()
                 if not exact or int(k.split(".")[1]) <= 16]
        if exact:
            tasks = [dict(t, exact=True) for t in tasks]
        results = search_chunks(folder/"checks", tasks)
        print("Replayed", len(results), "positions with", folder.name, "exact" if exact else "ordinary", flush=True)
        return {t["id"]: r for t, r in zip(tasks, results)}
    blind = batch(verified, protocol["search_work"])
    compare(protocol["blind"], sha(blind))
    return blind, batch(worker, protocol["search_work"]), batch(verified, protocol["opening_exact_work"], True)


def audit(verified, roots, decisions, flags, blind, fixed, wide):
    compare(sorted(roots), sorted(decisions))
    counts = Counter()
    recovered, clock, openings, seen = {}, {}, [], set()
    for k, (info, played) in decisions.items():
        before, after = blind[k], fixed[k]
        require(complete(after, 5) or early_win(after), "Incomplete replacement " + k)
        counts[str(info["depth"])] += 1
        if info["player"] == "emergency":
            compare({"status":"unsupported"}, before)
            require(info["fallback"] == "unsupported" and complete(after, 5), "Unexpected failure")
            recovered[k] = dict(played=notation(played), new=notation(after["line"][0]),
                                work=after["resolutions"], flagged=k in flags)
            continue
        compare(before, after, k)
        require(info["player"] == "worker" and not info["fallback"], "Wrong attribution")
        if info["stop"] == "clock":
            # Clock can stop between any two resolutions. Replay the work
            # prefix and compare the recorded move and depth separately.
            task = request(k, roots[k], work=info["work"])
            prefix, = run_search(verified/"checks", [task])
            compare(before["iterations"][:info["depth"]], prefix["iterations"])
            clock[k] = dict(work=info["work"], depth=info["depth"], move=notation(played))
            before = prefix
        compare(info["depth"], before["depth"])
        compare(info["work"], before["resolutions"])
        compare(route_key(played), route_key(before["line"][0]), k)
        if k in wide:
            compare_bounds(before, wide[k])
            identity = sha(roots[k])
            if identity not in seen:
                openings.append(review(k, roots[k], wide[k]))
                seen.add(identity)
    require(len(recovered) == 14 and len(clock) == 1, "Unexpected fallback or clock count")
    return dict(depths=dict(counts), flags=len(flags), clock=clock, recovered=recovered,
                unchanged=len(roots)-len(recovered), fixed=sha(fixed), wide=sha(wide),
                openings=summarize(openings), exact_roots=len(wide),
                diagnostics=[r for r in openings if r["id"] in flags or r["id"].endswith(".4")])


def follow_up(worker, roots, fixed):
    # Explicitly post-review, separate from the blind and opening panels.
    # Inspect the most consequential fallback and the later disputed moves.
    tasks = [dict(request(k, roots[k], work=4500000), exact=True)
             for k in ("2.80", "1.20", "1.22", "2.58", "4.22", "4.24")]
    details = {}
    for t, result in zip(tasks, run_search(worker/"checks", tasks)):
        k = t["id"]
        require(complete(result, 5), "Incomplete follow-up")
        compare_bounds(fixed[k], result)
        table = result["tables"][-1]
        best = [notation(row["action"]) for row in table if row["value"] == result["value"]]
        details[k] = dict(legal=len(table), leaders=len(best), selected=best[0], outputs=sha(result))
        if k == "2.80":
            scores = {notation(row["action"]): int(row["value"]) for row in table}
            details[k].update(best=best, scores={a: scores[a] for a in ["c7g7", "h8g8", "c8b8"]})
    return details


def demonstrate(godot, verified, worker, roots, recovered, fixed, label):
    tasks = [request(k, roots[k], ms=LIMIT) for k in recovered]
    rows, _ = run(godot, verified, worker, label, WORKER, list(map(play_request, tasks)))
    for task, row in zip(tasks, rows):
        check_play(task, row, fixed[task["id"]])
        require(row["elapsed_us"] <= LIMIT*1000 and complete(row["search"], 5), "Emergency regression")
    return max(row["elapsed_us"] for row in rows)


def reproduce(godot, verified, worker, records, out):
    protocol = read(ROOT/"protocol.json")
    inputs, decisions, flags = collect(records, protocol)
    rows = group(godot, out/"roots", inputs, ORACLE)
    roots = {k: p for r in rows for k, p in r["positions"].items()}
    compare(protocol["public_roots"], sha(roots))
    blind, fixed, wide = search(verified, worker, roots, protocol)
    result = audit(verified, roots, decisions, flags, blind, fixed, wide)
    result["actions"] = sum(len(r["steps"]) for r in inputs)
    result["follow_up"] = follow_up(worker, roots, fixed)
    compare(read(ROOT/"review.json"), result)
    print("Replayed", result["actions"], "actions")
    print("Maximum recovery time in microseconds",
          demonstrate(godot, verified, worker, roots, result["recovered"], fixed, str(out/"recovered")))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot", required=True)
    for name in ("verified", "worker", "records", "out"):
        p.add_argument("--"+name, type=Path, required=True)
    args = p.parse_args()
    folder = args.out.resolve()
    require(Path.cwd() not in folder.parents and folder != Path.cwd(), "Use a new temporary directory")
    folder.mkdir()
    reproduce(args.godot, args.verified.resolve(), args.worker.resolve(), args.records.resolve(), folder)
