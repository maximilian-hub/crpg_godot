"""Analyze one blind Dupré Advanced export, resuming verified questions after interruption."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import build
from check_dupre_advanced import ARCHIVE as SEARCH
from check_dupre_native import compare
from dupre_advanced_package import ROOT, TESTED, output, rules
from dupre_advanced_replay import advance, proofs, safety
from dupre_advanced_source import restore
from dupre_engine_cases import group, resource
from dupre_grants import name, primary
from dupre_match_safety import risks
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha
from install_dupre_lab import DEFAULT
from review_dupre_advanced_records import PUBLIC, select, survey
from run_dupre_challenger import stable
from run_dupre_wraith_targets import integers
from solve_dupre_endings import ARCHIVE as SOLUTION, FLAGS


def publish(path,data):
    """No partial answer file, and an existing answer must match exactly."""
    with TemporaryDirectory(dir=path.parent) as tmp:
        pending = Path(tmp)/path.name
        save(pending,data)
        try:
            os.link(pending,path)
        except FileExistsError:
            require(not path.is_symlink(),"Unexpected link")
            compare(read(pending),read(path))


def questions(folder):
    rows = read(folder/"blind.json")
    require(rows,"No blind positions")
    jobs = {}
    for q in rows:
        p = q["position"]
        key = sha(p)
        compare(PUBLIC,p["random_states"])
        compare(request(key,p,depth=7),q)
        require(key not in jobs,"Duplicate position")
        jobs[key] = q
    compare(sorted(jobs),list(jobs))
    return jobs


def answer(exe,code,job,cache):
    """One untimed search per public position. The live controller retains its normal clock."""
    key = sha([code,job])
    path = cache/(key+".json")
    require(not path.is_symlink(),"Unexpected cache link")
    if not path.exists():
        payload = {k:v for k,v in job.items() if k!="id"}
        run = subprocess.run([exe,"search"],input=json.dumps([payload]),capture_output=True,text=True,check=True)
        require(not run.stderr.strip(),run.stderr[-400:])
        row, = stable(json.loads(run.stdout))
        require(row["status"]!="unsupported","Unsupported position "+job["id"])
        publish(path,dict(key=key,fingerprint=sha(row),answer=row))
    receipt = read(path)
    result = receipt["answer"]
    compare([key,sha(result)],[receipt["key"],receipt["fingerprint"]])
    require(result["status"]=="completed" and result["line"],"Unfinished analysis "+job["id"])
    return result


def expand(src,work):
    """Use the archived compact solution only if it recreates the verified full table."""
    program = work/"expand"
    subprocess.run([os.environ.get("CXX","clang++"),*FLAGS,"-I",src,ROOT/"expand.cpp","-o",program],
                   check=True,timeout=120)
    path = work/"classic.bin"
    with path.open("xb") as stream:
        subprocess.run([program],stdout=stream,check=True,timeout=60)
    compare(read(SOLUTION)["table"]["values"],digest(path))


def verify(godot,work,src,jobs,answers):
    if any(r["verification"]=="tablebase" for r in answers.values()): expand(src,work)
    proof = proofs(godot,work,work,jobs,answers)
    starts = {k:dict(id=k,position=q["position"],moves=answers[k]["line"][:1],cost=50)
              for k,q in jobs.items()}
    risks,meta,after = safety(godot,work,starts)
    rows = {}
    # Keep the prompt sequence for comparing an actual human response to the assumed one.
    for t in advance(godot,work/"prompts",list(starts.values())):
        k = t["id"]
        compare(after[k],t["position"])
        r = answers[k]
        choices = t["turns"][0]["answers"]
        rows[k] = dict(depth=r["depth"],verification=r["verification"],value=r["value"],
                       move=name(r["line"][0]),line=r["line"],choices=choices,risk=risks[k],
                       fingerprint=sha(r))
    compare(list(jobs),list(rows))
    return dict(proofs=proof,safety=meta,rows=rows)


def analyze(godot,folder,receipt,*,driver=None):
    require(not (folder/"played.json").exists(),"Use a fresh blind review before revealing the game")
    jobs = questions(folder)
    header = read(SEARCH)["header"]
    compare([receipt["rules"],receipt["godot"],receipt["version"]["source"]],
            [rules(),output(godot,"--version"),header["algorithm"]])
    cache = folder/"answers"
    require(not cache.is_symlink(),"Unexpected cache link")
    cache.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        src = restore(work/"src")
        if driver is None:
            build(work/"engine",src)
            driver = work/"engine/checks"
        compare(header["binary"],digest(driver))
        answers = {}
        for i,(key,job) in enumerate(jobs.items(),1):
            answers[key] = answer(driver,header["binary"],job,cache)
            print("Checked",i,"of",len(jobs),flush=True)
        result = verify(godot,work,src,jobs,answers)
    compare(jobs,questions(folder))
    result.update(release=receipt["release"],binary=header["binary"],blind=sha(list(jobs.values())))
    publish(folder/"first-pass.json",result)
    return dict(positions=len(jobs),lines=result["proofs"]["lines"]["n"],
                checks=dict(Counter(t["verification"] for t in result["rows"].values())))


def difference(live,analysis):
    if primary(live["action"])!=primary(analysis["line"][0]): return "primary"
    actual,proposed = live["selections"],analysis["choices"]
    for a,b in zip(actual,proposed):
        compare([a["owner"],a["kind"]],[b["owner"],b["kind"]])
        if a["option"]!=b["option"]:
            return "own answer" if a["owner"]==live["side"] else "opponent answer"
    compare(len(actual),len(proposed))
    return "same"


def index(folder,receipt):
    original = questions(folder)
    blind = read(folder/"first-pass.json")
    played = read(folder/"played.json")
    compare([receipt["release"]]*2,[r["release"] for r in (blind,played)])
    compare([sha(list(original.values()))]*2,[r["blind"] for r in (blind,played)])
    compare(list(original),list(blind["rows"]))
    rows = {}
    for game,record in played["recordings"].items():
        rows[game] = {}
        for frame,t in record["turns"].items():
            q = blind["rows"][t["case"]]
            compare(original[t["case"]]["position"]["current_turn"],t["side"])
            rows[game][frame] = dict(case=t["case"],flagged=int(frame) in record["flags"],
                played=t["move"],proposed=q["move"],side=t["side"],book=t["book"],source=t["source"],
                comparison=difference(t,q),live_depth=t["depth"],review_depth=q["depth"])
    items = [r for v in rows.values() for r in v.values()]
    compare([set(original),played["summary"]["decisions"]],[{t["case"] for t in items},len(items)])
    totals = dict(Counter(r["comparison"] for r in items))
    publish(folder/"differences.json",dict(blind=blind["blind"],totals=totals,recordings=rows))
    return totals


def recorded_move(before,frame,choices):
    """Reconstruct the actual command, without using the searcher's presumed answers."""
    a = frame["action"]
    require(not before["battle"]["over"],"Play after the end of a game")
    piece, = [p for p in before["pieces"] if p["id"]==a["piece_id"]]
    compare([before["current_turn"],piece["color"],piece["type"],piece["coordinate"]],
            [a["color"],a["color"],a["piece_type"],a["from"]])
    ai = frame.get("ai",{})
    if "native_preview" in ai:
        compare({k:a[k] for k in ("kind","piece_type","from","target","path")},ai["selected"])
    action = {k:v for k,v in a.items() if k!="piece_type"}
    p = frame["position"]
    action.update(choices=choices,winner=p["battle"]["result"],next=p["current_turn"])
    return dict(played=action,settled=p)


def recorded_source(frame):
    ai = frame.get("ai",{})
    if "native_preview" in ai: return ai["native_preview"]["player"]
    if ai.get("brain_id"): return ai["brain_id"]
    context = frame.get("context",{})
    side = frame["action"]["color"]
    if context.get("ai_mode")==0 or context.get("ai_sides",{}).get(side) is False:
        return "human"
    return "unattributed"


def replay(godot,folder,receipt,paths):
    """After reveal, check the original games. Private streams stay outside search."""
    compare([receipt["rules"],receipt["godot"]],[rules(),output(godot,"--version")])
    index(folder,receipt)
    known = read(folder/"played.json")
    original = read(folder/"exports.json")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        # Reconstruct both passes to bind the actual files and every earlier
        # save to the blind review. Never take a directory of matches.
        fresh = work/"review"
        survey(paths,receipt,fresh)
        compare(original,read(fresh/"exports.json"))
        survey(paths,receipt,fresh,reveal=True)
        compare(known,read(fresh/"played.json"))
        games = select(paths)
        compare(original,sha(sorted(digest(p) for p in paths)))
        items,passes,notes = {},{},{}
        summary = Counter()
        # Replay the same command stream even if the caller lists copies in a
        # different order on a later validation.
        for game,g in sorted(games.items()):
            frames = g["frames"]
            turns = {}
            compare("baseline",frames[0]["kind"])
            record = known["recordings"][game]
            notes[game] = dict(turns=turns,flags=record["flags"],edits=[],
                               final=frames[-1]["position"]["battle"])
            for before,f in zip(frames,frames[1:]):
                n = str(f["index"])
                key = game+"/"+n
                p = before["position"]
                if f["kind"]=="edit":
                    require(not f["action"] and not f["selections"] and not f.get("ai"),"Invalid edit")
                    notes[game]["edits"].append(f["index"])
                    summary["edits"] += 1
                    continue
                compare("gameplay",f["kind"])
                answers = f["selections"]
                choices = [{k:t[k] for k in ("owner","kind","option")} for t in answers]
                summary["prompts"] += len(choices)
                if f["transition"]=="forced_pass":
                    require(not f["action"] and not f.get("ai"),"Action on forced pass")
                    passes[key] = dict(id=key,position=p,choices=choices),f["position"]
                    summary["passes"] += 1
                    continue
                compare("action",f["transition"])
                t = recorded_move(p,f,choices)
                items[key] = p,t,0
                source = recorded_source(f)
                summary["actions"] += 1
                summary[source] += 1
                turns[n] = dict(source=source,move=name(f["action"]),side=p["current_turn"],
                                prompts=answers,flagged=f["index"] in record["flags"])
                if n in record["turns"]: compare(source,record["turns"][n]["source"])
        if passes:
            rows = integers(group(godot,work/"passes",[q for q,_ in passes.values()],
                                  resource(ROOT/"replay_pass.gd")))
            compare([dict(id=k,position=p) for k,(_,p) in passes.items()],rows)
        facts,trace = risks(godot,work,items)
    for key,values in facts.items():
        game,n = key.split("/")
        notes[game]["turns"][n]["risk"] = values
    # A lost turn can be unavoidable. Surface it without calling it a mistake.
    summary["exposed"] = sum(not row["safe"] for row in facts.values())
    compare(known["summary"]["decisions"],summary["worker"]+summary["emergency"])
    result = dict(release=receipt["release"],exports=original,blind=known["blind"],
                  games=notes,summary=dict(summary),trace=trace)
    publish(folder/"replay.json",result)
    return result["summary"]


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True,help="Directory containing blind.json")
    cli.add_argument("--godot",type=Path,default=os.environ.get("GODOT",DEFAULT))
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--driver",type=Path,help="Optional, already built release checks binary")
    mode.add_argument("--index",action="store_true",help="Compare the revealed choices after the blind pass")
    mode.add_argument("--replay",nargs="+",type=Path,metavar="REPORT",
                      help="After reveal, replay both sides of the same reports and check immediate replies")
    opt = cli.parse_args()
    receipt = read(TESTED)
    if opt.index: print(index(opt.out,receipt))
    elif opt.replay: print(replay(opt.godot.resolve(),opt.out,receipt,opt.replay))
    else: print(analyze(opt.godot.resolve(),opt.out,receipt,driver=opt.driver.resolve() if opt.driver else None))
