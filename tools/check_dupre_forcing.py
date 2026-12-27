"""Challenge selective proofs with repeated routes, extra turns and nested human choices."""
import argparse
from collections import Counter
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_dupre_native import compare
import dupre_finish
import dupre_forcing as force
from dupre_native_controls import unit,position
from dupre_supplement import digest,read,require,save,sha
from time_dupre_advanced_regular import stamp


def additions():
    for color,enemy,mask in (("white","black",0),("black","white",7)):
        def man(kind,own,r,c,**kw):
            return unit(kind,color if own else enemy,r^mask,c,has_moved=True,**kw)

        def board(*pieces):
            return position(color,sorted(pieces,key=lambda x:x["coordinate"]))

        # A nonlethal hit can grant the defender two sequential placements.
        # No first or second square may be omitted.
        slime = man("slime_king",False,0,7,max_hp=5,current_hp=2,
                    custom=dict(engulfed_piece={},engulf_turns_remaining=0))
        yield "split."+color,board(slime,man("classic_king",True,7,6),man("knight",True,1,5),
                                   man("rook",True,7,7),man("rook",True,0,0),man("queen",True,4,3))
        # The first capture queues one decision for each army. Later
        # captures in the defense can reverse which owner gets first pick.
        yield "raise."+color,board(man("necromancer_king",True,2,5,max_hp=2,current_cooldown=4),
                                   man("necromancer_king",False,0,7,max_hp=2,current_cooldown=5),
                                   man("knight",False,1,6),man("queen",True,4,6),man("knight",True,3,5))


def jobs():
    positions = dict(dupre_finish.controls(),**dict(additions()))
    return {k:force.general.goal(force.clean(b),b["current_turn"],True,3,limit=512)
            for k,b in positions.items()}


def defective(godot,out,tests,replies):
    bad = []
    for color in ("white","black"):
        for tag in ("split","raise","promote","grant","duplicate"):
            k = tag+"."+color
            tokens = replies[k]["tokens"]
            # In both placement cases the defending prompt precedes the
            # next primary. Promotion and grant interrupt that next primary.
            indices = [1,2] if tag=="split" else [1]
            if tag in ("promote","grant"):
                indices = [tokens.index(-4,2)]
            for at in indices:
                require(tokens[at] < -1,"Missing alternatives in "+k)
                corrupted = tokens.copy()
                corrupted[at] += 1
                bad.append(force.general.question(k+"."+str(at),tests[k],corrupted))
    with TemporaryDirectory(dir=out) as tmp:
        result = force.general.judge(godot,Path(tmp)/"bad",bad)
    reasons = {k:v["error"] for k,v in result.items()}
    compare({"missing alternatives"},set(reasons.values()))
    return reasons


def requests(out,query):
    """Require malformed requests to fail at the boundary rather than change scope."""
    wrong = dict(not_win=dict(win=False),other=dict(side="black" if query["side"]=="white" else "white"),
                 guided=dict(guide=[]),constrained=dict(first=0),negative=dict(limit=-1),
                 not_boolean=dict(reuse=1),flag=dict(cancel="yes"),bad_time=dict(usec=0.5),
                 incomplete=dict(steps=[dict(depth=2,limit=9)]),empty=dict(steps=[]),
                 repeat=dict(steps=[dict(depth=3,limit=511),dict(depth=3,limit=1)]),
                 over=dict(steps=[dict(depth=1,limit=511),dict(depth=3,limit=2)]))
    with TemporaryDirectory(dir=out) as tmp:
        path = Path(tmp)/"malformed.json"
        for label,change in wrong.items():
            save(path,[dict(query,**change)])
            result = subprocess.run([out/"probe"],input=path.read_bytes(),capture_output=True,timeout=30)
            require(result.returncode==1 and result.stderr.strip(),"Did not reject "+label)
    return sorted(wrong)


def check(godot,out):
    version = force.build(godot,out)
    controls = read(force.ROOT/"controls.json")
    compare(version,{k:controls[k] for k in version})
    tests = jobs()
    answers = force.probe(out/"probe",tests)
    compare(answers,force.probe(out/"sanitized",tests))
    checked = force.certify(godot,out,tests,answers)
    compare({"knight.white","knight.black"},set(tests)-set(checked))
    for color,other in (("white","black"),("black","white")):
        compare("unknown",answers["knight."+color]["status"])
        compare(2,checked["retained."+color]["latest"])
        compare({other+"/split":9},checked["split."+color]["answers"])
        compare({other+"/promotion":4},checked["promote."+color]["answers"])
        compare({other+"/movement_type_grant":4},checked["grant."+color]["answers"])
        compare({e+"/raise_dead" for e in (color,other)},set(checked["raise."+color]["answers"]))
    corrupt = defective(godot,out,tests,answers)
    invalid = requests(out,tests["bare.white"])
    stats = Counter()
    for v in checked.values():
        for k in ("actions","leaves","prompts"): stats[k] += v[k]
    stamp(out/"choices.json",dict(version,exam=digest(Path(__file__)),inputs=sha(tests),results=checked,
                                  replies=sha(answers),corrupt=corrupt,invalid=invalid,totals=dict(stats)),True)
    print("Verified",len(checked),"of",len(tests),stats,"rejected",len(corrupt),len(invalid))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("godot","out"): parser.add_argument("--"+arg,type=Path,required=True)
    args = parser.parse_args()
    check(args.godot.resolve(),args.out.resolve())
