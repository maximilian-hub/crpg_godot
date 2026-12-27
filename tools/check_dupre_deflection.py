"""Check the defense experiment against independent complete root values and the game rules."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import answer
import build_dupre_deflection as trial
from check_dupre_advanced import ARCHIVE
from check_dupre_continuation import driver
import check_dupre_deep_branches as deep
import check_dupre_guided_grants as grant
from check_dupre_native import compare
import dupre_advanced_replay as game
from dupre_forcing import ROOT,clean
from dupre_grants import name,primary
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,sha
from run_dupre_challenger import stable
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp


def inspect(row):
    v = row["deflection"]
    spec = read(trial.PLAN)["limits"]
    for k in ("against","recheck"):
        a = v[k]
        require(0<=a["search"]<=spec["attack"] and 0<=a["audit"]<=spec["verify"] and
                a["project"] in (0,1) and 0<=a["latest"]<=9 and bool(a["latest"])==bool(a["tokens"]),
                "Invalid attack accounting")
        if a["latest"]:
            compare(a["audit"],sum(max(1,-i) for i in a["tokens"]))
            require(a["search"]>0 and a["project"],"Empty proposal")
    require(0<=v["work"]<=spec["alternative"],"Overspent")
    base,second = v["ordinary"],v["candidate"]
    if v["changed"]:
        require(v["against"]["latest"]>0 and v["probes"]>0 and not v["incomplete"] and
                v["recheck"]["latest"]==0 and v["recheck"]["search"]>0 and
                primary(base["line"][0])!=primary(second["line"][0]) and
                0<=base["value"]-second["value"]<=spec["gap"],"Invalid change")
    selected = second if v["changed"] else base
    compare([selected,"none","target","completed"],
            [{k:row[k] for k in ("line","value")},row["verification"],row["stop"],row["status"]])
    return dict(before=name(base["line"][0]),reply=name(base["line"][1]),after=name(row["line"][0]),
                probes=v["probes"],compare=v["work"],attack=v["against"]["search"],
                second=v["recheck"]["search"],latest=v["against"]["latest"],
                other=v["recheck"]["latest"],incomplete=v["incomplete"],changed=v["changed"],
                work=v["work"]+sum(v[k][j] for k in ("against","recheck") for j in ("project","search","audit")))


def rank(exe,cache,b,d,v):
    q = request("scores",b,depth=d)
    exact = integers(answer(exe,digest(exe),dict(q,exact=True),cache))
    compare([d,"none",v["ordinary"]["value"]],[exact["depth"],exact["verification"],exact["value"]])
    best = v["ordinary"]["line"][0]
    second = v["candidate"]["line"][0]
    rows = exact["tables"][-1]
    require(all(r["bound"]=="exact" for r in rows),"Inexact control")
    other = [r for r in rows if primary(r["action"])!=primary(best)]
    matches = [r for r in other if primary(r["action"])==primary(second)]
    value = max(r["value"] for r in other)
    compare([value,{value}],[v["candidate"]["value"],{r["value"] for r in matches}])
    return dict(work=exact["resolutions"],depth=d,rows=sha(rows),second=value,first=exact["value"])


def evidence(godot,out,b,v):
    """Verify every proved reply against the game, including any opposing response."""
    tasks = []
    for k,line in (("against","ordinary"),("recheck","candidate")):
        if v[k]["latest"]:
            tasks.append(dict(id=k,position=b,moves=v[line]["line"][:1],cost=50))
    if not tasks: return {}
    with TemporaryDirectory(dir=out) as folder:
        rows = game.advance(godot,Path(folder)/"answers",tasks)
    jobs,attacks = {},{}
    for row in rows:
        key = row["id"]
        after = clean(row["position"])
        compare([],row["turns"][0]["answers"])
        require(after["current_turn"]!=b["current_turn"] and not after["battle"]["over"],"No opponent")
        path = v["ordinary" if key=="against" else "candidate"]["line"]
        reply = path[1]
        jobs[key] = grant.request(after,[reply])
        attacks[key] = dict(line=[reply],extension_win=dict(v[key],depth=9))
    records = grant.trace(godot,out,jobs,attacks)
    result = {}
    for key,ref in records.items():
        require(not ref["error"],ref["error"])
        cmd = attacks[key]["line"][0]
        p = attacks[key]["extension_win"]
        s = ref["summary"]
        compare([p["latest"],p["audit"],primary(cmd),cmd.get("grant"),cmd.get("promotion")],
                [s["latest"],s["actions"]+s["prompts"],primary(s["roots"][0]["action"]),
                 ref["grants"].get("0"),ref["promotions"].get("0")])
        result[key] = dict(tokens=sha(p["tokens"]),actions=s["actions"],prompts=s["prompts"],
                           leaves=s["leaves"],after=sha(jobs[key]["position"]),game=sha(ref))
    compare(set(result),set(jobs))
    return result


def run(args):
    out = args.out
    build = trial.build(args.godot,out)
    exe = args.build/"engine/checks"
    compare(read(ARCHIVE)["header"]["binary"],digest(exe))
    b = deep.questions(args.root)["white-ten"]["position"]
    q = dict(request("guard",b,9),target=1500000,pace_from=7)
    base = integers(answer(exe,digest(exe),q,out))
    cmd = dict(q)
    del cmd["id"]
    tests = [cmd]+[dict(cmd,fault=i) for i in range(1,6)]
    tests.extend([dict(cmd,work=0),dict(cmd,target=3000000,work=base["resolutions"]),
                  dict(cmd,pace_from=5,target=100000),dict(cmd,depth=7)])
    version = None
    for variant in ("checks","sanitized"):
        rows = integers(stable(driver(out,"search",tests,variant)))
        compare([True],driver(out,"cancel_search",[b],variant))
        compare([dict(status="unsupported")],driver(out,"search",[dict(cmd,fault=6)],variant))
        for row in rows:
            if "deflection" in row: del row["deflection"]["us"]
        if version is None: version = rows
        else: compare(version,rows)
        print(variant,len(rows),"decisions plus two cancellations",flush=True)
    positive = rows[0]
    review = positive["deflection"]
    reference = dict(positive,**review["ordinary"])
    del reference["deflection"]
    compare(base,reference)
    scores = rank(exe,out,b,positive["depth"],review)
    proofs = evidence(args.godot,out,b,review)
    original = ROOT/"refutations-original.json"
    previous = read(original)
    event = previous["events"][trial.ref.panel.QUARTERLY[0]]
    compare([event["after"],previous["results"][event["case"]]["1000000"]["proof"]],
            [proofs["against"]["after"],proofs["against"]["tokens"]])
    summary = []
    for i,row in enumerate(rows[:6]):
        info = inspect(row)
        compare(i==0,info["changed"])
        if i:
            compare(base,{k:v for k,v in row.items() if k!="deflection"})
            compare(i!=2,info["incomplete"])
        summary.append(info)
    for row in rows[6:]: require("deflection" not in row,"Incorrect activation")
    compare([0,0,1,0,126976],[summary[1]["work"],summary[2]["attack"],summary[3]["compare"],
                              summary[4]["second"],summary[5]["second"]])
    with TemporaryDirectory(dir=out) as folder:
        routes = {k:(b,dict(score=x["value"],line=x["line"])) for k,x in
                  (("before",review["ordinary"]),("after",review["candidate"]))}
        game.play_lines(args.godot,Path(folder),routes,set())
    r = dict(build=build,release=digest(exe),judge=digest(grant.TRACE),review=digest(Path(__file__)),
             prior=digest(original),tests=sha(tests),rows=sha(rows),proofs=proofs,scores=scores,
             controls=summary,checks=len(tests)+2,base=base["resolutions"],candidate=review["candidate"])
    stamp(out/"deflect-checked.json",dict(r,check=sha(r)),True)
    print(summary[0],scores,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","out","build"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    run(cli.parse_args())
