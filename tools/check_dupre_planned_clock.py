"""Audit each actual prompt, forced pass, following win and worker result."""
import argparse
from pathlib import Path

from check_dupre_book_play import note, question, summary
from check_dupre_combined_clock import match
from check_dupre_native import compare
from check_dupre_planned import claim, confirm, selected
from dupre_book_play import STEPS
from dupre_deeper_order import run
from dupre_grants import advance, name, replay
from dupre_match_safety import risks
from dupre_opening_trial import load_rounds
from dupre_pace import TARGETS
from dupre_proofs import verified
from dupre_strategy import LABEL
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_worker import route
from time_dupre_planned import ARMS, CLOCK, PROFILES, fixtures, header, schedule


def pair(arm,pace,game,board):
    a,b = game["turns"]
    first,last = route(a),route(b)
    kind,option,_ = selected(first)
    actor = board["current_turn"]
    compare([actor,actor,"",actor],[a["played"]["color"],b["played"]["color"],
                               a["settled"]["battle"]["result"],b["settled"]["battle"]["result"]])
    require(not a["settled"]["battle"]["over"] and b["settled"]["battle"]["over"],"Missing finish")
    compare(actor,a["settled"]["current_turn"])
    compare([dict(owner=actor,kind=kind,option=option)],a["played"]["choices"])
    compare([],b["played"]["choices"])
    compare([1,0],[len(r["answers_us"]) for r in (a,b)])
    compare(a["forecast"]["line"],[first,last])
    compare(["won",1],[b["forecast"][k] for k in ("verification","depth")])
    require(a["answers_us"][0]>=a["commit_us"],"Answered before commit")
    if arm=="proof":
        compare([LABEL,2,3,3],[a["forecast"][k] for k in ("verification","depth","strategy_size","strategy_work")])
        compare(999998,a["forecast"]["value"])
    events = []
    for r in (a,b):
        timing = note(r)
        compare(["worker","",False,pace],[timing["actual"],timing["error"],r["details"]["book_enabled"],
                                           r["details"]["pace"]])
        require(timing["us"]<=7_000_000 and max(timing["answers"],default=0)<=7_000_000,"Late commitment")
        events.append(timing)
    if game["id"].startswith("chase."):
        marker, = a["settled"]["autonomous_entities"]
        promoted, = [p for p in a["settled"]["pieces"] if p["id"]==last["piece_id"]]
        require(promoted["id"]!=first["piece_id"] and promoted["type"]==option,"Expected new piece")
        compare(promoted["id"],marker["target_piece_id"])
    return dict(actor=actor,route=[name(first),name(last)],option=option,answer=a["answers_us"][0],
                work=a["forecast"]["resolutions"],initial=events[0],finish=events[1],
                played=sha([r["played"] for r in (a,b)]),positions=sha([r["settled"] for r in (a,b)]))


def compare_games(engines,boards,source):
    sealed = read(source/"complete.json")
    compare(header(engines,boards,source),sealed["header"])
    jobs,rows,known = {arm:{} for arm in ARMS},{},{}
    expected = {}
    for arm,pace,batch,inputs in schedule(boards):
        tag = "/".join((arm,pace,batch))
        groups = load_rounds(source/arm,pace,batch,inputs,sealed["results"][tag])
        for game in groups:
            k = game["id"]
            key = tag+"/"+k
            p = boards[k]
            row = pair(arm,pace,game,p)
            played = [row[field] for field in ("route","option","played","positions")]
            compare(known.setdefault(k,played),played)
            rows[key] = row
            for i,t in enumerate(game["turns"]):
                q = question(t,TARGETS[pace])
                jobs[arm][key+"/"+str(i)] = p,t,TARGETS[pace]
                expected.setdefault(arm,{})[q["id"]] = q
                p = t["settled"]
    compare(len(rows),96)
    return sealed,jobs,rows,expected


def audit(godot,out,engines,jobs,inputs):
    tasks,answers,lines,checks,whole,played = {},{},{},{},{},{}
    for arm,entries in jobs.items():
        requests = inputs[arm]
        replies = run(engines[arm],list(requests.values()))
        compare(len(requests),len(replies))
        results = dict(zip(requests,replies))
        short = {}
        for key,(p,t,target) in entries.items():
            k = question(t,target)["id"]
            r = results[k]
            match(p,t,target,r,short)
            played[key] = p,t,target
            for it in r["iterations"]:
                lines[sha([p,it["line"],it["score"]])] = p,it,False
            if r["verification"]==LABEL:
                compare("proof",arm)
                checks[k] = p,r
        compare({},short)
    for k,(p,r) in checks.items():
        tasks[k],answers[k] = claim(p,r)
        whole[k] = dict(id=k,position=p,moves=r["line"],cost=50)
    require(len(checks)>=8,"Missing proof variants")
    trees = verified(godot,out/"trees",tasks,answers)
    (out/"wins").mkdir()
    turns = advance(godot,out/"wins",list(whole.values()))
    for row in turns:
        k = row["id"]
        confirm(*checks[k],trees[k],row)
    _,facts = risks(godot,out,played)
    return dict(commands=len(played),questions=sum(map(len,inputs.values())),trees=len(trees),proofs=sha(trees),
                played=facts,lines=replay(godot,out,lines),driver=digest(STEPS))


def totals(rows):
    results = {}
    for arm in ARMS:
        results[arm] = {}
        for pace in (*PROFILES,"both"):
            items = [v for k,v in rows.items() if k.startswith(arm+"/") and (pace=="both" or k.split("/")[1]==pace)]
            results[arm][pace] = dict(first=summary([r["initial"] for r in items]),
                                       answer=summary([dict(r["initial"],us=r["answer"]) for r in items]),
                                       finish=summary([r["finish"] for r in items]),work=sum(r["work"] for r in items))
    return results


def check(godot,book,trial,baseline,source,out):
    boards,engines = fixtures(book,trial,baseline)
    sealed,jobs,rows,questions = compare_games(engines,boards,source)
    out.mkdir()
    verified_play = audit(godot,out,engines,jobs,questions)
    return dict(source=sealed,checks=verified_play,summary=totals(rows),tests=rows,script=digest(Path(__file__)))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","trial","baseline","source","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = check(*(getattr(args,k).resolve() for k in paths))
    save(args.out/CLOCK.name,result)
    print({k:v["both"] for k,v in result["summary"].items()})
