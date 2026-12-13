"""Reproduce the Cannon frame-158 diagnosis, not a test requiring Dupre to blunder."""
import argparse
import hashlib
import json
from pathlib import Path

from review_dupre_fallback import identity, selected
from review_dupre_matches import fixture
from review_dupre_quality import engine
from summarize_dupre_quality import notation


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        ap.error("use a fresh output directory")
    name = "laptop_player_necro_v_dupre_cannon"
    game = json.loads(Path("saved_matches", name + ".crpggame").read_bytes())
    fx = fixture(game, name, 158)
    turn, next_turn = game["frames"][158:160]
    key = [fx["position"], turn["action"], next_turn["action"]]
    assert hashlib.sha256(json.dumps(key, sort_keys=True, separators=(",", ":")).encode()).hexdigest() == (
        "0f6c4dbeaa48b2b5c74c5181e0ed42dd73d337cd1d7bf17147503c936907d1f1")
    fx["study"] = dict(root=turn["action"], setup=next_turn["action"],
                       after_root=turn["position"], after_setup=next_turn["position"])
    def run(label, mode, *opts):
        result = engine(args.godot, out, fp, mode, *opts)
        assert result["source"] == fx["source"]
        (out / (label + ".json")).write_text(json.dumps(result))
        return result

    fp = out / "full.fixture.json"
    fx["review_context"]["settings"].update(unlimited_time=True, unlimited_replies=True)
    fp.write_text(json.dumps(fx))
    board = run("board", "previous-defense")
    assert board["historical"] == {"after_root_diff": [], "after_setup_diff": []}
    legal = {identity(x["action"]) for x in board["roots"]}
    targets = {}
    for move in ("d3-e4", "d3-f1", "d3-a6"):
        a, = [x["action"] for x in board["roots"] if notation(x["action"]) == move]
        targets[move] = json.dumps(a, separators=(",", ":"))
        audit = run(move + ".audit", "previous-defense", "--challenge=" + targets[move], "--all-answers=on")
        alone = run(move + ".isolated", "isolated-root", "--choice=" + targets[move])
        assert audit["status"] != "unknown" and identity(selected(alone)) == identity(a)
        assert all(r["valid"] and r["complete"] for r in alone["examined"])
        assert len({identity(r["reply"]) for r in alone["examined"]}) == audit["total"] == len(alone["examined"])
        seq, check = next((i, r) for i, r in enumerate(alone["examined"], 1)
                          if identity(r["reply"]) == identity(next_turn["action"]))
        rank, entry = next((i, r) for i, r in enumerate(alone["ranked"], 1) if identity(r["action"]) == identity(a))
        print(move, "policy rank/score:", rank, entry["policy"], "Qb8 ordinal/score:", seq, check["score"],
              "survival:", audit["status"], flush=True)

    admit = ["--admit-root=" + targets["d3-a6"]]
    reserve = ["--quiet-order=reserve", "--blind=on"]
    for label, flags, limits in [("seven", ["--budget-ms=7000"], [7000, 4096]),
                                 ("full", [], [-1, -1])]:
        fp = out / (label + ".fixture.json")
        if label == "seven":
            fx["review_context"]["settings"].update(unlimited_time=False, unlimited_replies=False, think_seconds=7)
            fp.write_text(json.dumps(fx))
        for arm, opts in [("live", []), ("admit", admit), ("reserve", reserve), ("both", reserve + admit)]:
            r = run(label + "." + arm, "recorded", *opts, *flags)
            p = r["performance"]
            assert r["limits"][:2] == limits and r["restored_rng"] and not r["book_enabled"]
            assert p["backend"] == "classic_core" and p["invalid_root_candidates"] == 0
            assert {identity(a) for a in r["legal"]} == legal
            if label == "full": assert p["incomplete_root_candidates"] == 0
            if arm in ("reserve", "both"): assert not r["king_net"]["watched"] and r["king_net"]["probes"] <= 1
            print(label, arm, notation(selected(r)), p["selected_status"], p["evaluated_reply_count"],
                  "replies;", p["incomplete_root_candidates"], "incomplete;", round(r["elapsed_usec"]/1e6, 2), "s", flush=True)


if __name__ == "__main__":
    main()
