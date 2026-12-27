"""Exercise the Split policy on fresh contacts with independently chosen continuations."""
import argparse
from collections import Counter
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from build_dupre_book import players
import build_dupre_resistance as referee
from check_dupre_flight import (ARCHIVE as LOCAL, expand, flight, model, move,
                                node_at, options, pending, pick, reflected, source, trace, walk)
from check_dupre_native import compare
from check_dupre_raise import other,responses
from dupre_native_controls import position,unit
from dupre_pair_trial import confirm
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha
from run_dupre_native_generator import compile_driver
from run_dupre_native_settlement import native

PLAN = flight.ROOT/"general.json"
ARCHIVE = flight.ROOT/"general-checked.json"
KINGS = dict(classic=1,cannon=5,slime=5,quarterly_initiative=4,minotaur=4,necromancer=2,arakne=2,wraith=4)
METHOD = Path(__file__)
OBSERVER = flight.ROOT/"observe.cpp"
LIMIT = 200_000


def contacts():
    rng = Random(241205)
    def royal(label,side,at,current,cooldown):
        custom = {}
        if label=="slime": custom = dict(engulfed_piece={},engulf_turns_remaining=0)
        if label=="cannon": custom = dict(scheduled_arc_cooldown=4)
        return unit(label+"_king",side,*at,max_hp=KINGS[label],current_hp=current,
                    has_moved=True,current_cooldown=cooldown,custom=custom)

    kinds = ("king","king","rook","bishop","queen","knight","pawn","king",
             "knight","rook","king","bishop","queen","pawn","king","knight")
    for i in range(128):
        label = tuple(KINGS)[i%8]
        kind = kinds[i//8]
        r = rng.randint(1,5)
        c = rng.choice([0,7]) if (i+i//8)%3 else rng.randint(1,6)
        target = (r,c)
        sign = 1 if c<=3 else -1
        origin = (r+rng.choice([1,-1]),c+sign)
        if kind=="pawn": origin = (r+1,c+sign)
        elif kind=="knight": origin = (r+2,c+sign)
        elif kind in ("rook","queen"): origin = rng.choice([(r,c+sign),(r+1,c),(r-1,c)])
        points = [(y,x) for y in range(8) for x in range(8) if (y,x) not in (target,origin)]
        def neighbors(t): return max(abs(t[0]-r),abs(t[1]-c))==1
        local = [t for t in points if neighbors(t)]
        far = [t for t in points if not neighbors(t)]
        caster = origin if kind=="king" else rng.choice(far)
        powers = KINGS[label]
        pieces = [royal("slime","black",target,2,rng.choice([0,3])),
                  royal(label,"white",caster,rng.randint(1,powers),0)]
        if kind!="king":
            pieces.append(unit(kind,"white",*origin,has_moved=True))
            far.remove(caster)
        # At least three empty neighbors. Vary both blockers and pieces at a distance.
        spots = rng.sample(local,len(local)-rng.randint(3,min(5,len(local))))
        for cell in spots:
            pieces.append(unit(rng.choice(["slime_pawn","knight","bishop"]),"black",*cell,has_moved=True))
        for cell in rng.sample(far,rng.randint(0,4)):
            side = rng.choice(["white","black"])
            extra = rng.choice(["knight","rook","bishop","queen"])
            grants = rng.choice([[],[],[],["knight"],["bishop"]])
            pieces.append(unit(extra,side,*cell,has_moved=True,granted_movement_types=grants))
        p = position("white",sorted(pieces,key=lambda v:v["coordinate"]))
        task = move(p,str(i)+"."+label+"."+kind,origin,target)
        yield task
        yield reflected(task)


def build_observers(book,trial,out):
    # Never feed private in-progress Wraith positions to the public
    # loader. Recreate every prompt through the unmodified resolver.
    builds,exes = {},[]
    for arm,src,sanitized in (("prior",book/"src",False),("flight",trial/"src",False),
                              ("guard",trial/"src",True)):
        code = [src/n for n in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")]
        signature = sha([digest(p) for p in [OBSERVER,*code,*sorted(src.glob("*.hpp"))]])
        path = out/(arm+".json")
        exe = out/arm
        if not path.exists():
            _,info = compile_driver(out,sanitized,sources=["-I",src,*code,OBSERVER],name=arm)
            save(path,dict(script=signature,compiler=info))
        rec = builds[arm] = read(path)
        compare([signature,digest(exe),sanitized],
                [rec["script"],rec["compiler"]["binary"],"-fsanitize=address,undefined" in rec["compiler"]["flags"]])
        exes.append(exe)
    return builds,exes


def decisions(exe,examples,trees,label):
    data = {t["id"]:t for t in examples}
    calls = []
    nodes = pending(trees)
    for (k,path),n in nodes.items():
        task = data[k]
        m = {x:v for x,v in task["move"].items() if x!="piece_type"}
        actions = [dict(action=m)]+[dict(option=c["option"]) for c in responses(trees[k],path)]
        calls.append(dict(position=task["position"],steps=actions,order="entity_order" in n["state"]))
    rows = native(exe,"observe",calls)
    for ((k,path),node),r in zip(nodes.items(),rows):
        compare({a:b for a,b in node["state"].items() if a!="legal"},r["state"],k+" "+str(path))
        compare(node[label],r["policy"],k+" "+str(path))
    return dict(count=len(rows),requests=sha(calls),answers=sha(rows))


def compare_prompts(godot,folder,controller,examples,engines):
    script = folder/"test.gd"
    script.write_text(source(controller))
    trees = expand(godot,folder,examples,str(script))
    compare([s["id"] for s in examples],list(trees))
    observed = model(godot,folder,examples,trees,str(script))
    nodes = pending(trees)
    changed = 0
    for node in nodes.values():
        compare(node["ordinary"],node["rescue"]["ordinary"])
        compare(node["live"],node["rescue"]["best"])
        changed += node["ordinary"]!=node["live"]
    checks = [decisions(e,examples,trees,label) for e,label in
              zip(engines,("ordinary","live","live"))]
    compare(checks[1],checks[2])
    compare(checks[0]["requests"],checks[1]["requests"])
    observations,children = {},{}
    for k,t in trees.items():
        a,b = pick(t,"ordinary"),pick(t,"live")
        compare([2,2],[len(a),len(b)])
        if a==b: continue
        observations[k] = {}
        for tag,path in (("old",a),("new",b)):
            p = node_at(t,path)["position"]
            require(not p["battle"]["over"] and p["current_turn"]==t["state"]["choice"]["owner"],
                    "Not a mobile defender")
            code = sha(p)
            compare(children.setdefault(code,p),p)
            observations[k][tag] = dict(route=trace(t,path),position=code)
    total = sum(1 for t in trees.values() for _,n in walk(t) if "position" in n)
    info = dict(nodes=len(nodes),changes=changed,placements=sum(len(options(n)) for n in nodes.values()),
                complete=total,observed=observed,native=checks,trees=sha(trees))
    return observations,children,info


def deeper(changed):
    counted = Counter()
    for key in changed:
        flavor = key.endswith(".reversed")
        counted[flavor] += 1
        if counted[flavor]<=12: yield key


def questions(changed,boards):
    selected = set(deeper(changed))
    for name,versions in changed.items():
        for label,row in versions.items():
            p = boards[row["position"]]
            compare(row["position"],sha(p))
            for n in ((1,2,4) if name in selected else (1,2)):
                actor = p["current_turn"] if n==1 else other(p["current_turn"])
                q = goal(p,actor,True,n,limit=LIMIT)
                yield name+"/"+label+"/"+str(n),q


def verify(godot,solver,out,jobs):
    verdict = {}
    records = list(jobs.items())
    totals = Counter()
    for start in range(0,len(records),32):
        block = dict(records[start:start+32])
        answers = referee.analyze(solver/"analysis",block)
        compare(answers,referee.analyze(solver/"instrumented",block))
        with TemporaryDirectory(dir=out) as temp:
            proofs = referee.verify(godot,Path(temp)/"rules",block,answers)
        for k,v in answers.items():
            entry = verdict[k] = dict(status="open",attempt=v["status"],work=v["work"])
            if k not in proofs:
                require(v["status"] in ("unsupported","limit"),"Missing proof")
                continue
            proof = proofs[k]
            entry.update(status=v["status"],witness=sha(proof))
            for name in ("actions","prompts","leaves"): totals[name] += proof["summary"][name]
    compare(list(jobs),list(verdict))
    return verdict,totals


def performance(verdict):
    result = {}
    for name,row in verdict.items():
        k,label,n = name.split("/")
        if label!="old": continue
        pair = row["status"],verdict[k+"/new/"+n]["status"]
        require(set(pair)<={"won","survives","open"},"Invalid outcome")
        better = "won" if n=="1" else "survives"
        if "open" in pair: change = "unknown"
        elif pair[0]==pair[1]: change = "same_"+pair[0]
        elif pair[1]==better: change = "better"
        else: change = "worse"
        result.setdefault(n,{}).setdefault(change,[]).append(k)
    return result


def transfer(godot,book,trial,direct,games,checks,finder,solver,out):
    version = flight.verified(book,trial)
    compare(read(LOCAL),read(checks/LOCAL.name))
    compare(read(LOCAL)["version"],version)
    controller = checks/"runtime"
    mark = confirm(games,controller,direct,trial,[flight.PATCH])
    compare(read(LOCAL)["stage"],sha(mark))
    proof = referee.layout(finder,solver)["version"]
    out.mkdir(exist_ok=True)
    inputs = list(contacts())
    compare(256,len({t["id"] for t in inputs}))
    compiled,engines = build_observers(book,trial,out)
    groups,altered,boards = [],{},{}
    identity = dict(version=version,solver=proof,plan=digest(PLAN),grade=digest(METHOD),
                    stage=sha(mark),inherited=digest(LOCAL),schedule=sha(inputs),observers=compiled)
    for start in range(0,len(inputs),32):
        path = out/("contacts-"+str(start)+".json")
        if not path.exists():
            with TemporaryDirectory(dir=out) as tmp:
                block = inputs[start:start+32]
                results = compare_prompts(godot,Path(tmp),controller/"balanced/ordered",block,engines)
            save(path,dict(header=identity,block=start,results=results,seal=sha(results)))
        cached = read(path)
        compare([identity,start,sha(cached["results"])],[cached["header"],cached["block"],cached["seal"]])
        changed,states,info = cached["results"]
        require(set(changed).isdisjoint(altered),"Duplicate input")
        for h,p in states.items(): compare(h,sha(p))
        groups.append(info)
        altered.update(changed)
        boards.update(states)
        print("Checked",start+32,len(altered),"different responses",flush=True)
    require(altered,"No treatment exposure")
    jobs = dict(questions(altered,boards))
    answers,checks = verify(godot,solver,out,jobs)
    result = performance(answers)
    numbers = {n:sum(r[n] for r in groups) for n in ("nodes","changes","placements","complete")}
    report = dict(header=identity,groups=groups,counts=numbers,changed=altered,boards=sha(boards),
                  questions=sha(jobs),answers=answers,transcript=checks,tally=result)
    save(out/"positions.json",boards)
    save(out/ARCHIVE.name,report)
    print(numbers,checks)
    for n,findings in result.items(): print(n,{k:len(v) for k,v in findings.items()})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","trial","direct","games","checks","finder","solver","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    transfer(*(getattr(args,k).resolve() for k in paths))
