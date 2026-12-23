"""Verify the Wraith win screen independently of ordering. Keep search disabled."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_frontier import ROOT, build, controls, descendants, fixtures
from dupre_wraith_targets import extra
from probe_dupre_wraith_frontier import ARCHIVE as BASELINE
from run_dupre_native_search import group
from run_dupre_native_settlement import native
from run_dupre_wraith_pursuit import ARCHIVE as PREVIOUS, replay, sources as prior_sources
from run_dupre_wraith_targets import limits, regression, transport

ARCHIVE = ROOT/"checks.json"
ARMS = ("old","filter","simple","hints","sanitized")


def sources():
    files = [ROOT/f for f in ("hints.patch","order.patch","screen.patch","inspect.cpp","oracle.gd")]
    files += [Path("tools")/f for f in ("dupre_wraith_frontier.py","run_dupre_wraith_frontier.py",
              "probe_dupre_wraith_frontier.py","run_dupre_wraith_targets.py")]
    return {str(p):digest(p) for p in [*files,PREVIOUS,BASELINE]}


def primary(row):
    actor = row["initial"]["position"]["current_turn"]
    rival = "black" if actor=="white" else "white"
    return dict(id=row["id"],legal=row["initial"]["legal"],
                prompts=[i for i,t in enumerate(row["roots"]) if t["status"]=="pending"],
                losses=[i for i,t in enumerate(row["roots"]) if t["status"]=="completed" and
                        t["state"]["position"]["battle"]["result"]==rival],
                wins=[i for i,t in enumerate(row["roots"]) if t["status"]=="completed"
                      and t["state"]["position"]["battle"]["result"]==actor])


def counts(reports,truth):
    # Count the first real resolution that supplies a terminal witness.
    # Separately count how early such a move appears in the full move order.
    def first(order,wins):
        return next((i+1 for i,a in enumerate(order) if a in wins),len(order))
    positive = [r for r in reports if r["wins"]]
    return dict(boards=len(reports),actions=sum(r["actions"] for r in reports),
                pending=sum(len(r["prompts"]) for r in reports),winning_boards=len(positive),
                wins=sum(len(r["wins"]) for r in positive),
                found=sum(len(set(r["wins"]).intersection(r["screen"])) for r in positive),
                witnesses=sum(r["witness"]>=0 for r in reports),
                lists=sum(r["active"] for r in reports),candidates=sum(len(r["screen"]) for r in reports),
                checks=sum(r["checks"] for r in reports),
                exhaustive_until_win=sum(first(range(r["actions"]),r["wins"]) for r in reports),
                ordered_until_win=sum(first(r["order"],r["wins"]) for r in positive),
                ranked_first=sum(r["order"][0] in r["wins"] for r in positive),
                fallback=sum(r["fallback"] in r["wins"] for r in positive),
                losses=sum(len(t["losses"]) for t in truth),
                ranked_loss=sum(r["order"][0] in t["losses"] for r,t in zip(reports,truth)),
                fallback_loss=sum(r["fallback"] in t["losses"] for r,t in zip(reports,truth)),
                transcript=sha(reports))


def compare_panel(out, positions, truth, *, deep=False):
    compare(len(positions),len(truth))
    if deep: compare([str(i) for i in range(len(positions))],[r["id"] for r in truth])
    modes = {name:[] for name in ARMS}
    for i in range(0,len(positions),512):
        batch = positions[i:i+512]
        for name in ARMS:
            observed = native(out/name,"children" if deep else "roots",batch)
            for expected,r in zip(truth[i:i+512],observed):
                legal = r.pop("legal")
                compare(expected["legal"],legal,expected["id"])
                for key in ("wins","prompts"): compare(expected[key],r[key],expected["id"]+"."+key)
                compare(list(range(len(legal))),sorted(r["order"]))
                require(set(r["prompts"]).isdisjoint(r["wins"]),"Pending victory")
                require(r["witness"] in [-1,*r["wins"]],"Wrong witness")
                if name!="old":
                    require(set(r["wins"]).issubset(r["screen"]),"Missed win "+expected["id"])
                    compare(bool(r["wins"]),r["witness"]>=0)
            modes[name].extend(observed)
    # Changing the filter must preserve order. Changing the order must
    # preserve the filter, score witnesses and actual frontier work.
    for before,screen,simple,after in zip(modes["old"],modes["filter"],modes["simple"],modes["hints"]):
        compare([before[k] for k in ("order","fallback")],[screen[k] for k in ("order","fallback")])
        for row in (simple,after):
            compare(dict(screen,order=row["order"],fallback=row["fallback"]),row)
    compare(modes.pop("sanitized"),modes["hints"])
    results = {name:counts(reports,truth) for name,reports in modes.items()}
    results.update(inputs=sha(positions),oracle=sha(truth),
                   changed_order=sum(a["order"]!=b["order"] for a,b in zip(modes["old"],modes["hints"])))
    if not deep:
        results["cases"] = {}
        for row,old,simple,new in zip(truth,modes["old"],modes["simple"],modes["hints"]):
            if row["wins"] or row["losses"] or row["id"].split(".")[0] in ("later","survive","too_tough","gap","broken","promotion","split"):
                results["cases"][row["id"]] = dict(actions=new["actions"],wins=new["wins"],losses=row["losses"],prompts=new["prompts"],
                    prior=old["screen"],screen=new["screen"],checks=new["checks"],
                    first=[r["order"][0] for r in (old,simple,new)],
                    fallback=[r["fallback"] for r in (old,simple,new)])
    return results,modes["old"]


def compare_roots(out,rows):
    positions = [r["initial"]["position"] for r in rows]
    results,old = compare_panel(out,positions,[primary(r) for r in rows])
    baseline = read(BASELINE)
    n = baseline["boards"]
    compare(baseline["inputs"],sha(positions[:n]))
    compare(baseline["predictions"],sha([dict(legal=r["initial"]["legal"],order=t["order"],screen=t["screen"])
                                         for r,t in zip(rows[:n],old)]))
    return results


def panels(out,rows,children,truth):
    files = sources()
    prior = read(PREVIOUS)
    compare(prior["sources"],prior_sources())
    data = dict(sources=files,fixtures=sha(controls()))
    data["roots"] = compare_roots(out,rows)
    print("Primary results and previous misses reproduced",flush=True)
    data["children"],_ = compare_panel(out,children,truth,deep=True)
    print("Every distinct public successor checked",flush=True)
    compare(files,sources())
    return data


def check(godot,out,binaries,boards,original,additional,cases,data):
    prior = read(PREVIOUS)
    compare(prior["build"]["source"],binaries["old"]["source"])
    data["build"] = binaries
    # The older worker suite already has first.white and first.black.
    # Names are diagnostic only. Never merge two boards into one ticket.
    rows = original+additional+[dict(r,id="frontier."+r["id"]) for r in cases]
    names = {r["id"] for r in rows}
    require(len(names)==len(rows) and names.isdisjoint(extra()),"Duplicate worker control")
    for key,panel in (("reference",original),("extended",additional),("cases",cases)):
        data[key] = replay(out/"replay",panel)
        if key in prior: compare(prior[key],data[key])
    print("Full transcripts matched, including reactions",flush=True)
    data["limits"] = limits(out,boards,rows)
    data["transport"] = transport(godot,out,rows)
    data["regression"] = regression(godot,out,boards)
    compare(prior["regression"],data["regression"])
    compare(data["sources"],sources())
    save(out/"checks.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    print("Refusals, six-king regression and worker checks passed",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    folder = args.out.resolve()
    require(Path.cwd() not in folder.parents and folder!=Path.cwd(),"Use a new temporary directory")
    folder.mkdir()
    engine = str(args.godot.resolve())
    compiled = build(engine,folder)
    base,a,b,c = fixtures(engine,folder)
    public = descendants(a+b+c)
    expected = group(engine,folder/"deep",[dict(id=str(i),position=p) for i,p in enumerate(public)],
                     "res://"+str(ROOT/"oracle.gd"))
    data = panels(folder,a+b+c,public,expected)
    check(engine,folder,compiled,base,a,b,c,data)
