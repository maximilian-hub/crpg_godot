"""Measure a later use of move frequency without changing the scheduler."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_engine import build, checked, files
from build_dupre_horizon import replace
from build_dupre_loops import MEMORY, PATCH, ROOT, prepare
from check_dupre_live_memory import ARCHIVE as PLAY, intervened
from check_dupre_loop_pairs import ARCHIVE as SERIES
from check_dupre_loops import ARCHIVE as EARLY, available, representatives
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import name, replay
from dupre_lab_play import replay as certificates
from dupre_loops import assess, counts, frequency, signature
from dupre_match_safety import first
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from play_dupre_pairs import PACE, series

PLAN = ROOT/"late.json"
ARCHIVE = ROOT/"late-checked.json"


def revise(parent,src):
    prepare(parent,src)
    path = src/"search.cpp"
    path.write_text(replace(path.read_text(),"left >= 4 && limits.visits > 0","left >= 7 && limits.visits > 0"))
    return sha(files(src))


def setup(godot,book,trial):
    version = players(book)[2]
    if not trial.exists():
        trial.mkdir()
        revise(book/"src",trial/"src")
    with TemporaryDirectory() as tmp:
        source = revise(book/"src",Path(tmp)/"src")
    dest = trial/"engine"
    if not dest.exists(): build(dest,trial/"src",godot=godot)
    info = checked(dest,trial/"src")
    compare(source,info["source"])
    result = dict(source=source,parent=version["source"],memory=digest(MEMORY),patch=digest(PATCH),
                  binary=info["drivers"]["checks"]["binary"],worker=info["worker"]["library"])
    if not (trial/"trial.json").exists(): save(trial/"trial.json",result)
    compare(read(trial/"trial.json"),result)
    return result


def requests(book,direct,source,played):
    seal,jobs = series(book,direct,source)
    earlier = read(EARLY)
    compare(earlier["series"],sha(seal))
    original,live = {},{}
    for k,n,t,q,b in available(jobs,source,TARGETS[PACE]):
        compare("worker",t["actual"])
        label = k+"/"+str(n)
        require(label in earlier["cases"][b["id"]]["samples"],"New request")
        original[label] = q,b
    tested = read(PLAY)
    for label,p,t,q,b in intervened(read(SERIES),played):
        compare(tested["tests"][label]["position"],signature(t["public"]))
        live[label] = q,b
    compare([310,32],[len(original),len(live)])
    return dict(original=original,live=live)


def describe(q,r):
    move = r["line"][0]
    return dict(move=name(move),board=sha([q["position"],move]),value=r["value"],depth=r["depth"],
                visits=frequency(q["tried"],move),selection=r["status"],verified=r["verification"],
                work=r["resolutions"],stop=r["stop"] or r["status"],line=sha(r["line"]))


def compare_pair(q,a,b,lines):
    require(assess(q,a,lines)==assess(q,b,lines),"Changed options")
    compare(a["iterations"][:6],b["iterations"][:6])
    compare(a["tables"][:6],b["tables"][:6])
    if a["attempted"]<7: compare(a,b)
    for it,other in zip(a["iterations"],b["iterations"]): compare(it["score"],other["score"])
    if b["attempted"]==7:
        freq = [frequency(q["tried"],r["action"]) for r in b["tables"][6]]
        compare(sorted(freq),freq)
    return dict(prior=describe(q,a),experiment=describe(q,b))


def review(godot,book,direct,source,played,trial,out):
    version = setup(godot,book,trial)
    panels = requests(book,direct,source,played)
    out.mkdir(exist_ok=True)
    control = players(book)[0]
    lines,claims,short,calls,chosen,changes = {},{},{},{},{},{}
    for panel in panels.values():
        for q,b in panel.values():
            key = b["id"]
            if key in calls:
                compare(calls[key]["inputs"],sha([q,b]))
                continue
            a, = run(control,[q])
            r, = run(trial/"engine",[b])
            pair = compare_pair(b,a,r,lines)
            p = q["position"]
            for role,v in zip(("prior","experiment"),(a,r)):
                k = sha([p,v])
                if v["verification"]!="none": claims[k] = p,v
                if v["verification"]=="reply_win": short[k] = p,v
                if a["line"][0]!=r["line"][0]:
                    code = pair[role]["board"]
                    item = dict(id=code,position=p,moves=[v["line"][0]],cost=50)
                    compare(item,chosen.setdefault(code,item))
            calls[key] = dict(position=signature(p),actor=p["current_turn"],players=pair,
                              inputs=sha([q,b]),results=sha([a,r]))
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        proofs = prove(godot,folder/"claims",claims)
        direct_wins = certificates(godot,folder,short,{})
        verified = replay(godot,folder,lines)
        risks,coverage,boards = first(godot,folder,chosen)
    for case in calls.values():
        pair = case["players"]
        if pair["prior"]["board"]==pair["experiment"]["board"]: continue
        for v in pair.values(): v["risks"] = risks[v["board"]]
    groups = {}
    for label,tests in panels.items():
        subset = {k:dict(calls[v["id"]],samples=[k]) for k,(q,v) in tests.items()}
        alternatives = representatives(subset)
        for k,v in alternatives.items():
            c = changes.setdefault(k,dict(v,samples=[]))
            c["samples"].extend(label+"/"+m for m in v["samples"])
        groups[label] = dict(summary=counts(subset.values()),tests={k:b["id"] for k,(q,b) in tests.items()},
                             unique=list(alternatives))
        print(label,groups[label]["summary"],len(alternatives),flush=True)
    selected = {item["board"]:boards[item["board"]] for v in changes.values() for item in v["players"].values()}
    save(out/"positions.json",selected)
    result = dict(version=version,script=digest(Path(__file__)),plan=digest(PLAN),original=digest(EARLY),
        live=digest(PLAY),panels=groups,cases=calls,changed=changes,positions=sha(selected),
        verified=verified,proofs=sha(proofs),short=direct_wins,safety=coverage)
    save(out/ARCHIVE.name,result)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","played","trial","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    review(*(getattr(args,k).resolve() for k in keys))
