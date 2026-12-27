"""Compare every route out of the late Slime cycle against a fresh seven-ply response."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_extended_depth import validate,validate_lines
from check_dupre_loop_pairs import ARCHIVE as GAMES
from check_dupre_native import compare
from check_dupre_pairs import comparable
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import name
from dupre_lab_play import replay as certificates
from dupre_loops import signature
from dupre_match_safety import first
from dupre_repertoire import query
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import restore
from review_dupre_development import one_earlier,outcome
from run_dupre_wraith_targets import integers

FOCUS = "slime-slime-black"
PLAN = GAMES.parent/"slime.json"
ARCHIVE = GAMES.parent/"slime-checked.json"
PLIES = range(103,107)


def records(played):
    game = read(GAMES)
    job, = read(played/FOCUS/"in.json")
    seal,turns = restore(played,FOCUS,job)
    compare(game["series"]["games"][FOCUS],seal)
    rows = {}
    for n in PLIES:
        t = turns[n-1]
        p = t["public"]
        f = t["forecast"]
        compare([7,"worker",True,False],[f["depth"],t["actual"],bool(t["details"]["tried"]),bool(f["stop"])])
        compare([comparable(turns[n-2]["settled"]),signature(p),t["played"]],
                [comparable(turns[n+2]["settled"]),signature(turns[n+3]["public"]),turns[n+3]["played"]])
        compare([],t["played"]["choices"])
        require(not p["autonomous_entities"],"Additional autonomous actions")
        rows[str(n)] = dict(board=p,played=f["line"][0],forecast=f["line"][1],score=f["value"],
                            answer=turns[n]["forecast"]["line"][0],
                            child=dict(t["settled"],random_states=p["random_states"]))
    return rows


def collect(q,r,checks):
    lines,forced,trees,short = checks
    p = q["position"]
    validate(p,r,q["depth"])
    require(r["status"]=="completed" and not r["stop"],"Incomplete search")
    for it in r["iterations"]:
        key = sha([p,it["score"],it["line"]])
        lines[key] = p,it
    if r["verification"] in ("won","retained_win"): forced.add(key)
    if r["verification"]!="none": trees[q["id"]] = p,r
    if r["verification"]=="reply_win": short[q["id"]] = p,r


def expand(key,p,rows,steps):
    moves = {}
    for d,table in enumerate(rows["tables"],1):
        options = []
        for r in table:
            compare("exact",r["bound"])
            move = r["action"]
            require("promotion" not in move and "grant" not in move,"Analyze prompts explicitly")
            code = key+"/"+name(move)
            task = dict(id=code,position=p,moves=[move],cost=50)
            compare(task,steps.setdefault(code,task))
            moves.setdefault(code,[]).append(r["value"])
            options.append(code)
        compare(len(options),len(set(options)))
        compare(set(moves),set(options))
        compare(d,len(moves[options[0]]))
    return moves


def assess(parent,child,response):
    side = parent["current_turn"]
    if child["battle"]["over"]:
        return [one_earlier(outcome(child,side))]*5
    sign = 1 if side==child["current_turn"] else -1
    forecast = response["iterations"]
    return [one_earlier(sign*forecast[min(d,len(forecast))-1]["score"]) for d in range(3,8)]


def reviewed(key,case,grades,boards,fresh,safety):
    choices = {}
    selected = name(case["played"])
    for code,v in grades.items():
        child = boards[code]
        r = fresh.get(code)
        other = assess(case["board"],child,r)
        compare(v[3:],other[:-1],code)
        label = code.split("/",1)[1]
        if label==selected:
            compare(case["child"],child)
            compare(case["score"],integers(v[-1]))
        choices[label] = dict(scores=v+[other[-1]],cost=r["resolutions"] if r else 0,
                reply=[name(m) for m in r["line"]] if r else [],risks=safety[code])
    best,scores = {},{}
    for i in range(8):
        value = max(r["scores"][i] for r in choices.values())
        best[str(i+1)] = sorted(k for k,v in choices.items() if v["scores"][i]==value)
        scores[str(i+1)] = value
    require(selected in best["7"],"Player did not select a best action")
    return dict(actor=case["board"]["current_turn"],played=selected,forecast=name(case["forecast"]),
                actual=name(case["answer"]),scores=scores,best=best,options=choices,
                loss=scores["8"]-choices[selected]["scores"][7])


def review(godot,book,played,out):
    cases = records(played)
    engine,_,version = players(book)
    questions = {k:query(t["board"],7,True) for k,t in cases.items()}
    roots = dict(zip(questions,run(engine,list(questions.values()))))
    checks = {},set(),{},{}
    grades,steps = {},{}
    for k,q in questions.items():
        r = roots[k]
        collect(q,r,checks)
        compare(7,r["depth"])
        grades[k] = expand(k,q["position"],r,steps)
        print(k,len(grades[k]),r["resolutions"],flush=True)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        safety,coverage,boards = first(godot,stage,steps)
        replies = {k:query(p,7) for k,p in boards.items() if not p["battle"]["over"]}
        fresh = dict(zip(replies,run(engine,list(replies.values()))))
        compare(len(fresh),len(replies))
        for k,q in replies.items(): collect(q,fresh[k],checks)
        lines,forced,trees,short = checks
        claims = prove(godot,stage/"proofs",trees)
        immediate = certificates(godot,stage,short,{})
        (stage/"audit").mkdir()
        audit = validate_lines(godot,stage/"audit",lines,forced)
    rows = {k:reviewed(k,v,grades[k],boards,fresh,safety) for k,v in cases.items()}
    for k,t in rows.items():
        nxt = rows[str(int(k)+1) if int(k)<max(PLIES) else str(min(PLIES))]
        require(t["actor"]!=nxt["actor"],"Account for retained turn")
        vals = nxt["options"]
        compare(t["actual"],nxt["played"])
        compare(t["scores"]["7"],one_earlier(-vals[t["forecast"]]["scores"][5]))
        t["opponent"] = {move:[one_earlier(-v) for v in vals[move]["scores"][5:]]
                         for move in (t["forecast"],t["actual"])}
        compare(t["options"][t["played"]]["scores"][7],t["opponent"][t["actual"]][1])
        print(k,t["played"],t["actual"],t["scores"]["7"],t["best"]["7"],t["scores"]["8"],t["best"]["8"],t["loss"])
    save(out/"positions.json",boards)
    record = dict(selection=digest(GAMES),plan=digest(PLAN),version=version,driver=digest(Path(__file__)),
                  inputs=sha(cases),roots=sha(roots),positions=sha(boards),answers=sha(fresh),
                  cases=rows,safety=coverage,verification=sha(claims),short=immediate,audit=audit)
    save(out/ARCHIVE.name,record)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","played","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    review(*(getattr(args,k).resolve() for k in paths))
