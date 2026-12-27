"""After sealing, verify the actual setup and select an alternative delaying defense."""
from pathlib import Path

from check_dupre_native import compare
from dupre_engine_advance import advance
from dupre_engine_cases import group, resource
from dupre_native_coverage import notation, route_key
from dupre_proofs import goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from find_dupre_plans import opposite
from run_dupre_wraith_targets import integers
from time_dupre_transfer import (ROOT, arguments, follow, initial, inspect, labs, ordinary, panels)

SCRIPT = ROOT/"replies.gd"
PROOF = "review.json"


def clean(p,m):
    # Public streams replace any saved RNG. These cases must be
    # deterministic through every resolved command in their certificates.
    return dict(p,random_states=m["random_states"])


def conditions(items,records):
    groups,lookup = {},{}
    for batch,games in records.items():
        lookup[batch] = {}
        for k,r in games.items():
            question = items[k]
            before = question["position"]
            after = clean(r["settled"],before)
            public = clean(r["public"],before)
            compare(before,public,k)
            f = r["forecast"]
            line = f.get("line",[])
            previous = f["iterations"][-2]["line"] if f.get("depth",0)>=2 else []
            move = {x:v for x,v in r["selected"].items() if x not in ("color","piece_type")}
            if line: compare(line[0],move)
            case = dict(id=k,depth=question["depth"],before=before,after=after,actual=move,
                        choices=r["played"]["choices"],line=line,previous=previous)
            key = sha(case)
            lookup[batch][k] = key
            groups[key] = case
    return groups,lookup


def choices(godot,groups,out):
    queries = []
    for tag,c in groups.items():
        queries.append(dict(id=tag+".start",position=c["before"],index=c["actual"]))
        if (len(c["line"])<2 or c["after"]["battle"]["over"] or
                c["after"]["current_turn"]==c["before"]["current_turn"]): continue
        queries.append(dict(id=tag+".answers",position=c["after"],**{"except":c["line"][1]}))
    records = integers(group(godot,out/"choices",queries,resource(SCRIPT)))
    db = {r["id"]:r["rows"] for r in records}
    for tag,c in groups.items():
        routes = db[tag+".start"]
        require(routes,"Unknown route")
        compare({route_key({x:v for x,v in c["actual"].items() if x!="promotion"})},
                {route_key(r["move"]) for r in routes})
    return db


def trial_positions(godot,groups,out):
    moves = {key:(c["before"],c["previous"][:1]) for key,c in groups.items()
             if c["previous"] and c["actual"]!=c["previous"][0]}
    return advance(godot,out/"shallow",moves) if moves else {}


def setups(godot,finder,out,groups,db):
    tests = {}
    alternatives = trial_positions(godot,groups,out)
    for tag,c in groups.items():
        p,q,d,line = c["before"],c["after"],c["depth"],c["line"]
        side = p["current_turn"]
        tests[tag+".root"] = goal(p,side,True,d,limit=6_000_000,first=db[tag+".start"][0]["index"],guide=line)
        if not q["battle"]["over"]:
            tests[tag+".played"] = goal(q,side,True,d-1,limit=6_000_000,guide=line[1:])
        if tag in alternatives:
            old = alternatives[tag]["position"]
            if not old["battle"]["over"]:
                tests[tag+".different"] = goal(old,opposite(side),False,d-1,limit=2_000_000)
    return tests,propose(finder,tests),alternatives


def escapes(finder,groups,db):
    # First legal different reply that forces the original player to use
    # at least the same total number of primary actions. An unsettled
    # prompt is never treated as a defense. Responses cost no primary ply.
    pairs = {}
    other = {tag:iter(db.get(tag+".answers",[])) for tag in groups}
    tests,answers,attempts = {},{},{}
    while other:
        jobs,used = {},{}
        for tag in list(other):
            r = next(other[tag],None)
            if r is None:
                del other[tag]
                continue
            used[tag] = r
            c = groups[tag]
            actor = c["before"]["current_turn"]
            compare(actor,r["position"]["current_turn"])
            if len(c["line"])>1:
                require(route_key(r["move"])[:-1]!=route_key(c["line"][1])[:-1],"Expected a different primary")
            jobs[tag] = goal(r["position"],opposite(actor),False,c["depth"]-3,limit=1_000_000)
        if not jobs: break
        results = propose(finder,jobs)
        for tag,v in results.items():
            r = used[tag]
            attempts.setdefault(tag,[]).append([notation(r["move"]),v["status"],v["work"]])
            if v["status"]!="candidate": continue
            name = tag+".reply"
            pairs[tag] = r
            tests[name],answers[name] = jobs[tag],v
            del other[tag]
    return tests,answers,pairs,attempts


def certify(godot,finder,items,records,out):
    out.mkdir()
    groups,lookup = conditions(items,records)
    db = choices(godot,groups,out)
    tests,attempts,old = setups(godot,finder,out,groups,db)
    extra,replies,pairs,traces = escapes(finder,groups,db)
    tests.update(extra)
    attempts.update(replies)
    chosen = {k:v for k,v in attempts.items() if v["status"]=="candidate"}
    checks = verified(godot,out/"verified",{k:tests[k] for k in chosen},chosen)
    decisions = {}
    for tag,c in groups.items():
        check = {}
        for label in ("root","played","different","reply"):
            key = tag+"."+label
            if key in attempts:
                raw = attempts[key]
                check[label] = dict(verified=key in checks,status=raw["status"],work=raw["work"],
                                    leaves=checks[key]["summary"]["leaves"] if key in checks else 0)
                if key in checks:
                    s = checks[key]["summary"]
                    if label=="root":
                        move, = s["roots"]
                        compare(route_key(c["actual"])[:-1],route_key(move["action"])[:-1])
                    check[label].update(actions=s["actions"],prompts=s["prompts"],latest=s["latest"],
                                        board=checks[key]["board"],tree=sha(checks[key]))
        step = pairs.get(tag)
        entry = dict(case=c["id"],proof=check,alternatives=traces.get(tag,[]),response=step)
        if tag in old:
            old_step = old[tag]
            entry.update(previous_result=old_step["result"],previous_choices=old_step["turns"][0]["answers"])
        decisions[tag] = entry
    data = dict(script=digest(Path(__file__)),oracle=digest(SCRIPT),lookup=lookup,decisions=decisions,
                inputs=sha(tests),proofs=sha(checks),verified=len(checks))
    save(out/PROOF,data)
    return data


def boards_after(review):
    decisions = review["decisions"]
    return {batch:{k:decisions[tag]["response"]["position"] for k,tag in labels.items()
                   if decisions[tag]["response"]} for batch,labels in review["lookup"].items()}


def play_alternatives(godot,engine,package,out,finder):
    labs(godot,engine,package)
    build = inspect(out,7,package)
    items = panels()
    records = initial(out,build,items)
    ordinary(out,build,items,records)
    review = certify(godot,finder,items,records,out/"defense")
    print("Verified",review["verified"],"strategies. Starting alternative replies.",flush=True)
    follow(out,build,items,boards_after(review),"spoiler",2,godot=godot)


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--finder",type=Path,required=True)
    args = parser.parse_args()
    play_alternatives(*(getattr(args,k).resolve() for k in ("godot","engine","package","out","finder")))
