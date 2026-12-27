"""Measure proof search with the game's own principal variation as an ordering hint."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_guided as build
import check_dupre_executable as check
from check_dupre_native import compare
from dupre_advanced_arena import ROOT as ADV, batch
from dupre_forcing import ROOT, clean
from dupre_grants import primary
from dupre_proofs import goal,question,resource
from dupre_supplement import digest,invoke,read,require,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

METHODS = ("first","guided","wide","extend")
OPTIONS = ("queen","rook","bishop","knight")


def query(b,line):
    # Dates, evaluations, played replies and annotations never reach the solver.
    # An inner move can be played only by the board's actual current actor.
    hints = []
    for a in line:
        move = {k:a[k] for k in ("from","target","kind","path","piece_id")}
        hints.append(dict(action=dict(move,color=b["current_turn"])))
    pick = (1+OPTIONS.index(line[0]["promotion"])) if "promotion" in line[0] else 0
    return dict(position=b,forecast=hints,promotion=pick)


def label(score,proof):
    if score<0: return "negative"
    return "forecast" if proof=="none" else "verified"


def inputs(root,part):
    fresh = part.startswith("reset-")
    tag = part.removeprefix("reset-")
    require(tag in ("games","mirrors","regular","quiet") and (not fresh or tag!="quiet"),"Unknown panel")
    study = root/"fresh" if fresh else root
    report = ADV/(part+"-checked.json")
    files = study/("play-"+tag)
    folder = study/("grade-"+tag)
    log = read(files/"complete.json")
    rows = read(folder/"rows.json")
    source = read(report)
    compare([digest(report),tag,sha(log),sha(rows)],
            [digest(folder/(tag+"-checked.json")),source["series"],source["inputs"],source["verified"]])
    accepted = {k:r for k,r in rows.items() if abs(r.get("score") or 0)>=999900 and not r["hit"]}
    games = sorted(set(r["case"] for r in accepted.values()))
    records,tests = {},{}
    for g in games:
        mark,(game,) = batch(files,g,read(files/g/"in.json"))
        compare(log["marks"][g],mark)
        for t in game["turns"]:
            key = g+"/"+t["id"]
            if key not in accepted: continue
            r = accepted[key]
            f = t["forecast"]
            b = clean(t["public"])
            path = f["line"]
            steps = 1000000-abs(r["score"])
            compare([steps,r["score"],r["proof"],r["action"],r["player"],r["side"],primary(t["selected"])],
                    [len(path),f["value"],f["verification"],sha(t["played"]),t["engine"],b["current_turn"],primary(path[0])])
            require(1<=steps<=11,"Forecast outside the study horizon")
            row = dict(side=r["side"],player=r["player"],group=label(r["score"],r["proof"]),
                       depth=steps,proof=r["proof"],first=r["move"],board=sha(b),line=sha(path))
            if "grant" in path[0]:
                row["excluded"] = "initial grant"
            else:
                request = query(b,path)
                idx = sha(request)
                compare(request,tests.setdefault(idx,request))
                row["case"] = idx
            records[key] = row
    compare(set(accepted),set(records))
    return tests,records,digest(report)


def audit(godot,out,tests):
    records = {k:{} for k in tests}
    proofs = {}
    expected = {}
    cases = {}
    for mode in METHODS:
        for i in range(0,len(tests),24):
            group = list(tests)[i:i+24]
            jobs = [tests[k] for k in group]
            output = check.run(out,mode,jobs)
            for key,q,row in zip(group,jobs,output):
                b = q["position"]
                if row["status"]=="open":
                    require(0<=row["work"]<=63488 and "line" not in row,"Budget or output on failure")
                    records[key][mode] = dict(work=row["work"],reason=row.get("reason","open"))
                    continue
                info = row["extension_win"]
                check.review.inspect(row,info["tokens"],info["latest"],False)
                cmd = row["line"][0]
                first = q["forecast"][0]["action"]
                same = primary(cmd)==primary(first) and cmd.get("promotion")==(
                    OPTIONS[q["promotion"]-1] if q["promotion"] else None)
                if mode!="extend":
                    compare([True,len(q["forecast"])],[same,info["depth"]])
                tokens = info["tokens"]
                code = sha([b,info["depth"],tokens])
                case = question(code,goal(b,b["current_turn"],True,info["depth"]),tokens)
                compare(case,cases.setdefault(code,case))
                facts = dict(audit=info["audit"],promoted=info["promoted"],placed=info["placed"],
                             latest=info["latest"],promotion=cmd.get("promotion"),action=primary(cmd))
                compare(facts,expected.setdefault(code,facts))
                records[key][mode] = dict(work=info["search"],proof=code,steps=info["latest"],same=same)
        print(mode,len(tests),"cases",len(cases),"proofs so far",flush=True)
    group = []
    work = 0
    def replay(keys):
        with TemporaryDirectory(dir=out) as t:
            rows = integers(invoke(godot,Path(t),"grade",[cases[k] for k in keys],script=resource(check.TRACE)))
        for key,g in zip(keys,rows):
            require(not g["error"],g["error"])
            s = g["summary"]
            actual = dict(audit=s["actions"]+s["prompts"],promoted=len(g["promotions"]),placed=len(g["placements"]),
                          latest=s["latest"],promotion=g["promotions"].get("0"),action=primary(s["roots"][0]["action"]))
            compare(expected[key],actual)
            proofs[key] = dict(actions=s["actions"],prompts=s["prompts"],leaves=s["leaves"],
                               answers=s["answers"],restarts=len(g["restarts"])-1,trace=sha(g["longest"]))
        print("Verified",len(proofs),"/",len(cases),flush=True)
    for k,x in expected.items():
        if group and (work+x["audit"]>10000 or len(group)>=32):
            replay(group)
            group = []
            work = 0
        group.append(k)
        work += x["audit"]
    if group: replay(group)
    compare(set(proofs),set(cases))
    return records,proofs


def controls(out,tests):
    if not tests: return {}
    jobs = [tests[k] for k in list(tests)[::max(1,len(tests)//8)]]
    rejections = {}
    for mode in ("empty","cancel","deadline"):
        rows = check.run(out,mode,jobs)
        require(all(r["status"]=="open" and "line" not in r and not r["work"] and not r["audit"] for r in rows),
                "Used incomplete strategy")
        rejections[mode] = len(rows)
    return rejections


def counts(events,analysis):
    summary = {}
    for e in events.values():
        bucket = summary.setdefault(e["group"],Counter())
        bucket["turns"] += 1
        if "case" not in e:
            bucket["excluded"] += 1
            continue
        bucket["tested"] += 1
        results = analysis[e["case"]]
        hits = set()
        for mode,x in results.items():
            if "proof" in x:
                require(e["proof"]!="longest_defense","Contradicts verified loss")
                bucket[mode] += 1
                if x["same"] and x["steps"]<=e["depth"]:
                    hits.add(mode)
                    bucket[mode+"_kept"] += 1
        if hits.intersection(("guided","wide","first")):
            bucket["any"] += 1
            if "extend" not in hits: bucket["beyond_staged"] += 1
        if "guided" in hits and "first" not in hits: bucket["gain"] += 1
        if "first" in hits and "guided" not in hits: bucket["loss"] += 1
    return {key:dict(values) for key,values in summary.items()}


def test(godot,root,out,series):
    version = build.build(godot,out)
    for part in series:
        jobs,events,study = inputs(root,part)
        header = dict(version,series=part,study=study,inputs=sha(jobs),trace=digest(check.TRACE),
                      review=digest(Path(__file__)),earlier=digest(Path(check.__file__)),
                      verifier=digest(check.forcing.general.JUDGE),restart=digest(check.review.TRACE))
        path = out/f"guided-{part}.json"
        if not path.exists():
            print(part,len(jobs),"queries",len(events),"observations",flush=True)
            negative = controls(out,jobs)
            results,proofs = audit(godot,out,jobs)
            summary = counts(events,results)
            report = dict(header,events=events,summary=summary,controls=negative,results=results,proofs=proofs)
            stamp(path,dict(report,check=sha(report)),True)
        found = read(path)
        check_key = found.pop("check")
        compare([header,events,check_key],[{k:found[k] for k in header},found["events"],sha(found)])
        compare(found["summary"],counts(events,found["results"]))
        print(part,found["summary"],flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--series",nargs="+",required=True)
    args = cli.parse_args()
    test(args.godot,args.root,args.out,args.series)
