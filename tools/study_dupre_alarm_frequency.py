"""Outcome-stratified ordinary one-HP decisions; run serially from the game root."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from compare_dupre_quiet_checks import TARGET, CONTROLS, TRANSFER
from review_dupre_fallback import identity, selected
from review_dupre_matches import archive_notes, fixture, frame_reports
from review_dupre_quality import engine
from summarize_dupre_quality import notation


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def cohort(folder=Path("saved_matches")):
    known = set([TARGET, *CONTROLS, *TRANSFER])
    for c in json.loads(Path("tools/dupre_quality_cases.json").read_bytes()):
        known.add(f"{c['record']}.{c['frame']}")
    for file, col in [("dupre_review_cases", 2), ("dupre_fallback_cases", 1)]:
        for c in json.loads(Path("tools", file+".json").read_bytes()):
            known.add(f"{c[col]}.{c[col+1]}")
    pool = defaultdict(list)
    seen = set()
    counts = Counter()
    for path in sorted(folder.glob("*.crpggame")):
        counts["exports"] += 1
        game = json.loads(path.read_bytes())
        # Hidden annotations must not promote marked turns into the ordinary
        # quality sample. Frozen technical studies still replay by name.
        if archive_notes(game, path.stem):
            counts["archived"] += 1
            continue
        frames = game["frames"]
        flagged = {report["flagged_frame"] for report in frame_reports(game, path.stem)}
        start = 0
        for end, last in enumerate(frames):
            if last["kind"] != "gameplay":
                start = end
                continue
            battle = last["position"]["battle"]
            if not battle["over"]: continue
            counts["completed_segments"] += 1
            if battle["result"] not in ("black", "white"):
                start = end
                continue
            for i in range(start+1, end+1):
                f = frames[i]
                ai = f.get("ai") or {}
                prev = frames[i-1]["position"]
                if ai.get("brain_id") != "dupre" or prev["battle"]["over"]: continue
                side = ai["color"]
                kings = [p for p in prev["pieces"] if p["color"] == side and p["type"].endswith("_king")]
                if len(kings) != 1 or kings[0]["current_hp"] != 1: continue
                if ai.get("performance", {}).get("book_hit") is not False or "rng_state" not in (ai.get("pre_decision_context") or {}): continue
                outcome = "win" if side == battle["result"] else "loss"
                counts["low_hp_"+outcome] += 1
                if end-i <= 4 or i in flagged or f"{path.stem}.{i}" in known: continue
                key = digest(prev)
                if key in seen: continue  # Conservative even if recorded policy history differs.
                seen.add(key)
                counts["eligible_"+outcome] += 1
                pool[path.stem,outcome].append(dict(record=path.stem, frame=i, side=side, outcome=outcome,
                                                    king=kings[0]["type"], board=key))
            start = end
    cases = []
    for (_, outcome), rows in sorted(pool.items()):
        # Long games don't get more votes. Give sparse winning games a second
        # turn only if separated by at least six half-moves. No search data.
        rows.sort(key=lambda r: digest(["alarm-frequency-v1", r["board"]]))
        cases.append(rows[0])
        if outcome == "win":
            other = next((r for r in rows if abs(r["frame"]-rows[0]["frame"]) >= 6), None)
            if other: cases.append(other)
    return dict(counts=dict(counts), cases=sorted(cases, key=lambda r: digest(["order",r["board"]])))


def challenge(godot, out, tag, game, i, fx, choices):
    """Untimed: adjudicate actual root choices, not their heuristic scores."""
    turn, following = game["frames"][i:i+2]
    audit_fx = dict(fx,study=dict(root=turn["action"],setup=following["action"],
                                 after_root=turn["position"],after_setup=following["position"]))
    fp = out/f"{tag}.audit.fixture.json"
    fp.write_text(json.dumps(audit_fx))
    for choice in {identity(x):x for x in choices}.values():
        dest = out/f"{tag}.{digest(identity(choice))[:16]}.audit.json"
        if dest.exists(): continue
        v = engine(godot,out,fp,"previous-defense","--challenge="+json.dumps(choice,separators=(",",":")))
        assert identity(v["roots"][0]["action"]) == identity(choice)
        dest.write_text(json.dumps(v))
        print(tag,"independent",notation(choice),v["status"],flush=True)


def audit_rechecks(godot, out, manifest):
    # An answer to the specific alarm does not establish that the incumbent
    # itself was good. Check every alarmed timed choice, even when unchanged.
    for i,c in enumerate(manifest["cases"],1):
        tag = f"{i:02}"
        t = json.loads((out/f"{tag}.clock.recover.json").read_bytes())
        if not t["king_net"]["recovery"]: continue
        game = json.loads(Path("saved_matches",c["record"]+".crpggame").read_bytes())
        fx = json.loads((out/f"{tag}.clock.fixture.json").read_bytes())
        assert digest(fx["position"]) == c["board"]
        challenge(godot,out,tag,game,c["frame"],fx,[t["chosen_native"]])


def run(godot, out, manifest):
    results = []
    for i, c in enumerate(manifest["cases"]):
        tag = f"{i+1:02}"
        game = json.loads(Path("saved_matches",c["record"]+".crpggame").read_bytes())
        fx = fixture(game,c["record"],c["frame"])
        assert digest(fx["position"]) == c["board"]
        side = game["frames"][c["frame"]]["ai"]["color"]
        king, = [p for p in fx["position"]["pieces"] if p["color"] == side and p["type"].endswith("_king")]
        assert (side, king["type"], king["current_hp"]) == (c["side"], c["king"], 1)
        terminal = next(f for f in game["frames"][c["frame"]:] if f["kind"] != "gameplay" or f["position"]["battle"]["over"])
        assert terminal["kind"]=="gameplay" and ("win" if terminal["position"]["battle"]["result"]==side else "loss") == c["outcome"]
        del fx["expected_selected"]
        fx["source"] = {"record":"blind","frame":0}
        def pair(mode):
            timed = mode == "clock"
            fx["review_context"]["settings"].update(unlimited_time=not timed, unlimited_replies=not timed, think_seconds=7)
            fp = out / f"{tag}.{mode}.fixture.json"
            fp.write_text(json.dumps(fx))
            trials = {}
            for arm in (["reserve","recover"] if (i+int(timed))%2 else ["recover","reserve"]):
                flag = "--budget-ms=7000" if timed else "--resolution-cap=1100"
                t = engine(godot,out,fp,"recorded","--quiet-order="+arm,"--blind=on",flag)
                p, k = t["performance"], t["king_net"]
                assert t["limits"][:2] == ([7000,4096] if timed else [-1,-1])
                assert t["source"] == fx["source"] and t["restored_rng"] and not t["book_enabled"] and not p["book_hit"]
                assert p["backend"] == "classic_core" and not p["invalid_root_candidates"] and not k["watched"]
                assert timed or p["core_resolution_count"] <= 1100
                t["chosen_native"] = selected(t)
                trials[arm] = t
                dest = out / f"{tag}.{mode}.{arm}.json"
                dest.write_text(json.dumps(t))
                if arm == "recover":
                    rec = k["recovery"]
                    assert k["recovery_resolutions"] <= 320 and (not rec or k["forcing_screen_complete"] and len(k["losses"])==1)
                    if rec:
                        assert (rec["result"]=="replaced") == (identity(rec["incumbent"]) != identity(t["chosen_native"]))
                        audited = engine(godot,out,fp,"alarm-audit","--trial="+str(dest))
                        assert "error" not in audited and (rec["result"]!="replaced" or p["unverified"])
            a,b = trials["reserve"], trials["recover"]
            assert {identity(x) for x in a["legal"]} == {identity(x) for x in b["legal"]}
            if not timed:
                assert a["king_net"]["visits"] == b["king_net"]["visits"]
                assert a["performance"]["core_resolution_count"] + b["king_net"]["recovery_resolutions"] == b["performance"]["core_resolution_count"]
                incumbent = b["king_net"]["recovery"].get("incumbent", b["chosen_native"])
                assert identity(incumbent) == identity(a["chosen_native"])
            return a,b

        def add(mode, a, b):
            k, p = b["king_net"], b["performance"]
            rec = k["recovery"]
            def moves(t): return notation(t["chosen_native"])
            row = dict(**c, mode=mode, baseline=moves(a), challenger=moves(b),
                       paired_change=int(identity(a["chosen_native"])!=identity(b["chosen_native"])),
                       nomination=len(k["nominations"]), proof=k["probes"], proof_unknown=k["unknowns"],
                       reserve_losses=len(k["losses"]), result=rec.get("result","inactive"),
                       incumbent_verdict=rec.get("incumbent_test",{}).get("status","-"),
                       extra=k["recovery_resolutions"], reserve_steps=k["steps"], status=p["selected_status"],
                       baseline_ms=round(a["elapsed_usec"]/1000), challenger_ms=round(b["elapsed_usec"]/1000),
                       baseline_work=a["performance"]["core_resolution_count"], challenger_work=p["core_resolution_count"])
            results.append(row)
            with (out/"rows.csv").open("w",newline="") as handle:
                writer = csv.DictWriter(handle,fieldnames=list(row),lineterminator="\n")
                writer.writeheader()
                writer.writerows(results)
            print(tag,c["record"],c["frame"],c["outcome"],mode,row["result"],row["extra"],row["baseline"],row["challenger"],flush=True)

        def audit_changes(a,b):
            # A timed pair can differ only because one ordinary search got farther.
            # Audit that separately from a real switch relative to the same run's incumbent.
            rec = b["king_net"]["recovery"]
            if identity(a["chosen_native"]) == identity(b["chosen_native"]) and rec.get("result") != "replaced": return
            choices = [a["chosen_native"], b["chosen_native"]]
            if rec.get("result") == "replaced": choices.append(rec["incumbent"])
            challenge(godot,out,tag,game,c["frame"],fx,choices)

        a,b = pair("clock")
        add("clock",a,b)
        audit_changes(a,b)
        if i==0 or a["king_net"]["losses"] or b["king_net"]["losses"] or identity(a["chosen_native"]) != identity(b["chosen_native"]):
            a,b = pair("work")
            add("work",a,b)
            audit_changes(a,b)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--manifest",type=Path,help="Replay a frozen selection instead of drawing from today's corpus.")
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): ap.error("use a fresh output directory")
    manifest = json.loads(args.manifest.read_bytes()) if args.manifest else cohort()
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print("Frozen before search:",manifest["counts"],Counter(c["outcome"] for c in manifest["cases"]),flush=True)
    run(args.godot,out,manifest)
    audit_rechecks(args.godot,out,manifest)
