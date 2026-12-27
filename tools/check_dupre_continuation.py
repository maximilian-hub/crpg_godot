"""Check that verified attacks survive a new ticket and a public position round trip."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import build_dupre_continuation as build
from check_dupre_native import compare
from dupre_advanced_arena import ROOT as ADV, batch
import dupre_forcing as forcing
from dupre_grants import primary
from dupre_proofs import goal, question, resource
from dupre_supplement import digest, invoke, read, require, sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

TRACE = build.ROOT/"restart.gd"
EXAMPLES = {"mirror-60424-black":(77,83),"balanced-cannon-cannon-black":(94,96)}


def original(root,series):
    path = build.ROOT/(series+"-checked.json")
    ref = read(path)
    fresh = series.startswith("reset-")
    folder = root/"fresh" if fresh else root
    base = series.removeprefix("reset-")
    grade = ADV/path.name
    verify = read(grade)
    archive = folder/("play-"+base)
    log = read(archive/"complete.json")
    compare([fresh,base,digest(grade),digest(path),sha(log)],
            [ref["reset"],ref["series"],ref["source"],digest(root/"forcing"/path.name),verify["inputs"]])
    sources = {}
    boards,events = {},{}
    for e in ref["events"].values():
        tag = e["tag"]
        if tag not in sources:
            mark,(record,) = batch(archive,tag,read(archive/tag/"in.json"))
            compare(log["marks"][tag],mark)
            turns = record["turns"]
            compare(verify["results"]["games"][tag]["signal"],sha([t["played"] for t in turns]))
            sources[tag] = turns
        key = e["board"]
        board = forcing.clean(sources[tag][e["index"]-1]["public"])
        compare([key,board["current_turn"],board],[sha(board),e["side"],boards.setdefault(key,board)])
        events.setdefault(key,[]).append(e)
    compare(set(boards),set(ref["proofs"]))
    return boards,events,ref["proofs"],digest(path)


def driver(out,mode,queries,kind="checks"):
    exe = out/kind/"checks"
    p = subprocess.run([exe,mode],input=json.dumps(queries),capture_output=True,text=True,timeout=480)
    require(p.returncode==0 and not p.stderr,p.stderr[-700:] or "Execution failed")
    rows = json.loads(p.stdout)
    compare(len(queries),len(rows))
    return rows


def inspect(row,expected,latest,renewal):
    info = row["extension_win"]
    cost = sum(max(1,-t) for t in expected)
    compare(["completed","continue_win" if renewal else "extended_win","extended_win",
             0,[],expected,latest,cost,1000000-latest],
            [row["status"],row["stop"],row["verification"],row["depth"],row["iterations"],
             info["tokens"],info["latest"],info["audit"],row["value"]])
    require(0 < info["latest"] <= info["depth"] <= 11,"Unreported time to win")
    require(0 < info["audit"] <= 63488 and 0 <= info["search"] <= (0 if renewal else 63488),"Overspent")
    compare(row["resolutions"],info["search"]+info["audit"])


def invalid(out,q,reply):
    saved = reply["extension_win"]["continuations"]
    require(saved,"No continuation control")
    bad = [[],None,"unrecognized",{},[{}],[0],[saved[0]]*257]
    # A matching diagram is insufficient to authorize a move. Corrupt the
    # indices, horizon, completeness, board hint and remaining payload.
    item = q["carry"][0]
    tokens = item["route"]
    for values in ([],[0],tokens[:-1],tokens+[1],[1.25]+tokens[1:],[True]+tokens[1:],[-999999]):
        bad.append([dict(item,route=values)])
    bad.extend([[dict(item,left=x)] for x in (0,11,-1,2.5)])
    bad.append([dict(item,board="other")])
    cases = [dict(q,carry=h) for h in bad]
    changed = deepcopy(q)
    side = changed["position"]["current_turn"]
    enemy, = [p for p in changed["position"]["pieces"] if p["color"]!=side and p["type"].endswith("_king")]
    # The hint deliberately ignores HP. The referee must notice that a
    # surviving king invalidates a leaf of the otherwise identical strategy.
    enemy.update(max_hp=9,current_hp=9)
    cases.append(changed)
    for mode in ("verify","expired","aborted"):
        queries = cases if mode=="verify" else [q]
        rows = driver(out,mode,queries)
        compare(rows,driver(out,mode,queries,"sanitized"))
        require(all(v["status"]=="open" and "line" not in v for v in rows),"Used an unsafe hint")
        if mode=="verify": require(rows[-1]["audit"]>0,"No board collision tested")
    return len(cases)+2


def trace(godot,out,rows):
    with TemporaryDirectory(dir=out) as temp:
        return integers(invoke(godot,Path(temp),"grade",rows,script=resource(TRACE)))


def continuations(godot,out,original,nodes,corrupt):
    # Nodes are listed in preorder. Match each first opportunity for a new
    # decision to the actual packet the previous decision would have sent.
    children = [[] for _ in nodes]
    for i,n in enumerate(nodes):
        if i: children[n["parent"]].append(i)
    current = {0:original}
    steps,leaves,actions,prompts,refusals = 0,0,0,0,0
    compare([0,-1,len(original["extension_win"]["tokens"])],
            [nodes[0]["first"],nodes[0]["parent"],nodes[0]["last"]])
    expected = original["extension_win"]["tokens"]
    while current:
        cases = {}
        for i,r in current.items():
            packets = r["extension_win"]["continuations"]
            compare(len(children[i]),len(packets))
            for ix,packet in zip(children[i],packets):
                n = nodes[ix]
                compare([expected[n["first"]:n["last"]],r["extension_win"]["latest"]-(n["ply"]-nodes[i]["ply"])],
                        [packet["route"],packet["left"]])
                cases[ix] = dict(position=forcing.clean(n["position"]),carry=[packet])
        if not cases: break
        if corrupt:
            refusals = invalid(out,next(iter(cases.values())),original)
            corrupt = False
        current = {}
        keys = list(cases)
        for i in range(0,len(cases),256):
            group = keys[i:i+256]
            tests = [cases[key] for key in group]
            answers = driver(out,"verify",tests)
            compare(answers,driver(out,"verify",tests,"sanitized"))
            again = []
            for key,q,row in zip(group,tests,answers):
                require(row["status"]=="completed",f"Could not resume at {key}")
                current[key] = row
                p = row["extension_win"]
                hint, = q["carry"]
                inspect(row,hint["route"],p["latest"],True)
                compare(p["depth"],hint["left"])
                b = q["position"]
                again.append(question(str(key),goal(b,b["current_turn"],True,p["depth"]),p["tokens"]))
            with TemporaryDirectory(dir=out) as temp:
                actual = integers(invoke(godot,Path(temp),"grade",again,script=resource(forcing.general.JUDGE)))
            for k,v in zip(group,actual):
                require(not v["error"],v["error"])
                s = v["summary"]
                info = current[k]["extension_win"]
                compare([info["latest"],info["audit"],primary(current[k]["line"][0])],
                        [s["latest"],s["actions"]+s["prompts"],primary(s["roots"][0]["action"])])
                steps += 1
                leaves += s["leaves"]
                actions += s["actions"]
                prompts += s["prompts"]
    compare(len(nodes)-1,steps)
    return dict(restarts=steps,leaves=leaves,actions=actions,prompts=prompts,rejections=refusals)


def exercise(events):
    return next((f"{e['tag']}.{e['index']}" for e in events if e["index"] in EXAMPLES.get(e["tag"],())),None)


def check(godot,out,root,series):
    version = build.build(godot,out)
    boards,events,proofs,source = original(root,series)
    header = dict(version,review=digest(Path(__file__)),study=source,series=series,trace=digest(TRACE),
                  referee=digest(forcing.general.JUDGE))
    samples = {}
    record = {}
    base = out/"studies"/series
    base.mkdir(parents=True,exist_ok=True)
    seen = Counter()
    for key,b in boards.items():
        e = events[key]
        shape = proofs[key]
        use = exercise(e) if series in ("games","mirrors") else None
        own = any(a.split("/")[0]==b["current_turn"] for a in shape["answers"])
        path = base/(key+".json")
        stamp_key = sha([header,key,shape,e])
        if not path.exists():
            request = [dict(position=b)]
            row, = driver(out,"extend",request)
            compare([row],driver(out,"extend",request,"sanitized"))
            result = dict(key=stamp_key,own=own,turns=len(e),depth=shape["latest"])
            if own:
                compare("open",row["status"])
            else:
                info = row["extension_win"]
                compare([shape["tokens"],primary(shape["action"])],[sha(info["tokens"]),primary(row["line"][0])])
                inspect(row,info["tokens"],shape["latest"],False)
                q = question(key,goal(b,b["current_turn"],True,info["depth"]),info["tokens"])
                game, = trace(godot,out,[dict(q,exercise=bool(use))])
                require(not game["error"],game["error"])
                s = game["summary"]
                compare([s[k] for k in ("leaves","actions","prompts","latest","answers")],
                        [shape[k] for k in ("leaves","actions","prompts","latest","answers")])
                result.update(continuations(godot,out,row,game["restarts"],use=="mirror-60424-black.83"))
                if use:
                    result["case"] = dict(id=use,board=key,defenses=game["examples"])
                    compare(len(game["examples"]),len(info["continuations"]))
                print(series,key[:7],result["depth"],"plies",result["restarts"],"restarts",flush=True)
            stamp(path,result,True)
        r = read(path)
        compare(stamp_key,r["key"])
        if use:
            compare(use,r["case"]["id"])
            samples[use] = r["case"]
        record[key] = {k:v for k,v in r.items() if k not in ("key","case")}
        for k in ("actions","prompts","leaves","restarts","rejections"):
            seen[k] += r.get(k,0)
        seen["declined" if own else "accepted"] += 1
        seen["declined_turns" if own else "accepted_turns"] += len(e)
    print(series,seen,flush=True)
    stamp(out/f"continuation-{series}.json",dict(header,summary=dict(seen),boards=record,samples=samples),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out","root"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--series",nargs="+",required=True)
    args = cli.parse_args()
    for part in args.series: check(args.godot,args.out,args.root,part)
