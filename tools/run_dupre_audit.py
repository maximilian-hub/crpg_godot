"""Reproduce the December 2026 audit from the project root. No blind games."""
import argparse
import json
import subprocess
from pathlib import Path

from run_dupre_depth_exam import fixture, run
from run_dupre_planning_exam import engine, freeze, key, measure, notation, read, save, sha

PANEL = (
    "leviathan_bishop_defense", "leviathan_first_wave", "minotaur_checking_queen",
    "minotaur_last_defense_frame48", "necro_active_foothold", "nimzo_recovery_before_nc6",
    "quarterly_philidor_before_be7", "queen_hit_before_frame_20",
)
TRACE = ("cannon158", "cannon34", "wraith42")
SHARED = ("--attack-query=mask", "--pair-screen=on")


def controls(base):
    # The small-board fixture helper makes moved, one-HP units. Stun ticks on turn entry.
    white = ("white", "classic_king", "a1", 0)
    black = ("black", "classic_king", "h8", 2)
    rook = ("white", "rook", "b2", 0)
    units = {
        "draw": [("white", "archer_king", "e4", 0), ("black", "classic_king", "e6", 0)],
        "archerpass": [white, ("black", "archer_king", "e4", 0), rook, ("white", "pawn", "e6", 0)],
        "retain": [white, black, rook],
        "passpawn": [white, black, ("white", "pawn", "b6", 0)],
        "foolex": [("white", "checker", "c3", 0), ("black", "classic_king", "h8", 0)],
    }
    for name, pieces in units.items():
        position = fixture(base, pieces)["position"]
        for piece in position["pieces"]:
            if piece["type"] == "archer_king":
                piece.update(max_hp=2, current_cooldown=4, custom=dict(arrows=2))
                if name == "archerpass":
                    piece["custom"].update(draw_target=[2, 4], draw_target_piece_id="unit3", draw_turns_waited=0)
        if name == "foolex":
            position["fool_captures"] = {"white": 0}
        yield name, position


def supplement(out, godot):
    base = read(out / "race.fixture.json")
    boards = {}
    for name in PANEL:
        src = read(Path("tests/fixtures/dupre_replay") / (name + ".json"))
        boards[name] = src.get("position", src)
    boards.update(controls(base["position"]))
    for i, (name, pos) in enumerate(boards.items()):
        path = out / (name + ".json")
        ctx = dict(settings=dict(think_seconds=7, unlimited_time=False, unlimited_replies=False),
                   seed=90210, history_label="audit position only, book off")
        save(path, dict(base, position=pos, source=dict(record=name, frame=0), review_context=ctx))
        for arm in (("offline", "live") if name in PANEL and i % 2 else ("live", "offline")):
            if arm == "live":
                row = engine(godot, out, path, "recorded", *SHARED)
            elif name in PANEL:
                row = run(out, godot, name, "trial", "cheap", "tactical", 4, 7000, -1,
                          "--distance", "--sibling-first")
            elif name != "foolex":
                arm = "exact"
                row = run(out, godot, name, "exact-roots", "static", "tactical", 2, -1, -1)
            else:
                continue
            save(out / f"{name}.{arm}.json", row)
            print(name, arm, flush=True)
    for name in TRACE:
        r = engine(godot, out, out / (name + ".fixture.json"), "schedule", "--schedule=breadth",
                   "--reply-budget=1000000", "--trace=1", "--bound-evidence=1",
                   "--reference-roots=1", "--root-pruning=off", *SHARED)
        save(out / (name + ".trace.json"), r)
        print(name, "full trace", flush=True)


def grade(out, godot):
    for name in PANEL:
        selected = read(out / (name + ".live.json"))["selected"]
        predicted = read(out / (name + ".offline.json"))["line"][0]
        path = out / (name + ".choices.json")
        save(path, [selected, predicted])
        r = engine(godot, out, out / (name + ".json"), "audit", "--reply-facts=on",
                   "--audit-choices=" + str(path))
        assert all(not a["unsettled"] for a in r["audit"])
        assert {key(a) for a in r["audit"]} == {key(selected), key(predicted)}
        save(out / (name + ".grade.json"), r)
        print(name, "graded", flush=True)


def shadow(r, full):
    """Replay exact per-root prefixes. Keep every move in the inclusive five-point band."""
    roots = r["reference_roots"]
    assert r["selected"] == full["selected"]
    assert all(q["valid"] and q["complete"] and not q["defeated_by"] for q in r["trace"])
    assert all(c["status"] == "complete" and c["covered"] == c["available"] for c in roots)
    records = []
    for c in roots:
        rows = [q for q in r["trace"] if q["root"] == c["action"]]
        assert len(rows) == c["available"] and min(q["score"] for q in rows) == c["score"]
        records.append((c, rows))
    best = max(c["score"] for c in roots)
    band = [c for c in roots if c["score"] >= best - 5]
    assert any(key(c["action"]) == key(r["selected"]) for c in band)
    assert sum(len(rows) for _, rows in records) == len(r["trace"])
    assert sum(q["nodes"] for q in r["trace"]) == r["quiescence_nodes"]
    stats = {}
    for order in ["admitted", "policy", "oracle_root", "oracle_both"]:
        examined = []
        floor = -float("inf")
        work = records.copy()
        if order == "policy":
            policy = {key(c["action"]): c["policy_score"] for c in r["candidates"]}
            work.sort(key=lambda pair: -policy[key(pair[0]["action"])])
        if order.startswith("oracle"):
            work.sort(key=lambda pair: -pair[0]["score"])
        for c, rows in work:
            if order == "oracle_both":
                rows = sorted(rows, key=lambda q: q["score"])
            for q in rows:
                examined.append(q)
                if q["score"] < floor - 5:
                    assert c not in band
                    break
            else:
                floor = max(floor, c["score"])
        assert floor == best
        stats[order] = [len(examined), sum(q["nodes"] for q in examined)]
    stats["in_band"] = len(band)
    stats["actual"] = [full["performance"]["covered_reply_count"], full["cost"]["quiescence_node_count"]]
    stats["all"] = [len(r["trace"]), r["quiescence_nodes"]]
    return stats


def paired(out, godot):
    # One alternating matched-finish pair per board, then four deadline challenges.
    runs = [
        ("cannon158", -1, ["policy", "breadth"]),
        ("cannon34", -1, ["breadth", "policy"]),
        ("wraith42", -1, ["policy", "breadth"]),
        ("wraith42", 7000, ["policy"] * 3),
        ("cannon34", 7000, ["policy"]),
    ]
    for name, budget, arms in runs:
        for index, arm in enumerate(arms):
            tag = f"{name}.{arm}.{budget}.{index}"
            cmd = [godot, "--headless", "--path", ".", "--log-file", str(out / "order.log"),
                   "--script", "res://tools/dupre_audit_order.gd", "--",
                   str(out / (name + ".fixture.json")), arm, str(budget)]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            rows = [json.loads(line[6:]) for line in proc.stdout.splitlines() if line.startswith("ORDER ")]
            if proc.returncode or len(rows) != 1 or "SCRIPT ERROR" in proc.stdout:
                raise RuntimeError(proc.stdout[-1000:])
            save(out / (tag + ".order.json"), rows[0])
            print(tag, notation(rows[0]["selected"]), rows[0]["think_us"], flush=True)


def order_summary(out, stats):
    trials = {}
    for file in sorted(out.glob("*.order.json")):
        name, arm, budget, index, _, _ = file.name.split(".")
        r = read(file)
        roots = r.pop("roots")
        reference = read(out / (name + ".trace.json"))["reference_roots"]
        assert not r["invalid"] and len(roots) == len(reference)
        top = max(c["score"] for c in reference)
        for row, ref in zip(roots, reference):
            assert row["action"] == ref["action"]
            if row["status"] == "complete":
                assert row["search_score"] == ref["score"]
            if row["status"] == "pruned":
                assert ref["score"] < top - 5
        if budget == "-1":
            assert not r["incomplete"] and r["exact"] + r["pruned"] == len(reference)
            assert r["selected"] == read(out / (name + ".full.json"))["selected"]
            assert [r["attempts"], r["extensions"]] == stats[name]["policy" if arm == "policy" else "actual"]
        trials[".".join((name, arm, budget, index))] = r
    assert len(trials) == 10
    return trials


def check_followups(out, godot):
    for name in ("archerpass", *TRACE):
        if name == "archerpass":
            path = out / (name + ".json")
            rows = read(out / (name + ".exact.json"))["root_rows"]
            moves = [r["action"] for r in rows if r["value"] == 1000000]
            moves.append(read(out / (name + ".live.json"))["selected"])
        else:
            path = out / (name + ".fixture.json")
            moves = [read(out / f"{name}.{label}.json")["selected"] for label in ("seven1", "full")]
            moves.extend(read(f)["selected"] for f in out.glob(name + ".policy.7000.*order.json"))
        dst = out / (name + ".check_choices.json")
        save(dst, moves)
        result = engine(godot, out, path, "audit", "--reply-facts=on", "--audit-choices=" + str(dst))
        assert {key(a) for a in result["audit"]} == {key(a) for a in moves}
        save(out / (name + ".check.json"), result)


def live_summary(r):
    p = r["performance"]
    assert key(r["selected"]) in {key(a) for a in r["legal"]}
    assert not p["book_hit"] and p["backend"] == "classic_core" and not p["invalid_root_candidates"]
    return dict(move=notation(r["selected"]), path=r["selected"]["path"], status=p["selected_status"],
                legal=p["root_action_count"], prepared=p["prepared_root_candidates"],
                available=p["total_available_replies"], covered=p["covered_reply_count"], work=p.get("work_units_started"),
                attempts=p["evaluated_reply_count"], extensions=r["cost"]["quiescence_node_count"],
                exact=p["exact_root_candidates"], pruned=p["pruned_root_candidates"],
                elapsed_us=r["elapsed_usec"], think_us=p["thinking_usec"],
                first_complete_us=r["cost"]["time_to_first_completed_usec"],
                wait_us=r["cost"]["cooperative_wait_usec"], resolutions=p["core_resolution_count"])


def summarize(out):
    build = read(out / "build.json")
    data = dict(build={k: v for k, v in build.items() if k != "files"},
                incumbent={}, panel={}, controls={}, shadow={})
    for case in read(out / "frozen.json")["cases"]:
        name = case["id"]
        trials = {}
        for label in ("fixed1", "fixed2", "seven1", "seven2", "seven3", "full"):
            trials[label] = live_summary(read(out / f"{name}.{label}.json"))
        data["incumbent"][name] = trials
    for name in TRACE:
        data["shadow"][name] = shadow(read(out / f"{name}.trace.json"), read(out / f"{name}.full.json"))
    data["order_trials"] = order_summary(out, data["shadow"])
    data["followups"] = {}
    for name in ("archerpass", *TRACE):
        rows = read(out / (name + ".check.json"))["audit"]
        assert all(not row["unsettled"] for row in rows)
        data["followups"][name] = [
            dict(move=notation(row), path=row["path"], replies=row["reply_count"], floor=row["floor"],
                 helper_loss=row["loss"], outcomes=[[notation(q["reply"]), q["winner"]]
                     for q in row["reply_facts"] if q["winner"]]) for row in rows]
    for name in PANEL:
        live = read(out / f"{name}.live.json")
        r = read(out / f"{name}.offline.json")
        assert live["limits"] == [7000, 4096, 6] and r["stop"] in ("", "clock")
        assert r["depth"] > 0 and r["status"] in ("completed", "last_completed")
        grades = []
        for a in read(out / f"{name}.grade.json")["audit"]:
            # A reply can be another action by the original actor. Use the actual winner.
            assert not a["unsettled"]
            replies = a["reply_facts"]
            side = read(out / (name + ".json"))["position"]["current_turn"]
            wins = [q for q in replies if q["winner"] == ("white" if side == "black" else "black")]
            grades.append(dict(move=notation(a), path=a["path"], replies=len(replies),
                               terminal=a["terminal"], enemy_winning_replies=len(wins),
                               first_loss=notation(wins[0]["reply"]) if wins else "",
                               before=a["before"], after=a["after"], floor=a["floor"],
                               material_reply=notation(a["material_reply"])))
        data["panel"][name] = dict(position_sha256=sha(read(out / (name + ".json"))["position"]),
                                   incumbent=live_summary(live), line=[notation(a) for a in r["line"]],
                                   paths=[a["path"] for a in r["line"]], completed_depth=r["depth"],
                                   stop=r["stop"], resolutions=r["resolutions"], elapsed_us=r["elapsed_us"],
                                   iterations=[[i["depth"], i["resolutions"], i["elapsed_us"]] for i in r["iterations"]],
                                   audit=grades)
    for name, pos in controls(read(out / "race.fixture.json")["position"]):
        assert read(out / (name + ".json"))["position"] == pos
        r = read(out / (name + ".live.json"))
        details = dict(incumbent=live_summary(r), candidates=[
            dict(move=notation(a["action"]), policy=a["policy_score"], score=a.get("search_score"),
                 status=a["status"], reason=a["reason"]) for a in r["candidates"]])
        if name != "foolex":
            trial = read(out / (name + ".exact.json"))
            assert trial["depth"] == 2 and not trial["stop"]
            details["two_ply"] = dict(line=[notation(m) for m in trial["line"]], value=trial["value"],
                                      winning_roots=[notation(a["action"]) for a in trial["root_rows"]
                                                     if a["value"] == 1000000])
        data["controls"][name] = details
    # One row per position, with all counts and line paths in each row.
    def compact(obj):
        return json.dumps(obj, separators=(",", ":"))

    blocks = []
    for section, entries in data.items():
        body = ",\n".join("    " + compact(k) + ": " + compact(v) for k, v in entries.items())
        blocks.append("  " + compact(section) + ": {\n" + body + "\n  }")
    (out / "dupre_audit_results.json").write_text("{\n" + ",\n".join(blocks) + "\n}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error("Use an empty output directory")
    manifest, inputs = freeze(out, args.godot)
    measure(out, args.godot, manifest["cases"], inputs)
    supplement(out, args.godot)
    grade(out, args.godot)
    paired(out, args.godot)
    check_followups(out, args.godot)
    summarize(out)


if __name__ == "__main__":
    main()
