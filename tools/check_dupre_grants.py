"""Validate Quarterly choices against full pure-rule enumeration and replay."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_grants import LINES, engines, extra, name, primary, replay
from dupre_native_controls import position, unit
from dupre_native_coverage import complete, notation, request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grants import ARCHIVE, OPTIONS, selected
from run_dupre_wraith_targets import integers
from time_dupre_transfer import panels


def controls():
    rows = {}
    for us,enemy in (("white","black"),("black","white")):
        def piece(kind,r,c,owner=us,**props):
            return unit(kind,owner,r if us=="white" else 7-r,c,has_moved=True,**props)
        crown = piece("quarterly_initiative_king",6,4,max_hp=4,current_hp=4)
        rival = piece("classic_king",1,2,enemy)
        def put(tag,*army,king=crown,them=rival,turn=4,actor=us):
            p = position(actor,sorted([king,them,*army],key=lambda x:x["coordinate"]))
            p["global_turn_number"] = turn
            rows[tag+"."+us] = p

        minor = piece("knight",4,3)
        put("free",minor)
        put("paid",minor,turn=3)
        put("last",minor,king=dict(crown,current_hp=1),turn=3)
        put("disabled",minor,king=dict(crown,current_cooldown=2))
        put("duplicate",piece("rook",4,1,granted_movement_types=["rook"]))
        put("complete",dict(minor,granted_movement_types=OPTIONS))
        put("promote",piece("pawn",1,6))
        put("passes",minor,them=dict(rival,stunned=True,stun_timer=2))
        other = piece("quarterly_initiative_king",1,2,enemy,max_hp=4,current_hp=4)
        put("both",minor,piece("bishop",3,6,enemy),them=other)
        put("opposing",minor,actor=enemy)
    return rows


def studies():
    data = panels()
    cases = {"grant.0":dict(data["grant.0"],name="@f7c3/rook")}
    cases.update(selected())
    return cases


def compare_roots(r,truth):
    # A primary remains a single entry. Options are nested inside it.
    r = integers(r)
    compare(truth["value"],r["value"])
    table = r["tables"][-1]
    require(Counter(primary(q["action"]) for q in truth["roots"])==
            Counter(primary(q["action"]) for q in table),"Missing or repeated primary")
    expected = {primary(row["action"]):row for row in truth["roots"]}
    options = 0
    for row in table:
        a = row["action"]
        case = expected[primary(a)]
        key = case["field"]
        require(("grant" in a)==(key=="grant") and ("promotion" in a)==(key=="promotion"),"Wrong prompt")
        values = case["scores"]
        option = a[key] if key else None
        require(option in case["options"],"Unavailable option")
        compare(["exact",max(values),max(values)],[row["bound"],row["value"],values[case["options"].index(option)]])
        if key=="grant":
            compare(OPTIONS,case["options"])
            options += len(values)
    return options


def compare_windows(filtered,all_rows):
    filtered,all_rows = integers(filtered),integers(all_rows)
    compare(len(filtered["iterations"]),len(all_rows["iterations"]))
    for it,table,truth in zip(filtered["iterations"],filtered["tables"],all_rows["tables"]):
        leader = max(truth,key=lambda t:t["value"])
        compare([leader["action"],leader["value"]],[it["line"][0],it["score"]])
        compare(len(truth),len(table))
        alpha = -2_000_000
        for r,t in zip(table,truth):
            compare(primary(t["action"]),primary(r["action"]))
            compare("exact",t["bound"])
            if r["bound"]=="exact":
                compare(t,r)
                require(r["value"]>alpha,"Lost first tied choice")
                alpha = r["value"]
            else:
                require(r["bound"]=="upper" and t["value"]<=r["value"]<=alpha,"Wrong fail-low bound")


def exact(godot,out,engine,guard,tests):
    jobs = []
    for k,p in tests.items():
        for d in (1,2):
            jobs.append(dict(id=k+"/"+str(d),position=p,full=d))
    queries = [dict(request(t["id"],t["position"],t["full"]),exact=True,witness=False) for t in jobs]
    actual = run_search(engine/"checks",queries)
    compare(actual,run_search(guard/"checks",queries))
    normal = run_search(engine/"checks",[dict(t,exact=False) for t in queries])
    rows = integers(group(godot,out/"truth",jobs,resource(LINES)))
    compare([t["id"] for t in jobs],[r["id"] for r in rows])
    count = 0
    for t,r,a,b in zip(jobs,rows,actual,normal):
        require(complete(a,t["full"]) or (a["verification"]=="won" and a["depth"]==1),"Failed open-window search "+t["id"])
        extra(a)
        extra(b)
        if a["depth"]==t["full"]: count += compare_roots(a,r)
        else: compare(r["value"],integers(a["value"]))
        compare_windows(b,a)
    return dict(requests=sha(jobs),comparisons=len(jobs),roots=sum(len(x["roots"]) for x in rows),
                options=count,work=sum(r["work"] for r in rows),pure=sha(rows),exact=sha(actual),normal=sha(normal))


def exercise(godot,out,base,engine,guard,cases):
    # Compare ordinary bounds and complete rows at each puzzle's exact
    # distance. Search every option inside its actual primary action.
    boards = {k:r["position"] for k,r in cases.items()}
    tests = [request(k,boards[k],r["depth"]) for k,r in cases.items()]
    fresh = run_search(engine/"checks",tests)
    compare(fresh,run_search(guard/"checks",tests))
    old = run_search(base/"checks",tests)
    expanded = run_search(engine/"checks",[dict(t,exact=True) for t in tests])
    lines,choices = {},{}
    for k,a,b,full in zip(cases,old,fresh,expanded):
        t,p = cases[k],boards[k]
        compare_windows(b,full)
        extra(b)
        extra(full)
        choice = t["name"].split("/",1)[1]
        key = t["name"].split("/",1)[0]
        choices[k] = {}
        for label,s in (("control",a),("choices",b)):
            require(complete(s,t["depth"]),"Insufficient search "+k)
            for it in s["iterations"]:
                tag = sha([p,it["line"],it["score"],label])
                lines[tag] = (p,it,label=="control")
            move = s["line"][0]
            policy = t.get("policy","bishop")
            option = move.get("grant",policy if move["kind"]==1 else "")
            solves = notation(move)==key and choice==option
            choices[k][label] = dict(move=name(move),grant=option,solves=solves,
                            work=s["resolutions"],value=int(s["value"]),goals=s.get("grant_work",{}),
                            line=[name(m) for m in s["line"]])
        choices[k]["expected"] = t["name"]
        choices[k]["depth"] = t["depth"]
    return dict(inputs=sha(tests),control=sha(old),candidate=sha(fresh),expanded=sha(expanded),
                choices=choices,verified=replay(godot,out,lines))


def main(godot,out,base,folder):
    out.mkdir()
    engine,guard = engines(folder)
    cases = studies()
    tests = controls()
    tests.update({k:t["position"] for k,t in cases.items()})
    rows = exact(godot,out,engine,guard,tests)
    print("Exhaustive",rows,flush=True)
    results = exercise(godot,out,base,engine,guard,cases)
    checks = dict(selection=digest(ARCHIVE),source=read(folder/"branch.json"),script=digest(Path(__file__)),
                  oracle=digest(LINES),tools=digest(Path("tools/dupre_grants.py")),
                  inputs=sha(tests),exhaustive=rows,studies=results)
    save(out/"checks.json",checks)
    for k,v in results["choices"].items(): print(k,v["expected"],v["control"]["move"],
                    v["choices"]["move"],v["choices"]["value"],v["choices"]["work"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("godot","out","base","folder"): parser.add_argument("--"+arg,type=Path,required=True)
    args = parser.parse_args()
    main(args.godot.resolve(),args.out.resolve(),args.base.resolve(),args.folder.resolve())
