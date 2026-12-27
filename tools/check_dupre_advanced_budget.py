"""Compare the two production pacing proposals to identical unpaced search trees."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import dupre_advanced_budget as schedule
from build_dupre_engine import build, checked, files
from build_dupre_horizon import layout, prepared
from check_dupre_advanced import calculate, performance
from check_dupre_extended_clock import soft
from check_dupre_extended_depth import strategy, validate, validate_lines
from check_dupre_horizon import ARCHIVE as CEILING
from check_dupre_native import compare
from dupre_advanced_cases import FIXTURE, load
from dupre_combined import attest
from dupre_grants import name
from dupre_lab_play import replay as certificates
from dupre_match_safety import first
from dupre_native_depth import run_search
from dupre_pace import estimate
from dupre_proofs import verified
from dupre_supplement import digest, read, require, save, sha


def version(book, earlier, out):
    control = read(CEILING)["build"]
    compare(control, layout(earlier, book))
    with TemporaryDirectory(dir=out) as temp:
        reference = Path(temp)/"src"
        prepared(book/"src", reference)
        compare(files(earlier/"src"), files(reference))
        expected = schedule.enable(reference)
    src = out/"src"
    if not src.exists():
        prepared(book/"src", src)
        schedule.enable(src)
    compare(expected, sha(files(src)))
    if not (out/"engine").exists():
        build(out/"engine", src)
    worker = checked(out/"engine", src)
    return dict(plan=digest(schedule.PLAN), ceiling=digest(CEILING), method=digest(Path(__file__)),
                patch=digest(Path(schedule.__file__)), fixtures=[digest(FIXTURE), digest(schedule.DEFENSES)],
                parent=control["sources"]["source"], source=expected,
                binary=worker["drivers"]["checks"]["binary"])


def same_tree(q, full, limited):
    """A stop must be the first affordable cutoff after the specified floor.

    Earlier iteration counts exclude work between a comparison and its
    subsequent proof attempts. This makes them a lower bound on work spent.
    At a claimed cutoff check the actual post-proof count and exact forecast.
    """
    target, floor, cap = q["target"], q["pace_from"], q["depth"]
    d = limited["depth"]
    if limited["stop"]=="target":
        require(floor<=d<cap and d<=full["depth"], "Premature stop")
        soft(limited, cap, target)
        compare(full["iterations"][:d], limited["iterations"])
        compare(full["tables"][:d], limited["tables"])
        compare(limited["tables"][-1], limited["root_rows"])
        validate(q["position"], dict(limited, stop=""), d)
        require(d<full["depth"] or full["attempted"]>d, "Stopped ahead of proof or completion")
    else:
        compare(full, limited)
    costs = [it["resolutions"] for it in full["iterations"]]
    for i in range(floor, limited["attempted"]):
        require(costs[i-1]<target and estimate(costs[:i])<=target, "Iteration started after cutoff")
    return d


def probes(exe, q, full):
    """Exercise both sides of the integer forecast and warm-up work cuts."""
    no_budget = dict(q, work=0)
    good = dict(no_budget, target=1, pace_from=7)
    invalid = [dict(good, pace_from=k) for k in (0, 4, 10, 21, -1, 6.5, True, None, "7")]
    invalid += [dict(no_budget, pace_from=7), dict(good, target=0), dict(good, depth=6),
                dict(good, exact=True), dict(good, spurious=1)]
    rows = run_search(exe, [good, *invalid])
    require(rows[0]["status"]!="unsupported" and rows[0]["depth"]==0, "Bad zero-work control")
    compare([dict(status="unsupported")]*len(invalid), rows[1:])
    costs = [it["resolutions"] for it in full["iterations"]]
    require(len(costs)==9 and full["verification"]=="none" and
            not full.get("strategy_work") and not full.get("replay_work"), "Unexpected boundary fixture")
    cuts = []
    for floor in (5, 7, 8):
        spent = costs[floor-1]
        forecast = estimate(costs[:floor])
        require(spent<forecast<10**9, "Indistinct thresholds")
        for amount in (1, spent-1, spent, spent+1, forecast-1, forecast, forecast+1):
            row = dict(q, target=amount, pace_from=floor)
            r, = run_search(exe, [row])
            d = same_tree(row, full, r)
            compare(amount<forecast, d==floor)
            cuts.append([floor, amount, d, r.get("estimated_work")])
    hard = []
    for work in sorted({0, 1, *(c+offset for c in costs[4:8] for offset in (-1, 0, 1))}):
        control = dict(q, work=work)
        test = dict(control, pace_from=7, target=1)
        x,y = run_search(exe, [control, test])
        if y["stop"]=="target":
            compare(7, same_tree(test, full, y))
            compare(x["iterations"][:7], y["iterations"])
        else:
            compare(x, y)
            compare("work", y["stop"])
            require(y["depth"]<7, "Failed to stop at seven")
        require(y["resolutions"]<=work, "Work exceeded")
        hard.append([work, y["depth"], y["stop"]])
    return dict(position=q["id"], rejected=len(invalid), boundaries=cuts, hard=hard)


def audit(godot, out, jobs, answers):
    lines, forced, replies, goals, trees = {}, set(), {}, {}, {}
    starts, actions = {}, {}
    for k, q in jobs.items():
        p, r = q["position"], answers[k]
        d = r["depth"]
        require(r["resolutions"]<=q["work"], "Exceeded work limit")
        if r["stop"]=="target":
            validate(p, dict(r, stop=""), d)
        else:
            validate(p, r, q["depth"])
        for it in r["iterations"]:
            key = sha([p, it["line"], it["score"]])
            lines[key] = p, it
        if r["verification"] in ("won","retained_win"): forced.add(key)
        if r["verification"]=="reply_win": replies[k] = p, r
        tree = strategy(p, r, q["depth"])
        if tree: goals[k], trees[k] = tree
        action = r["line"][0]
        address = sha([p, action])
        starts[address] = dict(id=address, position=p, moves=[action], cost=50)
        actions[k] = dict(move=name(action), depth=d, score=r["value"], status=r["status"],
                          stop=r["stop"], proof=r["verification"], board=address)
    with TemporaryDirectory(dir=out) as temp:
        root = Path(temp)
        claims = verified(godot, root/"trees", goals, trees) if goals else {}
        for k,t in claims.items(): attest(answers[k], t)
        replay = validate_lines(godot, root, lines, forced)
        short = certificates(godot, root, replies, {})
        facts, meta, positions = first(godot, root, starts)
    for record in actions.values(): record["risks"] = facts[record["board"]]
    return dict(choices=actions, replay=replay, short=short, claims=len(claims), proofs=sha(claims),
                safety=meta, positions=sha(positions))


def study(godot, book, earlier, out):
    out.mkdir(exist_ok=True)
    stamp = version(book, earlier, out)
    questions = load()
    control = earlier/"engine/checks"
    engine = out/"engine/checks"
    legacy = questions["regression"]
    compare(read(CEILING)["regression"]["inputs"], sha(legacy))
    before = calculate(control, legacy, out, "regression")
    after = calculate(engine, legacy, out, "regression")
    compare(before, after)
    print("Unchanged", len(legacy), flush=True)
    profile = schedule.settings()
    queries = [dict(t, depth=9) for t in questions["work"]]+schedule.defenses()
    compare(61, len({q["id"] for q in queries}))
    results, jobs, totals = {}, {}, {}
    arms = dict(unpaced={}, **profile)
    for mode, params in arms.items():
        print(mode, flush=True)
        batch = [dict(q, **params) for q in queries]
        rows = calculate(engine if params else control, batch, out, "work")
        totals[mode] = performance(rows)
        for q,r in zip(batch,rows):
            key = mode+"/"+q["id"]
            jobs[key], results[key] = q,r
            if params:
                raw = results["unpaced/"+q["id"]]
                same_tree(q, raw, r)
                require(r["depth"]>=min(params["pace_from"],raw["depth"]), "Lost depth before soft floor")
            if q["id"]==schedule.CANNON:
                compare([9,"b5b6"], [r["depth"], name(r["line"][0])])
        print(mode, totals[mode], flush=True)
    q = min((q for q in queries if results["unpaced/"+q["id"]]["depth"]==9 and
             results["unpaced/"+q["id"]]["verification"]=="none" and
             not results["unpaced/"+q["id"]].get("strategy_work") and
             not results["unpaced/"+q["id"]].get("replay_work")),
            key=lambda x:results["unpaced/"+x["id"]]["resolutions"])
    limits = probes(engine, q, results["unpaced/"+q["id"]])
    print("Limit tests", q["id"], flush=True)
    public = audit(godot, out, jobs, results)
    compare(stamp, version(book, earlier, out))
    save(out/schedule.ARCHIVE.name, dict(version=stamp, legacy=dict(count=len(legacy), results=sha(before)),
         tests=limits, requests=sha(jobs), answers=sha(results), totals=totals, **public))
    print("Public replay", public["replay"], flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("godot","book","earlier","out")
    for key in names: parser.add_argument("--"+key, type=Path, required=True)
    args = parser.parse_args()
    study(*(getattr(args,key).resolve() for key in names))
