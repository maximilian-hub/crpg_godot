"""Study one earlier decision in the all-refuted cohort; run from the project root."""
import argparse
import hashlib
import json
from pathlib import Path

from review_dupre_fallback import identity, selected
from review_dupre_last_defense import endings, verdict
from review_dupre_matches import fixture
from review_dupre_quality import engine
from summarize_dupre_quality import notation


def summarize(folder, name, fx, fingerprint, decisions):
    def read(stage):
        base = decisions if stage in ("five", "full") else folder
        trial = json.loads((base / (name + "." + stage + ".json")).read_bytes())
        if trial["source"] != fx["source"] or trial["fixture_sha256"] != fingerprint:
            raise ValueError("Mixed trials: " + name)
        return trial

    audit, classification = read("setup"), read("classify")
    roots = {identity(r["action"]): r for r in audit["roots"]}
    result = dict(source=fx["source"], archived=notation(fx["study"]["root"]),
                  setup=notation(fx["study"]["setup"]), replay_differences=audit["historical"],
                  root_count=len(roots), verdict=classification["status"])
    for stage in ("five", "full"):
        trial = read(stage)
        if {identity(a) for a in trial["legal"]} != roots.keys():
            raise ValueError("Search and audit disagree about legal roots")
        root = roots[identity(selected(trial))]
        result[stage] = dict(move=notation(root["action"]), immediate=root["immediate"]["status"],
                             after_setup=root["setup"]["status"], search=trial["performance"]["selected_status"])
    for challenge in classification["challenges"]:
        if challenge["status"] in ("holds", "holds all setups"):
            result["example"] = notation(challenge["roots"][0]["action"])
            result["setups_tested"] = challenge.get("tested", 0)
            break
    return result


def inputs(last):
    digests = {(fx["source"]["record"], fx["source"]["frame"]): digest
               for fx, _, _, digest in endings(Path("saved_matches"))}
    for case in json.loads(last.read_bytes()):
        if case["verdict"] != "all refuted":
            continue
        record, frame = case["source"]["record"], case["source"]["frame"]
        if digests.get((record, frame)) != case["digest"]:
            raise ValueError("Ending no longer matches saved cohort: " + str(case["source"]))
        prior = json.loads((last.parent / f"{record}.{frame}.audit.json").read_bytes())
        if prior["source"] != case["source"] or verdict(prior["roots"]) != "all refuted":
            raise ValueError("Missing legal-root evidence: " + record)
        i = frame - 2
        game = json.loads((Path("saved_matches") / (record + ".crpggame")).read_bytes())
        frames = game["frames"]
        ours, setup, last_move = frames[i:i+3]
        if (i < 1 or setup["kind"] != "gameplay" or ours["ai"]["color"] != last_move["ai"]["color"]
                or setup["action"]["color"] == ours["ai"]["color"] or ours["ai"]["performance"]["book_hit"]):
            raise ValueError("Not consecutive ordinary turns: " + record)
        fx = fixture(game, record, i)
        fx["review_context"]["settings"].update(unlimited_time=True, unlimited_replies=True)
        fx["study"] = dict(root=ours["action"], setup=setup["action"], after_root=ours["position"],
                           after_setup=setup["position"], ending_digest=case["digest"])
        yield record + "." + str(i), fx


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--last", required=True, type=Path, help="Previous last-defense summary.json")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--stage", required=True, choices=["five", "full", "setup", "challenge", "classify", "report", "admit-five", "admit-full"])
    ap.add_argument("--cases", nargs="+", help="Optional record.frame identifiers")
    ap.add_argument("--decisions", type=Path, help="For report: separate directory containing the timed/uncapped trials")
    ap.add_argument("--choice", help="Challenge one legal root, in the notation printed by the setup stage")
    args = ap.parse_args()
    folder = args.out.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    cases = dict(inputs(args.last))
    if args.cases and not set(args.cases) <= cases.keys():
        ap.error("Unknown case")
    admission = args.stage.startswith("admit-")
    if bool(args.choice) != (args.stage == "challenge" or admission):
        ap.error("Specify --choice for challenge or admit-five/admit-full only")
    if args.decisions and args.stage != "report":
        ap.error("--decisions applies to report only")
    for name in args.cases or cases:
        fx = cases[name]
        fp = folder / (name + ".fixture.json")
        encoded = json.dumps(fx)
        if fp.exists() and fp.read_text() != encoded:
            raise ValueError("Fixture changed: " + name)
        fp.write_text(encoded)
        if args.stage == "report":
            print(json.dumps(summarize(folder, name, fx, hashlib.sha256(encoded.encode()).hexdigest(),
                                       args.decisions or folder)))
            continue
        dest = folder / (name + "." + args.stage + ("." + args.choice if args.choice else "") + ".json")
        if dest.exists():
            raise ValueError("Result already exists: " + str(dest))
        if args.stage == "classify":
            # A root must survive immediate replies AND withstand the recorded
            # setup (or prevent it). Neither alone proves a playable defense.
            audit = json.loads((folder / (name + ".setup.json")).read_bytes())
            assert audit["fixture_sha256"] == hashlib.sha256(encoded.encode()).hexdigest()
            assert len({identity(row["action"]) for row in audit["roots"]}) == len(audit["roots"])
            challenges = []
            status = "all refuted" if audit["roots"] else "unknown"
            for row in audit["roots"]:
                if row["immediate"]["status"] == "loses" or row["setup"]["status"] == "loses":
                    continue
                trial = engine(args.godot, folder, fp, "previous-defense",
                               "--challenge=" + json.dumps(row["action"], separators=(",", ":")))
                assert trial["source"] == fx["source"] and identity(trial["roots"][0]["action"]) == identity(row["action"])
                challenges.append(trial)
                if trial["status"] in ("holds all setups", "holds"):
                    status = "defense exists"
                    break
                if trial["status"] != "refuted":
                    status = "unknown"
            r = dict(source=fx["source"], status=status, challenges=challenges)
            print(name, status, [(notation(t["roots"][0]["action"]), t["status"]) for t in challenges], flush=True)
        elif args.stage in ("five", "full") or admission:
            timed = args.stage.endswith("five")
            opts = ["--budget-ms=5000"] if timed else []
            if admission:
                audit = json.loads((folder / (name + ".setup.json")).read_bytes())
                assert audit["fixture_sha256"] == hashlib.sha256(encoded.encode()).hexdigest()
                a, = [r["action"] for r in audit["roots"] if notation(r["action"]) == args.choice]
                opts += ["--admit-root=" + json.dumps(a, separators=(",", ":"))]
            r = engine(args.godot, folder, fp, "recorded", *opts)
            p = r["performance"]
            assert r["restored_rng"] and not p["book_hit"] and p["backend"] == "classic_core"
            assert not p["invalid_root_candidates"] and r["limits"][:2] == ([5000, -1] if timed else [-1, -1])
            assert timed or not p["incomplete_root_candidates"]
            assert not admission or identity(r["admitted_root"]) == identity(a)
            print(name, args.stage, notation(selected(r)), p["selected_status"], round(r["elapsed_usec"]/1e6, 2), flush=True)
        else:
            opts = []
            if args.stage == "challenge":
                audit = json.loads((folder / (name + ".setup.json")).read_bytes())
                a, = [r["action"] for r in audit["roots"] if notation(r["action"]) == args.choice]
                opts = ["--challenge=" + json.dumps(a, separators=(",", ":"))]
            r = engine(args.godot, folder, fp, "previous-defense", *opts)
            assert "error" not in r
            if args.stage == "setup":
                assert r["historical"].keys() == {"after_root_diff", "after_setup_diff"}, "Recorded line did not replay"
            print(name, args.stage, r.get("historical", {}), r.get("status", ""), flush=True)
        assert r["source"] == fx["source"]
        r["fixture_sha256"] = hashlib.sha256(encoded.encode()).hexdigest()
        dest.write_text(json.dumps(r))


if __name__ == "__main__":
    main()
