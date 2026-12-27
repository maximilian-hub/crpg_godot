"""Compare time to a matching decision and independently inspect each departure."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import median
from math import exp, log
from tempfile import TemporaryDirectory

from check_dupre_book_play import note, question
from check_dupre_extended_clock import check, reliable, timing
from check_dupre_native import compare
from check_dupre_reuse import ROOT, selected, shared
from compare_dupre_responses import inspect
from dupre_combined import prove
from dupre_deeper_order import run
import dupre_grants as rules
from dupre_lab_play import replay as certificates
from dupre_match_safety import risks
from dupre_pace import TARGETS
from dupre_raise_observer import reactions
from dupre_supplement import digest, read, require, save, sha
from review_dupre_alternatives import challenge, variants
from time_dupre_reuse import MODES, batch, controlled, schedule, stage

ARCHIVE = ROOT/"timed.json"


def unpack(baseline,book,builds,limits,played):
    boards = controlled(baseline)
    header = stage(boards,book,builds,limits,played)
    items,rows,marks = {},{},{}
    queries = {k:{} for k in header["stages"]}
    for arm,mode,label,jobs in schedule(boards,queries):
        tag = "/".join((arm,mode,label))
        marks[tag],records = batch(played/arm,"seven",mode,label,jobs)
        for r in records:
            t, = r["turns"]
            k = r["id"]
            key = tag+"/"+k
            target = TARGETS[mode]
            require(key not in items,"Duplicate decision")
            items[key] = boards[k],t,target
            qid = ""
            if t["reason"]!="deadline":
                q = question(t,target)
                qid = q["id"]
                require("opening" not in q,"Unexpected opening suggestion")
                compare(q,queries[arm].setdefault(qid,q))
            f = t["forecast"]
            calls = reactions(t)
            compare(len(t["played"]["choices"]),len(t["answers_us"]))
            require(t["answers_us"]==sorted(t["answers_us"]) and
                    all(x>=t["commit_us"] for x in t["answers_us"]),"Unordered reaction")
            rows[key] = dict(note(t),key=k,round=label,player=arm,pace=mode,query=qid,
                    action=sha(t["played"]),board=sha(t["settled"]),choices=t["played"]["choices"],
                    difference=sum(r["actual"]!=r["expected"] for r in calls),work=f.get("resolutions",0),
                    attempted=f.get("attempted",0),status=f.get("status",""),value=f.get("value"),
                    verified=f.get("verification",""))
    compare(3*len(boards)*len(MODES)*len(queries),len(rows))
    version = dict(header=header,marks=marks)
    compare(read(played/"complete.json"),version)
    return version,boards,items,rows,queries


def audit(godot,engines,items,rows,queries,out):
    answers,lines,trees,quick,prior = {},{},{},{},{}
    compare(list(engines),list(queries))
    for arm,jobs in queries.items():
        for (key,q),r in zip(jobs.items(),run(engines[arm],list(jobs.values()))):
            answers[arm,key] = r
            if r["status"]=="unsupported":
                compare({"status":"unsupported"},r)
                continue
            claims,short = {},{}
            inspect(q,r,lines,claims,short)
            for source,dest in ((claims,trees),(short,quick)):
                for p,result in source.values(): dest[sha([p,result])] = p,result
            mark = sha(q["position"])
            other = prior.setdefault(mark,r)
            shared(key,other,r)
            if other["depth"]<r["depth"]: prior[mark] = r
    positions = {}
    for code,(p,t,target) in items.items():
        v = rows[code]
        r = answers.get((v["player"],v["query"]))
        require(not v["query"] or r is not None,"Missing search")
        check(p,t,7,target,r)
        compare(t["settled"],positions.setdefault(v["board"],t["settled"]))
    with TemporaryDirectory(dir=out) as tmp:
        path = Path(tmp)
        proof = prove(godot,path/"trees",trees)
        one = certificates(godot,path,quick,{})
        review = rules.replay(godot,path,lines)
        facts,meta = risks(godot,path,items)
    for code,r in rows.items():
        r["risks"] = facts[code]
        compare(positions[r["board"]]["battle"]["result"],r["risks"]["winner"])
    save(out/"positions.json",positions)
    data = dict(requests=len(answers),jobs=sha(queries),inputs=len(prior),decisions=sha(list(answers.items())),
                proofs=sha(proof),short=one,lines=review,safety=meta,positions=sha(positions))
    return data,positions


def groups(rows,arm,mode,boards):
    keyed = defaultdict(lambda:defaultdict(list))
    for r in rows.values():
        if r["player"] in ("prior",arm) and r["pace"]==mode:
            keyed[r["key"]][r["player"]].append(r)
    require(keyed.keys()==boards.keys(),"Incomplete clock panel")
    for k,v in keyed.items():
        a,b = (sorted(v[name],key=lambda r:r["round"]) for name in ("prior",arm))
        compare([3,3],[len(a),len(b)])
        compare([r["round"] for r in a],[r["round"] for r in b])
        yield k,a,b


def comparable(r):
    if r["actual"]!="worker" or r["error"] or r["us"]>7_000_000 or r["stop"]=="clock": return None
    return (r["action"],r["board"],r["depth"],r["status"],r["value"],r["verified"],r["stop"])


def report(rows,arm,mode,boards,changed):
    control,trial = [],[]
    samples = {}
    prior,later,different,exposed = [],[],[],[]
    for k,a,b in groups(rows,arm,mode,boards):
        control.extend(a)
        trial.extend(b)
        if reliable(a)>reliable(b): prior.append(k)
        if reliable(a)<reliable(b): later.append(k)
        if min(r["risks"]["safe"] for r in b)<min(r["risks"]["safe"] for r in a): exposed.append(k)
        x,y = variants(a),variants(b)
        if x.keys()!=y.keys(): different.append(k)
        for one,left in x.items():
            for two,right in y.items():
                if one==two:
                    compare([left["board"],left["risks"]],[right["board"],right["risks"]])
                    continue
                code = sha([k,one,two])
                entry = changed.setdefault(code,dict(key=k,actor=boards[k]["current_turn"],players={},samples=[]))
                entry["samples"].append(mode)
                for label,r in (("prior",left),(arm,right)):
                    view = {f:r[f] for f in ("board","risks","move")}
                    compare(view,entry["players"].setdefault(label,view))
        # Use the whole board or omit it. Do not select the fastest clock attempts.
        common = {comparable(r) for r in a+b}
        if None in common or len(common)>1: continue
        us = [[r["us"] for r in group] for group in (a,b)]
        work = [[r["work"] for r in group] for group in (a,b)]
        samples[k] = dict(us=us,work=work,depth=a[0]["depth"],move=a[0]["move"],
                          speed=median(us[0])/median(us[1]))
    common = dict(count=len(samples))
    if samples:
        ratio = [q["speed"] for q in samples.values()]
        total = [sum(sum(q["us"][i]) for q in samples.values()) for i in (0,1)]
        common.update(total_us=total,median_us=[median(q["us"][i][n] for q in samples.values()
                                                      for n in range(3)) for i in (0,1)],
                      median_speed=median(ratio),geometric=exp(sum(map(log,ratio))/len(ratio)),
                      faster=sum(r>1 for r in ratio),relative=total[1]/total[0])
    return dict(control=timing(control),trial=timing(trial),deeper=later,shallower=prior,changes=different,
                exposed=exposed,same=common,matched=samples)


def check_all(godot,baseline,book,builds,limits,played,out):
    out.mkdir(exist_ok=True)
    stamp,boards,items,rows,queries = unpack(baseline,book,builds,limits,played)
    engines = selected(book,builds)
    proof,positions = audit(godot,engines,items,rows,queries,out)
    scores = {}
    for arm in engines:
        if arm=="prior": continue
        changed = {}
        results = {mode:report(rows,arm,mode,boards,changed) for mode in MODES}
        folder = out/arm
        folder.mkdir(exist_ok=True)
        defense = challenge(godot,engines["prior"],folder,changed,positions,rules,arm) if changed else {}
        scores[arm] = dict(paces=results,changed=changed,defense=defense)
        for k,v in results.items():
            print(arm,k,v["same"],v["deeper"],v["shallower"],v["changes"],v["exposed"],flush=True)
    save(out/ARCHIVE.name,dict(stamp=sha(stamp),script=digest(Path(__file__)),checks=proof,
         peak={arm:max(v["rss"] for k,v in stamp["marks"].items() if k.startswith(arm+"/")) for arm in engines},
         decisions=rows,results=scores))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","book","builds","limits","played","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    check_all(*(getattr(args,k).resolve() for k in keys))
