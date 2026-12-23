"""Check the offline replay grader against actual winners and the two-ply oracle."""
import argparse
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from run_dupre_audit import SHARED, controls, live_summary
from run_dupre_depth_exam import fixture, run
from run_dupre_planning_exam import engine, key, notation, read, save, valid_full, verified_continuation


def perspective(pos, side):
    result = deepcopy(pos)
    if side == "black":
        result["current_turn"] = side
        for piece in result["pieces"]:
            piece["color"] = "black" if piece["color"] == "white" else "white"
            piece["coordinate"][0] = 7 - piece["coordinate"][0]
            if "draw_target" in piece["custom"]:
                target = piece["custom"]["draw_target"]
                target[0] = 7 - target[0]
    return result


def audit(out, godot, name, pos, side):
    board = perspective(pos, side)
    path = out / (name + ".json")
    save(path, dict(schema="crpg_dupre_fixed_work_fixture", version=1, position=board,
                    source=dict(record=f"synthetic:{name}-{side}", frame=0)))
    return engine(godot, out, path, "audit", "--reply-facts=on")["audit"]


def check_board(out, godot, name, pos, side):
    enemy = "white" if side == "black" else "black"
    rows = audit(out, godot, name, pos, side)
    assert rows and not any(r["unsettled"] or r["terminal"] for r in rows)
    origin = "b2" if side == "white" else "b7"
    winning = {origin + "-b4", origin + "-e2"} if side == "white" else {origin + "-b5", origin + "-e7"}
    if name == "pass":
        winning = {origin + "-b8", origin + "-h2"} if side == "white" else {origin + "-b1", origin + "-h7"}
    if name in ("cancel", "absent", "ordinary"):
        winning = set()
    witnessed = {notation(r) for r in rows if any(q["winner"] == side for q in r["reply_facts"])}
    assert witnessed == winning, (side, name, witnessed)
    retained = name in ("shot", "pass")
    for row in rows:
        outcomes = [q["winner"] for q in row["reply_facts"]]
        assert outcomes and len(outcomes) == row["reply_count"]
        assert row["next_actor"] == (side if retained else enemy)
        forced_loss = all(w == enemy for w in outcomes) if retained else enemy in outcomes
        assert row["loss"] == forced_loss, (side, name, notation(row), outcomes, row["loss"])
        assert bool(row["losing_reply"]) == row["loss"]
    if name == "ordinary":
        assert any(r["loss"] for r in rows) and any(not r["loss"] for r in rows)
    if name in ("shot", "pass", "cancel"):
        trial = run(out, godot, name, "exact-roots", "static", "tactical", 2, -1, -1)
        assert trial["depth"] == 2 and not trial["stop"]
        assert {notation(r["action"]) for r in trial["root_rows"] if r["value"] == 1000000} == winning
    print(side, name, len(rows), "roots,", sum(r["reply_count"] for r in rows),
          "continuations, winning setups", sorted(winning), flush=True)
    return winning, {key(r): r for r in rows}


def measure_live(out, godot, source, side, winning, audit_rows):
    """Require a real winning choice with honest counts on both clock settings."""
    board = read(source)
    for cap in (("seven", "full") if source.stem == "shot" else ("full",)):
        settings = dict(think_seconds=7, unlimited_time=cap == "full", unlimited_replies=cap == "full")
        board["review_context"] = dict(settings=settings, seed=90210, history_label="synthetic, book off")
        name = f"{source.stem}-{side}-{cap}"
        path = out / (name + ".json")
        save(path, board)
        result = engine(godot, out, path, "recorded", *SHARED)
        assert result["limits"] == ([-1, -1, 6] if cap == "full" else [7000, 4096, 6])
        save(out / (name + ".live.json"), result)
        stats = live_summary(result)
        scores = {notation(c["action"]): c.get("search_score") for c in result["candidates"]
                  if notation(c["action"]) in winning}
        print(name, stats["move"], stats["status"], "scores", scores,
              "covered", stats["covered"], "of", stats["available"], flush=True)
        p = result["performance"]
        if cap == "full":
            assert valid_full(result)
        proven = [c for c in result["candidates"] if "winning_continuation" in c]
        assert p["winning_continuation_candidates"] == len(proven)
        assert {notation(c["action"]) for c in proven} == winning, (name, proven)
        if winning:
            assert stats["move"] in winning and stats["status"] == "winning_continuation"
            assert p["selected_next_actor"] == side and not p["unverified"]
            assert stats["exact"] + len(winning) + p["incomplete_root_candidates"] == stats["prepared"]
            assert stats["prepared"] == p["retained_turn_candidates"]
            assert stats["covered"] == len(winning) and p["incomplete_root_candidates"] > 0
            assert p["winning_outstanding_replies"] == sum(c["replies_available"] - c["replies_evaluated"] for c in proven)
            for c in proven:
                assert verified_continuation(c, audit_rows[key(c["action"])])
                witness = c["winning_continuation"]
                assert c["search_score"] == 1000000 and witness["winner"] == c["next_actor"] == side
                assert c["action"]["target"] == witness["from"] and witness["path"] == [witness["target"]]
        else:
            assert not p["retained_turn_candidates"] and p["selected_next_actor"] != side
            assert stats["status"] != "winning_continuation"


def check_terminal(out, godot, base, side):
    board = fixture(base, [("white", "classic_king", "a1", 0), ("black", "classic_king", "h8", 0),
                           ("white", "rook", "b8", 0)])
    rows = audit(out, godot, "terminal", board["position"], side)
    terminal = [r for r in rows if r["terminal"]]
    assert [notation(r) for r in terminal] == (["b8-h8"] if side == "white" else ["b1-h1"])
    move = terminal[0]
    assert move["win"] and not move["loss"] and not move["reply_count"] and not move["next_actor"]
    print(side, "immediate win", notation(move), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--live-out", type=Path, help="Also verify live decisions and save the complete reports")
    args = parser.parse_args()
    if args.live_out:
        args.live_out = args.live_out.resolve()
        args.live_out.mkdir(parents=True, exist_ok=True)
        if any(args.live_out.iterdir()):
            parser.error("Use a fresh directory for --live-out")
    base = read("tests/fixtures/dupre_replay/planning_pawn_race.json")
    saved = dict(controls(base))
    absent = deepcopy(saved["archerpass"])
    next(p for p in absent["pieces"] if p["type"] == "archer_king")["custom"] = dict(arrows=2)
    canceled = deepcopy(saved["archerpass"])
    # Keep the same target identity but put it beyond Archer range.
    next(p for p in canceled["pieces"] if p["type"] == "pawn")["coordinate"] = [2, 0]
    ordinary = fixture(base, [("white", "classic_king", "a1", 0), ("black", "classic_king", "h8", 0),
                              ("black", "rook", "b8", 0)])["position"]
    with TemporaryDirectory() as tmp:
        out = Path(tmp).resolve()
        for side in ("white", "black"):
            check_terminal(out, args.godot, base, side)
            for name, board in (("shot", saved["archerpass"]), ("cancel", canceled), ("absent", absent),
                                ("pass", saved["retain"]), ("ordinary", ordinary)):
                winning, audit_rows = check_board(out, args.godot, name, board, side)
                if args.live_out:
                    measure_live(args.live_out, args.godot, out / (name + ".json"), side, winning, audit_rows)


if __name__ == "__main__":
    main()
