"""Freeze public inputs and measure Dupré's filtered three-ply reference from the project root."""
import argparse
from pathlib import Path
from statistics import median

from dupre_supplement import digest, invoke, load_inputs, move, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_danger import boards, check, protocol
from run_dupre_danger_window import PROBE as WINDOW

ROOT = Path("tools/dupre_native")
SCOPE = ROOT/"scope.json"
PROFILE = "res://tools/dupre_native/profile.gd"
BASE = Path("tools/dupre_danger_results.json")
FILTERED = Path("tools/dupre_danger_window_results.json")


def fingerprint(godot,pool):
    spec = protocol(godot,pool)
    return dict(reference=spec,scope=read(SCOPE),tools={p.name:digest(p) for p in (
        SCOPE,Path(__file__),Path(PROFILE[6:]),Path(WINDOW[6:]),BASE,FILTERED)})


def requests(pool,scope):
    batch = []
    names = scope["timed"]
    for rep in range(3):
        for n in names[rep:]+names[:rep]:
            first = (names.index(n)+rep)%2==0
            for flag in (first,not first):
                batch.append(dict(pool[n],id=f"{n}.{rep}.{int(flag)}",arm="danger",instrument=flag,
                                  depth=3,ms=-1,work=-1,staged=False))
    return batch


def ledger(row):
    """Outer spans partition decision time. Inner spans partition core plus choice calls."""
    s = row["search"]
    p = s["profile"]
    t,c,m = p["spans"],p["calls"],p["core"]
    buckets = m["resolution_by_action_kind"].values()
    primary = sum(item["usec"] for item in buckets)
    count = sum(item["count"] for item in buckets)
    choices = c.get("choice",0)
    require(count==c["move_validation"]+c.get("ability_validation",0)
            and count==c["resolve_total"]+s["extension"]["resolutions"],"Unaccounted primary")
    require(choices==s["promotion_work"]["choices"] and
            count+choices==s["resolutions"]==m["state_copy_count"]==c["clone_and_index_pieces"],
            "Unexpected choice or copy")
    require(c["search_legal"]==c["search_classify"]==c["search_sort"]==s["nodes"]-s["leaves"]
            and m["silent_event_count"]==0,"Invalid generation or event count")
    # The extension includes its static score and all fourth-action calls.
    danger = s["extension"]["elapsed_us"]-p["witness_core_us"]-p["witness_eval_us"]
    costs = dict(generate=t["search_legal"],classify=t["search_classify"],sort=t["search_sort"],
                 evaluate=s["eval_us"],primary=primary,choice=t.get("choice",0),danger_other=danger)
    costs["search_other"] = s["elapsed_us"]-sum(costs.values())
    costs["setup"] = s["setup_us"]
    costs["cpu_other"] = row["elapsed_us"]-sum(costs.values())
    core = dict(validation=t["move_validation"]+t.get("ability_validation",0),
                clone_pieces=t["clone_and_index_pieces"],copy_other=m["state_copy_usec"]-t["clone_and_index_pieces"],
                pass_probe=m["pass_probe_usec"],finish_other=t["finish_action"]-m["pass_probe_usec"])
    core["apply_other"] = primary+costs["choice"]-sum(core.values())
    require(min(costs.values())>=0 and min(core.values())>=0 and sum(costs.values())==row["elapsed_us"],
            "Overlapping or missing time")
    return dict(costs=costs,core=core,primary_count=count,choice_count=choices,
                copies=m["state_copy_count"],pass_probes=m["pass_probe_count"])


def signature(row):
    s = dict(row["search"])
    s.pop("profile",None)
    return sha(stable(dict(search=s,played=row["played"],public=row["public"])))


def summarize(rows,batch,reference):
    require([r["id"] for r in rows]==[b["id"] for b in batch],"Missing sample")
    cases,public = {},{}
    for r,b in zip(rows,batch):
        check([r],[b])
        name = r["id"].split(".")[0]
        s = r["search"]
        frozen = reference[name]
        require(r["public"]==public.setdefault(name,r["public"]),"Changed snapshot")
        require(s["depth"]==3 and (s["value"],s["line"],s["resolutions"],s["skipped"])==
                (frozen["value"],frozen["line"],frozen["window"],frozen["skipped"]),
                "Reference mismatch "+name)
        require(("profile" in s)==b["instrument"] and not s["assumptions"]["samples"],"Arm or RNG mismatch")
        case = cases.setdefault(name,dict(signature=signature(r),snapshot=sha(r["public"]),
                        move=move(r["played"]),value=s["value"],work=s["resolutions"],samples=[]))
        require(signature(r)==case["signature"],"Changed search "+name)
        sample = dict(id=r["id"],elapsed_us=r["elapsed_us"],search_us=s["elapsed_us"],setup_us=s["setup_us"])
        if b["instrument"]: sample.update(ledger(r))
        case["samples"].append(sample)
    for case in cases.values():
        extra = [s for s in case["samples"] if "costs" in s]
        base = [s for s in case["samples"] if "costs" not in s]
        require(len(extra)==len(base)==3,"Missing pair")
        case["median_us"] = median(s["elapsed_us"] for s in base)
        case["profile_us"] = median(s["elapsed_us"] for s in extra)
        total = sum(s["elapsed_us"] for s in extra)
        for part in ("costs","core"):
            case[part+"_pct"] = {k:round(100*sum(s[part][k] for s in extra)/total,3) for k in extra[0][part]}
    return cases,public


def measure(godot,out):
    out.mkdir(exist_ok=True,parents=True)
    require(not any(out.iterdir()),"Use a fresh directory")
    pool = boards(godot,out)
    spec = fingerprint(godot,pool)
    original = read(BASE)["protocol"]
    prior = read(FILTERED)
    require(sha(original)==prior["protocol"] and spec["reference"]["panel"]==original["panel"],
            "Different packed development pool")
    scope = spec["scope"]
    _, packed = load_inputs(check_local=False)
    inputs = {n:pool[n]["position"] for n in scope["timed"]}
    inputs.update({n:packed[n]["position"] for n in scope["rules_only"]})
    spec["inputs"] = sha(inputs)
    save(out/"inputs.json",inputs)
    batch = requests(pool,scope)
    spec["requests"] = sha(batch)
    save(out/"protocol.json",spec)
    print("Frozen",sha(spec),len(batch),"decisions",flush=True)
    rows = invoke(godot,out,"play",batch,script=PROFILE)
    cases,public = summarize(rows,batch,prior["comparison"])
    require(dict(fingerprint(godot,pool),inputs=sha(inputs),requests=sha(batch))==spec,"Changed reference build")
    save(out/"public.json",public)
    save(out/"reference.json",dict(protocol=spec,outputs=sha(rows),cases=cases))
    for n,c in cases.items(): print(n,c["move"],c["work"],c["median_us"],c["costs_pct"],flush=True)


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--out",type=Path,required=True)
    args = ap.parse_args()
    measure(args.godot,args.out.resolve())
