"""Play alternative replies only after the public challenger panel is locked."""
import argparse
from pathlib import Path

from dupre_supplement import digest, invoke, move, read, require, save, sha
from grade_dupre_challenger import LIVE, compact
from run_dupre_challenger import build, committed, play
from run_dupre_planning_exam import engine

BRANCH = "res://tools/dupre_challenger_lines.gd"
REPLIES = {"mortar119": [["@b3e3", "e5d6", "d6f4"], ["e5d6"]],
           "promotion": [["f3f2"], ["h8h7"]], "cannon158": [["b6b8"]]}


def scenarios(panel, runs, live):
    # One intervention per distinct actual timed root, not a second chance to
    # predict. Use the pre-existing incumbent as a separate mortar control.
    paths = {}
    for label,rows in runs.items():
        if not label.startswith("seven"): continue
        for r in rows:
            if r["id"] in REPLIES:
                paths["challenger",r["id"],sha(r["played"])] = r["played"]
        for r in live["runs"][label]:
            if r["id"] == "mortar119":
                paths["live",r["id"],sha(r["path"])] = r["path"]
    items = {}
    for (arm,name,key),a in paths.items():
        for replies in REPLIES[name]:
            tag = ".".join((arm,name,key[:12],replies[0]))
            items[tag] = dict(id=tag, position=panel[name]["position"], replies=replies, actions=[a])
    return items


def deeper(godot, folder, panel, runs):
    # Identify a clock miss without crediting the extra time to the timed
    # opponent. Verify the entire shared prefix of completed iterations.
    requests = [dict(panel[name],work=-1,ms=-1,depth=depth,staged=False)
                for name,depth in [("wraith42",3),("cannon158",4)]]
    rows = play(godot,folder/"uncapped",requests)
    result = {}
    checks = []
    for r in rows:
        name = r["id"]
        for label,batch in runs.items():
            if not label.startswith("seven"): continue
            prior = next(t for t in batch if t["id"]==name)
            for a,b in zip(prior["search"]["iterations"],r["search"]["iterations"]):
                require(all(a[k]==b[k] for k in ("line","score","resolutions","nodes","cutoffs")),
                        "Different search before interruption")
        result[name] = compact(r)
        checks.append(dict(id=name,position=panel[name]["position"],played=r["played"],
                           category="queen20" if name=="wraith42" else "original"))
        print("Clock removed",name,result[name]["depth"],result[name]["move"],r["elapsed_us"],flush=True)
    for proof in invoke(godot,folder,"grade",checks):
        result[proof["id"]]["immediate"] = proof
    return result


def run(godot,out,folder):
    spec, playable, runs = committed(godot,out)
    folder.mkdir(parents=True)
    panel = {p["id"]:p for p in playable}
    live = read(LIVE)
    require(live["build"]["runtime"] == spec["build"]["runtime"], "Different live version")
    items = scenarios(panel,runs,live)
    uncapped = deeper(godot,folder,panel,runs)
    a = uncapped["cannon158"]["played"]
    tag = "uncapped.cannon158."+sha(a)[:12]+".b6b8"
    items[tag] = dict(id=tag,position=panel["cannon158"]["position"],actions=[a],replies=["b6b8"])
    result = {k:dict(turns=[]) for k in items}
    play_through(godot,folder,spec,panel,items,result)
    save(folder/"lines.json",dict(protocol=sha(spec), live=digest(LIVE), runner=digest(Path(__file__)),
                                 branch=digest(Path(BRANCH[6:])), lines=result,uncapped=uncapped))


def evasion(godot,out,folder):
    # Post-hoc stress test. Preserve both decisions through the first answer
    # to the shot. Change only Black's next reply and play to impact again.
    spec,playable,_ = committed(godot,out)
    panel = {p["id"]:p for p in playable}
    original = read(folder/"lines.json")
    require(original["protocol"]==sha(spec) and original["branch"]==digest(Path(BRANCH[6:])), "Changed experiment")
    items, result = {}, {}
    for tag,r in original["lines"].items():
        if not tag.endswith(".@b3e3"): continue
        require(len(r["line"])>=3 and r["turns"][0]["played"]==r["line"][2],"Missing shot response")
        items[tag] = dict(id=tag,position=panel["mortar119"]["position"],actions=r["line"][:3:2],
                          replies=["@b3e3","b3b4","e5d6"])
        result[tag] = dict(turns=r["turns"][:1])
    require(len(items)==2,"Expected two mortar arms")
    dest = folder/"evasion"
    dest.mkdir()
    play_through(godot,dest,spec,panel,items,result)
    for r in result.values():
        require(move(r["line"][3]).split("=")[0]=="b3b4","Cannon did not evade")
    save(dest/"lines.json",dict(original=sha(original),runner=digest(Path(__file__)), lines=result))


def escapes(godot,out,folder):
    # The b4 evasion walked into a queen capture. Independently enumerate
    # all replies surviving one White turn under the existing prompt policy.
    spec,playable,_ = committed(godot,out)
    panel = {p["id"]:p for p in playable}
    original = read(folder/"lines.json")
    require(original["protocol"]==sha(spec) and original["branch"]==digest(Path(BRANCH[6:])), "Changed experiment")
    tag, = [k for k in original["lines"] if k.startswith("challenger.") and k.endswith(".@b3e3")]
    r = original["lines"][tag]
    prefix = dict(id=tag,position=panel["mortar119"]["position"],actions=r["line"][:3:2],replies=["@b3e3"])
    dest = folder/"escapes"
    dest.mkdir()
    start, = invoke(godot,dest,"grade",[prefix],script=BRANCH)
    require(start["line"]==r["line"][:3],"Different shot response")
    fixture = dest/"escape.json"
    save(fixture,dict(schema="crpg_dupre_fixed_work_fixture",source=dict(record="mortar119",frame=119),
                      position=start["position"]))
    audit = engine(godot,dest,fixture,"last-defense")["roots"]
    require(audit and all(a["status"] in ("survives","lost") and not a["failed"] for a in audit),
            "Unresolved defense")
    items, result = {}, {}
    for row in audit:
        if row["status"]!="survives": continue
        reply = move(row["action"])
        name = tag+"."+reply
        items[name] = dict(prefix,id=name,replies=["@b3e3",reply,"e5d6"])
        items[name]["actions"] = prefix["actions"].copy()
        result[name] = dict(turns=r["turns"][:1])
    if items: play_through(godot,dest,spec,panel,items,result)
    for key,v in result.items():
        require(move(v["line"][3]).split("=")[0]==key.split(".")[-1],"Defense changed")
    save(dest/"lines.json",dict(original=sha(original),runner=digest(Path(__file__)),audit=audit,lines=result))


def play_through(godot,folder,spec,panel,items,result):
    final_checks = []
    for i in range(4):
        stage = folder/str(i)
        stage.mkdir()
        frames = invoke(godot,stage,"grade",list(items.values()),script=BRANCH)
        pending = {"live":[], "challenger":[]}
        for frame in frames:
            tag = frame["id"]
            arm, name = tag.split(".")[:2]
            request = items[tag]
            record = result[tag]
            record.update({k:frame[k] for k in ("line","winner","projectile","landed")})
            if frame["winner"] or frame["landed"] or len(request["actions"]) > len(request["replies"]):
                require(not frame["projectile"] or frame["landed"] or frame["winner"], "Missing impact")
                if name=="cannon158" and len(record["turns"])==1:
                    final_checks.append(dict(id=tag,position=record.pop("after_reply"),
                                             played=record["turns"][0]["played"],category="original"))
                print(tag,[move(a) for a in frame["line"]],frame["winner"] or "alive",flush=True)
                del items[tag]
                continue
            original = panel[name]
            ctx = dict(original["context"])
            ctx["own_actions"] = ctx.get("own_actions",[]) + request["actions"]
            ctx["settled_history"] = (ctx.get("settled_history",[]) + frame["own_history"])[-12:]
            # No challenge labels or suggested actions enter a decision.
            if name=="cannon158": record["after_reply"] = frame["position"]
            pending["live" if arm=="live" else "challenger"].append(dict(id=sha(tag),position=frame["position"],context=ctx,ms=7000,
                                     work=4096 if arm=="live" else -1,depth=original["depth"],staged=False))
        if not items: break
        for arm,requests in pending.items():
            if not requests: continue
            dest = stage/arm
            if arm=="live":
                dest.mkdir()
                rows = invoke(godot,dest,"play",requests)
            else:
                rows = play(godot,dest,requests)
            for r in rows:
                tag = next(k for k in items if sha(k) == r["id"])
                items[tag]["actions"].append(r["played"])
                turn = compact(r) if arm=="challenger" else dict(played=r["played"], elapsed_us=r["elapsed_us"],
                    status=r["performance"]["selected_status"],work=r["performance"]["work_units_started"])
                result[tag]["turns"].append(turn)
    require(not items and build(godot)==spec["build"], "Incomplete interventions or build changed")
    if final_checks:
        for proof in invoke(godot,folder/"uncapped","grade",final_checks):
            result[proof["id"]]["immediate"] = proof


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--evade",action="store_true",help="Use the locked first answers in an existing report")
    modes.add_argument("--escapes",action="store_true",help="Try every immediately surviving Cannon reply")
    args = parser.parse_args()
    experiment = escapes if args.escapes else evasion if args.evade else run
    experiment(args.godot,args.out.resolve(),args.report.resolve())
