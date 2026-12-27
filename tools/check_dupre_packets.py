"""Audit the storage of decisions after multiple defensive choices in one turn."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_packets as build
import check_dupre_executable as check
import check_dupre_continuation as review
from check_dupre_native import compare
from dupre_forcing import ROOT,clean
from dupre_proofs import goal,question,resource
from dupre_supplement import digest,invoke,read,require,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp
import time_dupre_executable as controller

TRACE = ROOT/"pairs.gd"
STUDY = "balanced-slime-slime-black"


def size(rows):
    return len(json.dumps(rows,separators=(",",":"),ensure_ascii=True))


def entries(original,grouped):
    require(len(original)<=(256 if grouped else 2048),"Message overflow")
    rows = []
    keys = set()
    for packet in original:
        key = packet["board"]
        left = packet["left"]
        route = tuple(packet["route"])
        require(1<=left<=10 and route,"Illegal deadline or strategy")
        if grouped:
            require((left,route) not in keys,"Repeated plan")
            keys.add((left,route))
        if isinstance(key,str): values = [key]
        else:
            require(grouped and len(key)>1 and sorted(set(key))==key,"Malformed diagram list")
            values = key
        for board in values:
            require(isinstance(board,str) and len(board)==65,"Illegal diagram size")
            rows.append((board,left,route))
    require(len(rows)<=2048,"Too many replies")
    return rows


def compare_routes(raw,packed):
    expected = entries(raw,False)
    delivered = entries(packed,True)
    compare(sorted(set(expected)),sorted(delivered))
    return dict(raw=len(raw),diagrams=len(delivered),groups=len(packed),
                before=size(raw),after=size(packed))


def inspect_resume(out,q,answer,expected):
    """Account for every rejected candidate on a diagram shared by several plans."""
    info = answer["extension_win"]
    extra = info["audit"]-sum(max(1,-v) for v in expected)
    require(0<=extra<info["audit"]<=63488,"Invalid continuation cost")
    if not extra:
        review.inspect(answer,expected,info["latest"],True)
        return 0
    diagram = check.diagram(q["position"])
    matches = [dict(q,carry=[g]) for g in q["carry"] if diagram in g["board"]]
    require(len(matches)>1,"Unexplained extra audit work")
    rejected = 0
    for r in check.run(out,"verify",matches):
        if r["status"]=="open":
            require(r["work"]==0 and r["audit"]>0 and "line" not in r,"Invalid rejected candidate")
            rejected += r["audit"]
            continue
        review.inspect(r,expected,info["latest"],True)
        compare(rejected,extra)
        compare(dict(r,resolutions=r["resolutions"]+rejected,
                     extension_win=dict(r["extension_win"],audit=r["extension_win"]["audit"]+rejected)),answer)
        return extra
    raise ValueError("Combined message accepted without a verified candidate")


def failures(out,q,reference):
    # Test the entire envelope, including invalid data after a valid entry.
    b = q["position"]
    d = check.diagram(b)
    original = q["carry"]
    row, = [p for p in original if d in p["board"]]
    good = dict(row,board=d)
    old, = check.run(out,"verify",[dict(q,carry=[good])])
    compare(reference,old)
    count = [d[:-3]+x+y+z for x in "ABCDEFGHIJKLM" for y in "ABCDEFGHIJKLM" for z in "ABCDEFGHIJKLM"]
    corrupt = [[good]*257,[dict(row,board=count)],[dict(good,route=[1]*63489)],[]]
    for key in (None,[],[d],[d,d],sorted(count[:3],reverse=True),d[:-1],"!"+d[1:],d[:-1]+"?"):
        corrupt.append([good,dict(good,board=key)])
    for route in ([0],[-1.5],[True],[63489],[],None):
        corrupt.append([good,dict(good,route=route)])
    for left in (0,11,True,1.5):
        corrupt.append([good,dict(good,left=left)])
    cases = [dict(q,carry=r) for r in corrupt]
    # Even with an exact matching key, an enemy that can take additional
    # damage may refute the suffix. Verify this mutated board from scratch.
    other = deepcopy(q)
    rival, = [p for p in other["position"]["pieces"] if p["color"]!=b["current_turn"] and p["type"].endswith("_king")]
    rival.update(max_hp=9,current_hp=9)
    cases.append(other)
    rows = check.run(out,"verify",cases)
    require(all(r["status"]=="open" and "line" not in r for r in rows),"Bad message accepted")
    require(rows[-1]["audit"]>0,"Changed HP escaped verification")
    return len(cases)+sum(check.refuse(out,m,[q]) for m in ("expired","aborted"))


def exercise(godot,out,b,row,pairs):
    """Give each later decision the entire grouped message the player receives."""
    attack = row["extension_win"]
    tokens = attack["tokens"]
    job = question(sha(b),goal(b,b["current_turn"],True,attack["depth"]),tokens)
    with TemporaryDirectory(dir=out) as temp:
        g, = integers(invoke(godot,Path(temp),"grade",[dict(job,pairs=pairs)],script=resource(TRACE)))
    require(not g["error"],g["error"])
    s = g["summary"]
    compare([attack["latest"],attack["placed"],attack["promoted"],attack["audit"]],
            [s["latest"],len(g["placements"]),len(g["promotions"]),s["actions"]+s["prompts"]])
    nodes = g["restarts"]
    children = [[] for _ in nodes]
    for i,n in enumerate(nodes):
        if i: children[n["parent"]].append(i)
    current = {0:row}
    counts = Counter()
    while current:
        more = {}
        for index,r in current.items():
            info = r["extension_win"]
            packets = info["continuations"]
            compare([tokens[nodes[index]["first"]:nodes[index]["last"]],g["promotions"].get(str(index))],
                    [info["tokens"],r["line"][0].get("promotion")])
            raw = []
            for child in children[index]:
                n = nodes[child]
                board = clean(n["position"])
                turn = n["ply"]-nodes[index]["ply"]
                allowed = info["latest"]-turn
                path = tokens[n["first"]:n["last"]]
                raw.append(dict(board=check.diagram(board),left=allowed,route=path))
                more[child] = dict(position=board,carry=packets)
            part = compare_routes(raw,packets)
            if index==0: first = part
        current = {}
        ids = list(more)
        for i in range(0,len(ids),32):
            group = ids[i:i+32]
            tests = [more[j] for j in group]
            replies = check.run(out,"verify",tests)
            for j,q,answer in zip(group,tests,replies):
                require(answer["status"]=="completed","Missing suffix")
                info = answer["extension_win"]
                n = nodes[j]
                extra = inspect_resume(out,q,answer,tokens[n["first"]:n["last"]])
                if extra:
                    counts["multiple"] += 1
                    counts["extra_audit"] += extra
                if pairs and not counts["rejected"]: counts["rejected"] = failures(out,q,answer)
                counts["restarts"] += 1
                counts["audit"] += info["audit"]
                current[j] = answer
    compare(len(nodes)-1,counts["restarts"])
    result = dict(first=first,tests=dict(counts),actions=s["actions"],prompts=s["prompts"],leaves=s["leaves"])
    if pairs:
        lines = g["pairs"]
        compare(20,len(lines))
        result["pairs"] = {k:dict(length=v["ply"],line=sha(v["line"])) for k,v in lines.items()}
        compare(20,len(set(tuple(tuple(x["value"]) for x in v["line"][1:3]) for v in lines.values())))
        placement = {}
        for choice in g["placements"]:
            prompt = dict(position=choice["position"],before=choice["before"])
            key = sha(prompt)
            wanted = {k:choice[k] for k in ("owner","caller","options","kind","pick")}
            compare((prompt,wanted),placement.setdefault(key,(prompt,wanted)))
        stamp(out/"slime.json",dict(position=b,proof=sha(tokens),placed=attack["placed"],promoted=attack["promoted"],
                                    attacks=lines,choices={k:list(v) for k,v in placement.items()}),True)
    return result


def report(godot,root,out,part,version):
    boards,events,_,source = review.original(root,part)
    before = root/"executable"
    earlier = ROOT/("executable-"+part+".json")
    evidence = read(earlier)
    compare(digest(earlier),digest(before/earlier.name))
    compare([set(boards),source],[set(evidence["boards"]),evidence["study"]])
    metadata = dict(version,part=part,control=digest(earlier),study=source,script=digest(Path(__file__)),
                    trace=digest(TRACE),routing=digest(check.TRACE),restart=digest(review.TRACE),
                    oracle=digest(check.forcing.general.JUDGE))
    total = Counter()
    facts = {}
    for i in range(0,len(boards),12):
        keys = list(boards)[i:i+12]
        jobs = [dict(position=boards[k]) for k in keys]
        prior = review.driver(before,"extend",jobs)
        current = check.run(out,"extend",jobs)
        for k,a,b in zip(keys,prior,current):
            old = evidence["boards"][k]
            compare(old["accepted"],a["status"]=="completed")
            total["tested"] += 1
            if b["status"]=="open":
                compare(a,b)
                total["remaining"] += 1
                continue
            info = b["extension_win"]
            review.inspect(b,info["tokens"],info["latest"],False)
            packed = info["continuations"]
            total["accepted"] += 1
            improved = not old["accepted"]
            example = part=="games" and any(x["tag"]==STUDY and x["index"]==74 for x in events[k])
            if improved:
                total["added"] += 1
                delta = True
                raw = []
            else:
                original = a["extension_win"]
                compare(old["proof"],sha(original["tokens"]))
                raw = original["continuations"]
                compare(a,dict(b,extension_win=dict(info,continuations=raw)))
                delta = raw!=packed
            row = dict(improved=improved,changed=delta,latest=info["latest"],proof=sha(info["tokens"]))
            if not improved: row["first"] = compare_routes(raw,packed)
            if delta:
                evidence_new = exercise(godot,out,boards[k],b,example)
                if not improved: compare(row["first"],evidence_new["first"])
                row.update(evidence_new)
                print(part,k[:8],row["first"],row["tests"],flush=True)
                total["changed"] += 1
                total["restarts"] += row["tests"]["restarts"]
                total["rejected"] += row["tests"].get("rejected",0)
                for key in ("multiple","extra_audit"):
                    if key in row["tests"]: total[key] += row["tests"][key]
            if example:
                require(improved and row["first"]["raw"]>256,"Did not exercise the capacity boundary")
                row["study"] = digest(out/"slime.json")
            facts[k] = row
            if row["first"]["raw"]:
                total["messages"] += 1
                total.update(row["first"])
    print(part,total,flush=True)
    stamp(out/f"packets-{part}.json",dict(metadata,summary=dict(total),details=facts),True)


def play(godot,out,smoke):
    path = out/"packets-games.json"
    compare(digest(ROOT/path.name),digest(path))
    index = read(path)
    case = out/"slime.json"
    study = read(case)
    record = index["details"][sha(study["position"])]
    compare([digest(case),study["proof"],digest(Path(__file__))],[record["study"],record["proof"],index["script"]])
    series = {}
    for k,d in study["attacks"].items():
        compare([record["latest"],record["pairs"][k]["line"]],[d["ply"],sha(d["line"])])
        series[k] = dict(position=study["position"],line=d["line"],
                         stats=dict(proof=study["proof"],placed=study["placed"],
                                    promoted=study["promoted"],depth=d["ply"]))
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        version = build.stage(godot,out,folder/"trial")
        compare({k:index[k] for k in version if k!="runtime"},{k:v for k,v in version.items() if k!="runtime"})
        driver = folder/"player.gd"
        driver.write_text(controller.SCRIPT.read_text().replace("<trial>",str(folder/"trial")))
        key = dict(version,proof=digest(path),controller=digest(controller.SCRIPT),method=digest(Path(controller.__file__)))
        placements = controller.placement(godot,folder,driver,study["choices"])
        data = controller.clocks(godot,out,folder,driver,series,key,smoke)
    print(data["summary"],placements["counts"],flush=True)
    if not smoke: stamp(out/"packets-play.json",dict(key,placements=placements,**data),True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("godot","root","out"):
        parser.add_argument("--"+field,required=True,type=lambda v:Path(v).resolve())
    parser.add_argument("--series",nargs="+")
    parser.add_argument("--play",action="store_true")
    parser.add_argument("--smoke",action="store_true")
    args = parser.parse_args()
    if args.play or args.smoke: play(args.godot,args.out,args.smoke)
    else:
        require(args.series,"Select series or --play")
        version = build.build(args.godot,args.out)
        for tag in args.series: report(args.godot,args.root,args.out,tag,version)
