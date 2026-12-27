"""Separate the first consequences of a new-game cooldown from interrupted search."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_advanced import calculate
from check_dupre_native import compare
import dupre_advanced_reset as reset
from dupre_advanced_replay import proofs
from dupre_grants import name,primary
from dupre_supplement import digest,read,require,sha
from dupre_report_stamp import stamp

ADV = reset.arena.ROOT
PLAN = ADV/"reset-changes.json"


def difference(a,b):
    if a==b: return "equal"
    if not a or not b: return "other"
    def fields(p):
        return {k:v for k,v in p.items() if k!="pieces"},[
            {k:v for k,v in piece.items() if k not in (reset.scenes.FLAG,"current_cooldown")}
            if piece["color"]=="white" and piece["type"].endswith("_king") else piece
            for piece in p["pieces"]]
    if fields(a)!=fields(b): return "other"
    def king(p):
        g, = [v for v in p["pieces"] if v["color"]=="white" and v["type"].endswith("_king")]
        return g
    p,q = king(a),king(b)
    if p.get(reset.scenes.FLAG)!=q.get(reset.scenes.FLAG):
        return "pending" if p.get("current_cooldown")==q.get("current_cooldown") else "both"
    return "cooldown"


def at(q,work):
    r = dict(q,id="",work=work)
    return dict(r,id=sha(r))


def impact(cells):
    # Rows are boards, columns are caps. The diagonal contains the two
    # original observations. Both comparisons hold the other input fixed.
    (a,b),(c,d) = cells
    if None in (a,b,c,d): return "unscored"
    require(a!=d,"No observed change")
    if a==c and b==d: return "work"
    if a==b and c==d: return "board"
    return "interaction"


def first(job,turns,series,profile,n):
    iterator = (reset.regular_inputs(job,turns,profile["caps"]) if series=="regular" else
                reset.inputs(job,turns,profile["caps"],bool(profile["memory"])))
    for i,(_,t,q) in enumerate(iterator,1):
        if i==n: return t,q
    raise ValueError("Missing first different action")


def record(a,b,p,q):
    compare(a["engine"],b["engine"])
    route = primary(a["played"])!=primary(b["played"])
    change = difference(a["public"],b["public"])
    item = dict(actor=a["played"]["color"],engine=a["engine"],input=change,
                primary=route,clock=[t.get("forecast",{}).get("stop")=="clock" for t in (a,b)])
    def done(status):
        return dict(item,effect=status),None
    if not route: return done("choice" if a["played"]["choices"]!=b["played"]["choices"] else "settlement")
    if a["engine"]=="regular": return done("regular")
    if not p or not q or any(t.get("reason") for t in (a,b)): return done("reserve")
    item.update(work=[p["work"],q["work"]],requests=[p["id"],q["id"]])
    def common(v):
        return {x:y for x,y in v.items() if x not in ("work","id","position")}
    if common(p)!=common(q): return done("advice")
    if change=="other": return done("other")
    if p["work"]==q["work"]:
        require(change!="equal","Identical request changed its primary action")
        return done("board")
    if change=="equal": return done("work")
    return item,[(a,p),(b,q)]


def crossed(godot,folder,engine,table,control,pairs,entries):
    if not pairs: return {}
    jobs = {}
    grid = {}
    for key,pair in pairs.items():
        cells = []
        for _,p in pair:
            cells.append([])
            for _,q in pair:
                r = at(p,q["work"])
                compare(r,jobs.setdefault(r["id"],r))
                cells[-1].append(r["id"])
        grid[key] = cells
    folder.mkdir(exist_ok=True)
    binary = engine/"engine/checks"
    answers = dict(zip(jobs,calculate(binary,list(jobs.values()),folder,"work")))
    claim = proofs(godot,folder,table,jobs,answers,control=control)
    def route(code):
        r = answers[code]
        if r.get("depth") or r.get("verification")=="tablebase": return r["line"][0]
        return None
    for key,pair in pairs.items():
        cells = [[route(code) for code in row] for row in grid[key]]
        for i,(t,q) in enumerate(pair):
            compare(q["id"],grid[key][i][i])
            reset.live.delivered(q["position"],t,q,answers[q["id"]])
            compare(primary(t["played"]),primary(cells[i][i]))
        moves = [[primary(m) if m else None for m in row] for row in cells]
        entries[key].update(effect=impact(moves),grid=grid[key],
                            routes=[[name(m) if m else None for m in row] for row in cells])
    return dict(source=digest(binary),jobs=sha(jobs),results=sha(answers),check=claim)


def panel(root,series):
    path = root/("play-"+series)
    grade = root/("grade-"+series)/(series+"-checked.json")
    raw = read(grade)
    marks = read(path/"complete.json")
    compare([raw["arena"],raw["inputs"]],[read(path/"arena.json"),sha(marks)])
    return path,raw,marks["marks"],digest(grade)


def load_batch(path,marks,tag):
    jobs = read(path/tag/"in.json")
    fingerprint,rows = reset.arena.batch(path,tag,jobs)
    compare(marks[tag],fingerprint)
    return jobs,rows


def review(godot,root,book,build,table,series):
    base,_,earlier,old = panel(root,series)
    fresh,study,later,new = panel(root/"fresh",series)
    compare(digest(ADV/(series+"-checked.json")),old)
    config = study["arena"]
    compare([False,digest(Path(reset.__file__))],[study["pilot"],study["script"]])
    profile = config["version" if series=="regular" else "profile"]
    pairs = {"advanced":{},"openings":{}}
    entries = {}
    for tag in later:
        jobs,right = load_batch(fresh,later,tag)
        indices = [i for i,t in enumerate(jobs) if study["changes"][tag+"/"+t["id"]]["first"]]
        if not indices: continue
        originals,left = load_batch(base,earlier,tag)
        compare(len(originals),len(jobs))
        compare([dict(v,position=w["position"]) for v,w in zip(originals,jobs)],jobs)
        for i in indices:
            key = tag+"/"+jobs[i]["id"]
            reported = study["changes"][key]
            compare(reported,reset.comparison(left[i]["turns"],right[i]["turns"]))
            n = reported["first"]
            a,p = first(originals[i],left[i]["turns"],series,profile,n)
            b,q = first(jobs[i],right[i]["turns"],series,profile,n)
            item,request = record(a,b,p,q)
            entries[key] = dict(item,first=n)
            if request: pairs[item["engine"]][key] = request
    compare(study["overview"]["changed"],len(entries))
    out = root/"fresh/contrast"
    out.mkdir(exist_ok=True)
    reviews = {}
    for who,problems in pairs.items():
        prior = who=="openings"
        reviews[who] = crossed(godot,out/who,book if prior else build,table,prior,problems,entries)
    summary = dict(comparisons=len(study["changes"]),changed=len(entries),
                   by_actor=dict(Counter(a["engine"] for a in entries.values())),
                   inputs=dict(Counter(a["input"] for a in entries.values())),
                   effects=dict(Counter(a["effect"] for a in entries.values())),
                   interrupted=sum(any(a["clock"]) for a in entries.values()),
                   crossed=sum(map(len,pairs.values())))
    output = dict(plan=digest(PLAN),script=digest(Path(__file__)),series=series,earlier=old,reset=new,
                  summary=summary,review=reviews,changes=entries)
    stamp(out/("contrast-"+series+".json"),output,True)
    print(series,summary,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","book","build","table"):
        cli.add_argument("--"+k,type=lambda x:Path(x).resolve(),required=True)
    compare(list(reset.SERIES),read(PLAN)["series"])
    cli.add_argument("--series",nargs="+",choices=reset.SERIES,default=reset.SERIES)
    args = vars(cli.parse_args())
    for series in args.pop("series"):
        review(**args,series=series)
