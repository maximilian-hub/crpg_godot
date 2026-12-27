"""Test promotions and placements with actual Dupré preview tickets and model commands."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_executable as build
import check_dupre_executable as check
from check_dupre_native import compare
from dupre_grants import name, primary
from dupre_supplement import digest, invoke, read, require, sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

SCRIPT = build.ROOT/"routed_play.gd.in"


def cases(out,series,version):
    studies,unique,references = {},{},{}
    for group in series:
        path = out/f"executable-{group}.json"
        source = read(path)
        compare([group,digest(Path(check.__file__)),digest(check.TRACE),version],
                [source["series"],source["review"],source["trace"],{k:source[k] for k in version}])
        references[group] = digest(path)
        for key,x in source["boards"].items():
            if "trace" not in x: continue
            item = read(out/"studies"/group/(key+".json"))
            game = item["examples"]
            b = game["position"]
            if group!="controls": compare(key,sha(b))
            compare([x,x["trace"],x["placement_digest"]],[item["stats"],sha(game["line"]),sha(game["placements"])])
            for a in game["placements"]:
                q = dict(position=a["position"],before=a["before"])
                answer = {k:a[k] for k in ("owner","caller","options","kind","pick")}
                code = sha(q)
                compare((q,answer),unique.setdefault(code,(q,answer)))
            studies[group+"."+key] = dict(stats=x,position=b,line=game["line"])
    return studies,unique,references


def placement(godot,t,script,unique):
    entries = list(unique)
    counts = Counter()
    for i in range(0,len(entries),48):
        group = entries[i:i+48]
        tests = [dict(unique[k][0],id=k) for k in group]
        results = integers(invoke(godot,t,"play",tests,script=script))
        for key,r in zip(group,results):
            compare(dict(unique[key][1],id=key),r)
            counts[r["owner"]+"/"+r["kind"]] += 1
        print("Replayed",min(i+48,len(entries)),"/",len(entries),"placements",flush=True)
    compare(sum(counts.values()),len(entries))
    return dict(counts=dict(counts),questions=sha(entries),responses=sha([unique[k][1] for k in entries]))


def requests(out,studies):
    trials = []
    for key,c in studies.items():
        b = c["position"]
        side = b["current_turn"]
        enemy = {str(i):v for i,v in enumerate(c["line"]) if v["owner"]!=side}
        require(all(v["kind"] in ("primary","promotion","split","raise_dead") for v in enemy.values()),
                "Missing opposition policy")
        settings = {}
        if key.startswith("controls."):
            # A hint permits testing the underpromotion path even though
            # normal search already sees this two-action win on its own.
            row, = check.run(out,"extend",[dict(position=b)])
            info = row["extension_win"]
            compare(c["stats"]["proof"],sha(info["tokens"]))
            settings["hint"] = check.hint(b,info["latest"],info["tokens"])["carry"]
        for auto in (False,True):
            for balanced in (True,False):
                tag = key+"/"+("auto" if auto else "step")+"/"+("balanced" if balanced else "maximum")
                trials.append(dict(id=tag,position=b,opposition=enemy,auto=auto,balanced=balanced,**settings))
    return trials


def assess(c,q,row):
    history,commands = row["history"],row["commands"]
    first = history[0]
    side = c["position"]["current_turn"]
    control = "hint" in q
    compare([q["id"],side,primary(first["move"])],[row["id"],commands[0]["value"]["color"],primary(commands[0]["value"])])
    result = dict(first=name(first["move"]),auto=q["auto"],balanced=q["balanced"],control=control,
                  stop=first["stop"],verification=first["verification"],normal_depth=first["depth"],
                  extended=bool(first["node"]),timing=[first["us"]],receipt=sha(row))
    if not first["node"]:
        require(not control and first["stop"] not in ("continue_win","extended_win"),"Missing proof")
        return result
    expected = c["stats"]
    compare([expected["proof"],expected["depth"],expected["promoted"],expected["placed"],side,len(c["line"])],
            [sha(first["node"]),first["latest"],first["promoted"],first["placed"],row["winner"],len(commands)])
    turns = []
    for i,(a,m) in enumerate(zip(c["line"],commands)):
        compare(a["kind"],m["kind"])
        if a["kind"]=="primary":
            compare([a["owner"],primary(a["value"])],[m["value"]["color"],primary(m["value"])])
            if a["owner"]==side: turns.append(i)
        else: compare(a["value"],m["value"])
    compare(turns,[o["at"] for o in history])
    for i,o in enumerate(history):
        at = o["at"]
        resume = i>0 or control
        compare(["continue_win" if resume else "extended_win",primary(commands[at]["value"]),
                 sum(max(1,-x) for x in o["node"]),sum(m["kind"]=="primary" for m in commands[at:])],
                [o["stop"],primary(o["move"]),o["audit"],o["latest"]])
        require(0<o["audit"]<=63488 and 0<=o["search"]<=(0 if resume else 63488),"Work overflow")
        if resume: compare({},o["ordinary"])
        else: require(o["ordinary"]["depth"]>=5,"Missing normal search")
        if at+1<len(commands) and commands[at+1]["kind"]=="promotion":
            if c["line"][at+1]["owner"]==side:
                compare(commands[at+1]["value"],o["move"]["promotion"])
    result.update(timing=[o["us"] for o in history],ordinary=first["ordinary"],winner=side,
                  latest=first["latest"],search=first["search"],review=sum(o["audit"] for o in history),
                  prompts=dict(Counter(m["owner"]+"/"+m["kind"] for m in c["line"] if m["kind"]!="primary")))
    return result


def clocks(godot,out,t,script,studies,header,smoke):
    jobs = requests(out,studies)
    if smoke: jobs = jobs[:4]+jobs[-4:]
    results = {}
    trials = out/"times"
    trials.mkdir(exist_ok=True)
    for i in range(0,len(jobs),4):
        group = jobs[i:i+4]
        code = sha([header,group])
        path = trials/(code+".json")
        if smoke or not path.exists():
            records = integers(invoke(godot,t,"play",group,script=script))
            part = {q["id"]:assess(studies[q["id"].split("/")[0]],q,r) for q,r in zip(group,records)}
            entry = dict(key=code,records=part,check=sha(part))
            if not smoke: stamp(path,entry,True)
        else: entry = read(path)
        block = entry["records"]
        compare([code,sha(block),[q["id"] for q in group]],[entry["key"],entry["check"],list(block)])
        results.update(block)
        print("Played",len(results),"/",len(jobs),Counter(v["stop"] or v["verification"] for v in block.values()),flush=True)
    compare(len(jobs),len(results))
    starts = [r["timing"][0] for r in results.values()]
    again = [us for r in results.values() for us in r["timing"][1:]]
    totals = dict(games=len(jobs),again=len(again),starts=max(starts),longest=max(again,default=0),
                  late=sum(us>7000000 for us in starts+again),controls=sum(r["control"] for r in results.values()),
                  wins=dict(Counter(r["stop"] for r in results.values() if r["extended"])),
                  other=dict(Counter(r["verification"]+"/"+r["stop"] for r in results.values() if not r["extended"])))
    return dict(summary=totals,requests=sha(jobs),results=results)


def play(godot,out,series,mode,label):
    with TemporaryDirectory(dir=out) as tmp:
        t = Path(tmp)
        version = build.stage(godot,out,t/"trial")
        studies,unique,refs = cases(out,series,{k:v for k,v in version.items() if k!="runtime"})
        driver = t/"play.gd"
        driver.write_text(SCRIPT.read_text().replace("<trial>",str(t/"trial")))
        header = dict(version,code=digest(Path(__file__)),controller=digest(SCRIPT),references=refs,inputs=sha(studies))
        if mode in ("placements","smoke"):
            answers = placement(godot,t,driver,unique)
            print(answers,flush=True)
            if mode=="placements": stamp(out/f"placements-{label}.json",dict(header,**answers),True)
        if mode in ("clock","smoke"):
            data = clocks(godot,out,t,driver,studies,header,mode=="smoke")
            print(data["summary"],flush=True)
            if mode=="clock": stamp(out/f"played-{label}.json",dict(header,**data),True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("out","godot"):
        parser.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    parser.add_argument("--mode",choices=("placements","clock","smoke"),required=True)
    parser.add_argument("--series",nargs="+",required=True)
    parser.add_argument("--label",default="original")
    args = parser.parse_args()
    play(args.godot,args.out,args.series,args.mode,args.label)
