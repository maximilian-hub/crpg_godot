"""Independently test immediate and three-action winning opportunities for both players."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from build_dupre_resistance import analyze, layout
from check_dupre_native import compare
from dupre_advanced_arena import ROOT, batch
from dupre_proofs import goal
from dupre_supplement import digest, read, require, save, sha
import review_dupre_advanced_defenses as defense
from review_dupre_advanced_records import clean
from time_dupre_advanced_regular import stamp

PLAN = ROOT / "chances.json"


def positions(root, series, reset):
    """Bind the screen to both the graded series and the actual settled positions."""
    played = root / ("play-" + series)
    scored = root / ("grade-" + series)
    path = scored / (series + "-checked.json")
    compare(digest(ROOT / (("reset-" if reset else "") + path.name)), digest(path))
    grade, rows = read(path), read(scored / "rows.json")
    log = read(played / "complete.json")
    compare([series, sha(log), sha(rows), read(played / "arena.json")],
            [grade["series"], grade["inputs"], grade["verified"], grade["arena"]])
    boards, games, used = {}, {}, set()
    compare(set(log["marks"]), set(grade["results"]["games"]))
    for tag, mark in log["marks"].items():
        jobs = read(played / tag / "in.json")
        job, = jobs
        receipt, (game,) = batch(played, tag, jobs)
        compare(mark, receipt)
        summary = grade["results"]["games"][tag]
        turns = game["turns"]
        compare([tag, summary["signal"], summary["length"]],
                [game["id"], sha([t["played"] for t in turns]), len(turns)])
        panel = tag.split(".")[1] if series == "regular" else job["pace"]
        track = games[tag] = []
        p = clean(job["position"])
        for t in turns:
            key = tag + "/" + t["id"]
            require(key not in used and not p["battle"]["over"], "Invalid turn " + key)
            used.add(key)
            r = rows[key]
            compare(p, clean(t["public"]))
            side = p["current_turn"]
            compare([side, side, job["players"][side], t["engine"], sha(t["played"])],
                    [t["played"]["color"], r["side"], t["engine"], r["player"], r["action"]])
            code = sha(p)
            compare(p, boards.setdefault(code, p))
            p = clean(t["settled"])
            answers = t["played"]["choices"]
            require(all(a["owner"] in ("white", "black") for a in answers), "Unknown response owner")
            track.append(dict(board=code, side=side, player=r["player"], panel=panel, move=r["move"],
                              choices=answers, other=any(a["owner"] != side for a in answers),
                              book=r["hit"], timely=r["timely"], fallback=bool(r.get("fallback")),
                              actual=r.get("actual", "regular"), winner=p["battle"]["result"]))
        if not p["battle"]["over"]:
            # The observation cap may stop play with a live board to test.
            boards.setdefault(sha(p), p)
            track[-1]["live"] = sha(p)
    compare(set(rows), used)
    return digest(path), boards, games


def requests(boards, games, depth, limit):
    keys = sorted({t["board"] for turns in games.values() for t in turns})
    return {k: goal(boards[k], boards[k]["current_turn"], True, depth, limit=limit) for k in keys}


def blocks(jobs):
    keys = sorted(jobs)
    for i in range(0, len(keys), 32):
        yield {k: jobs[k] for k in keys[i:i+32]}


def screen(exe, jobs):
    """Estimate certificate size before committing the game to the full replay."""
    results = {}
    for group in blocks(jobs):
        for k, a in analyze(exe, group).items():
            results[k] = dict(status=a["status"], work=a["work"],
                              commands=sum(max(1, -n) for n in a["tokens"]))
    return results


def confirm(godot, resist, folder, identity, jobs):
    """Only cache fully replayed blocks, keyed by the verifier and exact questions."""
    folder.mkdir(exist_ok=True)
    results = {}
    for group in blocks(jobs):
        key = sha([identity, group])
        path = folder / (key + ".json")
        if not path.exists():
            verified, _ = defense.resolve(godot, resist, folder, group)
            save(path, dict(key=key, answers=verified, check=sha(verified)))
        saved = read(path)
        verified = saved["answers"]
        compare([key, sha(verified), set(group)], [saved["key"], saved["check"], set(verified)])
        for k, q in group.items():
            v = verified[k]
            compare([q["depth"], q["side"], sha(q["position"])], [v["depth"], v["target"], v["board"]])
        results.update(verified)
    return results


def opportunities(boards, games, depth, verified, limit):
    """Keep the pre-move and post-move questions at the same absolute deadline."""
    observations, tests = {}, {}

    def test(board, side, horizon):
        q = goal(boards[board], side, True, horizon, limit=limit)
        code = sha(q)
        compare(q, tests.setdefault(code, q))
        return code

    for tag, turns in games.items():
        for i, t in enumerate(turns):
            pre = verified.get(t["board"])
            if not pre or pre["status"] != "won":
                continue
            side = t["side"]
            key = tag + "/" + str(i+1)
            current = observations[key] = dict(t, game=tag, number=i+1)
            if i and turns[i-1]["side"] != side:
                previous = turns[i-1]
                current.update(opponent=previous["player"], previous=previous["move"],
                               earlier_choices=previous["choices"], earlier_other=previous["other"],
                               before=test(previous["board"], side, depth+1))
            if depth > 1 and not t["winner"]:
                board = turns[i+1]["board"] if i+1 < len(turns) else t["live"]
                current["after"] = test(board, side, depth-1)
            line = turns[i:i+depth]
            end = line[-1]["winner"]
            if end:
                current["observed"] = "win" if end == side else "other"
            else:
                current["observed"] = "cap" if len(line) < depth else "live"
    return observations, tests


def assess(row, answers):
    if row["winner"] == row["side"]:
        kept = "finished"
    elif "after" in row:
        kept = dict(won="kept", survives="released", open="unresolved")[answers[row["after"]]["status"]]
    else:
        kept = "released"
    prior = "no_opposing_turn"
    if "before" in row:
        prior = dict(won="forced", survives="could_hold", open="prior_open")[answers[row["before"]]["status"]]
    return dict(row, conversion=kept, prior=prior)


def summarize(games, events, verified):
    groups, tags = defaultdict(Counter), defaultdict(set)
    for turns in games.values():
        for t in turns:
            counts = groups[t["panel"] + "/" + t["player"]]
            counts["turns"] += 1
            counts[verified.get(t["board"], {}).get("status", "screen_only")] += 1
    for event in events.values():
        label = event["panel"] + "/" + event["player"]
        counts = groups[label]
        tags[label].add(event["game"])
        counts[event["conversion"]] += 1
        counts[event["prior"]] += 1
        counts["observed_" + event["observed"]] += 1
        counts["opposing_choice"] += int(event["other"])
    for label, counts in groups.items():
        counts["games_with_win"] = len(tags[label])
        compare(counts["won"], sum(counts[k] for k in ("finished", "kept", "released", "unresolved")))
    return {k: dict(c) for k, c in groups.items()}


def run(godot, root, finder, resist, out, series, reset, stage):
    config = read(PLAN)
    require(series in config["repeat" if reset else "series"], "Unknown series")
    source, boards, games = positions(root, series, reset)
    folder = out / series
    folder.mkdir(parents=True, exist_ok=True)
    spec = layout(finder, resist)["version"]
    key = dict(plan=digest(PLAN), driver=digest(Path(defense.__file__)), verifier=spec,
               godot=digest(godot), source=source, series=series, reset=reset)
    evidence = dict(key, method=digest(Path(__file__)), depths={})
    for depth in config["depths"]:
        jobs = requests(boards, games, depth, config["limit"])
        path = folder / ("screen-" + str(depth) + ".json")
        version = sha([key, jobs])
        if not path.exists():
            raw = screen(resist / "analysis", jobs)
            stamp(path, dict(version=version, rows=raw, check=sha(raw)), True)
        cache = read(path)
        raw = cache["rows"]
        compare([version, sha(raw), set(jobs)], [cache["version"], cache["check"], set(raw)])
        total = Counter(r["status"] for r in raw.values())
        commands = sum(r["commands"] for r in raw.values())
        print(series, depth, len(jobs), total, commands, "commands", flush=True)
        if stage == "scan":
            continue
        checks = {}
        for negative in (False, True):
            if negative and depth > 1 and stage != "complete":
                continue
            batch_jobs = {k: jobs[k] for k in jobs if (raw[k]["status"] == "survives") == negative}
            checks.update(confirm(godot, resist, folder / "proofs", key, batch_jobs))
        for k, row in checks.items():
            observed = raw[k]
            status = observed["status"]
            compare([status if status in ("won", "survives") else "open", observed["work"], observed["commands"]],
                    [row["status"], row["work"], row.get("actions", 0) + row.get("prompts", 0)])
        found, tests = opportunities(boards, games, depth, checks, config["limit"])
        replies = confirm(godot, resist, folder / "proofs", key, tests)
        events = {k: assess(v, replies) for k, v in found.items()}
        summary = summarize(games, events, checks)
        totals = {a: sum(r.get(a, 0) for r in [*checks.values(), *replies.values()])
                  for a in ("actions", "prompts", "leaves")}
        evidence["depths"][str(depth)] = dict(screen=digest(path), scope=dict(total), commands=commands,
                verified=sha(checks), replay=totals, unchecked=len(jobs)-len(checks),
                attacks={k: r for k, r in checks.items() if r["status"] == "won"},
                events=events, replies=replies, summary=summary)
        print(series, depth, summary, flush=True)
    if stage != "scan":
        save(out / ("chances-" + series + ".json"), evidence)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("scan", "review", "complete"))
    cli.add_argument("--reset", action="store_true")
    cli.add_argument("--series", required=True, nargs="+", choices=read(PLAN)["series"])
    for name in ("godot", "root", "finder", "resist", "out"):
        cli.add_argument("--" + name, type=Path, required=True)
    args = cli.parse_args()
    for arm in args.series:
        run(args.godot.resolve(), args.root.resolve(), args.finder.resolve(), args.resist.resolve(),
            args.out.resolve(), arm, args.reset, args.stage)
