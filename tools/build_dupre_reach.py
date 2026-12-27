"""Expose cumulative costs at complete attack stages in an isolated trial driver."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_engine as native
import build_dupre_tactical_trial as trial
from check_dupre_native import compare
from dupre_advanced_package import TESTED,output,rules
from dupre_forcing import ROOT
from dupre_supplement import digest,read,sha

PLAN = ROOT/"reach.json"

STAGES = """
    struct StepCost { int depth, work, audit; Total us; };
    std::array<StepCost,5> stages{};
    int n{};
    Clock::time_point start{};
    Total elapsed() const {
        return std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-start).count();
    }
    void entering(int d) {
        if (n>=int(stages.size())) throw Halt{};
        stages[n++]={d,work,audit,elapsed()};
    }
"""

# Reuse both stages of the real optional search and its exact shared
# limits. The caller supplies the already computed forecast, if any.
TEST = """    if (mode=="reach") {
        Search previous{};
        previous.selected=l;
        const Search *base=&previous;
        cost.start=Clock::now();
        using namespace continuation;
        <attempt>
        auto elapsed=cost.elapsed();
        auto result=p ? continuation::describe(s,*p,cost,nullptr) :
            Document(record({{"status",text("open")}}),cJSON_Delete);
        auto dst=result.get();
        if (p) cJSON_DeleteItemFromObjectCaseSensitive(
            cJSON_GetObjectItemCaseSensitive(dst,"extension_win"),"continuations");
        cJSON_AddBoolToObject(dst,"confirmed",p && p->confirmed);
        cJSON_AddNumberToObject(dst,"work",cost.work);
        cJSON_AddNumberToObject(dst,"audit",cost.audit);
        cJSON_AddNumberToObject(dst,"total_us",elapsed);
        auto marks=cJSON_AddArrayToObject(dst,"before");
        for (int i=0;i<cost.n;++i) {
            const auto &a=cost.stages[i];
            add(marks,record({{"depth",number(a.depth)},{"work",number(a.work)},
                              {"audit",number(a.audit)},{"total_us",number(a.us)}}));
        }
        return result;
    }
"""


def sources(dest):
    trial.sources(dest)
    edit = trial.previous.previous.modify
    edit(dest/"continuation.hpp",[
        ("    int work{}, audit{};","    int work{}, audit{};"+STAGES),
        ("        limit+=2;","        limit+=2;\n        cost.entering(limit);")])
    token = "    try {\n        auto plan=continuation::confirm"
    attempt = trial.ATTEMPT.replace("std::optional<Plan>","std::optional<continuation::Plan>")
    attempt = attempt.replace("} else p=resume(cost,s.board,ids,hints);","}")
    edit(dest/"guided.hpp",[
        ("reserve_ids(s,96)","reserve_ids(s,80)"),
        ("l.count<1 || l.count>continuation::depth","(!l.count && mode!=\"reach\") || l.count>continuation::depth"),
        ("    l.score=victory-l.count;","    l.score=l.count ? victory-l.count : 0;"),
        (token,TEST.replace("<attempt>",attempt)+token)])
    edit(dest/"search_checks.cpp",[('if (mode=="confirm" ||','if (mode=="reach" || mode=="confirm" ||')])
    return sha(native.files(dest))


def build(godot,out):
    spec = read(PLAN)
    compare([6400000,250000,[3,5,7,9,11]],[spec[k] for k in ("usec","window","steps")])
    ref = read(TESTED)
    out.mkdir(exist_ok=True)
    src = out/"src"
    if not src.exists(): sources(src)
    with TemporaryDirectory(dir=out) as t:
        compare([ref["rules"],ref["godot"],sources(Path(t)/"rebuild")],
                [rules(),output(godot,"--version"),sha(native.files(src))])
    binaries = {}
    for k in ("checks","sanitized"):
        folder = out/k
        if not folder.exists(): native.build(folder,src,sanitize=k=="sanitized")
        native.checked(folder,src)
        binaries[k] = digest(folder/"build.json")
    return dict(plan=digest(PLAN),release=digest(TESTED),source=sha(native.files(src)),binaries=binaries,
                algorithm=digest(Path(trial.__file__)),prior=digest(trial.PLAN),builder=digest(Path(__file__)))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"): cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    print(build(args.godot,args.out))
