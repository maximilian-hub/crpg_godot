"""Paired, serial timing of the first-iteration win check. Packed positions only."""
import argparse
from pathlib import Path

from dupre_supplement import digest, invoke, read, require, save, sha
from grade_dupre_challenger import native
from run_dupre_challenger import build, prepare, stable
from run_dupre_pair_probe import PAIR, validate_pair

PROBE = "res://tools/dupre_win_probe.gd"
CASES = ("win44","race","promotion","charge48","grant_white","quarterly100","italian")
ARMS = ("plain","verify")
LIMITS = (("fixed1",-1,840),("fixed2",-1,840),("seven1",7000,-1),
          ("seven2",7000,-1),("seven3",7000,-1))


def protocol(godot,panel):
    return dict(build=build(godot),panel=sha(panel),cases=list(CASES),arms=list(ARMS),
                limits=[list(t) for t in LIMITS],positions={n:sha(p["position"]) for n,p in panel.items()},
                tools={p.name:digest(p) for p in (Path(__file__),Path(PROBE[6:]),Path(PAIR[6:]))},
                rule="Only win44 and race should qualify. Require the same wins, no false positives, "
                     "fixed-work parity on controls and at least half the median CPU wait saved on each win.")


def schedule(panel,label,ms,work):
    turn = int(label[-1])-1
    return [dict(panel[n],id=n+"."+arm,arm=arm,ms=ms,work=work,staged=False)
            for n in CASES[turn:]+CASES[:turn]
            for arm in (ARMS if (CASES.index(n)+turn)%2==0 else ARMS[::-1])]


def check(rows,batch):
    require([r["id"] for r in rows]==[p["id"] for p in batch],"Incomplete batch")
    for row,p in zip(rows,batch):
        s = row["search"]
        require((p["arm"]=="verify")==("verification" in s),"Trial arm mismatch")
        if s.get("verification")!="won":
            validate_pair(row,p)
            continue
        require(s["execution_matches"] and s["status"]=="completed" and not s["stop"]
                and "pair" not in s and "ordinary" not in row,"Incomplete win")
        require(s["depth"]==s["attempted"]==len(s["iterations"])==1 and
                s["line"]==s["iterations"][0]["line"] and len(s["line"])==1,"Extra depth")
        it = s["iterations"][0]
        require(it["resolutions"]-s.get("promotion_work",{}).get("choices",0)==len(s["root_rows"])==s["legal"]==len(s["last_iteration_started"])
                and s["resolutions"]==it["resolutions"]+1,"Uncharged check or missing root")
        require(p["work"]<0 or s["resolutions"]<=p["work"],"Work limit")
        require(p["ms"]<0 or s["setup_us"]+s["elapsed_us"]<=p["ms"]*1000,"Late proof")
        a = row["played"]
        side = p["position"]["current_turn"]
        require(a["winner"]==a["color"]==side and not a["choices"] and
                dict(a,sampled=False)==s["line"][0],"Unconfirmed execution")
        require(s["value"]==it["score"]==999999 and any(
            r["bound"]=="exact" and r["action"]==native(a) and r["value"]==s["value"]
            for r in s["root_rows"]),"Unproven score")


def indexed(rows):
    return {r["id"]:r for r in rows}


def measure(godot,out):
    out.mkdir(parents=True,exist_ok=True)
    require(not any(out.iterdir()),"Use a fresh directory")
    panel = {p["id"]:p for p in prepare(godot,out) if p["id"] in CASES}
    spec = protocol(godot,panel)
    save(out/"panel.json",panel)
    save(out/"protocol.json",spec)
    for label,ms,work in LIMITS:
        folder = out/label
        folder.mkdir()
        batch = schedule(panel,label,ms,work)
        rows = invoke(godot,folder,"play",batch,script=PROBE)
        check(rows,batch)
        if label=="fixed2":
            require(stable(indexed(rows))==stable(indexed(read(out/"fixed1/play.out"))),
                    "Deterministic repeat changed")
        require(protocol(godot,panel)==spec,"Inputs changed during trial")
        save(folder/"commit.json",dict(inputs=sha(batch),outputs=sha(rows),stable=sha(stable(indexed(rows)))))
        print(label,"locked",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.out.resolve())
