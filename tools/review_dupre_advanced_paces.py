"""Renew opposition to every different Advanced decision across pace and display comparisons."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_advanced_scene import actual_moves
from check_dupre_native import compare
from dupre_advanced import ROOT
import dupre_advanced_display as display
from dupre_grants import name
from dupre_match_safety import risks
from dupre_supplement import digest,read,require,save,sha
from review_dupre_alternatives import challenge,original,review

PLAN = ROOT/"waits.json"
ARCHIVE = ROOT/"waits-checked.json"
ARMS = ("balanced","maximum")
RISK = ("safe","winner","material","hp","retained")


def add_board(boards,p):
    key = sha(p)
    compare(p,boards.setdefault(key,p))
    return key


def controls(folder,key,n,boards):
    source = folder/("grade-"+key)
    path = source/(key+"-checked.json")
    data = read(path)
    cells = read(source/"positions.json")
    compare([key,sha(data["rows"]),sha(cells)],[data["series"],data["verified"],data["positions"]])
    for code,p in cells.items(): compare(code,add_board(boards,p))
    groups = defaultdict(lambda:{k:[] for k in ARMS})
    for tag,t in data["rows"].items():
        if t["player"]!="advanced": continue
        compare([True,False,0,False],[t["timely"],t["book"],t["visits"],t["missed"]])
        require(t["board"] in cells,"Missing submitted board")
        groups[t["case"]][t["pace"]].append(t)
    compare(n,len(groups))
    return groups,digest(path),data


def visible(godot,folder,work,control,source,boards):
    path = folder/"grade-display"/display.ARCHIVE.name
    data = read(path)
    compare(source,data["reference"])
    refs = display.aliases(control["rows"])
    compare(display.summarize(data["rows"],refs),data["summary"])
    extras,found = {},{}
    for label,positions,options in display.schedule(read(display.PLAN)):
        scene = display.game(folder/"play-display"/label,True)
        seal = data["groups"][label]["seal"]
        compare([sha(scene),sha(positions),sha(options)],[seal[k]for k in ("results","positions","options")])
        for r in scene["results"]:
            key = label+"/"+r["id"]+"/0"
            obs = data["rows"][key]
            compare([obs["us"],obs["depth"]],[r["commit_us"],r["info"]["depth"]])
            compare(positions[r["id"]],r["position"])
            if obs["action"]!=refs[key]["action"]:
                extras[key] = dict(r,source=r["position"])
            else:
                compare(refs[key]["board"],sha(r["settled"]))
                found[key] = dict(refs[key],**obs)
    if extras:
        actual_moves(godot,work/"extra",list(extras.values()))
        facts,_ = risks(godot,work,{k:(r["position"],r,0) for k,r in extras.items()})
        for k,r in extras.items():
            obs = data["rows"][k]
            compare([obs["action"],obs["safe"]],[sha(r["played"]),facts[k]["safe"]])
            found[k] = {**obs,**facts[k],"board":add_board(boards,r["settled"]),"move":name(r["selected"])}
    compare(set(refs),set(found))
    groups = defaultdict(lambda:{k:[] for k in ARMS})
    changes = {}
    for k,ref in refs.items():
        row = found[k]
        groups[row["case"]][row["pace"]].append(row)
        if k in extras: changes[k] = ref,row
    return groups,changes,digest(path)


def detail(row):
    return dict(move=row["move"],board=row["board"],risks={k:row[k] for k in RISK})


def compare_arms(tests,case,left,right,source):
    compare([case,left["side"]],[right["case"],right["side"]])
    key = sha([case,left["action"],right["action"]])
    item = dict(actor=left["side"],key=case,players={review.CONTROL:detail(left),"maximum":detail(right)})
    prior = tests.setdefault(key,dict(item,samples=[]))
    compare(item,{k:prior[k] for k in item})
    if source not in prior["samples"]: prior["samples"].append(source)
    return key


def describe(tests,groups,source):
    result = {}
    for case,arms in groups.items():
        left,right = [arms[k] for k in ARMS]
        compare([3,3],[len(left),len(right)])
        def brief(rows):
            return dict(us=sum(r["us"] for r in rows),median=median(r["us"] for r in rows),
                        depths=[r["depth"] for r in rows],status=[r["status"] for r in rows],
                        moves=[r["move"] for r in rows])
        changed = set()
        for a in left:
            for b in right:
                if a["action"]==b["action"]:
                    compare(detail(a),detail(b))
                else: changed.add(compare_arms(tests,case,a,b,source))
        result[case] = dict(balanced=brief(left),maximum=brief(right),pairs=sorted(changed))
    return result


def run(godot,book,folder,out):
    out.mkdir(exist_ok=True)
    positions,signatures,samples,tests = {},{},{},{}
    for k,n in (("clock",61),("middles",48)):
        groups,signatures[k],data = controls(folder,k,n,positions)
        samples[k] = describe(tests,groups,k)
    with TemporaryDirectory(dir=out) as tmp:
        visible_rows,changes,signatures["display"] = visible(godot,folder,Path(tmp),data,signatures["middles"],positions)
    samples["display"] = describe(tests,visible_rows,"display")
    shifts = {k:compare_arms(tests,a["case"],a,b,"window")for k,(a,b) in changes.items()}
    engine,_,version = players(book)
    report = challenge(godot,engine,out,tests,positions,original,"maximum") if tests else {}
    record = dict(inputs=signatures,protocol=digest(PLAN),method=digest(Path(__file__)),
                  referee=version["source"],samples=samples,pairs=tests,rendered=shifts,report=report)
    save(out/ARCHIVE.name,record)
    print(report.get("summary",{}))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name_ in ("godot","book","source","out"): cli.add_argument("--"+name_,type=Path,required=True)
    args = cli.parse_args()
    run(args.godot.resolve(),args.book.resolve(),args.source.resolve(),args.out.resolve())
