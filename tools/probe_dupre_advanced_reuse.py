"""Test one-pair reuse in isolated copies of the command-line driver, never in a worker."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import answer
from build_dupre_engine import build,checked,files
from build_dupre_horizon import replace
from check_dupre_native import compare
from dupre_advanced_arena import batch
from dupre_advanced_replay import play_lines,safety
from dupre_advanced_source import restore
from dupre_grants import name,primary
from dupre_loops import frequency
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,save,sha
import review_dupre_advanced_exits as exits
from run_dupre_challenger import stable
from run_dupre_native_settlement import native
from run_dupre_wraith_targets import integers

PLAN = exits.ROOT/"repeat-reuse.json"
HEADER = exits.ROOT/"repeat-reuse.hpp.in"
ARMS = ("control","root","order")
LIMIT = 6700


def modify(src,arm):
    require(arm in ARMS,"Unknown branch")
    wire = src/"search_wire.cpp"
    # Measure both arms at the same point. Keep JSON writing and process
    # startup outside the inner interval. The clock still starts at input.
    send = """    auto doc = Writer{s}.write(r,tables);
    cJSON_AddNumberToObject(doc.get(),"measured_us",
        std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-start).count());
    <storage>
    return print(doc);"""
    body = replace(wire.read_text(),"    return print(Writer{s}.write(r,tables));",send)
    if arm=="control":
        wire.write_text(replace(body,"<storage>",""))
        return
    (src/"repeat_test.hpp").write_text(replace(HEADER.read_text(),"<history>","true" if arm=="order" else "false"))
    include = '#include "repeat_test.hpp"\n'
    call = "    const auto r = search(s.board,ids,limits);"
    body = replace(body,call,'    repeat_test::prepare(field(v,"position"),s.board,limits);\n'+call+
                   '\n    repeat_test::finish(r);')
    body = replace(body,"<storage>",'''cJSON_AddNumberToObject(doc.get(),"storage",repeat_test::bytes);
    cJSON_AddNumberToObject(doc.get(),"credit",repeat_test::credit);''')
    wire.write_text(include+body)
    path = src/"search.cpp"
    begin = "        if (solved_ending()) return;"
    acquire = """
        if (repeat_test::previous) {
            poll();
            repeat_test::restore(out,history,limits);
            vary(int(out.iterations.size()));
            poll();
            return;
        }"""
    body = replace(path.read_text(),begin,begin+acquire)
    body = replace(body,"{ vary(depth); break; }","{ repeat_test::save(root,out,history); vary(depth); break; }")
    body = replace(body,"int(start + std::min<Total>(375000,start/2))",
                   "int(start + repeat_test::credit + std::min<Total>(375000,start/2))")
    path.write_text(include+body)


def drivers(out):
    result,version = {},{}
    for arm in ARMS:
        root = out/arm
        src,exe = root/"src",root/"engine"
        with TemporaryDirectory(dir=out) as tmp:
            expected = restore(Path(tmp)/"src")
            modify(expected,arm)
            if not src.exists(): shutil.copytree(expected,src)
            compare(files(expected),files(src))
        if not exe.exists(): build(exe,src)
        info = checked(exe,src)
        result[arm] = exe/"checks"
        version[arm] = dict(source=info["source"],binary=info["drivers"]["checks"]["binary"])
        print(arm,version[arm]["source"],flush=True)
    return result,version

def classic(p):
    kings = [a["type"] for a in p["pieces"] if a["type"].endswith("_king")]
    return kings==["classic_king"]*2 and not p["autonomous_entities"] and 8<p["global_turn_number"]<=1_000_000 \
           and not any(a["granted_movement_types"] for a in p["pieces"])


def query(t):
    info = t["details"]
    q = request(t["id"],t["public"],depth=info["depth_cap"])
    require(not info["book"].get("proposed"),"Unexpected recommendation")
    if info["tried"]: q["tried"] = info["tried"]
    return dict(q,target=info["target"],pace_from=info["pace_from"])


def samples(root,series):
    path = root/"exit-probes"/("exit-probes-"+series+".json")
    study = read(path)
    prev = root/"exits"/("exits-"+series+".json")
    compare(digest(prev),study["inputs"])
    d = read(prev)
    grade = root/("grade-"+series)/(series+"-checked.json")
    compare(d["source"],digest(grade))
    base = root/("play-"+series)
    log = read(base/"complete.json")
    compare(read(grade)["inputs"],sha(log))
    omitted,matched,cache = {},{},{}
    for key,row in study["cases"].items():
        g = row["game"]
        if g not in cache:
            mark,(item,) = batch(base,g,read(base/g/"in.json"))
            compare(log["marks"][g],mark)
            cache[g] = item["turns"]
        ix = row["action"]-1
        turns = cache[g]
        t = turns[ix]
        p = t["public"]
        require(t["engine"]=="advanced" and not exits.exclusion(t),"Nonordinary visit")
        compare(sha([g,exits.state(p),t["forecast"]["depth"]]),key)
        if not classic(p):
            omitted[key] = "outside_classic"
            continue
        recent = [i for i in range(ix) if turns[i]["engine"]=="advanced"][-12:]
        old = [i for i in recent if exits.state(turns[i]["public"])==exits.state(p)]
        if not old:
            omitted[key] = "no_recent_match"
            continue
        earlier = turns[old[-1]]
        if exits.exclusion(earlier) or earlier["details"]["book"].get("proposed") or not classic(earlier["public"]):
            omitted[key] = "previous_ineligible"
            continue
        compare([t["played"]["color"],t["details"]["pace"],row["depth"]],
                [earlier["played"]["color"],earlier["details"]["pace"],earlier["forecast"]["depth"]])
        compare(earlier["selected"]["piece_id"],t["details"]["tried"][-1]["action"]["piece_id"])
        compare(primary(earlier["selected"]),primary(t["details"]["tried"][-1]["action"]))
        matched[key] = dict(game=g,earlier=old[-1]+1,later=ix+1,observations=[earlier,t],
                questions=[query(earlier),query(t)],states=d["games"][g]["states"],
                ordinary=row["ordinary"],budget=row["budget"],exact=d["positions"][key])
    return dict(inputs=digest(path),excluded=omitted),matched


def run(exe,questions):
    # Each process exits after two queries, even for a deliberately bad key.
    data = [{k:v for k,v in q.items() if k!="id"} for q in questions]
    return integers(native(exe,"search",data))


def standard(r):
    return stable({k:v for k,v in r.items() if k not in ("storage","credit")})


def recorded(t,result):
    require(result["status"]=="completed" and result["verification"]=="none","Unfinished reference")
    for field in ("stop","depth","attempted","line","root_rows","iterations","value","resolutions","variation"):
        compare(stable(t["forecast"].get(field)),stable(result.get(field)),field)

def compatibility(arms,exe,case,second):
    """Different ancestors, times and settings must start a fresh search."""
    one,two = case["questions"]
    plain = {k:v for k,v in two.items() if k!="tried"}
    origin = one["position"]["global_turn_number"]
    def at(n):
        return dict(two,position=dict(two["position"],global_turn_number=n))
    last = two["tried"][-1]["action"]
    other = next(row["action"] for row in second["root_rows"] if
                 primary(row["action"])!=primary(last))
    route = {k:v for k,v in other.items() if k not in ("grant","promotion")}
    alternative = dict(action=dict(route,color=last["color"]))
    tests = {
        "no_visits": [one,plain],
        "not_submitted": [one,dict(two,tried=[alternative])],
        "wrong_age": [one,at(origin)],
        "expired": [one,at(origin+13)],
        "opening_turn": [dict(one,position=dict(one["position"],global_turn_number=7)),two],
        "new_ids": [one,dict(two,position=dict(two["position"],next_state_id=two["position"]["next_state_id"]+1))],
        "pace": [one,dict(two,pace_from=5 if two["pace_from"]==7 else 7)],
        "other_target": [one,dict(two,target=two["target"]-1)],
        "depth": [one,dict(two,depth=8)],
        "book": [one,dict(plain,opening=alternative)],
        "interrupted": [dict(one,work=1),two],
        "zero": [one,dict(two,work=0)],
    }
    results = {}
    for label,jobs in tests.items():
        expected = run(exe,jobs)
        require(all(r["status"]!="unsupported" for r in expected),label+" invalid input")
        for worker in arms:
            actual = run(worker,jobs)
            compare([0,0],[r["credit"] for r in actual],label)
            compare(list(map(standard,expected)),list(map(standard,actual)),label)
        results[label] = sha(list(map(standard,expected)))
    return results


def measure(executables,case,control,oracle,lines,questions):
    one,two = case["questions"]
    current = control[1]
    original = current["iterations"][-1]["line"]
    ordinary = case["ordinary"]
    budget = ordinary+case["budget"]
    compare(current["resolutions"],budget)
    compare(case["exact"]["answer"],sha(oracle))
    roots = exits.verify(current,oracle)
    results = {}
    for label,exe in executables.items():
        a,b = run(exe,[one,two])
        compare(standard(control[0]),standard(a))
        if label=="control": compare(standard(current),standard(b))
        else:
            compare([0,ordinary],[a["credit"],b["credit"]])
            require(a["storage"]>0 and b["storage"]==0,"Missing saved entry")
        for field in ("iterations","depth","value","tables","root_rows","status","stop","verification"):
            compare(standard(current)[field],standard(b)[field],field)
        meta = b["variation"]
        spent = b["resolutions"]-b.get("credit",0)
        require(0<spent<=budget,"More work on the repeat than the actual controller")
        compare(ordinary,b["resolutions"]-meta["work"])
        data = dict(move=name(b["line"][0]),change=meta["changed"],limited=meta["limited"],
                    cost=spent,reused=b.get("credit",0),bytes=a.get("storage",0),
                    first=sha(standard(a)),second=sha(standard(b)),probe=meta["work"])
        results[label] = data
        if not meta["changed"]:
            compare(original,b["line"])
            continue
        move = b["line"][0]
        require(label!="control" and move!=original[0] and
                any(t["action"]==move and t["value"]==b["value"] for t in roots),"Unequal substitution")
        require(frequency(two["tried"],move)<frequency(two["tried"],original[0]),"Overused option")
        cuts = []
        for n in (spent-1,spent):
            start,r = run(exe,[one,dict(two,work=n)])
            compare(standard(a),standard(start))
            compare([ordinary,n],[r["credit"],r["resolutions"]-ordinary])
            if n==spent: compare(standard(b),standard(r))
            else:
                compare(["work","last_completed",False,original],
                        [r["stop"],r["status"],r["variation"]["changed"],r["line"]])
                compare([b["value"],b["tables"]],[r["value"],r["tables"]])
            cuts.append(sha(standard(r)))
        data["cuts"] = cuts
        p = two["position"]
        k = data["check"] = sha([p,move])
        questions[k] = dict(id=k,position=p,moves=[move],cost=50)
        lines[sha([p,b["line"]])] = p,dict(line=b["line"],score=b["value"])
    return results


def evaluate(godot,root,out,build_dir,series,programs,stamp,*,guard=False):
    info,cases = samples(root,series)
    reference = build_dir/"engine/checks"
    compare(digest(reference),read(exits.ARCHIVE)["header"]["binary"])
    rows,lines,checks = {},{},{}
    details = dict(info,series=series,code=stamp,positions=rows)
    for k,c in cases.items():
        q = c["questions"]
        original = run(reference,q)
        for t,r in zip(c["observations"],original): recorded(t,r)
        p = q[1]["position"]
        exact = dict(request(k,p,depth=original[1]["depth"]),exact=True)
        oracle = integers(answer(reference,digest(reference),exact,root/"exits/cache"))
        results = measure(programs,c,original,oracle,lines,checks)
        rows[k] = dict({f:c[f] for f in ("game","earlier","later","ordinary","budget")},
                       inputs=sha(q),arms=results)
        print(c["game"],c["later"],{label:[r["move"],r["cost"]] for label,r in results.items()},flush=True)
        if guard and len(rows)==1:
            details["mismatches"] = compatibility([programs[a] for a in ARMS[1:]],reference,c,original[1])
    facts,children = {},{}
    if checks:
        with TemporaryDirectory(dir=out) as tmp:
            _,details["lines"] = play_lines(godot,Path(tmp)/"lines",lines,set())
            facts,details["safety"],children = safety(godot,Path(tmp),checks)
    totals = {k:Counter() for k in ARMS}
    for code,info in rows.items():
        for label,r in info["arms"].items():
            counts = totals[label]
            counts.update(cases=1,transitions=r["cost"],changes=r["change"],limited=r["limited"])
            if r["change"]:
                k = r["check"]
                require(facts[k]["safe"] and facts[k]["hp"]>=0 and not children[k]["battle"]["over"],
                        "Unsafe route")
                r["left"] = exits.state(children[k]) not in cases[code]["states"]
                counts["outside"] += r["left"]
    save(out/("reuse-"+series+".json"),dict(details,summary=totals))
    print(series,totals,flush=True)

def timed(root,out,series,programs,stamp):
    from dupre_advanced_scores import time_stats
    target = out/("reuse-clock-"+series+".json")
    require(not target.exists(),"Keep previous timings")
    source = out/("reuse-"+series+".json")
    prior = read(source)
    info,cases = samples(root,series)
    compare([prior["inputs"],prior["code"],set(prior["positions"])],[info["inputs"],stamp,set(cases)])
    trials = []
    stats = {arm:dict(first=[],second=[],pair=[],changed=0,late=0) for arm in ARMS}
    for turn in range(3):
        for position,(k,c) in enumerate(cases.items()):
            p = prior["positions"][k]
            compare(p["inputs"],sha(c["questions"]))
            order = (turn+position)%len(ARMS)
            for arm in ARMS[order:]+ARMS[:order]:
                a,b = run(programs[arm],[dict(q,ms=LIMIT) for q in c["questions"]])
                stamps = [sha(standard(x)) for x in (a,b)]
                expected = p["arms"][arm]
                matched = stamps==[expected["first"],expected["second"]]
                first,second = a["measured_us"],b["measured_us"]
                changes = stats[arm]
                changes["first"].append(first)
                changes["second"].append(second)
                changes["pair"].append(first+second)
                changes["changed"] += not matched
                changes["late"] += sum(v>1000*LIMIT for v in (first,second))
                trials.append(dict(round=turn,key=k,branch=arm,first=first,second=second,matched=matched,
                                   answers=stamps,stops=[a["stop"],b["stop"]]))
            print(series,turn+1,p["game"],p["later"],flush=True)
    for summary in stats.values():
        for field in ("first","second","pair"):
            summary[field] = time_stats(summary[field])
            summary[field].pop("late",None)
    save(target,dict(inputs=digest(source),ms=LIMIT,series=series,trials=trials,summary=stats))
    print(series,[(k,r["second"].get("median"),r["late"],r["changed"]) for k,r in stats.items()],flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","build","out"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--series",nargs="+",choices=exits.SERIES,required=True)
    cli.add_argument("--clock",action="store_true")
    args = cli.parse_args()
    directory = args.out.resolve()
    directory.mkdir(exist_ok=True)
    drivers_by_arm,versions = drivers(directory)
    stamp = dict(arms=versions,method=digest(Path(__file__)),header=digest(HEADER),plan=digest(PLAN))
    for label in args.series:
        if args.clock:
            timed(args.root.resolve(),directory,label,drivers_by_arm,stamp)
        else:
            evaluate(args.godot.resolve(),args.root.resolve(),directory,args.build.resolve(),label,
                     drivers_by_arm,stamp,guard=label=="mirrors")
