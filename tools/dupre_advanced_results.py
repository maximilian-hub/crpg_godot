"""Build the local match report from independently graded AI games only."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path

from check_dupre_native import compare
from dupre_advanced_arena import ROOT
from dupre_supplement import digest,read,require,sha

DATA = ROOT/"matches.js"
PREFIX = "window.dupreMatches = "
SUFFIX = ";\n"
PANELS = ("regular","games","mirrors","quiet")
KINGS = {"classic","cannon","arakne","wraith","slime","minotaur","quarterly_initiative","necromancer"}


def mode(r):
    if r["player"]=="regular":
        if r["fallback"]: return "fallback"
        if r["status"]=="book_fast_path": return "book"
        return "regular"
    if r["actual"]=="emergency": return "emergency"
    if r["ordinary"]:
        d = r["depth"]
        require(type(d) is int and 1<=d<=9,"Missing completed depth")
        return d
    if r["stop"]=="book": return "book"
    if r["proof"]=="tablebase": return "solved"
    if r["proof"]=="longest_defense": return "defense"
    require(r["proof"] in ("won","retained_win","strategy_win","reply_win"),"Unknown decision type")
    return "win"


def describe(series,tag,game,reset):
    # The trial tags have a fixed format. Never infer who won from a label.
    start = "reset" if reset else "preset"
    group = series
    if series=="regular":
        a,t,color = tag.split(".")
        b = a
        require(t in ("start","quiet"),"Unknown start")
        if t=="quiet":
            require(not reset,"Duplicated developed board")
            group,start = "regularQuiet","developed"
    elif series=="games":
        pace,a,b,color = tag.split("-")
        compare(game["pace"],pace)
    elif series=="mirrors":
        _,seed,color = tag.split("-")
        compare(str(game["seed"]),seed)
        a = b = "classic"
    elif series=="quiet":
        require(not reset,"Duplicated developed board")
        _,a,color = tag.split("-")
        b,start = a,"developed"
    else:
        raise ValueError("Unexpected series")
    require({a,b}<=KINGS and color in ("white","black"),"Unknown roster entry")
    compare("advanced",game["players"][color])
    opponent = "regular" if series=="regular" else "openings"
    compare(["advanced",opponent],sorted(game["players"].values()))
    require(game["pace"] in ("balanced","maximum"),"Unknown pace")
    compare(game["result"],game["players"].get(game["winner"],game["winner"]))
    require(game["result"] in ("advanced",opponent,"unfinished","draw"),"Unknown result")
    if game["result"]=="unfinished": compare(120,game["length"])
    return dict(id=tag,series=group,start=start,white=a,black=b,side=color,pace=game["pace"],
                outcome=game["result"],seed=game.get("seed") if series=="mirrors" else None)


def compact(series,tag,game,rows,reset):
    meta = describe(series,tag,game,reset)
    compare(game["length"],len(rows))
    if "moves" in game:
        field = "move" if series=="regular" and not reset else "action"
        compare(game["moves"],[t[field] for t in rows])
    turns = []
    for t in rows:
        require(type(t["us"]) is int and t["us"]>=0,"Invalid time")
        compare([tag,game["players"][t["side"]],game["pace"]],[t["case"],t["player"],t["pace"]])
        # Save actual actor even when the turn was retained. The fifth
        # column distinguishes a clock stop from a late submission.
        turns.append([int(t["player"]=="advanced"),t["move"],t["us"],mode(t),int(t.get("stop")=="clock")])
    return dict(meta,turns=turns)


def generate(root,*,historical=False):
    evidence = {}
    games = []
    for fresh in (False,True):
        if historical and fresh: continue
        for series in PANELS:
            if fresh and series=="quiet": continue
            name = ("reset-" if fresh else "")+series+"-checked.json"
            folder = (root/"fresh" if fresh else root)/("grade-"+series)
            report = folder/(series+"-checked.json")
            compare(digest(ROOT/name),digest(report))
            grade = read(report)
            compare(series,grade["series"])
            rows = read(folder/"rows.json")
            compare(grade["verified"],sha(rows))
            records = grade["results"]["games"]
            grouped = defaultdict(dict)
            for key,r in rows.items():
                case = r["case"]
                require(case in records and key.startswith(case+"/"),"Unknown game")
                i = int(key.rsplit(".",1)[1])
                require(i not in grouped[case],"Duplicate action index")
                grouped[case][i] = r
            compare(set(records),set(grouped))
            for tag,g in records.items():
                by_action = grouped[tag]
                compare(set(range(g["length"])),set(by_action))
                games.append(compact(series,tag,g,[by_action[i] for i in range(g["length"])],fresh))
            evidence[name] = digest(report)
            print(name,len(records),"games",len(rows),"turns",flush=True)
    data = dict(release=read(ROOT/"release.json")["release"],evidence=evidence,games=games)
    check(data,historical)
    return data


def check(data,historical=False):
    compare(read(ROOT/"release.json")["release"],data["release"])
    expected = {}
    for fresh in (False,True):
        if fresh and historical: continue
        for s in PANELS:
            if fresh and s=="quiet": continue
            name = ("reset-" if fresh else "")+s+"-checked.json"
            compare(data["evidence"][name],digest(ROOT/name))
            for tag,g in read(ROOT/name)["results"]["games"].items():
                m = describe(s,tag,g,fresh)
                expected[m["start"],tag] = (m,g["length"])
    counts = Counter()
    for game in data["games"]:
        t = game["turns"]
        item = {k:v for k,v in game.items() if k!="turns"}
        compare(expected.pop((game["start"],game["id"])),(item,len(t)))
        counts[game["start"],game["series"]] += 1
        for actor,move,usec,kind,clock in t:
            require(actor in (0,1) and clock in (0,1) and type(usec) is int and usec>=0 and
                    isinstance(move,str) and 1<=len(move)<=80,"Invalid action")
            require((type(kind) is int and 1<=kind<=9) or kind in
                    ("solved","book","win","defense","fallback","regular","emergency"),"Unknown category")
    compare({},expected)
    groups = {("developed","regularQuiet"):16,("developed","quiet"):16}
    for start in (["preset"] if historical else ["preset","reset"]):
        for key,n in (("regular",16),("games",32),("mirrors",16)):
            groups[start,key] = n
    compare(sorted(groups.items()),sorted(counts.items()))
    return len(data["games"]),sum(len(g["turns"]) for g in data["games"])


def encode(data):
    text = json.dumps(data,ensure_ascii=True,separators=(",",":")).replace("<","\\u003c")
    return PREFIX+text+SUFFIX


def decode(path):
    text = path.read_text()
    require(text.startswith(PREFIX) and text.endswith(SUFFIX),"Unexpected script wrapper")
    item = json.loads(text[len(PREFIX):-len(SUFFIX)])
    require(text==encode(item),"Unexpected script contents")
    return item


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-run",type=Path,help="Verify row digests and regenerate from the measured run")
    cli.add_argument("--data",type=Path,default=DATA)
    cli.add_argument("--historical",action="store_true",help="Check the initial trial before the repeat")
    args = cli.parse_args()
    if args.from_run:
        data = generate(args.from_run,historical=args.historical)
        if not args.data.exists(): args.data.write_text(encode(data))
        compare(data,decode(args.data))
    n,m = check(decode(args.data),args.historical)
    print(n,"games",m,"actions",digest(args.data))


if __name__=="__main__":
    run()
