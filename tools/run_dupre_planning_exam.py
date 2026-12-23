"""Frozen M1 baseline. Run from the game root with --godot PATH --out NEW_DIR."""
import argparse
import base64
import hashlib
import json
import platform
import subprocess
import zlib
from pathlib import Path

from review_dupre_matches import fixture, key
from review_dupre_quality import engine
from summarize_dupre_quality import notation
from summarize_dupre_trace import summarize

PACK = Path("tests/fixtures/dupre_replay/planning_sources.json")


def read(p):
    return json.loads(Path(p).read_bytes())


def save(p, value):
    Path(p).write_text(json.dumps(value, separators=(",", ":")) + "\n")


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def source(c, archive_dir=Path("saved_matches")):
    """Local exports are gitignored. Ship only the exact excerpts needed to replay."""
    path=archive_dir/(c["record"]+".crpggame") if archive_dir is not None else None
    if path is None or not path.exists():
        packed=read(PACK)[c["id"]]
        return json.loads(zlib.decompress(base64.b64decode(packed)))
    g=read(path); i=c["frame"]; frame=g["frames"][i]
    assert not frame["ai"]["performance"]["book_hit"]
    f=fixture(g,c["record"],i)
    history=[sha([x["position"],x["action"]]) for x in g["frames"]]
    excerpt=dict(fixture=f,recorded=frame["action"],history=history)
    if c["id"]=="cannon158":
        reply=g["frames"][i+1]
        excerpt["grader"]=dict(root=frame["action"],setup=reply["action"],
            after_root=frame["position"],after_setup=reply["position"])
    return excerpt


def runtime_files(files):
    return {p:v for p,v in files.items() if p=="project.godot" or
            p.startswith(("scripts/","scenes/","resources/","assets/data/"))}


def check_build(out, godot):
    build=read(out/"build.json")
    assert build["godot"]==subprocess.check_output([godot,"--version"],text=True).strip()
    for p,digest in runtime_files(build["files"]).items():
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest, "changed baseline: "+p


def freeze(out, godot, archive_dir=Path("saved_matches")):
    manifest = read("tools/dupre_planning_exam.json")
    inputs, prefixes = {}, []
    for c in manifest["cases"]:
        name, i = c["record"], c["frame"]
        if i:
            excerpt=source(c,archive_dir); f=excerpt["fixture"]
            pin = sha([f["position"], excerpt["recorded"], f["review_context"]])
            # Some exports reuse record IDs; actual committed game histories distinguish them.
            history = excerpt["history"]
            assert all(history[:min(len(h),len(history))] != h[:min(len(h),len(history))] for h in prefixes)
            prefixes.append(history)
            del f["expected_selected"]
        else:
            p = read("tests/fixtures/dupre_replay/planning_pawn_race.json")
            pin = sha(p)
            f = dict(schema="crpg_dupre_fixed_work_fixture", version=1, position=p,
                     source=dict(record=name, frame=0), review_context=dict(settings={},seed=90210,
                     history_label="synthetic; empty history, seed 90210; book off"))
        assert pin == c["input_sha256"] and c["position_sha256"] == sha(f["position"])
        assert f["position"]["current_turn"] == c["side"]
        f["fixed_work"] = dict(think_budget_msec=-1,max_reply_leaves=48,candidate_limit=6)
        inputs[c["id"]] = f
    assert len(inputs) == len(set(c["position_sha256"] for c in manifest["cases"])) == 6
    files = subprocess.check_output(["git","ls-files","-co","--exclude-standard","-z",
        "--","scripts","tests","tools","scenes","resources","assets/data","project.godot"]).decode().split("\0")
    hashes = {p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in sorted(set(files)) if Path(p).is_file()}
    save(out/"build.json",dict(head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        inputs_sha256=sha(hashes),files=hashes,host=platform.platform(),machine=platform.machine(),
        godot=subprocess.check_output([godot,"--version"],text=True).strip(),manifest_sha256=sha(manifest)))
    save(out/"frozen.json",manifest)
    return manifest, inputs


def valid_full(r):
    p = r["performance"]
    # A winning continuation is checked against the independent replay in report().
    terminal = p["selected_reason"] == "immediate_win" or (
        p["selected_status"] == "winning_continuation" and p.get("winning_continuation_candidates", 0) > 0)
    return not p["invalid_root_candidates"] and (not p["incomplete_root_candidates"] or
        (terminal and not p["unverified"]))


def verified_continuation(candidate, audit):
    """Check the recorded choice against the settled path and actual winner."""
    witness = candidate.get("winning_continuation")
    if not witness or candidate["status"] != "winning_continuation" or audit["unsettled"]:
        return False
    side = candidate["action"]["color"]
    return (key(candidate["action"]) == key(audit) and not audit["terminal"]
            and candidate["next_actor"] == audit["next_actor"] == witness["winner"] == side
            and any(q["winner"] == side and q["reply"]["piece_id"] == witness["piece_id"]
                    and key(q["reply"]) == key(witness) for q in audit["reply_facts"]))


def measure(out, godot, cases, inputs, resume=False):
    for n,label in enumerate(("fixed1","fixed2","seven1","seven2","seven3","full")):
        for c in cases[n:]+cases[:n]:
            tag=c["id"]; f=inputs[tag]; path=out/(tag+".fixture.json")
            result_file=out/(tag+"."+label+".json")
            if resume and result_file.exists():
                assert not label=="full" or valid_full(read(result_file))
                continue
            fixed=label.startswith("fixed"); full=label=="full"
            f["review_context"]["settings"].update(think_seconds=7, unlimited_time=full, unlimited_replies=full)
            save(path,f)
            r=engine(godot,out,path,"fixed" if fixed else "recorded","--attack-query=mask","--pair-screen=on")
            assert r["limits"] == ([-1,48,6] if fixed else [-1,-1,6] if full else [7000,4096,6])
            assert not r["book_enabled"] and not r["performance"]["book_hit"] and r["performance"]["backend"]=="classic_core"
            work = r["performance"].get("work_units_started")
            if work is not None and r["limits"][1] >= 0:
                assert 0 <= work <= r["limits"][1], (tag, label, work)
            assert key(r["selected"]) in {key(a) for a in r["legal"]}
            save(result_file,r)
            if label=="fixed2":
                a=read(out/(tag+".fixed1.json"))
                assert a["selected"] == r["selected"] and a["candidates"] == r["candidates"]
                assert a["performance"].get("work_units_started") == work, tag
                for k in ("selected_status","core_resolution_count","covered_reply_count","evaluated_reply_count",
                          "exact_root_candidates","incomplete_root_candidates","invalid_root_candidates","pruned_root_candidates"):
                    assert a["performance"][k]==r["performance"][k],(tag,k)
                assert a["cost"]["quiescence_node_count"]==r["cost"]["quiescence_node_count"]
            if full:
                assert valid_full(r)
            print(tag,label,notation(r["selected"]),r["performance"]["selected_status"],flush=True)


def audits(out,godot,cases):
    for c in cases:
        tag=c["id"]; choices={}
        for label in ("fixed1","fixed2","seven1","seven2","seven3","full"):
            r=read(out/(tag+"."+label+".json"))
            for a in r["legal"]:
                if tag.startswith("race") or key(a)==key(r["selected"]) or notation(a) in c["compare"]: choices[key(a)]=a
        assert set(c["compare"]) <= {notation(a) for a in choices.values()},tag
        dst=out/(tag+".choices.json"); save(dst,list(choices.values()))
        r=engine(godot,out,out/(tag+".fixture.json"),"audit","--reply-facts=on","--audit-choices="+str(dst))
        save(out/(tag+".audit.json"),r)
        assert {key(a) for a in r["audit"]} == set(choices)
        if tag in ("race","race_control","cannon34","quarterly100"):
            proc=subprocess.run([godot,"--headless","--path",".","--log-file",str(out/"challenge.log"),
                "--script","res://tools/dupre_exam_challenges.gd","--",str(out/(tag+".fixture.json")),
                str(dst),tag],capture_output=True,text=True)
            result=[json.loads(l[10:]) for l in proc.stdout.splitlines() if l.startswith("CHALLENGE ")]
            if proc.returncode or "SCRIPT ERROR" in proc.stdout or len(result)!=1:
                raise RuntimeError(proc.stdout[-1500:]+proc.stderr[-1500:])
            save(out/(tag+".challenge.json"),result[0])
        if tag=="cannon158":
            f=read(out/(tag+".fixture.json"))
            f["study"]=source(c)["grader"]
            path=out/(tag+".grader.json"); save(path,f)
            proofs=[]
            for a in choices.values():
                proofs.append(engine(godot,out,path,"previous-defense","--challenge="+json.dumps(a),"--all-answers=on"))
            save(out/(tag+".challenge.json"),proofs)
        print("audited",tag,flush=True)


def window(out,godot):
    log=out/"render.log"
    r=subprocess.run([godot,"--path",".","--log-file",str(log),"tests/sandbox/dupre_frame_trace.tscn",
        "--","wraith42","3000","3","timed","breadth","bounds-off","default"],capture_output=True,text=True)
    lines=log.read_text()
    rows=[summarize(json.loads(l[6:])) for l in lines.splitlines() if l.startswith("TRACE ")]
    assert not r.returncode and "SCRIPT ERROR" not in lines and len(rows)==3
    assert all(v["pair_screen"] and v["attack_masks"] and v["budget_msec"]==7000 and v["display"]!="headless" for v in rows)
    save(out/"render.json",[{k:r[k] for k in ("action","display","gpu","window","run","covered","invalid","fallback",
        "p95_ms","p99_ms","longest_slice","latency")} for r in rows])


def supplement(out,godot):
    c=read("tools/dupre_planning_race_control.json")
    p=read(c["use_position"])
    for piece in p["pieces"]:
        piece["coordinate"]=c["coordinates_by_id"][piece["id"]]
        piece["has_moved"]=c["all_pieces_have_moved"]
    fx=read(out/"race.fixture.json"); fx["position"]=p; fx["source"]["record"]="synthetic:race_control"
    c=dict(c,record=fx["source"]["record"],frame=0,position_sha256=sha(p))
    save(out/"supplement.json",c)
    measure(out,godot,[c],{c["id"]:fx})
    audits(out,godot,[c])
    vals={notation(r["action"]):r["first_promotion_or_king_result"] for r in read(out/"race_control.challenge.json")}
    assert vals["c6-c7"]==1 and vals["a1-a2"]==-1


def unresolved_stop(r):
    """Classify observed limits at the end of a decision with unfinished roots."""
    ms, cap, _ = r["limits"]
    p, cost = r["performance"], r["cost"]
    clock = ms >= 0 and cost["thinking_usec"] >= ms * 1000
    work = p.get("work_units_started")
    if work is None:  # Old recordings have only a lower bound on attempted work.
        work = p["evaluated_reply_count"] + cost["quiescence_node_count"]
    if 0 <= cap <= work:
        return "clock+work" if clock else "work"
    return "clock" if clock else "unresolved"


def report(out,cases):
    build=read(out/"build.json")
    rows=[]; evidence={}; sources={}
    cases=[*cases,read(out/"supplement.json")]
    for c in cases:
        tag=c["id"]
        audit={key(a):a for a in read(out/(tag+".audit.json"))["audit"]}
        evidence[tag]=[dict(move=notation(a),win=a["win"],loss=a["loss"],floor=a["floor"],
            floor_replies=[notation(m) for m in a["floor_witnesses"]],unsettled=a["unsettled"],
            losing_reply=notation(a["losing_reply"]),material_reply=notation(a["material_reply"]),
            best_balance_answer=notation(a.get("material_answer")),balance_after_answer=a.get("material_answer",{}).get("balance"))
            for a in audit.values()]
        fx=read(out/(tag+".fixture.json")); context=fx["review_context"]
        sources[tag]=dict(seed=context["seed"],history=context["history_label"],cpu_rng_state=context.get("rng_state"),
            rules_rng=fx["position"]["random_states"],archived_action=source(c)["recorded"] if c["frame"] else None)
        for label in ("fixed1","fixed2","seven1","seven2","seven3","full"):
            r=read(out/(tag+"."+label+".json")); p=r["performance"]; cost=r["cost"]; a=audit[key(r["selected"])]
            chosen,=[v for v in r["candidates"] if v["selected"]]
            continuation = p["selected_status"] == "winning_continuation"
            if continuation:
                assert not p["unverified"] and verified_continuation(chosen, a)
            assert (continuation or p["unverified"] or (chosen["status"]=="complete" and
                chosen["replies_evaluated"]==chosen["replies_available"])) and key(chosen["action"])==key(r["selected"])
            assert not a["unsettled"] and (label!="full" or valid_full(r))
            if p["selected_reason"]=="immediate_win": assert a["win"]
            unresolved=p["invalid_root_candidates"] or p["incomplete_root_candidates"]
            stop=("terminal" if a["win"] else "invalid" if p["invalid_root_candidates"] else "winning_continuation" if continuation
                  else unresolved_stop(r) if unresolved else "completed")
            rows.append(dict(case=tag,run=label,chosen=chosen["action"],limits=r["limits"],status=p["selected_status"],
                stop=stop,elapsed_us=r["elapsed_usec"],wait_us=cost["cooperative_wait_usec"],
                active_estimate_us=cost["thinking_usec"]-cost["cooperative_wait_usec"],
                covered=p["covered_reply_count"],attempts=p["evaluated_reply_count"],extensions=cost["quiescence_node_count"],
                work=p.get("work_units_started"),
                core_steps=p["core_resolution_count"],root_legal=len(r["legal"]),shortlist=len(r["candidates"]),
                chosen_covered=[chosen["replies_evaluated"],chosen["replies_available"]],
                chosen_forcing=[chosen["forcing_replies_evaluated"],chosen["forcing_replies_total"]],
                chosen_root_status=chosen["status"],exact=p["exact_root_candidates"],pruned=p["pruned_root_candidates"],refuted=p["refuted_root_candidates"],
                incomplete=p["incomplete_root_candidates"],invalid=p["invalid_root_candidates"],bounded=p["bounded_reply_count"],
                audited_replies=a["reply_count"],unsettled=a["unsettled"],won=a["win"],allows_loss=a["loss"],
                floor=a["floor"],known_line=[chosen["action"], chosen["winning_continuation"]] if continuation else None))
    provenance={k:v for k,v in build.items() if k!="files"}
    provenance["runtime_sha256"]=sha(runtime_files(build["files"]))
    # Index the actual dirty runtime files as well as HEAD.
    changed=subprocess.check_output(["git","ls-files","-mo","--exclude-standard"],text=True).splitlines()
    provenance["runtime_overlays"]={k:v for k,v in runtime_files(build["files"]).items() if k in changed}
    provenance["supplement_sha256"]=sha(read(out/"supplement.json"))
    # Keep the independent refutations and their scope with the measurements,
    # not just in the temporary directory.
    challenges={c["id"]:read(out/(c["id"]+".challenge.json")) for c in cases
                if (out/(c["id"]+".challenge.json")).exists()}
    data=dict(version=1,build=provenance,sources=sources,immediate_audit=evidence,
        challenges=challenges,rows=rows,render=read(out/"render.json"))
    # One record per line in each top-level collection, retaining native paths.
    lines=[]
    compact=lambda obj:json.dumps(obj,separators=(",",":"))
    for k,v in data.items():
        if isinstance(v,list): body="[\n"+",\n".join(compact(x) for x in v)+"\n]"
        elif isinstance(v,dict): body="{\n"+",\n".join(compact(i)+":"+compact(x) for i,x in v.items())+"\n}"
        else: body=compact(v)
        lines.append(compact(k)+":"+body)
    (out/"scorecard.json").write_text("{\n"+",\n".join(lines)+"\n}\n")
    lines=["# Dupre M1 incumbent decisions","",
           "Active time subtracts cooperative waits from thinking time. Replay-verified winning continuations appear in the JSON scorecard.",
           "", "| Case | Run | Move | Status / stop | Work started | Replies covered / extensions | Wall / active / wait (s) |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        times=" / ".join("%.3f"%(r[k]/1e6) for k in ("elapsed_us","active_estimate_us","wait_us"))
        work=r["work"] if r["work"] is not None else "unknown"
        lines.append(f'| {r["case"]} | {r["run"]} | {notation(r["chosen"])} | {r["status"]} / {r["stop"]} | {work} | {r["covered"]} / {r["extensions"]} | {times} |')
    (out/"scorecard.md").write_text("\n".join(lines)+"\n")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot",required=True); p.add_argument("--out",required=True,type=Path)
    p.add_argument("--stage",choices=["all","decisions","resume","audit","supplement","window","report"],default="all")
    args=p.parse_args(); out=args.out.resolve()
    if args.stage in ("all","decisions"):
        out.mkdir(parents=True,exist_ok=True)
        if any(out.iterdir()): p.error("Use a fresh directory")
        manifest,inputs=freeze(out,args.godot)
        measure(out,args.godot,manifest["cases"],inputs)
    else:
        manifest=read(out/"frozen.json")
        assert manifest==read("tools/dupre_planning_exam.json")
        check_build(out,args.godot)
        if args.stage=="resume":
            inputs={c["id"]:read(out/(c["id"]+".fixture.json")) for c in manifest["cases"]}
            assert all(sha(inputs[c["id"]]["position"])==c["position_sha256"] for c in manifest["cases"])
            measure(out,args.godot,manifest["cases"],inputs,resume=True)
    if args.stage in ("all","audit"): audits(out,args.godot,manifest["cases"])
    if args.stage in ("all","supplement"): supplement(out,args.godot)
    if args.stage in ("all","window"): window(out,args.godot)
    if args.stage in ("all","report"): report(out,manifest["cases"])


if __name__=="__main__":
    main()
