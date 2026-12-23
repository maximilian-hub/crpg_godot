"""Replay and compare the Wraith desktop tests, including real and injected clock misses."""
import argparse
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_display import (ARCHIVE as READINESS, ARMS, CONTROLS, DESKTOP, ENDING, LABELS, REGULAR, ROOT,
                                  WINS, cases, current, options, ready_sources)
from run_dupre_wraith_readiness import actual_moves, describe, integers, notation, player
from run_dupre_wraith_horizon import replay

ARCHIVE = ROOT/"checks.json"


def sources():
    compare(read(READINESS)["sources"],ready_sources())
    paths = [READINESS,DESKTOP,ROOT/"controls.gd",ROOT/"clock.gd",ROOT/"automatic.gd",Path("tools/dupre_wraith_display.py"),
             Path(__file__),Path("scripts/sandbox/board_sandbox.gd"),Path("scripts/ai/chess_cpu_player.gd")]
    return {str(p.resolve().relative_to(Path.cwd())):digest(p) for p in paths}


def stats(samples):
    require(samples and min(samples)>=0,"Missing frame samples")
    return dict(frames=len(samples),median_us=median(samples),max_us=max(samples),
                over_50ms=sum(t>50000 for t in samples),over_100ms=sum(t>100000 for t in samples))


def game(folder,rendered):
    info = integers(read(folder/"results.json"))
    compare(rendered,info["rendered"])
    compare([],info["errors"])
    log = (folder/"console.txt").read_text()
    require("PREVIEW DONE" in log,"No preview shutdown")
    require(not any("leaked" in s or "INVALID " in s or ("ERROR" in s and 'Condition "ret != noErr"' not in s)
                    for s in log.splitlines()),"Scene errors in "+str(folder))
    return info


def compare_move(row,expected,search):
    fields = ["actor","move","source","settled","winner","choices"]
    if search: fields += ["player","brain","fallback","depth","verification","score","work","stop"]
    compare([expected[k] for k in fields],[row[k] for k in fields])


def measure(folder,arm,build,fixtures,faults,rendered,moves,lines,labels=False):
    prior = read(READINESS)
    library = read(WINS)["control"]["library"] if arm=="risk" else prior["libraries"][arm]
    data = game(folder,rendered)
    opts = read(folder/"options.json")
    keys = list(LABELS) if labels else options(arm)
    compare(keys,opts["order"])
    if labels:
        compare(keys,opts["images"])
        require("DUPRE WRAITH READY "+build in (folder/"console.txt").read_text(),"Wrong title build")
    compare({k:fixtures[k] for k in keys},read(folder/"cases.json"))
    compare({k:faults[k] for k in keys if k in faults},opts["faults"])
    rows = data["results"]
    compare([(k,i) for k in keys for i in range(5 if k in ENDING else 1)],[(r["id"],r["index"]) for r in rows])
    results,groups = {},{}
    for i,row in enumerate(rows):
        k,index = row["id"],row["index"]
        tag = k+"/"+str(index)
        row["fault"] = opts["faults"].get(k,"")
        row["source"] = rows[i-1]["settled"] if index else fixtures[k]
        expected = row["source"]
        if k=="impact.insertion":
            expected = dict(expected,autonomous_entities=sorted(expected["autonomous_entities"],key=lambda e:e["id"]))
        compare(expected,row["position"],tag)
        player(row,build,library)
        who = row["info"]["player"]
        item = describe(row)
        if who=="regular":
            compare(["Unsupported king","Using regular Dupré"],row["status"])
            require(k in REGULAR or (arm=="six" and k=="wraith42"),"Unexpected regular fallback")
        else:
            compare(row["text"],row["status"][1])
            require(0<row["ticket_us"]<=row["commit_us"],"Ticket clock "+tag)
            arm_key = "six" if arm=="six" else "seven"
            packed = k in prior["decisions"][arm_key+"/packed"]
            reference = prior["decisions"][arm_key+("/packed" if packed else "/controls")][k][index]
            compare_move(item,reference,arm!="risk")
            if arm=="risk":
                require(k in ENDING and (who=="worker" or item["fallback"]=="deadline"),tag)
            for it in row["forecast"].get("iterations",[]):
                key = sha([row["public"],it["line"],it["score"]])
                lines[key] = (key,row["public"],it,50)
        part = "regular" if who=="regular" else "injected" if row["fault"] else "refused" if k.startswith("boundary") else "search"
        gaps = data["frames"][tag]
        n = row["count"]
        require(0<n<=len(gaps) and row["return_us"]>=0,"Missing commit frame "+tag)
        groups.setdefault(part,[]).extend(gaps[:n])
        groups.setdefault("settlement",[]).extend(gaps[n:])
        item.update({key:row[key] for key in ("ticket_us","call_us","submit_us","return_us") if key in row})
        item.update(label=row["status"],frames=stats(gaps[:n]),late_us=max(0,row["commit_us"]-7000000))
        results[tag] = item
        moves.append(row)
    images = {}
    if rendered:
        for k in opts["images"]:
            images[k] = digest(folder/(k+".png"))
    return dict(decisions=results,intervals={k:stats(v) for k,v in groups.items() if v},
                idle=stats(data["frames"]["idle"]),images=images,resolution=data["resolution"],raw=sha(data))


def state(board):
    # Fresh sandbox resets pick independent private streams.
    return sha({k:v for k,v in board.items() if k!="random_states"})


def controls(folder,build,fixtures,rendered,moves):
    data = game(folder,rendered)
    results,cancel = {},{}
    compare(["side.wraith43","reset.fork14",*CONTROLS[2:]],[g["id"] for g in data["results"]])
    for case in data["results"]:
        k = case["id"]
        if "moves" not in case:
            require(0<case["handler_us"]<=case["idle_us"] and "action" not in case,k)
            cancel[k] = {key:case[key] for key in ("handler_us","idle_us")}
            continue
        series = case["moves"]
        start = {"queued":"wraith43","held":"fork14","split":"impact.sorted","raise":"impact.sorted",
                 "blink":"ambush.white","fade":"ambush.white"}.get(k,k.replace("promote.","chase."))
        if k.startswith("human."):
            board = series[0]["source"]
            compare(32,len(board["pieces"]))
            compare(["wraith_king"]*2,[p["type"] for p in board["pieces"] if p["type"].endswith("_king")])
        else:
            compare(fixtures[start],series[0]["source"],k)
        for prev,nxt in zip(series,series[1:]): compare(prev["settled"],nxt["source"],k)
        rows = []
        for r in series:
            info = r["info"]
            if info:
                compare([build,"worker",""],[info["release"],info["player"],info["fallback"]],k)
            rows.append(dict(move=notation(r["action"]),actor=r["action"]["color"],choices=r["choices"],
                             player=info.get("player","human"),depth=info.get("depth"),owner=info.get("choice_owner"),
                             source=state(r["source"]),settled=state(r["settled"]),winner=r["settled"]["battle"]["result"]))
            moves.append(r)
        results[k] = rows
    validate_controls(results)
    images = {}
    if rendered:
        for path in folder.glob("*_status.png"):
            key = path.name[:-len("_status.png")]
            images[key] = digest(folder/(key+".png"))
        require(set(("blink","fade","human.white","human.black","promote.white_rook","promote.black_rook",
                     "split_second","raise_first_raise",*ENDING))<=images.keys(),"Missing screen captures")
    return dict(controls=results,cancel=cancel,intervals={k:stats(v) for k,v in data["frames"].items()},
                resolution=data["resolution"],images=images,raw=sha(data))


def validate_controls(all_rows):
    decisions = read(READINESS)["decisions"]
    compare(25,sum(map(len,all_rows.values())))
    for k,reference in (("queued","wraith43"),("held","fork14")):
        row, = all_rows[k]
        compare(decisions["seven/packed"][reference][0]["settled"],row["settled"])
        compare(["worker",5],[row["player"],row["depth"]])
    for k in ("blink","fade"):
        row, = all_rows[k]
        compare(["white","worker","e1e2"],[row["winner"],row["player"],row["move"]])
    for human,pattern in (("white","hw"),("black","whw")):
        rows = all_rows["human."+human]
        compare(pattern,"".join(r["player"][0] for r in rows))
        compare("e2e4" if human=="white" else "e7e5",rows[pattern.index("h")]["move"])
        require(all(r["actor"]==human if r["player"]=="human" else r["actor"]!=human and r["depth"]==5
                    for r in rows),"Wrong side")
        start,reply = all_rows["promote."+human]
        compare(["worker","worker",human,human,"human"],
                [start["player"],reply["player"],start["actor"],reply["actor"],start["owner"]])
        compare([dict(owner=human,kind="promotion",controller="human",option="rook")],start["choices"])
        require(start["settled"]!=decisions["seven/controls"]["chase."+human][0]["settled"],"Stale knight")
    for k,skip in (("split",1),("raise",2)):
        row, = all_rows[k]
        prior = decisions["seven/controls"]["impact.sorted"][0]
        compare([prior["settled"],"worker","human"],[row["settled"],row["player"],row["owner"]])
        compare([s if i<skip else dict(s,controller="human") for i,s in enumerate(prior["choices"])],row["choices"])
    for k in ENDING:
        rows = all_rows[k]
        compare(5,len(rows))
        for r,earlier in zip(rows,decisions["seven/controls"][k]):
            compare({key:earlier[key] for key in r if key!="owner"},{key:v for key,v in r.items() if key!="owner"})


def evaluate(path,rendered,fixtures,faults,moves,lines):
    builds = read(path/"builds.json")
    compare(read(READINESS)["builds"],{k:builds[k] for k in ("seven","six")})
    folder = path/("rendered" if rendered else "headless")
    groups = {a:measure(folder/a,a,builds[a],fixtures,faults,rendered,moves,lines) for a in ARMS}
    groups["takeover"] = controls(folder/"controls",builds["seven"],fixtures,rendered,moves)
    for group in groups.values(): compare(groups["seven"]["resolution"],group["resolution"])
    return groups


def labels(path,fixtures,faults,moves,lines):
    manifest = read(path/"seven/cache/manifest.json")
    old = read(path.parent/"seven/cache/manifest.json")
    compare(old["build"],manifest["build"])
    previous = (path.parent/"seven/preview.gd").read_text().replace(str(path.parent/"seven"),"<stage>")
    changed = (path/"seven/preview.gd").read_text().replace(str(path/"seven"),"<stage>")
    compare(previous.replace("DUPRÉ TEST · SLIME","DUPRÉ TEST · WRAITH").replace("DUPRE SLIME ","DUPRE WRAITH "),changed)
    old["staged"]["preview.gd"] = sha(changed)
    compare(old,manifest)
    build = digest(path/"seven/cache/manifest.json")
    compare(build,read(path/"builds.json")["seven"])
    panel = measure(path/"rendered/seven","seven",build,fixtures,faults,True,moves,lines,True)
    return dict(build=build,**panel)


def automatic(path,report,moves):
    build = report["labels"]["build"]
    compare(build,read(path/"builds.json")["seven"])
    data = game(path/"rendered/probe",True)
    *games,trace = data["results"]
    order = [*ENDING,*reversed(ENDING)]
    compare(order,[g["id"] for g in games])
    compare(order,[g["id"] for g in trace["runs"]])
    offsets = dict.fromkeys(ENDING,0)
    groups = {"decision":[],"other":[]}
    observations = []
    for i,(g,run) in enumerate(zip(games,trace["runs"])):
        key = g["id"]
        expected = report["rendered"]["takeover"]["controls"][key]
        compare(5,len(g["moves"]))
        for r,prior in zip(g["moves"],expected):
            compare([build,"worker",prior["source"],prior["settled"],prior["depth"],prior["move"]],
                    [r["info"]["release"],r["info"]["player"],state(r["source"]),state(r["settled"]),
                     r["info"]["depth"],notation(r["action"])])
            moves.append(r)
        events = run["events"]
        compare(["thinking","returned","commit","settled"]*5,[e[0] for e in events])
        times = [e[1] for e in events]
        compare(sorted(times),times)
        windows = list(zip(times[::4],times[2::4]))
        gaps = data["frames"][key]
        start = run["offset"]
        compare(offsets[key],start)
        end = next((r["offset"] for r in trace["runs"][i+1:] if r["id"]==key),len(gaps))
        offsets[key] = end
        elapsed = 0
        slow = []
        for gap in gaps[start:end]:
            # Classify the entire frame as decision time if even part of it
            # overlaps thinking or submission. Keep time between decisions separate.
            inside = any(a<elapsed+gap and b>=elapsed for a,b in windows)
            group = "decision" if inside else "other"
            groups[group].append(gap)
            if gap>50000: slow.append([elapsed,gap,group])
            elapsed += gap
        require(elapsed>=windows[-1][1],"Last commit missing from the frame sample")
        observations.append(dict(id=key,events=events,durations_us=[b-a for a,b in windows],
                                 frames=end-start,slow=slow))
    return dict(runs=observations,intervals={k:stats(v) for k,v in groups.items()},raw=sha(data))


def check_repeat(first,second):
    for k in ("sources","builds","libraries"): compare(first[k],second[k],k)
    compare(first["labels"]["build"],second["labels"]["build"])
    for mode in ("headless","rendered"):
        compare(first[mode]["takeover"]["controls"],second[mode]["takeover"]["controls"])
        for arm in ARMS:
            current_run = second[mode][arm]["decisions"]
            old = first[mode][arm]["decisions"]
            compare(sorted(old),sorted(current_run))
            for k,row in current_run.items():
                if old[k]["player"]=="regular":
                    compare("regular",row["player"])
                else:
                    compare_move(row,old[k],arm!="risk")


def run(godot,worker,wins,headless,screen,out):
    fixtures,faults = cases(worker,wins)
    builds = read(headless/"builds.json")
    compare(builds,read(screen/"builds.json"))
    libraries = dict(read(READINESS)["libraries"],risk=read(WINS)["control"]["library"])
    compare(libraries["six"],current(godot)["build"])
    moves,lines = [],{}
    report = dict(builds=builds,libraries=libraries,sources=sources())
    for mode,path in (("headless",headless),("rendered",screen)):
        report[mode] = evaluate(path,mode=="rendered",fixtures,faults,moves,lines)
    compare(report["headless"]["takeover"]["controls"],report["rendered"]["takeover"]["controls"])
    report["labels"] = labels(screen/"labels",fixtures,faults,moves,lines)
    report["automatic"] = automatic(screen/"frames",report,moves)
    actual_moves(godot,out/"moves",moves)
    report["replay"] = dict(primaries=len(moves),answers=sum(len(r["choices"]) for r in moves),
                            moves=sha([r["played"] for r in moves]),**replay(godot,out,lines.values()))
    save(out/"checks.json",report)
    if ARCHIVE.exists(): check_repeat(read(ARCHIVE),report)
    print(report["replay"])
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","worker","wins","headless","screen","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    paths = {key:value.resolve() for key,value in vars(args).items()}
    out = paths["out"]
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a fresh external directory")
    out.mkdir()
    run(**paths)
