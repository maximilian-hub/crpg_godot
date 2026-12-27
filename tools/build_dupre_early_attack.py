"""Move a single 7m verification earlier in Maximum, in a separate test worker."""
import argparse
from pathlib import Path

import build_dupre_tactical_trial as prior
from check_dupre_native import compare
from dupre_forcing import ROOT
from dupre_supplement import read,sha

PLAN = ROOT/"early.json"

# Controls in the native checks executable only. A worker accepts none
# of these inputs, including the one that simulates cancellation.
FAULTS = """    int fault=0;
    if (tables && cJSON_GetObjectItemCaseSensitive(v,"fault")) {
        fault=limit(v,"fault",1,4);
        cJSON_DeleteItemFromObjectCaseSensitive(v,"fault");
    }
"""

INTERCEPT = """    std::optional<std::string> proof;
    std::atomic<bool> interrupted{false};
    if (fault==2 || fault==3) limits.cancel=&interrupted;
    int checked=0;
    std::int64_t extra_us=0;
    continuation::Cost cost{};
    if (!exact && !memory && !opening && limits.witness && limits.work==-1 && ms>=0 &&
        limits.depth==9 && limits.target==1500000 && limits.pace_from==7 && fault!=4) {
        limits.review=[&](const Search &complete) {
            if (checked) return false;
            checked=int(complete.iterations.size());
            auto before=Clock::now();
            if (fault==2) interrupted=true;
            proof=continuation::attempt(s,ids,limits,&complete,nullptr,&cost,fault==1);
            if (fault==3 && proof) interrupted=true;
            extra_us=std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-before).count();
            return bool(proof);
        };
    }
"""

# Never count a failed or abandoned check as a deeper iteration, and
# never charge the ordinary search for a second attempt after a miss.
OUTPUT = """    auto result=Writer{s}.write(r,tables);
    if (checked) cJSON_AddItemToObject(result.get(),"early",record({
        {"depth",number(checked)},{"search",number(cost.work)},{"audit",number(cost.audit)},
        {"us",number(extra_us)}}));
    return print(result);"""


def sources(dest):
    prior.sources(dest)
    edit = prior.previous.previous.modify
    edit(dest/"search.hpp",[
        ("#include <optional>","#include <optional>\n#include <functional>"),
        ("struct Limits {","struct Search;\nstruct Limits {"),
        ("std::atomic<bool> *searched = nullptr;","""std::atomic<bool> *searched = nullptr;
    std::function<bool(const Search &)> review{};""")])
    stop = "if (enough(depth) || depth == limits.depth) { vary(depth); break; }"
    edit(dest/"search.cpp",[(stop,stop+"""
            if (limits.review && depth>=5 && depth<limits.pace_from &&
                line.count && line.score==victory-line.count) {
                const bool solved=limits.review(out);
                poll();
                if (solved) break;
            }""")])
    edit(dest/"continuation.hpp",[
        ("const Search *base, const cJSON *hints) try {","""const Search *base, const cJSON *hints,
                                         Cost *observed=nullptr, bool expire=false) try {"""),
        ("    Cost cost{now+window,limits.cancel};","""    Cost local{};
    Cost &cost=observed ? *observed : local;
    cost=Cost{expire ? now : now+window,limits.cancel};""")])
    wire = dest/"search_wire.cpp"
    hint = '    Document memory(cJSON_DetachItemFromObjectCaseSensitive(v,"carry"),cJSON_Delete);'
    search = "    const auto r = search(s.board,ids,limits);"
    edit(wire,[(hint,FAULTS+hint),(search,INTERCEPT+search),
        ("    if (!exact && !memory) {","""    if (proof && r.stop==Stop::none) return *proof;
    if (!exact && !memory && !checked && fault!=4) {"""),
        ("    return print(Writer{s}.write(r,tables));",OUTPUT)])
    return sha(prior.native.files(dest))


def build(godot,out):
    plan = read(PLAN)
    compare([read(prior.PLAN)["limits"],dict(depth=9,target=1500000,pace_from=7)],
            [plan["limits"],plan["pace"]])
    return prior.previous.compile_trial(godot,out,sources,PLAN,Path(__file__),Path(prior.__file__))


def stage(godot,out,dest):
    return prior.previous.stage_trial(godot,out,dest,build(godot,out),"com.crpg.dupre.early-trial")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"): cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    print(build(args.godot,args.out))
