"""Compare four orders at identical work on the recorded seventh-ply cutoffs. Offline only."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from analyze_dupre_advanced_records import answer
from build_dupre_engine import build,checked,files
from build_dupre_horizon import replace
from check_dupre_advanced import ARCHIVE as SEARCH,calculate
from check_dupre_advanced_cutoffs import ARCHIVE as KNOWN,PANELS
from check_dupre_native import compare
from dupre_advanced import ROOT
import dupre_advanced_middles as middle
from dupre_advanced_source import restore
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,save,sha
from time_dupre_advanced import positions

PLAN = ROOT/"ordering.json"
SEEDS = ROOT/"order-streams.json"
ARMS = ("standard","previous","contenders","effort")
TRIALS = ("exact",*ARMS)
START = """        if (!ply && left == 7 && !limits.exact_roots && !b.pursuit.count &&
            !limits.opening && ordered.size() > 1 && !refuted(out.selected.moves[0])) {
"""
ORDER = {
"previous": """            const Action old = out.iterations[4].line.moves[0].action;
            const auto it = std::find_if(ordered.begin(),ordered.end(),[&](const Ranked &r) {
                return r.action == old;
            });
            if (it == ordered.end()) throw Stop::unsupported;
            if (it > ordered.begin()+1) std::rotate(ordered.begin()+1,it,it+1);
""",
"contenders": """            // Upper bounds can suggest an order, never the selected move.
            auto close = [&](Action action,int i) {
                const int score = out.iterations[i].line.score;
                for (const Row &r : out.tables[i])
                    if (r.plan.action == action && r.score >= score) return true;
                return false;
            };
            std::stable_partition(ordered.begin()+1,ordered.end(),[&](const Ranked &r) {
                return close(r.action,4) && close(r.action,5);
            });
""",
"effort": """            std::stable_sort(ordered.begin()+1,ordered.end(),[&](const Ranked &a,const Ranked &b) {
                return spent[a.index] > spent[b.index];
            });
"""
}


def variant(text,arm):
    require(arm in ORDER,"No such order")
    hook = "        // A third summon dismisses"
    text = replace(text,hook,START+ORDER[arm]+"        }\n"+hook)
    if arm=="effort":
        text = replace(text,"    bool compound{};","    bool compound{};\n    std::vector<Total> spent{};")
        hook = "        for (const Ranked &r : ordered) {\n            // A first-reply cutoff"
        text = replace(text,hook,"        if (!ply && left==6) spent.resize(ordered.size());\n"+hook)
        hook = "            const Window local = !ply"
        text = replace(text,hook,"            const Total work_at_start = out.counts.resolutions;\n"+hook)
        hook = "            if (!ply) out.tables.back().push_back"
        text = replace(text,hook,"            if (!ply && left==6) spent[r.index] = out.counts.resolutions-work_at_start;\n"+hook)
    return text


def program(base,out,arm):
    spec = read(SEARCH)["header"]
    engine,src = base/"engine",base/"src"
    info = checked(engine,src)
    compare([spec["algorithm"],spec["binary"]],[info["source"],info["drivers"]["checks"]["binary"]])
    if arm in ("standard","exact"): return engine/"checks",info["source"]
    root = out/arm
    engine,src = root/"engine",root/"src"
    with TemporaryDirectory(dir=out) as tmp:
        source = restore(Path(tmp)/"src")
        path = source/"search.cpp"
        path.write_text(variant(path.read_text(),arm))
        if not src.exists(): shutil.copytree(source,src)
        compare(files(source),files(src))
    if not engine.exists(): build(engine,src)
    return engine/"checks",checked(engine,src)["source"]


def panels():
    compare(list(ARMS),list(read(PLAN)["arms"]))
    inputs = read(SEEDS)
    boards = {**positions(),**{k:r["position"] for k,r in middle.load().items()}}
    cuts = defaultdict(dict)
    for panel in PANELS:
        path = ROOT/(panel+"-checked.json")
        compare(inputs["panels"][panel],digest(path))
        data = read(path)
        for tag,r in data["rows"].items():
            if r.get("player","advanced")!="advanced" or r["pace"]!="maximum": continue
            if r["status"] not in ("partial_comparison","last_completed"): continue
            compare([6,"clock","none"],[r["depth"],r["stop"],r["proof"]])
            cuts[r["case"]][panel+"/"+tag] = {k:r[k] for k in ("work","status","action","hp","safe")}
    compare([17,74,set(inputs["streams"])],[len(cuts),sum(map(len,cuts.values())),set(cuts)])
    public = {k:dict(boards[k],random_states=inputs["streams"][k]) for k in cuts}
    return public,cuts


def trial(base,out,arm,*,existing=False):
    out.mkdir(exist_ok=True)
    exe,src = program(base,out,arm)
    binary = digest(exe)
    cache = out/"cache"
    cache.mkdir(exist_ok=True)
    boards,cuts = panels()
    results = {}
    print(arm,src,len(boards),flush=True)
    for k,p in sorted(boards.items()):
        q = request(k,p,depth=7)
        if arm=="exact": q["exact"] = True
        r = answer(exe,binary,q,cache)
        limited = {}
        if arm!="exact":
            for tag,t in cuts[k].items():
                limited[tag], = calculate(exe,[dict(q,work=t["work"])],cache,"cut")
        results[k] = dict(full=r,limited=limited)
        print(arm,k,r["resolutions"],len(limited),flush=True)
    path = out/(arm+".json")
    header = dict(plan=digest(PLAN),seed=digest(SEEDS),version=src,binary=binary,
                  boards=sha(boards),cuts=sha(cuts),results=sha(results))
    if not existing and not path.exists(): save(path,header)
    compare(header,read(path))
    return header,results


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("build","out"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--arm",choices=TRIALS,required=True)
    args = cli.parse_args()
    trial(args.build.resolve(),args.out.resolve(),args.arm)
