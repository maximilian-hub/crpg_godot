"""What would the first probe cost with perfect knowledge of a tied exit? Offline only."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import answer
from build_dupre_engine import build,checked,files
from build_dupre_horizon import replace
from check_dupre_advanced import calculate
from check_dupre_native import compare
from dupre_advanced_replay import play_lines,safety
from dupre_advanced_source import restore
from dupre_advanced_ties import CAP
from dupre_grants import name,primary
from dupre_loops import frequency
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,save,sha
import review_dupre_advanced_exits as exits
from run_dupre_challenger import stable
from run_dupre_wraith_targets import integers

PLAN = exits.ROOT/"exit-probes.json"
# The experiment always requests exactly the number of plies completed in
# play. A target with pace_from == depth is inert in enough(). This driver
# uses its value exclusively to select a 1-based row after ordinary search.
SINGLE = """        if (limits.target) {
            if (limits.pace_from != depth || limits.depth != depth ||
                    limits.target > int(out.tables.back().size())) throw Stop::unsupported;
            const Row &only = out.tables.back()[limits.target-1];
            if (only.score != score || uses(only.plan.action) >= count) throw Stop::unsupported;
            confirm_alternative(only,depth,replies);
            return;
        }
"""


def variant(source):
    where = "        for (int n=0; n<count; ++n) for (int tier=0; tier<3; ++tier) {"
    text = replace(source,where,SINGLE+where)
    # Hard work limits still interrupt the probe for the boundary test.
    return replace(text,"const int cap = int(start + std::min<Total>(375000,start/2));",
                   "const int cap = 2000000000;")


def driver(out):
    src,engine = out/"src",out/"engine"
    with TemporaryDirectory(dir=out) as tmp:
        rebuilt = restore(Path(tmp)/"src")
        p = rebuilt/"search.cpp"
        p.write_text(variant(p.read_text()))
        if not src.exists(): shutil.copytree(rebuilt,src)
        compare(files(rebuilt),files(src))
    if not engine.exists(): build(engine,src)
    return engine/"checks",checked(engine,src)["source"]


def eligible(item):
    return item["depth"]>=7 and item["uses"]>0 and item["variation"].get("limited",False)


def first_choices(roots,options,prior,used):
    """Map the retained exact values back to the actual order of the bounded search."""
    by_move = {}
    for row in roots:
        a = row["action"]
        by_move.setdefault(primary(a),row)
    compare(len(by_move),len(options))
    choices = {}
    for (k,row),o in zip(by_move.items(),options):
        compare(name(row["action"]),o["move"])
        if not exits.assess([o],used)["less_used"]: continue
        slot = next(i for i,t in enumerate(prior,1) if primary(t["action"])==k)
        require(row["action"]==prior[slot-1]["action"] and prior[slot-1]["bound"]=="upper" and
                prior[slot-1]["value"]==row["value"],"Missing eligible bound")
        choices[slot] = row["action"]
    return choices


def boundaries(exe,cache,q,r,base):
    work = r["resolutions"]
    a,b = calculate(exe,[dict(q,work=n) for n in (work-1,work)],cache,"work")
    compare(r,b)
    compare([work-1,"last_completed","work",False],
            [a["resolutions"],a["status"],a["stop"],a["variation"]["changed"]])
    for field in ("depth","value","line","iterations","tables"): compare(base[field],a[field])
    return sha([a,b])


def probe(reference,exe,cache,control_cache,code,context,item,lines,questions):
    tag,t,seen,index = context
    compare([tag,index],[item["game"],item["actions"]])
    f,p,tried = t["forecast"],t["public"],t["details"]["tried"]
    job = request(code,p,depth=f["depth"])
    exact = integers(answer(reference,digest(reference),dict(job,exact=True),control_cache))
    compare(item["answer"],sha(exact))
    roots = exits.verify(f,exact)
    q = dict(job,tried=tried)
    base, = calculate(reference,[q],cache,"work")
    for field in ("iterations","root_rows","value","line","depth","resolutions","variation"):
        compare(stable(f[field]),integers(base[field]),field)
    budget = f["variation"]["work"]
    ordinary = f["resolutions"]-budget
    compare(min(CAP,ordinary//2),budget)
    tries = first_choices(roots,item["options"],f["root_rows"],item["uses"])
    compare(item["less_used"],len(tries))
    record = dict(game=tag,action=index[0],depth=f["depth"],ordinary=ordinary,budget=budget,first={})
    for slot in [0,*tries]:
        query = dict(q,target=slot,pace_from=f["depth"]) if slot else q
        r = answer(exe,digest(exe),query,cache)
        for field in ("depth","value","iterations","tables","root_rows"): compare(base[field],r[field],field)
        meta = r["variation"]
        compare([False,ordinary+meta["work"]],[meta["limited"],r["resolutions"]])
        a = r["line"][0]
        data = dict(move=name(a),work=meta["work"],probes=meta["probes"],changed=meta["changed"],
                    fits=meta["work"]<=budget,output=sha(r))
        if slot:
            compare([True,1,tries[slot]],[meta["changed"],meta["probes"],a])
            if data["fits"]: data["cuts"] = boundaries(exe,cache,query,r,base)
            record["first"][str(slot)] = data
        else:
            require(meta["work"]>budget,"Limit failed to match observation")
            record["continued"] = data
        if not meta["changed"]:
            compare(base["line"],r["line"])
            continue
        require(frequency(tried,a)<item["uses"] and
                any(v["action"]==a and v["value"]==r["value"] for v in roots),"Lost best score")
        key = sha([p,a])
        data["check"] = key
        questions[key] = dict(id=key,position=p,moves=[a],cost=50)
        lines[sha([p,r["line"]])] = p,dict(line=r["line"],score=r["value"])
    return record


def evaluate(record,seen,facts,children):
    for item in [record["continued"],*record["first"].values()]:
        if not item["changed"]: continue
        k = item["check"]
        risk = facts[k]
        require(risk["safe"] and risk["hp"]>=0 and not children[k]["battle"]["over"],"Unprotected")
        item["departure"] = exits.state(children[k]) not in seen
        if item is not record["continued"]: require(item["departure"],"Unexpected repeated board")
    options = record["first"].values()
    if not options: return "no_eligible_exit"
    return "can_fit_first" if any(r["fits"] for r in options) else "first_too_costly"


def review(godot,root,build_dir,out,series):
    path = root/"exits"/("exits-"+series+".json")
    original = read(path)
    compare([original["method"],original["plan"]],[digest(Path(exits.__file__)),digest(exits.PLAN)])
    source,_,games,selection = exits.visits(root,series)
    compare([original["source"],original["games"],set(original["positions"])],[source,games,set(selection)])
    exe,revision = driver(out)
    reference = build_dir/"engine/checks"
    compare(digest(reference),original["header"]["binary"])
    record = dict(series=series,plan=digest(PLAN),method=digest(Path(__file__)),inputs=digest(path),
                  source=revision,driver=digest(exe),cases={})
    cache = out/"cache"
    cache.mkdir(exist_ok=True)
    lines,questions = {},{}
    for k,item in original["positions"].items():
        if not eligible(item): continue
        result = probe(reference,exe,cache,root/"exits/cache",k,selection[k],item,lines,questions)
        record["cases"][k] = result
        print(series,result["game"],result["action"],len(result["first"]),"single probes",flush=True)
    facts,children = {},{}
    if questions:
        with TemporaryDirectory(dir=out) as tmp:
            _,record["lines"] = play_lines(godot,Path(tmp)/"lines",lines,set())
            facts,record["safety"],children = safety(godot,Path(tmp),questions)
    summary = Counter()
    for k,r in record["cases"].items():
        verdict = evaluate(r,selection[k][2],facts,children)
        summary[verdict] += 1
        summary["changed"] += r["continued"]["changed"]
        summary["left"] += bool(r["continued"].get("departure"))
        summary["cuts"] += 2*sum("cuts" in a for a in r["first"].values())
    save(out/("exit-probes-"+series+".json"),dict(record,summary=summary))
    print(series,summary,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","build","out"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--series",nargs="+",choices=exits.SERIES,required=True)
    args = cli.parse_args()
    args.out.mkdir(exist_ok=True)
    for panel in args.series: review(args.godot.resolve(),args.root.resolve(),args.build.resolve(),args.out.resolve(),panel)
