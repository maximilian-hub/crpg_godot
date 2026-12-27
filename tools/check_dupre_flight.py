"""Check a potential Slime king escape in native forecasts, real prompts and play."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_horizon import replace
from check_dupre_extended_depth import validate
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as GAMES
from check_dupre_raise import CHOICES,expand,flip,model,node_at,options,pending,pick,trace,walk
from check_dupre_split_escape import FOCUS
from dupre_book_play import args_of,arguments
from dupre_combined import prove
from dupre_engine_cases import resource
import dupre_flight as flight
from dupre_grants import advance,name,primary,replay
from dupre_lab_play import replay as certificates
from dupre_native_controls import position,unit
from dupre_native_depth import run_search
from dupre_pair_trial import MODULE,confirm,stage
from dupre_repertoire import query
from dupre_settlement_controls import shot
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import restore
from run_dupre_native_settlement import native

ARCHIVE = flight.ROOT/"responses.json"


def reflected(task):
    """Flip colors and ranks. The probe contains no cargo or timed entities."""
    t = deepcopy(task)
    customs = [u["custom"] for u in t["position"]["pieces"]]
    for u in t["position"]["pieces"]:
        require(not u["custom"].get("engulfed_piece"),"Cannot reflect cargo")
        u["custom"] = {}
    t = flip(t)
    for p,c in zip(t["position"]["pieces"],customs): p["custom"] = c
    t["position"]["pieces"].sort(key=lambda p:p["coordinate"])
    t["id"] += ".reversed"
    return t


def move(p,label,origin,target):
    actor, = [u for u in p["pieces"] if u["coordinate"]==list(origin)]
    compare(p["current_turn"],actor["color"])
    m = {"from":list(origin),"target":list(target),"path":[list(target)],"kind":0,
         "piece_type":actor["type"],"piece_id":actor["id"],"color":actor["color"]}
    return dict(id=label,position=p,move=m)


def positions(godot,source,temp):
    job, = read(source/FOCUS/"in.json")
    stamp,turns = restore(source,FOCUS,job)
    compare(read(GAMES)["series"]["games"][FOCUS],stamp)
    p = turns[101]["public"]
    piece, = [v for v in p["pieces"] if v["coordinate"]==[2,0]]
    compare(["slime_king",2],[piece["type"],piece["current_hp"]])
    # Resolve the alternative never played. No position edits to induce
    # the prompt or help the engine choose a primary action.
    probe = move(p,"origin",(2,0),(3,0))
    m = {k:v for k,v in probe["move"].items() if k not in ("piece_type","color")}
    (temp/"branch").mkdir()
    row, = advance(godot,temp/"branch",[dict(id="step",position=p,moves=[m],cost=50)])
    escape = move(row["position"],"escape",(2,1),(3,0))
    actual = move(turns[102]["public"],"lost",(2,1),(1,1))
    return probe,[escape,actual]


def delayed(task):
    t = deepcopy(task)
    t["id"] = "delayed." + t["id"]
    p = t["position"]
    compare([],p["autonomous_entities"])
    p["autonomous_entities"] = [shot(p["current_turn"],p["global_turn_number"]+3,[4,6],"mortar-test")]
    return t


def controls():
    def base(key,attacker,*,origin=(2,1),target=(3,0),hp=2,stun=0,allies=(),enemies=()):
        victim = unit("slime_king","black",*target,has_moved=True,current_hp=hp,max_hp=5,
                      stunned=stun>0,stun_timer=stun,custom=dict(engulfed_piece={},engulf_turns_remaining=0))
        player = unit(attacker,"white",*origin,has_moved=True)
        pieces = [victim,player,*allies,*enemies]
        if not attacker.endswith("_king"): pieces.append(unit("classic_king","white",0,7))
        p = position("white",sorted(pieces,key=lambda v:v["coordinate"]))
        return move(p,key,origin,target)
    def b(r,c): return unit("slime_pawn","black",r,c,has_moved=True)
    def w(kind,r,c,**kw): return unit(kind,"white",r,c,has_moved=True,**kw)
    # A long rook ray can be shielded. A short one projects past the
    # king's original square when the king moves. Keep this difference.
    return [
        base("shield","rook",origin=(7,3),target=(3,3)),
        base("adjacent","rook",origin=(3,4),target=(3,3)),
        base("no_ray","knight",origin=(1,4),target=(3,3)),
        base("corner","queen",origin=(2,1),target=(1,0)),
        base("pawn","pawn",origin=(4,1),target=(3,0)),
        base("winning_capture","classic_king",origin=(4,1),target=(3,0)),
        base("two_hp","classic_king",hp=3,allies=[b(2,0),b(3,1)]),
        base("stunned","rook",origin=(4,0),stun=3,allies=[b(2,0),b(3,1)]),
        base("granted","bishop",allies=[b(2,0),b(3,1)],enemies=[w("bishop",4,5,granted_movement_types=["rook"])]),
        base("crossed","bishop",allies=[b(2,0),b(3,1)],enemies=[w("rook",5,0)]),
        base("terminal","rook",origin=(6,4),target=(6,3)),
        base("single","rook",origin=(1,0),target=(0,0),allies=[b(0,1)])]


def source(controller):
    text = replace(CHOICES.read_text(),"var player := ChessCpuPlayer.new()","var player := Guard.new()")
    text = replace(text,"res://tools/dupre_engine/raise/placement.gd",resource(flight.POLICY))
    text = replace(text,"var p := Survey.choices(s,ch)","var p := Survey.survey(s,ch)")
    compare(2,text.count('&"raise_dead"'))
    text = text.replace('&"raise_dead"','&"split"')
    return text+'\nconst Guard := preload("'+str(controller/"guard.gd")+'")\n'


def native_policy(exe,trees,wanted):
    nodes = pending(trees)
    tasks = [dict(id=str(i),state={k:v for k,v in n["state"].items() if k!="legal"})
             for i,n in enumerate(nodes.values())]
    rows = []
    for i in range(0,len(tasks),24): rows.extend(native(exe,"judgment",tasks[i:i+24]))
    compare(len(nodes),len(rows))
    for ((case,path),n),r in zip(nodes.items(),rows):
        compare(n[wanted],r["policy"],case+" "+str(path))
    return dict(requests=sha(tasks),answers=sha(rows),count=len(rows))


def exercise(godot,folder,controller,examples,engines):
    script = folder/"test.gd"
    script.write_text(source(controller))
    trees = expand(godot,folder,examples,str(script))
    compare({t["id"] for t in examples},set(trees))
    active = model(godot,folder,examples,trees,str(script))
    selected = {}
    changes = Counter()
    for (tag,path),n in pending(trees).items():
        compare(n["ordinary"],n["rescue"]["ordinary"])
        compare(n["live"],n["rescue"]["best"])
        require(n["live"] in options(n),"Unsafe proposal")
        if n["live"]!=n["ordinary"]: changes[tag] += 1
    for k,t in trees.items():
        selected[k] = {label:trace(t,pick(t,label)) for label in ("ordinary","live")}
    controls = [native_policy(e/"checks",trees,"ordinary" if i==0 else "live") for i,e in enumerate(engines)]
    compare(controls[1],controls[2])
    for suffix,required in (("","a6"),(".reversed","a3")):
        pair = selected["escape"+suffix]
        require(required not in pair["ordinary"].split() and required in pair["live"].split(),"Unrepaired escape")
        for k in ("two_hp","stunned","winning_capture","shield","single"):
            compare(0,changes[k+suffix])
        compare(0,changes["delayed.escape"+suffix])
    leaves = sum(1 for t in trees.values() for _,v in walk(t) if "position" in v)
    return dict(tasks=sha(examples),transcripts=sha(trees),checks=controls,observations=active,changes=changes,
                selected=selected,settled=leaves,placements=sum(len(options(n)) for n in pending(trees).values())),trees


def cases(probe,contact):
    return {x["id"]:x for t in [probe,*contact] for x in (t,reflected(t))}


def challenge(godot,folder,boards,trees,engine,label):
    folder.mkdir()
    tests = {k+suffix:query(t["position"],7,bool(suffix))
             for k,t in boards.items() for suffix in ("",".exact")}
    responses = run_search(engine/"checks",list(tests.values()))
    compare(len(tests),len(responses))
    reports,proofs,lines,rows = {},{},{},{}
    direct = []
    changed = label=="live"
    for (k,q),r in zip(tests.items(),responses):
        p = q["position"]
        label_id = k.removesuffix(".exact")
        case = boards[label_id]
        v = validate(p,r,7)
        rows[k] = p,r
        if r["verification"]=="reply_win": proofs[k] = p,r
        for it in r["iterations"]:
            key = sha([p,it["line"],it["score"]])
            lines[key] = p,it,False
        chosen = r["line"][0]
        if k.startswith("origin"):
            compare([7,7],[r["depth"],len(r["tables"][-1])])
            if changed:
                compare(primary(case["move"]),primary(chosen))
                require(abs(r["value"])<900000,"Escape still misses deadline")
            else:
                compare(-999994,int(r["value"]))
                require(primary(chosen)!=primary(case["move"]),"Baseline did not reproduce")
        else:
            compare(primary(case["move"]),primary(chosen))
            direct.append(dict(id=k,position=p,moves=[chosen],cost=50))
            if k.startswith("lost") or not changed: compare(999995,int(r["value"]))
            else: require(abs(r["value"])<900000,"New opposing search found a finish")
        if q.get("exact"):
            scores = {}
            for item in r["tables"][-1]:
                compare("exact",item["bound"])
                move_id = name(item["action"])
                require(move_id not in scores,"Ambiguous root")
                scores[move_id] = int(item["value"])
            v["scores"] = scores
            previous = reports[label_id]
            compare([previous["move"],previous["value"]],[v["move"],v["value"]])
        reports[k] = v
    trees_proven = prove(godot,folder/"trees",rows)
    claims = certificates(godot,folder,proofs,{})
    replayed = (flight.replay if changed else replay)(godot,folder,lines)
    (folder/"responses").mkdir()
    settlements = (flight.advance if changed else advance)(godot,folder/"responses",direct)
    for row in settlements:
        t = trees[row["id"].removesuffix(".exact")]
        path = pick(t,label)
        compare(node_at(t,path)["position"],row["position"])
    return dict(answers=reports,tasks=sha(tests),results=sha(responses),lines=replayed,short=claims,
                strategies=sorted(trees_proven),evidence=sha(trees_proven),settled=sha(settlements))


def check(godot,base,package,book,direct,out,trial,played):
    version = flight.verified(book,trial)
    out.mkdir()
    target = out/"runtime"
    stage(godot,base,package,book,trial,target,[flight.PATCH])
    mark = confirm(played,target,direct,trial,[flight.PATCH])
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        probe,actual = positions(godot,played,folder)
        panel = actual+controls()
        extra = [delayed(actual[0]),delayed(reflected(actual[0]))]
        examples = panel+list(map(reflected,panel))+extra
        engines = [players(book)[0],trial/"engine",trial/"guard"]
        first,trees = exercise(godot,folder,target/"balanced/ordered",examples,engines)
        print("Prompts",first["checks"][0]["count"],"leaves",first["settled"],first["changes"],flush=True)
        tests = cases(probe,actual)
        outcomes = {}
        for tag,e in zip(("ordinary","live"),engines):
            outcomes[tag] = challenge(godot,folder/tag,tests,trees,e,tag)
            print(tag,outcomes[tag]["answers"]["origin"]["forecast"],flush=True)
        confirm(played,target,direct,trial,[flight.PATCH])
        result = dict(version=version,stage=sha(mark),method=digest(Path(__file__)),reference=digest(GAMES),
                      controller=digest(MODULE),observer=sha(source(Path("CONTROLLER"))),oracle=digest(CHOICES),
                      responses=first,searches=outcomes)
        save(out/ARCHIVE.name,result)
        print(sha(result))


if __name__=="__main__":
    cli = arguments(__doc__)
    for k in ("trial","source"): cli.add_argument("--"+k,required=True,type=Path)
    args = cli.parse_args()
    check(*args_of(args),args.trial.resolve(),args.source.resolve())
