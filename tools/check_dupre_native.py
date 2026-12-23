"""Generate, unpack or check the authoritative rules transcripts for Dupré's native study."""
import argparse
import base64
import json
import subprocess
import zlib
from pathlib import Path

from dupre_supplement import digest, invoke, read, require, runtime, save, sha, unpack
from run_dupre_challenger import stable
from run_dupre_native_reference import ROOT, SCOPE, FILTERED

RULES = "res://tools/dupre_native/rules.gd"
COMBINED = Path("tools/dupre_combined_results.json")
REFERENCE = ROOT/"reference.json"
LOCK = ROOT/"conformance.json"
PACK = Path("tests/fixtures/dupre_replay/native_v1.json")


def scripts(inputs):
    scope = read(SCOPE)
    prior = read(FILTERED)["comparison"]
    combined = read(COMBINED)["cases"]
    cases = []
    for n in scope["timed"]+scope["rules_only"]:
        forecast = prior[n]["line"] if n in prior else combined[n][-1]["line"]
        lines = dict(forecast=forecast)
        if n.startswith("net_"):
            lines["trap"] = ("b5d6 h4h1 a1b1 h1b1" if n.endswith("white") else "b4d3 h5h8 a8b8 h8b8").split()
        if n=="cannon158":
            lines["impact"] = forecast + "a6a5 e8f8 a5a6 f8e8 a6a5".split()
            lines["escape"] = forecast + "d6c6 e8f8 a6a5 f8e8 a5a6".split()
        cases.append(dict(id=n,position=inputs[n],lines=lines))
    return cases


def compare(expected, actual, path="result"):
    """Strict JSON comparison, including ordered routes and bool vs int."""
    require(type(expected) is type(actual),f"{path} type mismatch")
    if isinstance(expected,dict):
        require(expected.keys()==actual.keys(),f"{path} keys differ {expected.keys()^actual.keys()}")
        for k,v in expected.items():
            compare(v,actual[k],path+"."+k)
    elif isinstance(expected,list):
        require(len(expected)==len(actual),f"{path} length mismatch")
        for i,v in enumerate(expected):
            compare(v,actual[i],f"{path}[{i}]")
    else:
        require(expected==actual,f"{path} expected {expected!r}, got {actual!r}")


def verify_case(row, scope):
    n = row["id"]
    first = row["initial"]
    roots,lines = row["roots"],row["lines"]
    compare(first["legal"],[s["command"]["action"] for s in roots],n+".roots")
    require(len(row["rejected"])==2 and roots,n+" rejection controls")
    compare(first["piece_order"],[p["id"] for p in first["position"]["pieces"]],n+".piece_order")
    require(first["position"]["board"]==dict(rows=8,columns=8,type="default")
            and not first["choice"] and not first["queue"] and not first["context"],n+" unsupported root")
    require(set(first["position"]["random_states"])=={"archer_volley","lunacy","wraith_curse_mark"},n+" streams")
    totals = dict(roots=len(roots),transitions=0,options=0,rejections=2,events=0)

    def visit(before,step):
        totals["transitions"] += 1
        totals["events"] += len(step["events"])
        if before["choice"]:
            require(step["command"]["option"] in before["choice"]["options"],n+" invalid choice")
            totals["options"] += 1
        else:
            require(step["command"]["action"] in before["legal"],n+" invalid route")
        after = step["state"]
        p = after["position"]
        compare(first["position"]["random_states"],p["random_states"],n+".rng")
        require(all(u["type"] in scope["types"] and not u["granted_movement_types"] for u in p["pieces"])
                and all(e["type"] in scope["entities"] for e in p["autonomous_entities"])
                and not p["tile_effects"] and not after["fool"],n+" out of scope")
        prompt = after["choice"]
        if prompt:
            totals["rejections"] += 1
            require(prompt["kind"] in scope["prompts"] and step["status"]=="pending"
                    and not after["legal"] and step["rejected"]["unchanged"],n+" prompt")
            owner = next(u["color"] for u in p["pieces"] if u["id"]==prompt["piece_id"])
            compare(owner,prompt["owner"],n+".owner")
            compare(prompt["options"],[a["command"]["option"] for a in step["answers"]],n+".answers")
            for answer in step["answers"]:
                visit(after,answer)
        else:
            require(step["status"]=="completed" and "answers" not in step,n+" incomplete command")
        return after

    for r in roots:
        visit(first,r)
    for steps in lines.values():
        state = first
        for step in steps:
            state = visit(state,step)
        require(steps and not state["choice"],n+" unsettled continuation")

    def winner(key):
        return lines[key][-1]["state"]["position"]["battle"]["result"]

    def events(step):
        return [e["kind"] for e in step["events"]]

    side = first["position"]["current_turn"]
    if n.startswith("net_"):
        enemy = "white" if side=="black" else "black"
        require(winner("trap")== (enemy if "_1_" in n else "") and not winner("forecast"),n+" trap")
        if "_2_" in n:
            require("piece_damaged" in events(lines["trap"][-1]),n+" missing nonlethal damage")
    if n.startswith("knight_"):
        start,choice,finish = lines["forecast"]
        require("turn_passed" in events(choice) and choice["command"]=={"option":"knight"}
                and start["command"]["action"]["piece_id"]!=finish["command"]["action"]["piece_id"]
                and winner("forecast")==side,n+" retained win")
    if n=="cannon158":
        forecast = lines["forecast"]
        require(len(forecast[1]["answers"])==5 and forecast[1]["state"]["choice"]["kind"]=="raise_dead",
                "Raise Dead branches")
        landing = forecast[-1]["state"]["position"]["autonomous_entities"][0]["custom"]["landing_turn"]
        for key in ("impact","escape"):
            steps = lines[key]
            compare(forecast,steps[:len(forecast)],key)
            final = steps[-1]["state"]["position"]
            require(final["global_turn_number"]==landing==81 and not final["autonomous_entities"]
                    and "arc_mortar_impact" in events(steps[-1])
                    and all("arc_mortar_impact" not in events(s) for s in steps[:-1]),key+" impact")
        require(winner("impact")=="black" and not winner("escape"),"Mortar counterfactual")
    return totals


def requests(rows):
    # Expose only start positions and commands. The verifier requests every
    # legal primary plus every prompt option, including on the scripted lines.
    return [dict(id=r["id"],position=r["initial"]["position"],
                 reject=[v["command"] for v in r["rejected"]],
                 reject_options=dict(raise_dead=[-1,-1],promotion="not_a_piece"),
                 lines={k:[v["command"] for v in steps] for k,steps in r["lines"].items()})
            for r in rows]


def legal_panel(rows):
    """Include later positions with abilities ready, pending prompts and wins."""
    states,actions,index = [],[],{}

    def add(state):
        fields = dict(state)
        legal = fields.pop("legal")
        key = sha(fields)
        if key in index:
            i = index[key]
            compare(states[i],fields,"duplicate state")
            compare(actions[i],legal,"inconsistent legal list")
        else:
            index[key] = len(states)
            states.append(fields)
            actions.append(legal)

    def walk(step):
        add(step["state"])
        for answer in step.get("answers",[]):
            walk(answer)

    for row in rows:
        add(row["initial"])
        for step in row["roots"]:
            walk(step)
        for label in sorted(row["lines"]):
            for step in row["lines"][label]:
                walk(step)
    return states,actions


def verify(data,ref):
    scope = ref["protocol"]["scope"]
    rows,search = data["rules"],data["search"]
    compare(scope["timed"]+scope["rules_only"],[r["id"] for r in rows],"panel")
    require(set(search)==set(scope["timed"]),"Missing search")
    counts = {}
    for row in rows:
        n = row["id"]
        counts[n] = verify_case(row,scope)
        if n in search:
            public = row["initial"]["position"]
            record = ref["cases"][n]
            require(sha(public)==record["snapshot"] and sha(dict(search[n],public=public))==record["signature"],
                    "Different public root or search "+n)
    states,actions = legal_panel(rows)
    gen = dict(states=len(states),routes=sum(map(len,actions)),
               abilities=sum(a["kind"]==1 for group in actions for a in group),
               prompts=sum(s["choice"] is not None for s in states),
               finished=sum(s["position"]["battle"]["over"] for s in states),
               inputs=sha(states),expected=sha(actions))
    require(gen["abilities"] and gen["prompts"] and gen["finished"],"Incomplete legal action panel")
    return dict(counts=counts,legal=gen,requests=sha(requests(rows)),rules=sha(rows),search=sha(search))


def emit(folder,data):
    states,actions = legal_panel(data["rules"])
    save(folder/"states.json",states)
    save(folder/"legal_expected.json",actions)
    save(folder/"requests.json",requests(data["rules"]))
    save(folder/"expected.json",data["rules"])
    save(folder/"search_expected.json",data["search"])
    save(folder/"public.json",{r["id"]:r["initial"]["position"] for r in data["rules"] if r["id"] in data["search"]})


def generate(godot,run,folder):
    ref = read(run/"reference.json")
    spec = ref["protocol"]
    inputs,play = read(run/"inputs.json"),read(run/"play.out")
    require(sha(inputs)==spec["inputs"] and sha(play)==ref["outputs"],"Changed trial files")
    engine = subprocess.check_output([godot,"--version"],text=True).strip()
    build = spec["reference"]["build"]
    require(build["godot"]==engine and spec["scope"]==read(SCOPE) and build["runtime"]==runtime(),
            "Changed scope or rules")
    search = {}
    for r in play:
        if "profile" not in r["search"]:
            search[r["id"].split(".")[0]] = stable(dict(search=r["search"],played=r["played"]))
    tasks = scripts(inputs)
    rows = invoke(godot,folder,"grade",tasks,script=RULES)
    data = dict(rules=rows,search=search)
    meta = verify(data,ref)
    meta.update(protocol=sha(spec),reference=sha(ref),scripts=sha(tasks),
                sources={p.resolve().relative_to(Path.cwd()).as_posix():digest(p) for p in (
        Path(__file__),Path(RULES[6:]),Path("tools/dupre_repeat_census.gd"),COMBINED,FILTERED,SCOPE)})
    emit(folder,data)
    payload = json.dumps(data,sort_keys=True,separators=(",",":")).encode()
    save(folder/PACK.name,dict(version=1,zlib=base64.b64encode(zlib.compress(payload,9)).decode()))
    meta["pack"] = digest(folder/PACK.name)
    (folder/LOCK.name).write_text(json.dumps(meta,indent=2)+"\n")
    return data


def frozen():
    lock = read(LOCK)
    ref = read(REFERENCE)
    require(sha(ref["protocol"])==lock["protocol"] and sha(ref)==lock["reference"]
            and digest(PACK)==lock["pack"],"Changed fixture or protocol")
    packed = read(PACK)
    require(packed["version"]==1,"Unexpected format")
    data = unpack(packed["zlib"])
    for k,v in verify(data,ref).items():
        compare(lock[k],v,k)
    return data


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot")
    ap.add_argument("--run",type=Path,help="fresh reference run including raw decisions")
    ap.add_argument("--out",type=Path,help="empty folder for plain JSON")
    ap.add_argument("--legal",type=Path,help="ordered action lists for the states-only panel")
    ap.add_argument("--candidate",type=Path,help="rules output to check against the pack")
    ap.add_argument("--search",type=Path,help="untimed search output to check against the pack")
    args = ap.parse_args()
    if args.out:
        args.out = args.out.resolve()
        args.out.mkdir(parents=True,exist_ok=True)
        require(not any(args.out.iterdir()),"Use a fresh directory")
    if args.run:
        require(args.out and args.godot,"Generation needs --out and --godot")
        data = generate(args.godot,args.run,args.out)
        if LOCK.exists():
            compare(frozen(),data,"replay")
    else:
        data = frozen()
        if args.out:
            emit(args.out,data)
    print("Verified reference with",len(data["rules"]),"rules cases and",len(data["search"]),"searches")
    if args.legal:
        states,actions = legal_panel(data["rules"])
        compare(actions,read(args.legal),"legal")
        print("Matched legal lists for",len(states),"states")
    for key,path in (("rules",args.candidate),("search",args.search)):
        if path:
            compare(data[key],read(path),key)
            print("Matched candidate",key)
