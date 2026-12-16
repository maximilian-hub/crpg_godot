"""Run from the game root: python3 -B tools/check_dupre_layout_parity.py --godot PATH."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from run_dupre_planning_exam import engine, freeze, read, save, sha

# Canonical JSON digests of every candidate row (including native paths,
# scores, statuses and evidence) from the original M1 fixed1 raw trials.
M1_CANDIDATES = {
    "cannon158": "6d2b69f214685a59867902cca9acdf8f05a8a8f45a4aec4f7ca0819133b08eff",
    "cannon34": "3d2310864672c05c8f2da2fe8e3da435514366f13be8c0277b3ae684b2782aa0",
    "race": "69f3f12c58d3921032fe7353eba935f47d10981ee7bbef97a97462f67275044b",
    "win44": "1f384d38e68715d6c9b63fc9753d78863c5540dc2aff2a2904ab11d8b272bd7a",
    "quarterly100": "55353fe26e0f2cf50b75e30a1934a8282fd2fdc80c748e00fb657cdda4856ee6",
    "wraith42": "b4cedee4a954021ea37fa152fbd6c46c0bdb586d7af3c7daec52d545f05a1a1d",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    args = parser.parse_args()
    baseline = {r["case"]: r for r in read("tools/dupre_planning_baseline.json")["rows"] if r["run"] == "fixed1"}
    with TemporaryDirectory() as folder:
        out = Path(folder)
        _, inputs = freeze(out, args.godot)
        for case, fixture in inputs.items():
            path = out / (case + ".json")
            save(path, fixture)
            ref = baseline[case]
            pair = []
            for layout in ("desktop", "mobile"):
                r = engine(args.godot, out, path, "fixed", "--sandbox-layout=" + layout)
                assert r["pair_screen"] and r["attack_masks"] and not r["book_enabled"], (case, layout)
                p = r["performance"]
                choice, = [c for c in r["candidates"] if c["selected"]]
                facts = dict(chosen=choice["action"], status=p["selected_status"], limits=r["limits"],
                             chosen_root_status=choice["status"], covered=p["covered_reply_count"],
                             chosen_covered=[choice["replies_evaluated"], choice["replies_available"]],
                             chosen_forcing=[choice["forcing_replies_evaluated"], choice["forcing_replies_total"]],
                             core_steps=p["core_resolution_count"], attempts=p["evaluated_reply_count"],
                             extensions=r["cost"]["quiescence_node_count"], invalid=p["invalid_root_candidates"])
                assert all(ref[k] == v for k, v in facts.items()), (case, layout, facts)
                assert sha(r["candidates"]) == M1_CANDIDATES[case], (case, layout, "candidate evidence")
                pair.append((r["legal"], r["selected"], r["candidates"], facts))
            assert pair[0] == pair[1], case
            print(case, "PASS", flush=True)


if __name__ == "__main__":
    main()
