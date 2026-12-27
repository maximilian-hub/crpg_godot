"""Use the sandbox's actual first turn for new desktop comparisons. Preserve the older preset tests."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_dupre_native import compare
from dupre_advanced_arena import ROOT
from dupre_advanced_live import clean
from dupre_advanced_package import TESTED,validate
from dupre_book_play import boards
from dupre_supplement import digest,read,require,sha
from run_dupre_wraith_targets import integers
import time_dupre_advanced_regular as regular

PLAN = ROOT/"reset.json"
SCENE = ROOT/"starts.gd.in"
REPORT = ROOT/"reset-starts.json"
SCRIPT = Path(__file__)
FLAG = "initial_cooldown_turn_pending"


def entered(preset,actual):
    """Prove the difference in inputs. Build the new test from the scene, not by patching the old board."""
    expected = deepcopy(preset)
    king, = [p for p in expected["pieces"] if p["color"]=="white" and p["type"].endswith("_king")]
    require(king[FLAG] is True,"Historical preset changed")
    king[FLAG] = False
    result = dict(actual,random_states=preset["random_states"])
    compare(expected,result)
    return result


def identities(reset,fresh):
    """Initial piece IDs may be assigned by placement or square. They must be a bijection."""
    a,b = clean(reset),clean(fresh)
    require(a["last_move"] is None and not a["tile_effects"] and not a["autonomous_entities"],
            "Not a normal first turn")
    ids = [[p["id"] for p in row["pieces"]] for row in (a,b)]
    for group in ids:
        compare(32,len(group))
        compare({f"piece_{i}" for i in range(1,33)},set(group))
    compare(a,dict(b,pieces=[dict(p,id=k) for p,k in zip(b["pieces"],ids[0])]))
    return sum(i!=j for i,j in zip(*ids))


def availability(before,after,quiet):
    compare([before["position"],before["moves"]],[after["position"],after["moves"]])
    compare(quiet,after["position"])
    compare([16,16,16],[len(before["entries"]),len(after["entries"]),len(after["moves"])])
    changes = {}
    for i,(old,now) in enumerate(zip(before["entries"],after["entries"]),1):
        side = "white" if i%2 else "black"
        compare([side,side],[old["side"],now["side"]])
        if old==now: continue
        require(side=="white" and old["cooldown"]==now["cooldown"]+1>=1,"Unexpected timing difference")
        left,right = (Counter(sha(m) for m in entry["legal"]) for entry in (old,now))
        extra = right-left
        lost = left-right
        changes[str(i)] = dict(was=old["cooldown"],now=now["cooldown"],old=len(old["legal"]),
                                current=len(now["legal"]),added=sum(extra.values()),removed=sum(lost.values()),
                                legal=sha([old["legal"],now["legal"]]))
    return dict(changes=changes,commands=sha(before["moves"]),settled=sha(quiet))


def capture(godot,package,jobs):
    manifest = validate(package,godot)
    compare([package.name,manifest["rules"]],[read(TESTED)["release"],read(TESTED)["rules"]])
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        script = folder/"starts.gd"
        script.write_text(SCENE.read_text())
        src,dest = folder/"jobs.json",folder/"out.json"
        regular.stamp(src,jobs,True)
        process = subprocess.run([godot,"--headless","--path",".","--log-file",folder/"run.log",
                    "--script",script,"--",package/"preview.tscn",src,dest],
                    text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
        log = process.stdout
        errors = [s for s in log.splitlines() if any(t in s for t in ("ERROR","DISABLED","INVALID ","leaked"))
                  and 'Condition "ret != noErr"' not in s]
        require(not process.returncode and not errors and "SANDBOX STARTS 64" in log and
                "DUPRE ADVANCED READY "+package.name in log,str(errors[:3])+log[-460:])
        rows = integers(read(dest))
    compare([j["id"] for j in jobs],[r["id"] for r in rows])
    return rows


def signatures():
    return dict(plan=digest(PLAN),script=digest(SCRIPT),scene=digest(SCENE),release=digest(TESTED),
                quiet=digest(regular.PLAN),controls=digest(regular.QUIET),rules=read(TESTED)["rules"])


def build(godot,package,direct,out):
    reference = boards(direct)
    regular_starts,earlier = regular.prepare(godot,direct)
    lines = read(regular.PLAN)["quiet"]
    kings = read(regular.PAIRS)["mirrors"]
    jobs = []
    for a in kings:
        for b in kings:
            pair = a+"."+b
            task = dict(id=pair,white=a,black=b,preset=reference[pair+".start"])
            if a==b: task["quiet"] = regular.line(lines[a])
            jobs.append(task)
    compare(64,len(jobs))
    rows = capture(godot,package,jobs)
    starts,mirrors,order,live = {},{},{},{}
    for row in rows:
        key = row["id"]
        a,b = key.split(".")
        order[key] = identities(row["start"],row["fresh"])
        live[key] = dict(reset=sha(clean(row["start"])),fresh=sha(row["fresh"]))
        for move in ("start","e2e4","d2d4"):
            name = key+"."+move
            starts[name] = entered(reference[name],row[move])
        if a==b:
            mirrors[a] = availability(row["old"],row["live"],regular_starts[a+".quiet"])
    compare([192,8,64],[len(starts),len(mirrors),len(order)])
    record = dict(signatures(),original=earlier,inputs=sha(jobs),snapshot=sha(rows),fixtures=sha(starts),
                  id_changes=dict(Counter(str(n) for n in order.values())),mirrors=mirrors,model=live)
    out.mkdir(exist_ok=True)
    regular.stamp(out/"boards.json",starts,True)
    regular.stamp(out/REPORT.name,record,True)
    return record


def load(out):
    """Only validated captures matching the archived record can seed new games."""
    receipt = read(out/REPORT.name)
    compare(digest(REPORT),digest(out/REPORT.name))
    for k,v in signatures().items(): compare(v,receipt[k])
    starts = read(out/"boards.json")
    compare(sha(starts),receipt["fixtures"])
    return starts


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","package","direct","out"): cli.add_argument("--"+k,required=True,type=Path)
    opt = cli.parse_args()
    record = build(*(getattr(opt,k).resolve() for k in ("godot","package","direct","out")))
    print(record["fixtures"],record["id_changes"])
    for army,board in record["mirrors"].items():
        print(army,[(i,r["added"],r["removed"]) for i,r in board["changes"].items()])
