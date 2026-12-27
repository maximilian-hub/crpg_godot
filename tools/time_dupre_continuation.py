"""Play a verified attack against each first defense in the real controller."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_continuation as build
import check_dupre_continuation as check
from check_dupre_native import compare
from dupre_grants import name,primary
from dupre_proofs import goal,question
from dupre_supplement import digest,invoke,read,require,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

SCRIPT = build.ROOT/"follow.gd.in"


def cases(godot,out,root,smoke):
    positions = {}
    for series in ("games","mirrors"):
        boards,events,proofs,reference = check.original(root,series)
        if not smoke:
            saved = read(out/f"continuation-{series}.json")
            compare([saved["study"],saved["review"]],[reference,digest(Path(check.__file__))])
        for k,rows in events.items():
            key = check.exercise(rows)
            if not key: continue
            require(key not in positions,"Duplicate control")
            board = boards[k]
            row, = check.driver(out,"extend",[dict(position=board)])
            t = row["extension_win"]
            compare(proofs[k]["tokens"],sha(t["tokens"]))
            q = question(k,goal(board,board["current_turn"],True,t["depth"]),t["tokens"])
            game, = check.trace(godot,out,[dict(q,exercise=True)])
            require(not game["error"],game["error"])
            forks = game["examples"]
            if not smoke: compare(saved["samples"][key],dict(id=key,board=k,defenses=forks))
            compare(list(range(len(forks))),sorted(int(i) for i in forks))
            compare(t["latest"],2*max(map(len,forks.values()))+1)
            print(key,len(forks),"defenses",t["latest"],"actions",flush=True)
            positions[key] = dict(position=board,opposition=forks,result=proofs[k])
    compare(4,len(positions))
    return positions


def requests(positions,smoke):
    games = []
    for i,(key,case) in enumerate(positions.items()):
        main = max(case["opposition"].values(),key=len)
        branches = [main] if smoke else case["opposition"].values()
        for j,moves in enumerate(branches):
            games.append(dict(id=key+"/"+str(moves[0]),position=case["position"],
                              balanced=True,auto=bool((i+j)%2),replies=moves))
        if not smoke:
            games.append(dict(id=key+"/maximum",position=case["position"],balanced=False,
                              auto=not bool(i%2),replies=main))
    for variant in ("before","stop","reload","seed"):
        base = games[-1]
        games.append(dict(base,id="cancel/"+variant,balanced=True,auto=False,cancel=variant))
    return games


def assess(case,job,r):
    compare([job["id"],job["position"]["current_turn"]],[r["id"],r["winner"]])
    h = r["history"]
    compare([len(job["replies"])+1,2*len(h)-1],[len(h),len(r["commands"])])
    expected = case["result"]
    compare([expected["latest"],expected["tokens"],primary(expected["action"])],
            [h[0]["latest"],sha(h[0]["node"]),primary(h[0]["move"])])
    require(len(r["commands"])<=expected["latest"],"Deadline missed")
    for i,o in enumerate(h):
        compare(primary(o["move"]),primary(r["commands"][2*i]))
        compare(o["stop"],"continue_win" if i else "extended_win")
        compare(o["audit"],sum(max(1,-x) for x in o["node"]))
        require(0<o["audit"]<=63488 and 0<=o["search"]<=(0 if i else 63488),"Unaccounted work")
        if i:
            require(o["latest"]<=h[i-1]["latest"]-2,"Time gained without justification")
            compare({},o["normal"])
        else:
            require(o["normal"]["depth"]>=5,"Changed base search")
        require(bool(o["routes"])==(i+1<len(h)),"Extra or absent handoff")
    return dict(first=name(h[0]["move"]),winner=r["winner"],balanced=job["balanced"],auto=job["auto"],
                timing=[o["us"] for o in h],original=h[0]["normal"],moves=[name(m) for m in r["commands"]],
                attack=h[0]["search"],review=sum(o["audit"] for o in h),receipt=sha(r))


def play(godot,out,root,smoke):
    positions = cases(godot,out,root,smoke)
    queries = requests(positions,smoke)
    results = {}
    with TemporaryDirectory(dir=out) as temp:
        t = Path(temp)
        version = build.stage(godot,out,t/"trial")
        driver = t/"play.gd"
        driver.write_text(SCRIPT.read_text().replace("<trial>",str(t/"trial")))
        header = dict(version,code=digest(Path(__file__)),controller=digest(SCRIPT),
                      checks=digest(Path(check.__file__)),inputs=sha(positions),requests=sha(queries))
        trials = out/"times"
        trials.mkdir(exist_ok=True)
        for i in range(0,len(queries),8):
            jobs = queries[i:i+8]
            code = sha([header,jobs])
            path = trials/(code+".json")
            if smoke or not path.exists():
                mode = t/str(i)
                mode.mkdir()
                records = integers(invoke(godot,mode,"play",jobs,script=driver))
                part = {}
                for q,r in zip(jobs,records):
                    label = q["id"]
                    if "cancel" in q:
                        compare({"id":label,"cancel":q["cancel"]},r)
                        part[label] = r
                    else:
                        part[label] = assess(positions[label.split("/")[0]],q,r)
                entry = dict(test=code,records=part,check=sha(part))
                if not smoke: stamp(path,entry,True)
            else:
                entry = read(path)
            block = entry["records"]
            compare([code,sha(block),[q["id"] for q in jobs]],[entry["test"],entry["check"],list(block)])
            results.update(block)
            print("Played",len(results),"/",len(queries),flush=True)
    games = [r for r in results.values() if "cancel" not in r]
    first = [r["timing"][0] for r in games]
    following = [n for r in games for n in r["timing"][1:]]
    totals = dict(games=len(games),auto=sum(int(r["auto"]) for r in games),maximum=sum(not r["balanced"] for r in games),
                  starts=max(first),again=len(following),longest=max(following),late=sum(t>7000000 for t in first+following),
                  moves=dict(Counter(r["first"] for r in games)),
                  ordinary=dict(Counter(name(r["original"]["first"]) for r in games)))
    print(totals)
    if not smoke:
        stamp(out/"continuation-play.json",dict(header,summary=totals,games=results),True)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("out","root","godot"):
        p.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    p.add_argument("--smoke",action="store_true")
    args = p.parse_args()
    play(args.godot,args.out,args.root,args.smoke)
