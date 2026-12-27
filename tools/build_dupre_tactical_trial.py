"""Join the two positive searches behind one spare-time check in an isolated worker."""
import argparse
from pathlib import Path

import build_dupre_engine as native
import build_dupre_ordered_forecast as previous
from check_dupre_native import compare
from dupre_forcing import ROOT
from dupre_supplement import read,sha

PLAN = ROOT/"tactical.json"

ATTEMPT = """std::optional<Plan> p;
    if (base) {
        if (base->selected.score==victory-base->selected.count) {
            p=confirm(cost,s.board,ids,base->selected,budget);
            if (p) p->confirmed=true;
        }
        if (!p && cost.work<budget && cost.audit<budget) p=discover(cost,s.board,ids);
    } else p=resume(cost,s.board,ids,hints);"""

REPORT = """    if (base) {
        auto ordinary=cJSON_AddObjectToObject(proof,"ordinary");
        cJSON_AddNumberToObject(ordinary,"depth",int(base->iterations.size()));
        cJSON_AddNumberToObject(ordinary,"work",double(base->counts.resolutions));
        cJSON_AddNumberToObject(ordinary,"value",base->selected.score);
        cJSON_AddBoolToObject(ordinary,"confirmed",p.confirmed);
        auto line=cJSON_AddArrayToObject(ordinary,"line");
        for (int i=0;i<base->selected.count;++i) {
            const auto &command=base->selected.moves[i];
            executable::Root choices{};
            choices.promotion=command.promotion;
            choices.grant=command.grant;
            add(line,choices.play(s,command.action));
        }
    }"""


def sources(dest):
    previous.sources(dest)
    change = previous.previous.modify
    change(dest/"guided.hpp",[("constexpr int direct_budget=16384;","constexpr int direct_budget=budget/2;")])
    path = dest/"continuation.hpp"
    code = path.read_text()
    report = code[code.index('    if (base) cJSON_AddItemToObject(proof,"ordinary"'):]
    report = report[:report.index("\n    return result;")]
    declare = "struct Check {"
    change(path,[
        ("bool saved{};","bool saved{}, confirmed{};"),
        (declare,"""inline std::optional<Plan> confirm(Cost &,const Board &,const IdSupply &,const Line &,int);

"""+declare),
        ("for (int amount:amounts) {","""for (int amount:amounts) {
        amount=std::min(amount,budget-cost.work);
        if (amount<=0) break;"""),
        ("auto p=base ? discover(cost,s.board,ids) : resume(cost,s.board,ids,hints);",ATTEMPT),
        (report,REPORT)])
    path.write_text(path.read_text()+'\n#include "guided.hpp"\n')
    return sha(native.files(dest))


def build(godot,out):
    compare(dict(search=63488,direct=31744,verify=63488,extra_us=250000,spare_us=10000),read(PLAN)["limits"])
    return previous.compile_trial(godot,out,sources,PLAN,Path(__file__),Path(previous.__file__))


def stage(godot,out,dest):
    return previous.stage_trial(godot,out,dest,build(godot,out),"com.crpg.dupre.tactical-trial")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"): cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    print(build(args.godot,args.out))
