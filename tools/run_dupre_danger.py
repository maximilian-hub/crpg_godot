"""Freeze the panel before comparing the combined player with a lethal fourth-action check."""
import argparse
from pathlib import Path

from dupre_supplement import digest, invoke, read, require, save, sha
from run_dupre_challenger import build, prepare, stable
from run_dupre_horizon import LIMITS
from run_dupre_promotions import check_combined, commitment
from test_dupre_danger_controls import PANEL, LOCK

PROBE = "res://tools/dupre_danger_probe.gd"
ARMS = ("combined","danger")
ORDINARY = ("giant22","debate33","italian","gambit")
REGRESSIONS = ("cannon158","wraith42","charge48","quarterly100","knight_white","grant_black","win44","race")
SMALL = tuple(f"{kind}_{hp}_{side}" for kind in ("block","net","stun")
              for hp in (1,2) for side in ("white","black"))
CASES = SMALL + ORDINARY + REGRESSIONS
RULES = dict(
    small="Score all moves holding through four decisions. Track immediate losses separately. "
          "Report by motif, HP and side. Verify the losing setup for any failure.",
    ordinary="Immediate survival only. Report completed depth, work, overruns and time at equal depth.",
    cannon158="Hold all opposing setups. Same independent four-action grader as the original pilot.",
    wraith42="Immediate safety only. Report queen outcome separately, no preference.",
    quarterly100="Survive to impact.", charge48="Immediate safety.",
    retained="Convert the knight promotion and grant through actual consecutive play.",
    direct="Verify both direct wins from a complete first iteration.",
    gate="Seek new saves in at least two timed repeats confirmed uncapped. No new avoidable immediate "
         "loss or false terminal. Keep experimental for timing uncertainty, new losses or gains only "
         "on known regressions. A fourth action adds no completed depth. Recheck timed disagreements "
         "at matched work. No M4 credit.")


def boards(godot,out):
    refs = read(PANEL)
    require(sha(refs)==LOCK and set(refs)==set(SMALL),"Changed rules controls")
    pool = {p["id"]:p for p in prepare(godot,out)}
    # No oracle results, targets, replay descriptions or comments enter play.
    return {n:(dict(position=refs[n]["position"],context=dict(seed=90210))
               if n in refs else {k:pool[n][k] for k in ("position","context")}) for n in CASES}


def protocol(godot,panel):
    paths = [Path(__file__),PANEL]+[Path("tools")/p for p in (
        "dupre_danger_probe.gd","dupre_terminal_leaf.gd","dupre_combined_probe.gd",
        "dupre_promotion_probe.gd","dupre_win_probe.gd","dupre_pair_probe.gd",
        "dupre_danger_controls.gd","test_dupre_danger_controls.py","run_dupre_promotions.py",
        "run_dupre_win_probe.py","run_dupre_pair_probe.py","run_dupre_horizon.py")]
    return dict(build=build(godot),tools={p.name:digest(p) for p in paths},
                panel=sha(panel),cases=list(CASES),arms=list(ARMS),depth=3,rules=RULES,
                positions={n:dict(position=sha(p["position"]),actor=p["position"]["current_turn"],
                                  context=sha(p["context"]),seed=p["context"]["seed"]) for n,p in panel.items()},
                limits=[list(t) for t in LIMITS])


def schedule(panel,label,ms,work):
    turn = int(label[-1])-1 if label!="full" else 0
    return [dict(panel[n],id=n+"."+arm,arm=arm,ms=ms,work=work,depth=3,staged=False)
            for n in CASES[turn:]+CASES[:turn]
            for arm in (ARMS if (CASES.index(n)+turn)%2==0 else ARMS[::-1])]


def check(rows,batch):
    check_combined(rows,[dict(p,arm="combined") for p in batch])
    shallow = {}
    for r,p in zip(rows,batch):
        require(p["arm"] in ARMS,"Unknown arm")
        for turn in [r,r["follow"]] if "follow" in r else [r]:
            s = turn["search"]
            x = s["extension"]
            require(0<=x["lists"]<=x["tested"] and 0<=x["wins"]<=x["lists"],"Bad screen counts")
            done = sum(x[k] for k in ("wins","nonwins","pending","random"))
            require(done<=x["resolutions"]<=done+int(bool(s["stop"])) and
                    x["resolutions"]+s["promotion_work"]["choices"]<=s["resolutions"],"Extension budget")
            if p["arm"]=="combined" or s["attempted"]<3:
                require(not any(x.values()),"Extension ran early or in baseline")
            if p["ms"]==p["work"]==-1:
                require(not s["stop"] and (s["depth"]==3 or s["verification"]=="won"),"Incomplete full run")
            for it in s["iterations"]:
                line = it["line"]
                d = it["depth"]
                if turn is r and d<=2:
                    key = (r["id"].split(".")[0],d)
                    require(shallow.setdefault(key,stable(it))==stable(it),"Different shallow results")
                if len(line)>d:
                    require(d==3 and len(line)==4 and x["wins"] and not any(a["sampled"] for a in line)
                            and not line[-1]["choices"] and line[-1]["winner"]==line[-1]["color"]
                            and it["score"]==(999996 if line[-1]["color"]==line[0]["color"] else -999996),
                            "Unconfirmed fourth action")


def measure(godot,out):
    out.mkdir(parents=True,exist_ok=True)
    require(not any(out.iterdir()),"Use a fresh directory")
    panel = boards(godot,out)
    spec = protocol(godot,panel)
    save(out/"panel.json",panel)
    save(out/"protocol.json",spec)
    print("Frozen",len(panel),"positions",sha(spec),flush=True)
    for label,ms,work in LIMITS:
        folder = out/label
        folder.mkdir()
        batch = schedule(panel,label,ms,work)
        rows = invoke(godot,folder,"play",batch,script=PROBE)
        check(rows,batch)
        commit = commitment(rows,batch)
        if label=="fixed2":
            require(commit["stable"]==read(out/"fixed1/commit.json")["stable"],"Changed fixed decisions")
        require(protocol(godot,panel)==spec,"Build changed during trial")
        save(folder/"commit.json",commit)
        print(label,len(rows),"locked",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.out.resolve())
