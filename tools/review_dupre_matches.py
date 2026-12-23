"""Run from the game root. No dependencies outside Python 3 and Godot 4.5.

python3 tools/review_dupre_matches.py --godot /path/to/Godot --out /tmp/dupre-review
Results are one JSON file per trial; use a fresh directory for each build.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess


# Start of the new Android review process. Game creation is preserved on
# copy and export, unlike file timestamps. Godot writes UTC without a suffix.
ANDROID_REVIEW_START = datetime(2026, 12, 21, 3, 24, tzinfo=timezone.utc)


def key(action):
    return tuple(json.dumps(action[k], separators=(",", ":")) for k in ("kind", "from", "target", "path"))


def archive_notes(record, stem=""):
    """Archive the earlier Android collection, including later copies."""
    platform = (record.get("build") or {}).get("platform", "")
    android = str(platform).strip().casefold() == "android"
    if not android and not stem.casefold().startswith("android_"):
        return False
    try:
        created = datetime.fromisoformat(str(record.get("created_utc", "")).replace("Z", "+00:00"))
    except ValueError:
        return True  # Undated legacy Android exports stay archived.
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return created < ANDROID_REVIEW_START


def frame_reports(record, stem=""):
    """Unreviewed leads only. An annotation is never a target move."""
    if archive_notes(record, stem):
        return []
    if record.get("reports"):
        return record["reports"]
    legacy = record.get("report") or {}
    return [legacy] if legacy.get("flagged_frame", -1) >= 0 else []


def inventory(folder):
    records, rows, decisions = {}, [], set()
    for file in sorted(folder.glob("*.crpggame")):
        data = json.loads(file.read_text())
        archived = archive_notes(data, file.stem)
        if archived:
            # Suppress both the original single note and its multi-frame
            # replacement in the in-memory records as well as inventory.json.
            data = dict(data, report={}, reports=[])
        records[file.stem] = data
        prefix = hashlib.sha256()
        ids, configs, ai_turns = [], set(), 0
        for frame in data["frames"]:
            for k in ("position", "action"):
                prefix.update(json.dumps(frame[k], sort_keys=True, separators=(",", ":")).encode())
            ids.append(prefix.hexdigest())
            ai = frame.get("ai") or {}
            if ai.get("brain_id") == "dupre":
                ai_turns += 1
                c = frame["context"]
                cfg = (ai["color"], c.get("ai_sides"), c.get("dupre_settings", {}).get(ai["color"]))
                configs.add(json.dumps(cfg, sort_keys=True))
                decisions.add((ids[-1], ai["color"]))
        rows.append(dict(file=file.name, prefixes=ids, report=data.get("report", {}), reports=frame_reports(data,file.stem),
                         annotation_status="archived" if archived else "unreviewed",
                         platform=(data.get("build") or {}).get("platform","unknown"),
                         configs=sorted(configs), ai_turns=ai_turns, summary=data.get("performance_summary", {}),
                         kings=[(p["color"], p["type"]) for p in data["frames"][-1]["position"]["pieces"] if "king" in p["type"]]))
    for row in rows:
        row["shared_prefix_frames"] = {other["file"]: next((i for i,(a,b) in enumerate(zip(row["prefixes"],other["prefixes"])) if a!=b),
                min(len(row["prefixes"]),len(other["prefixes"]))) for other in rows if other is not row}
    for row in rows:
        row["frames"] = len(row.pop("prefixes"))
    return records, dict(exports=rows, unique_recorded_dupre_decisions=len(decisions))


def fixture(record, stem, i):
    frames = record["frames"]
    if not 0 < i < len(frames): raise ValueError("Frame must follow a settled position")
    f = frames[i]
    ai = f["ai"]
    color = ai["color"]
    if (ai["brain_id"] != "dupre" or f["kind"] != "gameplay" or f["action"].get("color") != color
            or key(ai["selected"]) != key(f["action"]) or frames[i-1]["position"]["current_turn"] != color):
        raise ValueError("Recorded choice, actor or path disagrees with committed frame")
    prev = frames[i-1]["position"]
    start = max(j for j in range(i) if frames[j]["kind"] != "gameplay")
    # Approximation: sessions/settings can reset without a board edit. Never
    # claim this reconstructs a private opening session or an exact replay.
    # ChessCpuPlayer calls on_position_settled after its own execution, not
    # after the opponent's turn. A history of both sides changes repetition.
    own = [h for h in frames[start+1:i] if (h.get("ai") or {}).get("color")==color
           and h["kind"]=="gameplay" and h["action"].get("piece_id")]
    ctx = f["context"]
    pre = ai.get("pre_decision_context") or {}
    if not ctx.get("dupre_settings", {}).get(color):
        raise ValueError(f"No recorded {color} search limits for {stem}:{i}")
    return dict(schema="crpg_dupre_fixed_work_fixture", version=1, source=dict(record=stem,frame=i),
                position=prev, expected_selected=ai["selected"], fixed_work=dict(candidate_limit=6,max_reply_leaves=48,think_budget_msec=-1),
                review_context=dict(seed=ctx["seed"], settings=ctx["dupre_settings"][color],
                    settled_history=[h["position"] for h in own[-12:]],
                    own_actions=[h["action"] for h in own],
                    history_label=("partial: own settled turns and own AI actions reconstructed" if own else
                                   "position only: no prior own AI actions") + "; private opening session unavailable, book off",
                    **{k:v for k,v in pre.items() if k in ("rng_state","king_safety_turns")}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cases", nargs="+")
    p.add_argument("--modes", nargs="+", choices=["fixed","recorded","diagnostic","extended"], default=["fixed","recorded","diagnostic"])
    args = p.parse_args()
    args.out = args.out.resolve()
    cases = json.loads(Path("tools/dupre_review_cases.json").read_text())
    if args.cases and set(args.cases) - {c[0] for c in cases}:
        p.error("unknown case; use names from tools/dupre_review_cases.json")
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        p.error("use an empty or new output directory to avoid mixing builds or overwriting results")
    records, summary = inventory(Path("saved_matches"))
    (args.out/"inventory.json").write_text(json.dumps(summary,indent=2))
    for name, group, stem, index, expectation, digest in cases:
        if args.cases and name not in args.cases: continue
        fx = fixture(records[stem],stem,index)
        commitment = [fx["position"], records[stem]["frames"][index]["action"]]
        fingerprint = hashlib.sha256(json.dumps(commitment,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        if fingerprint != digest:
            raise ValueError(f"{stem}:{index} no longer matches the reviewed position/action")
        file = args.out/(name+".fixture.json")
        file.write_text(json.dumps(fx))
        for mode in args.modes:
            for n in range({"fixed":2,"recorded":3}.get(mode,1)):
                dest = args.out/("%s.%s.%d.json"%(name,mode,n))
                cmd = [args.godot,"--headless","--path",".","--log-file",str(args.out/"engine.log"),"--script","res://tools/benchmark_dupre_fixture.gd","--","--fixture="+str(file.resolve()),"--mode="+mode]
                run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,timeout=300)
                lines = [v[7:] for v in run.stdout.splitlines() if v.startswith("REVIEW ")]
                if run.returncode or len(lines)!=1 or "SCRIPT ERROR" in run.stdout: raise RuntimeError(run.stdout[-6000:])
                result = json.loads(lines[0])
                legal = {key(a) for a in result["legal"]}
                if key(result["selected"]) not in legal: raise ValueError("Illegal selection")
                result["historical_legal"] = key(fx["expected_selected"]) in legal
                dest.write_text(json.dumps(result))
                print(dest.name,result["selected"],result["performance"]["evaluated_reply_count"],flush=True)


if __name__ == "__main__":
    main()
