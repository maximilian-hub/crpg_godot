"""Continue the Cannon defense with independent ceilings on the two real controllers."""
import difflib
from pathlib import Path
from tempfile import TemporaryDirectory

import check_dupre_extended_clock as clock
from build_dupre_horizon import layout, replace
from check_dupre_book_play import note, question
from check_dupre_native import compare
from check_dupre_pairs import balance, comparable, repetition, timing
from dupre_book_play import args_of, arguments, tasks
from dupre_pace import TARGETS
from dupre_pair_trial import MODULE, confirm, stage
from dupre_raise_observer import monitor, reactions
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_worker import run
from run_dupre_wraith_display import state
from run_dupre_wraith_targets import integers
from time_dupre_extended_depth import CAPS, MODES, ROOT
from time_dupre_last_defenses import ARCHIVE as PRIOR, CANNON, cases

PLAN = ROOT/"cannon-games.json"
ARCHIVE = ROOT/"cannon-games-checked.json"
LENGTH = 24


def pairs():
    return ((7,7),(7,20),(20,20),(20,7))


def job(p,white,black):
    name = "white%d-black%d"%(white,black)
    t, = tasks({name:p},dict(depth=20))
    compare([7000,-1],[t["ms"],t["work"]])
    return dict(t,white=False,black=False,length=LENGTH,context=dict(seed=23017))


def edit(code,white,black):
    require((white,black) in pairs(),"Unsupported assignment")
    revised = replace(code,"const MAX_DEPTH := 7","var search_depth: int")
    revised = replace(revised,"\tside = cpu.controlled_color",
        '\tside = cpu.controlled_color\n\tsearch_depth = %d if side=="white" else %d'%(white,black))
    compare(2,revised.count("MAX_DEPTH"))
    revised = revised.replace("MAX_DEPTH","search_depth")
    return "".join(difflib.unified_diff(code.splitlines(True),revised.splitlines(True),
                    fromfile="a/ticket.gd",tofile="b/ticket.gd"))


def setup(book,direct,source,trial,out,pre=None):
    original = cases(source)
    prior = read(PRIOR)
    compare(prior["sample"],sha(original))
    compare(prior["header"]["trial"],layout(trial,book))
    p = original[CANNON]["position"]
    compare(["black",10],[p["current_turn"],original[CANNON]["question"]["depth"]])
    body = (source/"runtime/balanced/ordered/ticket.gd").read_text()
    if pre: out.mkdir()
    records,children = {},{}
    for white,black in pairs():
        q = job(p,white,black)
        tag = q["id"]
        path = out/tag
        patch = out/(tag+".patch")
        code = edit(body,white,black)
        if pre:
            patch.write_text(code)
            stage(*pre,book,trial,path,[patch])
        compare(patch.read_text(),code)
        mark = confirm(source,path,direct,trial,[patch])
        drivers = {}
        for pace in MODES:
            text = monitor(path,pace,bool(pre))
            driver = path/(pace+".gd")
            if pre: driver.write_text(text)
            compare(text,driver.read_text())
            drivers[pace] = sha(text.replace(str(path),"<runtime>"))
        records[tag] = dict(patch=sha(code),build=sha(mark),job=sha(q),drivers=drivers)
        children[white,black] = q
    info = dict(prior=digest(PRIOR),method=digest(Path(__file__)),plan=digest(PLAN),
                shared=digest(MODULE),grade=digest(Path(clock.__file__)),records=records)
    if pre: save(out/"series.json",info)
    compare(info,read(out/"series.json"))
    return info,children


def order():
    for i,m in enumerate(MODES):
        for w,b in pairs()[::1 if i==0 else -1]: yield w,b,m


def episode(out,q,mode,w,b,godot=None):
    root = out/q["id"]
    folder = root/mode
    dest = folder/"game"
    if godot and not dest.exists():
        print("Playing",q["id"],mode,flush=True)
        rows,rss = run(godot,folder,folder,"game",str(root/(mode+".gd")),[q])
        save(dest/"checked.json",dict(request=sha(q),answers=sha(rows),rss=rss))
    compare([q],read(dest/"in.json"))
    data = read(dest/"out.json")
    stamp = read(dest/"checked.json")
    compare([stamp["request"],stamp["answers"]],[sha(q),sha(data)])
    result, = integers(data)
    compare(q["id"],result["id"])
    turns = result["turns"]
    require(0<len(turns)<=LENGTH and stamp["rss"]>0,"Empty game")
    p = q["position"]
    people = {}
    for i,t in enumerate(turns):
        require(not p["battle"]["over"],"Continued after victory")
        compare(state(p),state(t["public"]))
        side = p["current_turn"]
        details = t["details"]
        cap = w if side=="white" else b
        compare([q["id"]+"."+str(i),cap,False,mode,TARGETS[mode],side],
            [t["id"],details["depth_cap"],details["book_enabled"],details["pace"],details["target"],
             t["played"]["color"]])
        if side in people:
            earlier = people[side]
            compare([t["random_before"],t["before"]],[earlier["random_after"],earlier["after"]])
        people[side] = t
        p = t["settled"]
    require(len(turns)==LENGTH or p["battle"]["over"],"Truncated game")
    return stamp,turns


def play(godot,base,package,book,direct,source,trial,out):
    params = book,direct,source,trial,out
    info,children = setup(*params,None if out.exists() else (godot,base,package))
    stamps = []
    for w,b,m in order():
        q = children[w,b]
        r,turns = episode(out,q,m,w,b,godot)
        stamps.append(r)
        print(q["id"],m,len(turns),turns[-1]["settled"]["battle"]["result"],
              note(turns[0])["move"],max(t["commit_us"] for t in turns),flush=True)
    compare((info,children),setup(*params))
    result = dict(inputs=sha(info),stamps=stamps)
    if not (out/"complete.json").exists(): save(out/"complete.json",result)
    compare(result,read(out/"complete.json"))


def inspect_game(starter,turns,mode):
    items,rows,queries = {},{},dict(seven={},twenty={})
    p = starter
    target = TARGETS[mode]
    for t in turns:
        cap = t["details"]["depth_cap"]
        arm, = [k for k,n in CAPS.items() if n==cap]
        q = question(t,target,depth=cap) if t["reason"]!="deadline" else None
        key = q["id"] if q else ""
        if q: compare(q,queries[arm].setdefault(key,q))
        f = t["forecast"]
        extra = reactions(t)
        compare(len(t["answers_us"]),len(t["played"]["choices"]))
        require(t["answers_us"]==sorted(t["answers_us"]) and all(n>=t["commit_us"] for n in t["answers_us"]),
                "Unordered prompt")
        winner = t["settled"]["battle"]["result"]
        items[t["id"]] = p,t,target
        rows[t["id"]] = dict(note(t),player=arm,key=sha(t["public"]),side=p["current_turn"],query=key,
                  difference=sum(x["actual"]!=x["expected"] for x in extra),board=sha(t["settled"]),
                  action=sha(t["played"]),value=f.get("value"),verification=f.get("verification"),
                  work=f.get("resolutions",0),winner=winner)
        p = t["settled"]
    return items,rows,queries


def grade(godot,book,direct,source,trial,played,out):
    info,children = setup(book,direct,source,trial,played)
    out.mkdir(exist_ok=True)
    stamps,records = [],{}
    for w,b,m in order():
        q = children[w,b]
        label = m+"."+q["id"]
        stamp,turns = episode(played,q,m,w,b)
        stamps.append(stamp)
        header = sha([info,label,stamp])
        file = out/(label+".json")
        if file.exists():
            prior = read(file)
            compare(header,prior["header"])
            records[label] = prior
            continue
        items,rows,queries = inspect_game(q["position"],turns,m)
        with TemporaryDirectory(dir=out) as tmp:
            evidence = clock.verify(godot,book,trial,Path(tmp),rows,items,queries,shared_worker=True)
        positions = [q["position"]]+[t["settled"] for t in turns]
        final = positions[-1]["battle"]
        at = positions[min(10,len(turns))]["battle"]
        group = list(rows.values())
        game = dict(header=header,white=w,black=b,pace=m,defense=group[0]["move"],steps=group,
                  king=balance(positions[-1]),length=len(group),winner=final["result"] or "unfinished",
                  at99=at["result"] or "unfinished",resists=at["result"]!="white",
                  repeat=repetition([comparable(p) for p in positions]),timing=timing(group),
                  danger=[i+90 for i,r in enumerate(group) if not r["risks"]["safe"]],evidence=evidence)
        print(label,len(group),game["defense"],game["at99"],game["winner"],flush=True)
        records[label] = game
        save(file,game)
    compare(read(played/"complete.json"),dict(inputs=sha(info),stamps=stamps))
    save(out/ARCHIVE.name,dict(series=info,games=records))


if __name__=="__main__":
    cli = arguments(__doc__)
    for k in ("source","trial"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--grade",type=Path)
    args = cli.parse_args()
    godot,base,package,book,direct,out = args_of(args)
    source,trial = args.source.resolve(),args.trial.resolve()
    if args.grade: grade(godot,book,direct,source,trial,args.grade.resolve(),out)
    else: play(godot,base,package,book,direct,source,trial,out)
