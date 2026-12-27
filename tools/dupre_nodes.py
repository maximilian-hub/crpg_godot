"""Keep the search tree unchanged while reducing the cost of a node."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_engine import DRIVERS, compile_driver, files
from build_dupre_horizon import replace
from check_dupre_entry_limits import batches
from check_dupre_horizon import inputs
from check_dupre_native import compare
from dupre_cost import ARCHIVE as QUALIFIED, ROOT, WORK, fragment, positions, request
from dupre_supplement import digest, read, require, save, sha
from time_dupre_cost import ARCHIVE as TIMED

PLAN = ROOT/"nodes.json"
ARCHIVE = ROOT/"nodes-checked.json"
ARMS = tuple(read(PLAN)["arms"])
ACTIVE = ROOT/"active.inc"
STATE = ROOT/"step-check.inc"


def scratch(src):
    board = src/"board.hpp"
    line = "    std::array<Piece, 64> pieces{}; // core insertion order\n"
    end = "    std::array<std::int64_t, 3> streams{};\n"
    # Keep the suffix test in active.inc. Adding a later field must fail
    # the build rather than silently losing state during the prefix copy.
    board.write_text(replace(replace(board.read_text(),line,""),end,end+line))
    header = src/"resolve.hpp"
    start = "namespace detail {\n"
    header.write_text(replace(header.read_text(),start,start+
        "void generated_into(Step &out, const Board &parent, Action route, const IdSupply &ids);\n"))
    path = src/"resolve.cpp"
    end = "} // namespace dupre\n"
    path.write_text('#include <cstring>\n#if defined(DUPRE_CHECK_GENERATED)\n#include "memo.hpp"\n#endif\n'+
                    replace(path.read_text(),end,STATE.read_text()+"\n"+ACTIVE.read_text()+"\n"+end))

    path = src/"search.cpp"
    s = path.read_text()
    member = "        std::vector<Ranked> ranked;\n"
    s = replace(s,member,member+"        Step child;\n")
    old = fragment(s,"    Step apply(","    Step answer(")
    # Use precisely the same accounting and cancellation checks on both paths.
    setup = fragment(old,"        poll();","        // Only primary")
    accept = fragment(old,"        if (limits.searched","        return step;")
    s = replace(s,old,"    void begin(const Command &cmd) {\n"+setup+
                "    }\n\n    void validate(const Step &step) {\n"+accept+"""    }

    Step apply(const Board &b, const Command &cmd) {
        begin(cmd);
        Step step = resolve(b,cmd,ids);
        validate(step);
        return step;
    }

    const Step &generated(const Board &b, Action a, int ply) {
        begin(Command{a});
        Step &step = lists[ply].child;
        detail::generated_into(step,b,a,ids);
        validate(step);
        return step;
    }

""")
    for prefix in ("            Step step","        const Step step"):
        s = replace(s,prefix+" = apply(b,Command{a},true);",
                    prefix[:len(prefix)-len(prefix.lstrip())]+"const Step &step = generated(b,a,ply);")
    path.write_text(s)


def first(src):
    path = src/"judgment.cpp"
    s = path.read_text()
    old = fragment(s,"    std::sort(result.begin(),result.end(),","}\n\nnamespace {")
    body = fragment(old,"        if (a.priority","    });")
    header = src/"judgment.hpp"
    start = "void rank_into("
    h = replace(header.read_text(),start,
        "inline bool earlier(const Ranked &a, const Ranked &b) {\n"+body+"}\n"+start)
    end = "std::vector<Ranked> &result)"
    header.write_text(replace(h,end,"std::vector<Ranked> &result, bool first_only = false)"))
    s = replace(s,end,"std::vector<Ranked> &result, bool first_only)")
    path.write_text(replace(s,old,"""    if (!first_only) std::sort(result.begin(),result.end(),earlier);
    else if (!result.empty()) {
        const auto it = std::min_element(result.begin(),result.end(),earlier);
        if (it != result.begin()) std::iter_swap(it,result.begin());
    }
"""))
    path = src/"search.cpp"
    s = replace(path.read_text(),"ply ? &history : nullptr,ordered);","ply ? &history : nullptr,ordered,ply!=0);")
    start = "        for (const Ranked &r : ordered) {\n            poll();"
    path.write_text(replace(s,start,"""        for (const Ranked &r : ordered) {
            // A first-reply cutoff needs no further ordering. Each index
            // is unique. Re-sorting the tail restores the exact full order.
            if (ply && &r == ordered.data()+1)
                std::sort(ordered.begin()+1,ordered.end(),earlier);
            poll();"""))


def prepare(parent,src,arm):
    require(arm in ARMS,"Unknown cost change")
    shutil.copytree(parent,src)
    if arm in ("active","both"): scratch(src)
    if arm in ("first","both"): first(src)
    return sha(files(src))


def header(previous):
    record = read(QUALIFIED)["record"]["players"]["both"]
    compare(record["source"],sha(files(previous/"both/src")))
    compare(record["driver"]["binary"],digest(previous/"both/checks"))
    compare(read(TIMED)["header"]["qualified"],digest(QUALIFIED))
    return dict(previous=record,timing=digest(TIMED),plan=digest(PLAN),active=digest(ACTIVE),
                state=digest(STATE),script=digest(Path(__file__)))


def setup(previous,out,create=False):
    out.mkdir(exist_ok=True)
    report = dict(header=header(previous),players={})
    if not create: saved = read(out/"setup.json")
    for arm in ARMS:
        folder = out/arm
        src = folder/"src"
        with TemporaryDirectory(dir=out) as tmp:
            expected = prepare(previous/"both/src",Path(tmp)/"src",arm)
        if create:
            folder.mkdir(exist_ok=True)
            if not src.exists(): prepare(previous/"both/src",src,arm)
            compare(expected,sha(files(src)))
            exe,driver = compile_driver(folder,False,sources=[src/n for n in DRIVERS["checks"]],name="checks")
        else:
            driver = saved["players"][arm]["driver"]
            exe = folder/"checks"
        compare(expected,sha(files(src)))
        compare(driver["binary"],digest(exe))
        report["players"][arm] = dict(source=expected,driver=driver)
        if create: print(arm,expected,flush=True)
    if create: save(out/"setup.json",report)
    else: compare(report,saved)
    return report


def questions(baseline,book,direct,source):
    _,boards = positions(baseline,book,direct,source)
    work = read(WORK)
    tasks = {k:request(k,p,7,work=work["work"]) for k,p in boards.items()}
    compare(work["inputs"],sha(tasks))
    return dict(regression=list(inputs(read(baseline/"boards.json"),direct)),work=list(tasks.values()))


def check(baseline,book,direct,source,previous,out,create):
    record = setup(previous,out,create)
    oracle = read(QUALIFIED)["results"]["both"]
    comparison = questions(baseline,book,direct,source)
    results = {}
    for arm in ARMS:
        run = results[arm] = {}
        for k,tasks in comparison.items():
            path = out/arm/(sha([record["players"][arm],sha(tasks)])+".json")
            if not path.exists():
                outputs = batches(out/arm/"checks",tasks)
                save(path,dict(tests=len(tasks),inputs=sha(tasks),results=sha(outputs)))
            run[k] = read(path)
            compare(oracle[k],run[k])
            print(arm,k,len(tasks),flush=True)
    save(out/ARCHIVE.name,dict(record=record,results=results))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("baseline","book","direct","source","previous","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--build",action="store_true")
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys),args.build)
