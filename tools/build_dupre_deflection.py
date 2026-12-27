"""Build a separate desktop worker that can reconsider a refuted choice."""
import argparse
from pathlib import Path

import build_dupre_engine as native
import check_dupre_refutations as ref
from check_dupre_native import compare
from dupre_forcing import ROOT
from dupre_supplement import read,sha

PLAN = ROOT/"deflect.json"
SOURCE = ROOT/"deflect.hpp"

DATA = """struct Attack {
    int project{}, work{}, audit{}, latest{};
    std::vector<int> tokens{};
};
struct Review {
    Line original{}, backup{};
    Attack first{}, second{};
    Total work{}, us{};
    int probes{};
    bool incomplete{}, changed{};
};

"""

MESSAGE = """        if (r.review) {
            const auto &v=*r.review;
            auto attack=[](const Attack &a) {
                Node tokens=list();
                for (int i:a.tokens) add(tokens,number(i));
                return record({{"search",number(a.work)},{"audit",number(a.audit)},
                    {"project",number(a.project)},{"latest",number(a.latest)},{"tokens",tokens}});
            };
            auto first=record({{"value",number(v.original.score)},{"line",line(v.original)}});
            auto second=record({{"value",number(v.backup.score)},{"line",line(v.backup)}});
            cJSON_AddItemToObject(dst,"deflection",record({
                {"ordinary",first},{"candidate",second},
                {"against",attack(v.first)},{"recheck",attack(v.second)},
                {"probes",number(v.probes)},{"work",number(v.work)},{"us",number(v.us)},
                {"incomplete",cJSON_CreateBool(v.incomplete)},{"changed",cJSON_CreateBool(v.changed)}}));
        }
"""

TEST = """    int fault=0;
    if (tables && cJSON_GetObjectItemCaseSensitive(v,"fault")) {
        fault=limit(v,"fault",1,6);
        cJSON_DeleteItemFromObjectCaseSensitive(v,"fault");
    }
"""


def sources(dest):
    ref.sources(dest)
    edit = ref.order.previous.modify
    (dest/SOURCE.name).write_bytes(SOURCE.read_bytes())
    edit(dest/"search.hpp",[
        ("struct Limits {","struct Limits {\n    int fault=0;\n    std::atomic<bool> *interrupt=nullptr;"),
        ("struct Search {",DATA+"struct Search {\n    std::optional<Review> review{};")])
    edit(dest/"search.cpp",[
        ('#include "search.hpp"','#include "search.hpp"\n#include "guided.hpp"'),
        ("};\n} // namespace\n",'};\n#include "deflect.hpp"\n} // namespace\n'),
        ("        engine.run();","        engine.run();\n        reconsider(engine);")])
    # An inconclusive search can still be examined, but never treat an
    # unsupported branch or failed audit as a clean run on the backup.
    edit(dest/"guided.hpp",[
        ("forcing::Verdict::unsupported)\n            return {};",
         "forcing::Verdict::unsupported)\n            throw Halt{};"),
        ("            return plan;\n        return {};",
         "            return plan;\n        throw Halt{};")])
    edit(dest/"search_checks.cpp",[('else if (mode == "cancel")','else if (mode == "cancel_search")')])
    edit(dest/"search_wire.cpp",[
        ("        auto steps = cJSON_AddArrayToObject",MESSAGE+"        auto steps = cJSON_AddArrayToObject"),
        ('    Document memory(cJSON_DetachItemFromObjectCaseSensitive(v,"carry"),cJSON_Delete);',
         TEST+'    if (cJSON_GetObjectItemCaseSensitive(v,"carry")) throw std::invalid_argument("carry");'),
        ("    Limits limits;","    Limits limits;\n    limits.fault=fault;"),
        ("    limits.cancel = cancel;","""    std::atomic<bool> interrupted{false};
    limits.cancel = cancel;
    if (fault==6) {
        limits.cancel=&interrupted;
        limits.interrupt=&interrupted;
    }"""),
        ("""    if (!exact && memory) {
        if (auto reply = continuation::attempt(s,ids,limits,nullptr,memory.get())) return *reply;
    }
""",""),
        ("""    if (!exact && !memory) {
        if (auto reply = continuation::attempt(s,ids,limits,&r,nullptr)) return *reply;
    }
""","")])
    return sha(native.files(dest))


def build(godot,out):
    compare(dict(attack=126976,verify=63488,alternative=1000000,spare_us=20000,extra_us=1250000,gap=10),
            read(PLAN)["limits"])
    return ref.order.compile_trial(godot,out,sources,PLAN,Path(__file__),Path(ref.__file__))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"): cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    print(build(args.godot,args.out))
