"""Offline paired promotion searches. Use packed development fixtures only."""
import argparse
from pathlib import Path

from dupre_supplement import digest, invoke, read, require, save, sha
from run_dupre_challenger import build, prepare, stable
from run_dupre_pair_probe import PAIR, validate_pair
import run_dupre_win_probe as immediate

PROBE = "res://tools/dupre_promotion_probe.gd"
ORACLE = "res://tools/dupre_promotion_oracle.gd"
SMALL = tuple(f"{kind}_{side}" for kind in ("knight","queen","escape") for side in ("white","black"))
CASES = SMALL + ("grant_white","grant_black","promotion","race","win44","italian","gambit")
ARMS = ("plain","choices")
COMBINED_CASES = CASES + ("quarterly100",)
COMBINED_ARMS = ("choices","combined")
COMBINED_PROBE = "res://tools/dupre_combined_probe.gd"
LIMITS = (("fixed1",-1,840),("fixed2",-1,840),("seven1",7000,-1),
          ("seven2",7000,-1),("seven3",7000,-1))


def protocol(godot,panel,combined=False):
    spec = dict(build=build(godot),panel=sha(panel),cases=list(CASES),arms=list(ARMS),
                limits=[list(t) for t in LIMITS],positions={n:sha(p["position"]) for n,p in panel.items()},
                tools={p.name:digest(p) for p in (Path(__file__),Path(PROBE[6:]),Path(PAIR[6:]),Path(ORACLE[6:]))},
                rule="Require both knight wins through CPU play. Keep queen or rook wins, king escapes, "
                     "grants, pawn race and immediate wins. Count promotion options against work. "
                     "Report cost on non-promotion boards separately. Win shortcut off.")
    if combined:
        spec.update(cases=list(COMBINED_CASES),arms=list(COMBINED_ARMS),
                    rule="Keep both direct wins, all eight controls including actual follow-ups, "
                         "corrected race and survive impact. Same fixed searches until verified victory. "
                         "Halve median waits on both direct wins. Report ordinary cost and depth separately.")
        for path in (COMBINED_PROBE[6:],immediate.PROBE[6:],immediate.__file__):
            spec["tools"][Path(path).name] = digest(Path(path))
    return spec


def schedule(panel,label,ms,work,combined=False):
    turn = int(label[-1])-1
    cases,arms = (COMBINED_CASES,COMBINED_ARMS) if combined else (CASES,ARMS)
    return [dict(panel[n],id=n+"."+arm,arm=arm,ms=ms,work=work,staged=False)
            for n in cases[turn:]+cases[:turn]
            for arm in (arms if (cases.index(n)+turn)%2==0 else arms[::-1])]


def check_combined(rows,batch):
    require([r["id"] for r in rows]==[p["id"] for p in batch],"Incomplete batch")
    for row,p in zip(rows,batch):
        a = row["played"]
        retained = not a["winner"] and a["next"]==a["color"]
        require(retained==("follow" in row) and p["arm"] in COMBINED_ARMS,"Retained turn mismatch")
        for turn in ([row,row["follow"]] if retained else [row]):
            s = turn["search"]
            require(turn["id"]==p["id"]+("" if turn is row else ".follow"),"Wrong follow-up")
            require(("verification" in s)==(p["arm"]=="combined"),"Win check leakage")
            w = s["promotion_work"]
            require(0<=s["policy_choices"]<=w["choices"]<=s["resolutions"] and
                    w["choices"]-s["policy_choices"]+w["pruned"]<=4*w["prompts"],"Prompt budget")
            req = dict(p,id=turn["id"])
            if s.get("verification")=="won":
                immediate.check([turn],[dict(req,arm="verify")])
            else:
                promotion = dict(s)
                promotion.pop("verification",None)
                check([dict(turn,search=promotion)],[dict(req,arm="choices")])


def check(rows,batch):
    require([r["id"] for r in rows]==[p["id"] for p in batch],"Incomplete batch")
    for row,p in zip(rows,batch):
        s = row["search"]
        require((p["arm"]=="choices")==("promotion_work" in s),"Arm leakage")
        require("verification" not in s and row["played"]["color"]==p["position"]["current_turn"],
                "Win check or wrong actor")
        if "promotion_work" in s:
            w = s["promotion_work"]
            require(0<=w["choices"]<=s["resolutions"] and
                    0<=w["pruned"]<=4*w["prompts"],"Invalid prompt cost")
        # The shared pair validator checks the native route. Validate the
        # extra option before normalizing to its primary move representation.
        if "pair" in s:
            pair = dict(s["pair"])
            for key,field in (("prior","ordinary"),("alternative","played")):
                action = dict(pair[key]["action"])
                if "promotion" in action:
                    option = action.pop("promotion")
                    a = row[field]
                    require(a["choices"][0]==dict(kind="promotion",owner=a["color"],option=option),
                            "Wrong plan in partial comparison")
                pair[key] = dict(pair[key],action=action)
            row = dict(row,search=dict(s,pair=pair))
        validate_pair(row,p)


def commitment(rows,batch):
    return dict(inputs=sha(batch),outputs=sha(rows),stable=sha(stable({r["id"]:r for r in rows})))


def measure(godot,out,combined=False):
    out.mkdir(parents=True,exist_ok=True)
    require(not any(out.iterdir()),"Use a fresh directory")
    panel = {p["id"]:p for p in prepare(godot,out) if p["id"] in (COMBINED_CASES if combined else CASES)}
    spec = protocol(godot,panel,combined)
    save(out/"panel.json",panel)
    save(out/"protocol.json",spec)
    oracle = invoke(godot,out,"grade",[dict(id=n,position=panel[n]["position"]) for n in SMALL],script=ORACLE)
    save(out/"oracle.json",dict(results=sha(oracle)))
    for label,ms,work in LIMITS:
        folder = out/label
        folder.mkdir()
        batch = schedule(panel,label,ms,work,combined)
        rows = invoke(godot,folder,"play",batch,script=COMBINED_PROBE if combined else PROBE)
        (check_combined if combined else check)(rows,batch)
        commit = commitment(rows,batch)
        if label=="fixed2":
            require(commit["stable"]==read(out/"fixed1/commit.json")["stable"],"Fixed work divergence")
        require(protocol(godot,panel,combined)==spec,"Inputs changed during trial")
        save(folder/"commit.json",commit)
        print(label,len(rows),"locked",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--combined",action="store_true")
    args = parser.parse_args()
    measure(args.godot,args.out.resolve(),args.combined)
