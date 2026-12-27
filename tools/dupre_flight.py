"""Shared Split change in staged controllers, Godot forecasts and native searches."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_engine import ROOT as ENGINE,build,checked,files
from build_dupre_horizon import replace
from build_dupre_variant import RESCUE as SUPPORTED
from check_dupre_native import compare
from dupre_engine_cases import resource
from dupre_grants import LINES,check_prompt
from dupre_supplement import digest,read,require,save,sha
from run_dupre_native_search import group
from run_dupre_wraith_targets import integers

ROOT = ENGINE/"flight"
POLICY = ROOT/"response.gd"
PATCH = ROOT/"controller.patch"
PLAN = ROOT/"plan.json"
BASE = Path("scripts/ai/slime_split_policy.gd")
BODY = ROOT/"exit.inc"
TOOL = Path(__file__)


def revise(src):
    path = src/"judgment.cpp"
    text = path.read_text()
    a = text.index("Square split_square(")
    b = text.index("\n} // namespace",a)
    core = text[a:b]
    point = "    auto score = [&](const Placement &a, const Placement &other) {"
    core = replace(core,point,BODY.read_text().rstrip()+"\n"+point)
    core = replace(core,"                const bool capture = victim->hp <= 1;",
                   """                const bool capture = victim->hp <= 1;
                if (capture && king(victim->type)) wins = true;""")
    expression = "best + threat*(immediate ? 0.02 : 0.15) + 0.1*(a.quiet + other.quiet)"
    core = replace(core,"        return "+expression+";","        return value;")
    core = replace(core,"        view.cells[a.at] = 0;", """        const double value = """+expression+""";
        if (flight && !wins && value < -50.0 && value > flight_score && has_exit()) {
            flight_score = value;
            exit = a.at;
        }
        view.cells[a.at] = 0;""")
    core = replace(core,"    return pick;","""    // A lethal direct attack is -100. The strongest nonwinning
    // pawn capture is worth at most 12, plus small placement terms.
    return !wins && exit != absent && best < -50.0 ? exit : pick;""")
    path.write_text(text[:a]+core+text[b:])
    return sha(files(src))


def line_source():
    code = replace(LINES.read_text(),"var old_policy := false",
                   'const Response := preload("'+resource(POLICY)+'")\nvar old_policy := false')
    for expr in ("s,c","next.state,next.state.pending_choice"):
        code = replace(code,"Backend.policy_option("+expr+")","Response.forecast("+expr+")")
    return code


def advance(godot,folder,jobs):
    folder.mkdir(exist_ok=True)
    script = folder/"flight.gd"
    script.write_text(line_source())
    rows = []
    for i in range(0,len(jobs),96):
        rows.extend(integers(group(godot,folder/("flight"+str(i)),jobs[i:i+96],str(script))))
    compare([q["id"] for q in jobs],[r["id"] for r in rows])
    for q,r in zip(jobs,rows):
        compare(len(q["moves"]),len(r["turns"]))
        for m,t in zip(q["moves"],r["turns"]): check_prompt(m,t)
        compare(q["position"]["random_states"],r["position"]["random_states"])
        compare(r["position"]["battle"]["result"],r["result"])
    return rows


def replay(godot,folder,lines):
    jobs = [dict(id=k,position=p,moves=t["line"],cost=50) for k,(p,t,_) in lines.items()]
    answers = advance(godot,folder,jobs)
    for row in answers: compare(int(lines[row["id"]][1]["score"]),row["score"],row["id"])
    return dict(inputs=sha(jobs),results=sha(answers),lines=len(answers),grade=sha(line_source()),
                commands=sum(r["work"] for r in answers))


def layout(book,trial):
    _,_,origin = players(book)
    opt,guard = [checked(trial/k,trial/"src") for k in ("engine","guard")]
    require("-fsanitize=address,undefined" in guard["drivers"]["checks"]["flags"],"Missing instrumented trial")
    with TemporaryDirectory() as tmp:
        src = Path(tmp)/"src"
        shutil.copytree(book/"src",src)
        compare(origin["source"],sha(files(src)))
        expected = revise(src)
    compare([expected]*2,[opt["source"],guard["source"]])
    version = dict(source=expected,parent=origin["source"],worker=opt["worker"]["library"],
                   files={str(p.relative_to(ENGINE.parent.parent) if p.is_absolute() else p):digest(p)
                          for p in (TOOL,PLAN,BASE,SUPPORTED,BODY,POLICY,PATCH,LINES)},
                   primary=opt["drivers"]["checks"]["binary"],guard=guard["drivers"]["checks"]["binary"])
    return version


def verified(book,trial):
    data = layout(book,trial)
    compare(data,read(trial/"flight.json"))
    return data


def assemble(godot,book,trial):
    trial.mkdir()
    players(book)
    shutil.copytree(book/"src",trial/"src")
    src = trial/"src"
    revise(src)
    build(trial/"engine",src,godot=godot)
    build(trial/"guard",src,sanitize=True)
    save(trial/"flight.json",layout(book,trial))
    return verified(book,trial)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","trial")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    print(assemble(*(getattr(args,k).resolve() for k in paths))["source"])
