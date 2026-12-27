"""Exercise both parts of the response-planning trial through real CPU games."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import build_dupre_conditional as trial
from check_dupre_forcing_raise import cases
from check_dupre_native import compare
from check_dupre_raise import notation
import dupre_forcing as force
from dupre_grants import primary
from dupre_proofs import goal
from dupre_supplement import digest, invoke, read, require, sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

DRIVER = trial.ROOT/"conditional.gd.in"
REFERENCE = trial.ROOT/"response-checked.json"


def probe(out,jobs,mode,kind="checks"):
    cmd = [out/kind/"checks",mode]
    p = subprocess.run(cmd,input=json.dumps([q["position"] for q in jobs.values()]),capture_output=True,
                       timeout=240,text=True)
    require(not p.returncode and not p.stderr,p.stderr[-500:])
    rows = json.loads(p.stdout)
    compare(len(jobs),len(rows))
    answers = {}
    for key,row in zip(jobs,rows):
        a = row["attack"]
        require(0 <= a["replay"] <= a["work"] <= 4096,"Attempt over budget")
        if a["status"]=="candidate":
            compare(["completed","conditional_win","conditional_win",0,[],a["work"]+a["replay"]],
                    [row[k] for k in ("status","stop","verification","depth","iterations","resolutions")])
            require(0 < a["latest"] <= 3 and a["answers"] and a["tokens"],"Incomplete result")
            compare(a["replay"],sum(max(1,-t) for t in a["tokens"]))
            move, = row["line"]
            a.update(route=move)
        else:
            compare({"attack"},set(row))
            require(a["status"] in ("skip","unknown","unsupported","interrupted","limit") and
                    all(k not in a for k in ("route","answers","tokens")),"Invalid refusal")
        answers[key] = a
    return answers


def verify(godot,out,jobs,rows):
    proven = force.certify(godot,out,jobs,rows)
    for key,r in proven.items():
        native = rows[key]
        compare([r["latest"],r["actions"]+r["prompts"],primary(r["action"])],
                [native["latest"],native["replay"],primary(native["route"])])
        r.update(work=native["work"],replay=native["replay"],responses=native["answers"])
    return proven


def run(godot,out,requests):
    with TemporaryDirectory(dir=out) as temp:
        t = Path(temp)
        version = trial.stage(out,godot,t/"player")
        script = t/"driver.gd"
        script.write_text(DRIVER.read_text().replace("<trial>",str(t/"player")))
        played = integers(invoke(godot,t,"play",requests,script=script))
    return dict(version,controller_test=digest(DRIVER)),played


def regression(godot,out):
    for kind in ("checks","sanitized"):
        trial.binary(out,kind,godot)
    version = trial.verify(out)
    tests = {t["id"]:t for t in cases()}
    positions = {k:goal(t["position"],k,True,3,limit=4096) for k,t in tests.items()}
    probes = {}
    for name in ("plan","ordinary","empty","aborted","expired"):
        probes[name] = probe(out,positions,name)
        compare(probes[name],probe(out,positions,name,"sanitized"))
    certificates = verify(godot,out,positions,probes["plan"])
    for side in positions:
        compare(["candidate","unknown","limit","interrupted","interrupted"],
                [rows[side]["status"] for rows in probes.values()])
        compare(primary(tests[side]["move"]),primary(certificates[side]["action"]))
    reference = read(REFERENCE)
    requests = []
    for side,base in tests.items():
        chosen = reference["decisions"][side]
        for prior in chosen["placements"]:
            for auto in (True,False):
                requests.append(dict(id=f"{side}.{prior}."+("auto" if auto else "manual"),
                                     auto=auto,balanced=auto,position=base["position"],rival=prior,finish=True))
        requests.append(dict(id=side+".abandon",auto=False,balanced=True,position=base["position"],
                             rival=chosen["first"],cancel=True))
    controller,game = run(godot,out,requests)
    compare(version,{k:controller[k] for k in version})
    summary = {}
    for q,r in zip(requests,game):
        side = q["position"]["current_turn"]
        expected = probes["plan"][side]
        compare([q["id"],tests[side]["move"],{k:v for k,v in expected.items() if k!="route"}],
                [r["id"],r["move"],r["attack"]])
        prior = q["rival"]
        first,second = r["picks"]
        compare([["raise_dead",prior],"raise_dead"],[first,second[0]])
        pick = second[1]
        graded = reference["after"][" ".join([side,prior,pick])]
        compare(graded["board"],sha(force.clean(r["after"])))
        policy = reference["decisions"][side]["placements"][prior]
        result = dict(rival=prior,answer=pick,after=graded["board"],status=graded["status"])
        if q.get("cancel"):
            compare([policy["live"],"survives",False],[pick,graded["status"],"winner" in r])
        else:
            option, = [p for p in expected["answers"] if notation(p["prior"])==prior]
            compare([notation(option["target"]),"won",side,"bone_pawn",option["target"],r["move"]["target"]],
                    [pick,graded["status"],r["winner"],r["finish"]["piece_type"],r["finish"]["from"],r["finish"]["target"]])
            compare(r["picks"],r["responses"][:2])
            require(pick in policy["wins"] and len(r["responses"])==4,"Wrong continuation")
            result.update(finish=r["finish"],responses=r["responses"],winner=r["winner"])
        summary[q["id"]] = result
    print(len(summary),"games",sum("winner" in r for r in summary.values()),"wins against recapture",
          {k:[r["work"],r["replay"],r["leaves"]] for k,r in certificates.items()})
    report = dict(controller,regression=digest(Path(__file__)),base_proof=digest(REFERENCE),judge=digest(force.general.JUDGE),
                  questions=sha(requests),proposals=sha(probes),strategies=certificates,games=summary)
    stamp(out/"conditional-checked.json",report,True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    regression(args.godot,args.out)
