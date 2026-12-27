"""Check whether either Wraith move allows defeat on the intervening thirteenth turn."""
import argparse
from pathlib import Path

from check_dupre_extended_depth import ARCHIVE as SCREEN
from check_dupre_native import compare
from dupre_proofs import checked, goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from review_dupre_extended_depth import ARMS, ROOT, changes

ARCHIVE = ROOT/"thirteen.json"


def targets(screen,positions):
    compare(screen["positions"],sha(positions))
    answers = {}
    for k,r in changes(screen).items():
        if screen["tests"][k]["group"]!="pursuit": continue
        for arm in ARMS:
            p = positions[r[arm]["board"]]
            defender = r[arm]["actor"]
            require(defender!=p["current_turn"] and not p["battle"]["over"],"Expected attacker")
            # The first action is already reflected in each settled child.
            answers[k+"/"+arm] = goal(p,defender,False,12)
    compare(4,len(answers))
    return answers


def check(godot,grade,finder,out):
    out.mkdir()
    attempts = targets(read(SCREEN),read(grade/"positions.json"))
    answers = propose(finder,attempts)
    save(out/"candidates.json",answers)
    accepted = {k:a for k,a in answers.items() if a["status"]=="candidate"}
    examined = verified(godot,out/"judge",{k:attempts[k] for k in accepted},accepted) if accepted else {}
    proofs = {}
    for k,a in answers.items():
        row = dict(status=a["status"],work=a["work"])
        if k in examined:
            row.update(status="verified",proof=sha(examined[k]),summary=examined[k]["summary"])
        proofs[k] = row
    return dict(screen=digest(SCREEN),script=digest(Path(__file__)),engine=checked(finder),
                inputs=sha(attempts),proofs=proofs)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","grade","finder","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = check(*(getattr(args,k).resolve() for k in paths))
    save(args.out/ARCHIVE.name,result)
    print({k:v["status"] for k,v in result["proofs"].items()})
