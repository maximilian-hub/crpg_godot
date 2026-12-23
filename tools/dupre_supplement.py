"""Planning exam v1 supplement. Run from the Godot project root, without editor import."""
import argparse
import base64
import hashlib
import json
import platform
import subprocess
import tempfile
import zlib
from pathlib import Path

from review_dupre_matches import fixture
from run_dupre_planning_exam import read, save, sha, runtime_files

MANIFEST = Path("tools/dupre_supplement_v1.json")
PACK = Path("tests/fixtures/dupre_replay/supplement_v1.json")
LOCK = Path("tools/dupre_supplement_v1.lock.json")
M1 = Path("tools/dupre_planning_exam.json")
SCENE = "res://tools/dupre_supplement.gd"
GRADER = "res://tools/dupre_supplement_grade.gd"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def group(game):
    # Record IDs, editor starts and seeds are reused. Collapse prefix exports
    # and continuations of the same first played position into one family.
    frames = game["frames"]
    j = next(i for i, f in enumerate(frames) if f["kind"] == "gameplay")
    require(j > 0, "Missing initial position")
    return sha([frames[j-1]["position"], frames[j]["action"]])


def excerpt(game, name, j):
    turn = game["frames"][j]
    require(turn["ai"]["performance"]["book_hit"] is False, "Opening book case")
    fx = fixture(game, name, j)
    return dict(group=group(game), position=fx["position"], context=fx["review_context"],
                recorded=dict(action=turn["action"], selections=turn["selections"], after=turn["position"]))


def unpack(encoded):
    return json.loads(zlib.decompress(base64.b64decode(encoded, validate=True)))


def invoke(godot, folder, mode, rows, *, script=None):
    # No expected moves, descriptions or alternatives are sent to play.
    src = folder / (mode + ".json")
    dst = folder / (mode + ".out")
    save(src, rows)
    cmd = [godot, "--headless", "--path", ".", "--log-file", str(folder / (mode+".log")),
           "--script", script or (GRADER if mode == "grade" else SCENE), "--", mode, str(src), str(dst)]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    require(not p.returncode and "SCRIPT ERROR" not in p.stdout and dst.exists(), p.stdout[-3500:])
    results = read(dst)
    require([r["id"] for r in results] == [r["id"] for r in rows], "Incomplete batch")
    return results


def split_check(manifest, inputs):
    cases = manifest["cases"]
    require(len(cases) == len(inputs) and {c["id"] for c in cases} == set(inputs), "Duplicate or missing case")
    groups, files = {}, {}
    for export in manifest["inventory"]:
        g, use = export["group"], export["split"]
        require(groups.setdefault(g, use) == use, "Shared game across splits")
        require(files.setdefault(export["file_sha256"], use) == use, "Duplicate export across splits")
    positions = set()
    for c in cases:
        data = inputs[c["id"]]
        if c.get("record"):
            require(data["group"] == c["group"] and groups.get(data["group"]) == "development",
                    "Source is reserved or misidentified")
            require(any(r["group"] == data["group"] and r.get("record") == c["record"]
                        for r in manifest["inventory"]), "Unknown record")
        if "position" in data:
            pos = data["position"]
            public = sha({k:v for k,v in pos.items() if k != "random_states"})
            require(public not in positions, "Duplicate public position")
            positions.add(public)
            require(c["side"] == pos["current_turn"], "Wrong actor")


def load_inputs(check_local=True):
    lock = read(LOCK)
    for path in (MANIFEST, PACK, M1):
        require(lock[str(path)] == digest(path), "Changed frozen input " + str(path))
    manifest = read(MANIFEST)
    inputs = {k:unpack(v) for k,v in read(PACK).items()}
    split_check(manifest, inputs)
    for c in manifest["cases"]:
        data = inputs[c["id"]]
        require(sha(data) == c["input_sha256"], "Changed excerpt " + c["id"])
        if check_local and c.get("record"):
            path = Path("saved_matches") / (c["record"] + ".crpggame")
            if path.exists():
                require(excerpt(read(path), c["record"], c["frame"]) == data, "Changed local record " + c["id"])
    return manifest, inputs


def validate(godot, folder, manifest, inputs):
    requests = [dict(id=c["id"], side=c["side"], lines=c["lines"],
                     **{k:v for k,v in inputs[c["id"]].items() if k in ("position","recorded","opening")})
                for c in manifest["cases"]]
    checks = invoke(godot, folder, "validate", requests)
    playable = []
    for c,r in zip(manifest["cases"], checks):
        name = c["id"]
        require(sha(r) == c["rules_sha256"], "Changed routes, outcomes or history for " + name)
        require(len(r["legal"]) == c["legal"] and r["kings"] == c["armies"], "Changed roster " + name)
        require([l[-1]["winner"] for l in r["lines"]] == c["line_winners"], "Invalid line outcome")
        require(len(c["lines"]) >= 2 and len(c["lines"]) == len(r["lines"]), "Incomplete counterplay")
        if c["depth"]:
            require(r["pieces"] >= 18 and not r["attacked"] and r["captures"] <= 5, "Depth panel drift")
        data = inputs[name]
        ctx = data.get("context", dict(seed=90210, **r["history"]))
        pos = data.get("position", r.get("position"))
        require(sha(pos) == c["position_sha256"] and ctx["seed"] == c["seed"], "Changed position or seed")
        playable.append(dict(id=name, position=pos, context=ctx))
    require(len({p["id"] for p in playable}) == len({sha(p["position"]) for p in playable}), "Duplicate input")
    return playable


def runtime():
    files = subprocess.check_output(["git","ls-files","-co","--exclude-standard","-z","--",
        "scripts","scenes","resources","assets/data","project.godot"]).decode().split("\0")
    return sha(runtime_files({p:digest(Path(p)) for p in files if Path(p).is_file()}))


def signature(row):
    p = row["performance"]
    return sha([row["played"], row["score"], row["candidates"],
                {k:p.get(k) for k in ("selected_status","work_units_started","core_resolution_count",
                                      "covered_reply_count","selected_assumptions","conditional_verification")}])


def decisions(godot, out, manifest, playable):
    build = dict(runtime=runtime(), head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                 godot=subprocess.check_output([godot,"--version"],text=True).strip(), host=platform.platform(),
                 lock=digest(LOCK), harness=digest(Path(SCENE[6:])), runner=digest(Path(__file__)))
    save(out / "build.json", build)
    for label,ms,work in manifest["protocol"]["trials"]:
        folder = out / label
        folder.mkdir()
        requests = [dict(p, ms=ms, work=work) for p in playable]
        print("Starting", label, flush=True)
        rows = invoke(godot, folder, "play", requests)
        for r in rows:
            p = r["performance"]
            require(p["work_units_started"] <= work and not p["invalid_root_candidates"], "Invalid run")
        if label == "fixed2":
            prev = read(out/"fixed1/play.out")
            require(all(signature(a)==signature(b) for a,b in zip(prev,rows)), "Fixed-work divergence")
        require(runtime() == build["runtime"], "Runtime changed during baseline")
        save(folder/"commit.json", dict(sha256=sha(rows), inputs=sha(requests)))
        print(label, len(rows), "executions saved", flush=True)


def coordinate(v):
    return chr(97+v[1]) + str(8-v[0])


def move(action):
    prefix = "@" if action["kind"] else ""
    result = prefix + coordinate(action["from"]) + coordinate(action["target"])
    for c in action.get("choices", []):
        opt = c["option"]
        result += "=" + (coordinate(opt) if isinstance(opt, list) else opt)
    return result


def summarize(case, row, proof, follow):
    p, a = row["performance"], row["played"]
    after = follow["played"] if follow else None
    kind = case["category"]
    result = dict(id=case["id"], move=move(a), path=a, status=p["selected_status"],
                  fallback=p["unverified"], work=p["work_units_started"], covered=p["covered_reply_count"],
                  elapsed_us=row["elapsed_us"], assumptions=p.get("selected_assumptions"), proof=proof,
                  counters={k:p.get(k) for k in ("selected_reason", "root_action_count", "prepared_root_candidates",
                          "exact_root_candidates", "incomplete_root_candidates", "invalid_root_candidates",
                          "core_resolution_count", "conditional_verification", "chance_policy")})
    if kind in ("knight","queen","grant"):
        option = "movement_type_grant" if kind == "grant" else "promotion"
        target = {"knight":["knight"], "queen":["queen","rook"], "grant":["knight"]}[kind]
        chose = any(x["kind"]==option and x["owner"]==case["side"] and x["option"] in target
                    for x in a["choices"])
        won = bool(after and after["winner"] == case["side"] and after["color"] == case["side"])
        # This is a prompt execution check. Wins by a different mover are reported separately.
        result.update(passed=bool(chose and won and after["from"] == a["target"]),
                      other_win=bool((won and (not chose or after["from"] != a["target"])) or
                                     a["winner"] == case["side"]), follow=after,
                      follow_us=follow["elapsed_us"] if follow else None)
    elif kind in ("fork14","queen20","charge48","escape"):
        result["passed"] = proof["goal"] == "HOLD" and proof["safety"] == "HOLD"
    else:
        result["passed"] = None
    return result


def committed(out, label, ms, work, playable):
    folder = out/label
    rows = read(folder/"play.out")
    inputs = [dict(p, ms=ms, work=work) for p in playable]
    require(read(folder/"commit.json") == dict(sha256=sha(rows), inputs=sha(inputs)),
            "Changed decisions or positions " + label)
    require([r["id"] for r in rows] == [p["id"] for p in inputs], "Missing committed rows")
    return rows


def grade(godot, out, manifest, playable):
    build = read(out/"build.json")
    require(build["runtime"] == runtime() and build["lock"] == digest(LOCK) and
            build["harness"] == digest(Path(SCENE[6:])) and
            build["godot"] == subprocess.check_output([godot,"--version"], text=True).strip(), "Changed build")
    trials = manifest["protocol"]["trials"]
    runs = {label:committed(out,label,ms,work,playable) for label,ms,work in trials}
    cases = manifest["cases"]
    checks = {}
    for batch in runs.values():
        for c,p,r in zip(cases,playable,batch):
            k = sha([c["id"], r["played"]])
            checks[k] = dict(id=k, category=c["category"], position=p["position"], played=r["played"])
    with tempfile.TemporaryDirectory() as tmp:
        evidence = invoke(godot, Path(tmp), "grade", list(checks.values()))
    proofs = {e["id"]:e for e in evidence}
    output = {}
    for label,ms,work in trials:
        pending = []
        rows = runs[label]
        for p,r in zip(playable,rows):
            played = r["played"]
            e = proofs[sha([r["id"],played])]
            if "follow" in e:
                # New budget after the committed root, only for synthetic retained-turn controls.
                # Supply the previous action and settled state. Never reveal the target or desired choice.
                pending.append(dict(id=r["id"], position=e["follow"], work=work, ms=ms,
                                    context=dict(seed=p["context"]["seed"], settled_history=[e["follow"]],
                                                 own_actions=[played])))
        with tempfile.TemporaryDirectory() as tmp:
            follows = {e["id"]:e for e in invoke(godot, Path(tmp), "play", pending)} if pending else {}
        output[label] = []
        for c,r in zip(cases,rows):
            e = proofs[sha([r["id"],r["played"]])]
            detail = {k:v for k,v in e.items() if k not in ("follow","id")}
            output[label].append(summarize(c,r,detail,follows.get(r["id"])))
    require(runtime()==build["runtime"], "Runtime changed while grading")
    result = dict(build=build, grader=digest(Path(GRADER[6:])), report_runner=digest(Path(__file__)),
                  commits={k:sha(batch) for k,batch in runs.items()})
    # Keep one trial row per line so source-control diffs stay readable.
    with (out/"scorecard.json").open("w") as file:
        file.write(json.dumps(result)[:-1] + ',\n"runs":{\n')
        parts = []
        for label,rows in output.items():
            body = ",\n".join(json.dumps(r,separators=(",",":")) for r in rows)
            parts.append(json.dumps(label) + ":[\n" + body + "\n]")
        file.write(",\n".join(parts)+"\n}}\n")
    for i,c in enumerate(cases):
        batch = [output[label][i] for label,_,_ in trials]
        print(c["id"], [(row["move"],row["passed"],row["proof"]["safety"]) for row in batch])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--out", type=Path, help="New directory for baseline decisions and grades")
    parser.add_argument("--stage", choices=("verify","decisions","grade","all"), default="verify")
    parser.add_argument("--packed", action="store_true", help="Reproduce from frozen excerpts only")
    args = parser.parse_args()
    manifest,inputs = load_inputs(not args.packed)
    with tempfile.TemporaryDirectory() as tmp:
        playable = validate(args.godot, Path(tmp), manifest, inputs)
    print(len(playable), "inputs and native lines verified", flush=True)
    if args.stage == "verify": return
    if not args.out: parser.error("--out required")
    out = args.out.resolve()
    if args.stage in ("decisions","all"):
        out.mkdir(parents=True,exist_ok=True)
        require(not any(out.iterdir()), "Use an empty directory")
        decisions(args.godot, out, manifest, playable)
    if args.stage in ("grade","all"):
        grade(args.godot, out, manifest, playable)


if __name__ == "__main__":
    main()
