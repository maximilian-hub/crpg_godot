"""Certify a longest defense with separate upper and lower bounds on survival."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_engine import build, checked, files
from build_dupre_horizon import ROOT, layout, replace
from check_dupre_horizon import ARCHIVE as LIMITS
from check_dupre_native import compare
from dupre_supplement import digest, read, save, sha

LABEL = "longest_defense"
PLAN = ROOT/"delay.json"
BODY = ROOT/"delay.inc"
LAST = ROOT/"last.json"


def edit_search(s):
    # Keep the winning strategy verifier intact. Its usual player must
    # submit the selected opening. For a defeat the adversary must win
    # against *all* our first choices. For delay, our first choice is fixed.
    head,rest = s.split("    struct Strategy {",1)
    portion,end = rest.split("    bool verify_strategy(",1)
    portion = replace(portion,"        Total allowance;","""        Total allowance;
        Goal objective = Goal::win;

        Total &spent() {
            return objective == Goal::win ? engine.out.strategy_work : engine.out.defense_work;
        }""")
    portion = replace(portion,"            const auto side = engine.root.actor;","""            const auto root_side = engine.root.actor;
            const auto enemy = root_side == Side::black ? Side::white : Side::black;
            const bool hold = objective == Goal::delay;
            const auto side = objective == Goal::defeat ? enemy : root_side;""")
    portion = replace(portion,"""            if (primary && b.result != Result::ongoing) return won(b.result,side);
            if ((primary && ply >= line.count) || commands >= 32) return false;""",
    """            if (primary && b.result != Result::ongoing)
                return hold ? !won(b.result,enemy) : won(b.result,side);
            if (primary && ply >= line.count-int(hold)) return hold;
            if (commands >= 32) return false;
            // A prompt of the proving side would need a controller answer.
            // Decline it here. Opposing prompts are enumerated in full.
            if (!primary && objective != Goal::win && c.owner == side) return false;""")
    portion = replace(portion,"const bool last = pick &&","const bool last = !hold && pick &&")
    portion = replace(portion,"(commands ? count : 1)","(commands || !pick ? count : 1)")
    portion = replace(portion,"if (!commands && (line.moves[0].grant.has_value()",
                      "if (!commands && objective == Goal::win && (line.moves[0].grant.has_value()")
    compare(2,portion.count("++engine.out.strategy_work;"))
    compare(2,portion.count("engine.out.strategy_work >= allowance"))
    portion = portion.replace("++engine.out.strategy_work;","++spent();")
    portion = portion.replace("engine.out.strategy_work >= allowance","spent() >= allowance")
    s = head+"    enum class Goal { win, defeat, delay };\n    struct Strategy {"+portion
    s += "    bool verify_strategy("+end
    point = "    bool verify(const Line &line) {"
    s = replace(s,point,BODY.read_text()+"\n"+point)
    call = "            if (limits.retained_wins && verify_strategy(line,depth)) break;"
    return replace(s,call,call+"\n            if (limits.retained_wins && verify_defense(line,depth)) break;")


def revise(src,*,last=False):
    path = src/"search.hpp"
    v = path.read_text()
    point = "    Total strategy_work{};"
    v = replace(v,point,point+"\n    Total defense_work{};\n    std::vector<int> force, delay;")
    path.write_text(replace(v,"reply_win, strategy_win };","reply_win, strategy_win, longest_defense };"))
    path = src/"search.cpp"
    body = edit_search(path.read_text())
    if last:
        body = replace(body,"line.count < 2 || line.count > 6","line.count != 2")
        body = replace(body,"const Total fuel = std::clamp<Total>(ordinary/4,64,65536);",
            """// One defense and a winning reply normally cost two
        // commands per root. Allow spare checks and the selected move.
        const Total minimum = 4*static_cast<Total>(legal.size()) + 1;
        const Total fuel = std::clamp<Total>(std::max(ordinary/4,minimum),64,65536);""")
    path.write_text(body)
    path = src/"search_wire.cpp"
    text = replace(path.read_text(),'"reply_win","strategy_win"};','"reply_win","strategy_win","longest_defense"};')
    point = "        if (r.strategy_work)"
    path.write_text(replace(text,point,"""        if (r.defense_work) cJSON_AddNumberToObject(dst,"defense_work",r.defense_work);
        if (r.verification == Verification::longest_defense) {
            cJSON_AddNumberToObject(dst,"defeat_in",r.selected.count);
            cJSON_AddNumberToObject(dst,"force_size",r.force.size());
            cJSON_AddNumberToObject(dst,"delay_size",r.delay.size());
            if (tables) {
                auto force = cJSON_AddArrayToObject(dst,"force");
                for (int v : r.force) add(force,number(v));
                auto delay = cJSON_AddArrayToObject(dst,"delay");
                for (int v : r.delay) add(delay,number(v));
            }
        }
"""+point))
    return sha(files(src))


def prepare(source,dest,*,last=False):
    shutil.copytree(source,dest)
    return revise(dest,last=last)


def version(book,previous,trial,*,last=False):
    parent = layout(previous,book)
    compare(read(LIMITS)["build"],parent)
    src = trial/"src"
    with TemporaryDirectory() as tmp:
        expected = prepare(previous/"src",Path(tmp)/"src",last=last)
    normal,guard = (checked(trial/k,src) for k in ("engine","guard"))
    compare([expected,expected],[normal["source"],guard["source"]])
    return dict(parent=parent["sources"]["source"],source=expected,limits=digest(LIMITS),
                normal=normal["drivers"]["checks"],guard=guard["drivers"]["checks"],
                worker=normal["worker"]["library"],plan=digest(PLAN),implementation=digest(BODY),
                script=digest(Path(__file__)),last=digest(LAST) if last else "")


def verified(book,previous,trial):
    known = read(trial/"delay.json")
    report = version(book,previous,trial,last=bool(known.get("last")))
    compare(report,known)
    return report


def assemble(godot,book,previous,trial,*,last=False):
    compare(read(LIMITS)["build"],layout(previous,book))
    trial.mkdir()
    src = trial/"src"
    prepare(previous/"src",src,last=last)
    build(trial/"engine",src,godot=godot)
    build(trial/"guard",src,sanitize=True)
    save(trial/"delay.json",version(book,previous,trial,last=last))
    print(verified(book,previous,trial)["source"])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","previous","trial")
    cli.add_argument("--last",action="store_true",help="Only the final reply, with a root-sized allowance")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    assemble(*(getattr(args,k).resolve() for k in keys),last=args.last)
