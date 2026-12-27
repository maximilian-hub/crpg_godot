"""Audit forcing lines under the choices the real player can actually submit."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_executable as build
import check_dupre_continuation as review
from check_dupre_native import compare
from dupre_engine_baseline import LOCK
import dupre_forcing as forcing
from dupre_proofs import goal, question, resource
from dupre_supplement import digest, invoke, read, require, sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

TRACE = forcing.ROOT/"routed.gd"
TYPES = ("pawn bone_pawn knight bishop rook queen classic_king cannon_king necromancer_king "
         "arakne_king quarterly_initiative_king slime_king slime_pawn wraith_king minotaur_king").split()
CONTROLS = {f"{kind}_{color}": kind for kind in ("knight","queen") for color in ("white","black")}


def diagram(b):
    result = ["0"]*64
    for p in b["pieces"]:
        row,col = p["coordinate"]
        result[row*8+col] = chr(ord("A" if p["color"]=="white" else "a")+TYPES.index(p["type"]))
    return b["current_turn"][0]+"".join(result)


def fixture(path):
    source = read(path/"boards.json")
    compare(read(LOCK)["inputs"],sha(source))
    boards = {k:forcing.clean(source[k]) for k in CONTROLS}
    return boards,{k:[dict(tag=k,index=1)] for k in boards},{},digest(LOCK)


def hint(board,left,tokens):
    return dict(position=board,carry=[dict(board=diagram(board),left=left,route=tokens)])


def run(out,mode,tests):
    main = review.driver(out,mode,tests)
    compare(main,review.driver(out,mode,tests,"sanitized"))
    return main


def refuse(out,mode,cases):
    rows = run(out,mode,cases)
    for r in rows:
        compare("open",r["status"])
        require(not any(k in r for k in ("line","extension_win")),"Returned a refused attack")
        if mode=="verify": require(r["audit"]>0,"Incomplete refusal control")
    return len(rows)


def promotion_control(out,key,b,row):
    info = row["extension_win"]
    tokens = info["tokens"]
    chosen = CONTROLS[key]
    compare([2,1,chosen,3],[info["latest"],info["promoted"],row["line"][0]["promotion"],len(tokens)])
    case = hint(b,2,tokens)
    replay, = run(out,"verify",[case])
    review.inspect(replay,tokens,2,True)
    compare(chosen,replay["line"][0]["promotion"])
    # Corrupt the selected promotion, omit the answer, or shorten the horizon.
    cases = [hint(b,2,[tokens[0],5,tokens[2]]),hint(b,2,tokens[:1]),hint(b,1,tokens)]
    if chosen=="knight": cases.append(hint(b,2,[tokens[0],1,tokens[2]]))
    return refuse(out,"verify",cases)+sum(refuse(out,mode,[case]) for mode in ("expired","aborted"))


def original_hint(root,out,board,shape):
    # A legal win when the attacker controls all choices may require a
    # different answer from the player's actual policy. Test the same path.
    if shape["latest"]>10: return 0
    job = forcing.schedule(forcing.settings(),board)
    result = forcing.probe(root/"forcing"/"probe",dict(original=job))["original"]
    compare(shape["tokens"],sha(result["tokens"]))
    return refuse(out,"verify",[hint(board,shape["latest"],result["tokens"])])


def trace(godot,out,board,row):
    info = row["extension_win"]
    q = question(sha(board),goal(board,board["current_turn"],True,info["depth"]),info["tokens"])
    with TemporaryDirectory(dir=out) as temp:
        game, = integers(invoke(godot,Path(temp),"grade",[q],script=resource(TRACE)))
    require(not game["error"],game["error"])
    g = game["summary"]
    compare([info["promoted"],info["placed"],info["latest"],info["audit"],row["line"][0].get("promotion"),
             review.primary(row["line"][0])],
            [len(game["promotions"]),len(game["placements"]),g["latest"],g["actions"]+g["prompts"],
             game["promotions"].get("0"),review.primary(g["roots"][0]["action"])])
    compare(info["latest"],sum(t["kind"]=="primary" for t in game["longest"]))
    for tag,target in game["promotions"].items():
        if tag=="0": continue
        r = game["restarts"][int(tag)]
        child = hint(forcing.clean(r["position"]),info["latest"]-r["ply"],info["tokens"][r["first"]:r["last"]])
        answer, = run(out,"verify",[child])
        compare(target,answer["line"][0]["promotion"])
    checked = review.continuations(godot,out,row,game["restarts"],False)
    checked.update(root_actions=g["actions"],root_prompts=g["prompts"],root_leaves=g["leaves"])
    return checked,game["placements"],game["longest"]


def assess(godot,out,root,key,b,shape,events,control):
    side = b["current_turn"]
    previous = not control and not any(a.startswith(side+"/") for a in shape["answers"])
    row, = run(out,"extend",[dict(position=b)])
    stats = dict(before=previous,turns=len(events))
    examples = {}
    if row["status"]=="open":
        require(not previous and not control,"Lost a supported win")
        stats.update(accepted=False,rejections=original_hint(root,out,b,shape))
    else:
        info = row["extension_win"]
        tokens = info["tokens"]
        review.inspect(row,tokens,info["latest"],False)
        same = not control and sha(tokens)==shape["tokens"]
        stats.update(accepted=True,same=same,depth=info["latest"],placed=info["placed"],
                     promoted=info["promoted"],proof=sha(tokens),search=info["search"],audit=info["audit"])
        if same: compare(info["latest"],shape["latest"])
        if same and previous:
            compare([0,0],[info["placed"],info["promoted"]])
        else:
            extra,items,line = trace(godot,out,b,row)
            if control: extra["rejections"] = promotion_control(out,key,b,row)
            stats.update(extra,placement_digest=sha(items),trace=sha(line))
            examples = dict(position=b,line=line,placements=items)
    return dict(stats=stats,examples=examples)


def check(godot,out,root,series,master):
    version = build.build(godot,out)
    control = series=="controls"
    boards,events,proofs,source = fixture(master) if control else review.original(root,series)
    header = dict(version,review=digest(Path(__file__)),prior=digest(Path(review.__file__)),
                  study=source,series=series,trace=digest(TRACE),restart=digest(review.TRACE),
                  referee=digest(forcing.general.JUDGE))
    folder = out/"studies"/series
    folder.mkdir(parents=True,exist_ok=True)
    results = {}
    counts = Counter()
    for key,b in boards.items():
        e,shape = events[key],proofs.get(key,{})
        path = folder/(key+".json")
        identity = sha([header,key,shape,e,sha(b)])
        if not path.exists():
            row = assess(godot,out,root,key,b,shape,e,control)
            stamp(path,dict(row,identity=identity),True)
        item = read(path)
        compare(identity,item["identity"])
        x = item["stats"]
        results[key] = x
        counts["positions"] += 1
        counts["accepted"] += int(x["accepted"])
        counts["before"] += int(x["before"])
        if x["accepted"] and not x["before"]:
            counts["gained"] += 1
            counts["gained_turns"] += x["turns"]
        if item["examples"]:
            case = item["examples"]
            compare([b,x["trace"],x["placement_digest"]],[case["position"],sha(case["line"]),sha(case["placements"])])
            print(series,e[0]["tag"],e[0]["index"],x["depth"],"plies",x["placed"],"placements",
                  x["promoted"],"promotions",x["restarts"],"restarts",flush=True)
        for k in ("root_actions","root_prompts","root_leaves","actions","prompts","leaves",
                  "restarts","placed","promoted","rejections"):
            counts[k] += x.get(k,0)
    stamp(out/f"executable-{series}.json",dict(header,summary=dict(counts),boards=results),True)
    print(series,counts,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--master",type=lambda v:Path(v).resolve())
    cli.add_argument("--series",nargs="+",required=True)
    args = cli.parse_args()
    for part in args.series: check(args.godot,args.out,args.root,part,args.master)
