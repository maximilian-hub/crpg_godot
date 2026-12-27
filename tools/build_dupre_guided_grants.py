"""Stage grant-aware searches for the forecast experiment outside the installed release."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_engine as native
import build_dupre_packets as earlier
from check_dupre_native import compare
from dupre_advanced_package import TESTED,output,rules
from dupre_forcing import ROOT
from dupre_raise_observer import substitute
from dupre_supplement import digest,read,sha

PLAN = ROOT/"grants.json"
PROBE = ROOT/"forecast_plan.hpp"
PORTABLE = ROOT/"portable.hpp"

RECEIVE = """if (c.kind==Prompt::grant) {
            if (!previous || previous->kind!=Kind::ability || c.caller!=previous->id ||
                c.actor!=previous->side || c.owner!=previous->side || c.caller==c.recipient)
                return false;
            const auto *unit=b.find(c.caller);
            const auto *target=b.find(c.recipient);
            if (!unit || unit->type!=Type::quarterly || unit->side!=c.owner ||
                unit->at!=previous->from || !target || target->at!=previous->to ||
                target->side!=c.owner) return false;
            if (initial) grant=answer.selection;
            ++granted;
            return true;
        }"""

PLAY = """if (grant) {
            const char *names[]={"pawn","knight","bishop","rook"};
            for (int i=0;i<4;++i)
                if (*grant==grant_options[i]) cJSON_AddStringToObject(item,"grant",names[i]);
        }"""

ORDER = """} else if (pick && limits.choices && b.choice.kind==Prompt::grant && ply>0) {
            const auto &hint=limits.choices[ply-1];
            const auto *target=b.find(b.choice.recipient);
            int favored=-1;
            if ((commands==1 || limits.follow) && hint.grant && hint.action.kind==Kind::ability &&
                hint.action.id==b.choice.caller && target && target->at==hint.action.to) {
                for (int i=0;i<n;++i) if (grant_options[i]==*hint.grant) favored=i;
            }
            if (favored>=0) visits.push_back({favored,0});
            // Only the submitted first command must use the advertised choice.
            if (commands>1) for (int i=0;i<n;++i) if (i!=favored) visits.push_back({i,0});
        """


def modify(path,changes):
    src = path.read_text()
    for old,new in changes: src = substitute(src,old,new)
    path.write_text(src)


def sources(dest):
    earlier.sources(dest)
    (dest/"guided.hpp").write_bytes(PROBE.read_bytes())
    token = "if (placement(c.kind))"
    modify(dest/"executable.hpp",[
        ("int placed{}, promoted{};", "int placed{}, promoted{}, granted{};\n    std::optional<Type> grant{};"),
        (token,RECEIVE+"\n        "+token),
        ("return item;",PLAY+"\n        return item;")])
    token = "} else if (pick && executable::placement(b.choice.kind)) {"
    modify(dest/"strategy.hpp",[
        ('#include "executable.hpp"','#include "executable.hpp"\n#include "search.hpp"'),
        ("int promote{};", "int promote{};\n    const dupre::Plan *choices{};"),
        (token,ORDER+token)])
    token = 'cJSON_AddNumberToObject(proof,"promoted",p.choices.promoted);'
    original = (dest/"continuation.hpp").read_text()
    verifier = original[original.index("struct Check {"):original.index("inline bool prove(")]
    modify(dest/"continuation.hpp",[
        ("std::vector<int> route{};", "std::vector<int> route{}, portable{}, outgoing{};"),
        (verifier,PORTABLE.read_text()+"\n"),
        ("Check verifier{cost,b,ids,p};","p.portable=p.route;\n    Check verifier{cost,b,ids,p};"),
        ("number(p.route[k])","number(p.outgoing[k])"),
        (token,token+'\n    cJSON_AddNumberToObject(proof,"granted",p.choices.granted);')])
    modify(dest/"packets.hpp",[
        ("plan.route.size()", "plan.outgoing.size()"),
        ("plan.route.begin()+part.begin","plan.outgoing.begin()+part.begin"),
        ("plan.route.begin()+part.end","plan.outgoing.begin()+part.end")])
    modify(dest/"search_checks.cpp",[
        ('mode=="first" || mode=="guided" || mode=="wide"','mode=="confirm"')])
    return sha(native.files(dest))


def build(godot,out):
    compare(dict(search=63488,first=16384,audit=63488),read(PLAN)["limits"])
    src = out/"src"
    out.mkdir(exist_ok=True)
    if not src.exists(): sources(src)
    release = read(TESTED)
    with TemporaryDirectory(dir=out) as t:
        compare([sources(Path(t)/"check"),release["godot"],release["rules"]],
                [sha(native.files(src)),output(godot,"--version"),rules()])
    versions = {}
    for kind in ("checks","sanitized"):
        path = out/kind
        if not path.exists(): native.build(path,src,sanitize=kind=="sanitized")
        native.checked(path,src)
        versions[kind] = digest(path/"build.json")
    return dict(plan=digest(PLAN),inputs=sha(native.files(src)),compiled=versions,
                method=digest(Path(__file__)),parent=digest(Path(earlier.__file__)),tested=digest(TESTED))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    print(build(args.godot,args.out))
