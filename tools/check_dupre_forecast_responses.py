"""Can Black break the two forecasts in the developed Necromancer game?"""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_packets as build
import check_dupre_executable as trial
import check_dupre_forcing_raise as earlier
from check_dupre_native import compare
import check_dupre_raise as survey
from dupre_advanced_arena import ROOT as ADV,batch
import dupre_branch_proof as proof
from dupre_forcing import ROOT,clean
from dupre_grants import name
from dupre_proofs import goal,question,resource
from dupre_supplement import digest,invoke,read,require,sha
from run_dupre_wraith_targets import integers
import time_dupre_executable as timing
from time_dupre_advanced_regular import stamp

GAME = "necromancer.quiet.white"
PLAN = ROOT/"spoiler.json"
TRACE = ROOT/"replies.gd"


def sources(root):
    grade = ADV/"regular-checked.json"
    study = ROOT/"guided-regular.json"
    attacks = ROOT/"regular-checked.json"
    labels = dict(play=digest(grade),forecast=digest(study),attacks=digest(attacks))
    results = read(grade)
    log = read(root/"play-regular/complete.json")
    check = read(study)
    past = read(attacks)
    compare([sha(log),check["study"],past["source"]],[results["inputs"],labels["play"],labels["play"]])
    play = root/"play-regular"
    mark,(record,) = batch(play,GAME,read(play/GAME/"in.json"))
    compare(log["marks"][GAME],mark)
    rows = {i:t for i,t in enumerate(record["turns"],1)}
    compare([51,"white",results["results"]["games"][GAME]["signal"]],
            [len(rows),rows[51]["played"]["winner"],sha([v["played"] for v in rows.values()])])
    for n,expected in ((45,"a5c7"),(49,"b6c7")):
        move = rows[n]
        k = GAME+"/"+move["id"]
        info = check["events"][k]
        compare([expected,"advanced","white","forecast",52-n,sha(clean(move["public"]))],
                [info[s] for s in ("first","player","side","group","depth","board")])
        entry = check["results"][info["case"]]
        require(all("proof" not in entry[j] for j in ("first","guided","wide")),"Forecast already proved")
    compare([[],clean(rows[46]["public"]),"a7c7"],[rows[45]["played"]["choices"],clean(rows[45]["settled"]),
            name(rows[45]["forecast"]["line"][1])])
    alt = past["proofs"][sha(clean(rows[49]["public"]))]
    compare(["a6a7",3,0],[alt[k] for k in ("first","latest","prompts")])
    return labels,rows,alt


def placements(godot,out,rows):
    tests = [dict(id=str(i),position=clean(rows[i]["public"]),move=rows[i]["selected"]) for i in (46,49)]
    compare(["a7c7","b6c7"],[name(x["move"]) for x in tests])
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        script = folder/"observation.gd"
        script.write_text(earlier.program())
        trees = survey.expand(godot,folder,tests,str(script))
        live = survey.model(godot,folder,tests,trees,str(script))
    for node in survey.pending(trees).values():
        compare(node["rescue"]["best"],node["live"])
    jobs,paths = {},{}
    for tag,tree in trees.items():
        t = rows[int(tag)]
        actual = t["played"]["choices"]
        compare(2,len(actual))
        a,b = ("white","black") if tag=="46" else ("black","white")
        root = tree["state"]["choice"]
        compare([a,"raise_dead",5 if tag=="46" else 2],
                [root["owner"],root["kind"],len(survey.options(tree))])
        first = survey.notation(tree["live"])
        for i,ch in enumerate(tree["children"]):
            choice = ch["state"]["choice"]
            compare([b,"raise_dead"],[choice["owner"],choice["kind"]])
            options = [survey.notation(o) for o in survey.options(ch)]
            if tag=="49": compare(1,len(options))
            target = "b6" if "b6" in options else "c8"
            require(target in options,"Missing defensive placement")
            for j,node in enumerate(ch["children"]):
                sequence = survey.responses(tree,(i,j))
                match = sequence==actual
                if match: compare(clean(t["settled"]),clean(node["position"]))
                selected = match or tag=="49" or options[j]==target
                key = tag+" "+survey.trace(tree,(i,j))
                position = clean(node["position"])
                paths[key] = dict(actions=sequence,actual=match,live=[first,survey.notation(ch["live"])],
                                  board=sha(position),tested=selected)
                if selected:
                    q = goal(position,"white",True,51-int(tag),limit=2_000_000)
                    paths[key]["test"] = sha(q)
                    compare(q,jobs.setdefault(sha(q),q))
        compare(1,sum(p["actual"] for k,p in paths.items() if k.startswith(tag+" ")))
    return live,paths,jobs


def verify(godot,root,out,branches):
    labels,rows,alt = sources(root)
    version = proof.setup(godot,branches)
    compare(version,{k:read(ROOT/"branch-controls.json")[k] for k in version})
    out.mkdir(exist_ok=True)
    live,paths,jobs = placements(godot,out,rows)
    metadata = dict(labels,version=version,plan=digest(PLAN),driver=digest(Path(__file__)),
                    observer=sha(earlier.program()),helper=digest(Path(survey.__file__)),controls=digest(ROOT/"branch-controls.json"),
                    source=digest(survey.CHOICES),tests=sha(jobs))
    checked = {}
    for k,q in jobs.items():
        stored = out/(k+".json")
        claim = sha([metadata,k,q])
        if not stored.exists():
            query = {k:q}
            answer = proof.proposal(branches,query)
            print("Verifying",k[:7],proof.costs(answer[k]),flush=True)
            receipt = proof.verify(godot,out,query,answer)[k]
            stamp(stored,dict(input=claim,proof=receipt,cost=proof.costs(answer[k])),True)
        record = read(stored)
        compare(claim,record["input"])
        checked[k] = record
    for k,p in paths.items():
        if p["tested"]:
            result = checked[p["test"]]["proof"]["result"]
            p["status"] = result
            compare("won" if p["actual"] else "survives",result)
            print(k,result,flush=True)
    summary = dict(legal=len(paths),tested=sum(v["tested"] for v in paths.values()),distinct=len(checked),
                   **{f:sum(r["proof"][f] for r in checked.values()) for f in ("actions","prompts","leaves","references")})
    stamp(out/"spoiler-checked.json",dict(metadata,live=live,paths=paths,decisions=checked,
                                        alternative=alt,summary=summary),True)
    print(summary,flush=True)


def play(godot,root,out,packets,smoke):
    labels,rows,alt = sources(root)
    study = ROOT/"spoiler-checked.json"
    compare(digest(study),digest(out/study.name))
    compare(alt,read(study)["alternative"])
    b = clean(rows[49]["public"])
    row, = trial.run(packets,"extend",[dict(position=b)])
    p = row["extension_win"]
    compare(alt["tokens"],sha(p["tokens"]))
    q = question("all",goal(b,"white",True,p["depth"]),p["tokens"])
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        game, = integers(invoke(godot,folder,"grade",[q],script=resource(TRACE)))
        require(not game["error"],game["error"])
        compare(list(range(40)),sorted(map(int,game["defenses"])))
        series = {k:dict(position=b,line=v,stats=dict(proof=alt["tokens"],placed=0,promoted=0,depth=3))
                  for k,v in game["defenses"].items()}
        version = build.stage(godot,packets,folder/"trial")
        driver = folder/"play.gd"
        driver.write_text(timing.SCRIPT.read_text().replace("<trial>",str(folder/"trial")))
        header = dict(version,sources=labels,reference=digest(study),trace=digest(TRACE),defenses=sha(series),
                      controller=digest(timing.SCRIPT),runner=digest(Path(timing.__file__)),study=digest(Path(__file__)))
        data = timing.clocks(godot,out,folder,driver,series,header,smoke)
    original = Counter(name(r["ordinary"]["first"]) for r in data["results"].values() if r["extended"])
    print(data["summary"],original,flush=True)
    if not smoke: stamp(out/"spoiler-play.json",dict(header,first=dict(original),**data),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--play",action="store_true")
    cli.add_argument("--smoke",action="store_true")
    args = cli.parse_args()
    out = args.root/"spoiler"
    if args.play or args.smoke: play(args.godot,args.root,out,args.root/"packets",args.smoke)
    else: verify(args.godot,args.root,out,args.root/"branches")
