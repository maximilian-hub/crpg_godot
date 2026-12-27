"""Independent Godot reaction replay and targeted controls for the rescue trial."""
from collections import Counter
from pathlib import Path
from random import Random

from build_dupre_variant import RESCUE
from check_dupre_native import compare
from check_dupre_raise import CHOICES, expand, flip, model, probe
from dupre_engine_cases import group,resource
from dupre_grants import LINES, check_prompt
from dupre_native_controls import position,unit
from dupre_raise_observer import substitute
from dupre_supplement import sha
from run_dupre_wraith_targets import integers

MODULE = Path(__file__)
SEED = 231207
PRIORITY = 409600


def line_source():
    # Point both the reported variation and the exhaustive test at the
    # same rule. Keep the original test script intact and fail on drift.
    source = substitute(LINES.read_text(),"var old_policy := false",
                        'const Shield := preload("'+resource(RESCUE)+'")\nvar old_policy := false')
    for call in ("s,c","next.state,next.state.pending_choice"):
        source = substitute(source,"Backend.policy_option("+call+")","Shield.forecast("+call+")")
    return source


def advance(godot,out,jobs):
    rows = []
    out.mkdir(exist_ok=True)
    path = out/"rescue-lines.gd"
    path.write_text(line_source())
    for i in range(0,len(jobs),96):
        rows.extend(integers(group(godot,out/("rescue"+str(i)),jobs[i:i+96],str(path))))
    compare([q["id"] for q in jobs],[r["id"] for r in rows])
    for q,r in zip(jobs,rows):
        compare(len(q["moves"]),len(r["turns"]))
        for move,t in zip(q["moves"],r["turns"]): check_prompt(move,t)
        compare(r["position"]["battle"]["result"],r["result"])
        compare(q["position"]["random_states"],r["position"]["random_states"])
    return rows


def replay(godot,out,lines):
    jobs = [dict(id=k,position=p,moves=t["line"],cost=50) for k,(p,t,_) in lines.items()]
    rows = advance(godot,out,jobs)
    for r in rows: compare(int(lines[r["id"]][1]["score"]),r["score"],r["id"])
    answers = Counter(a["owner"]+"/"+a["kind"] for r in rows for t in r["turns"] for a in t["answers"])
    return dict(inputs=sha(jobs),outcomes=sha(rows),oracle=sha(line_source()),
                lines=len(rows),commands=sum(r["work"] for r in rows),answers=dict(answers))


def controller_source(controller):
    text = substitute(CHOICES.read_text(),"var player := ChessCpuPlayer.new()","var player := Guard.new()")
    text = substitute(text,"var p := Survey.choices(s,ch)",
                      "var p := Survey.choices(s,ch)\n\tp.updated = Shield.survey(s,ch)")
    text += '\nconst Shield := preload("'+resource(RESCUE)+'")\n'
    text += 'const Guard := preload("'+str(controller/"guard.gd")+'")\n'
    return text


def reactions(godot,folder,controller,tasks):
    path = folder/"reactions.gd"
    path.write_text(controller_source(controller))
    trees = expand(godot,folder,tasks,str(path))
    observations = model(godot,folder,tasks,trees,str(path))
    return trees,observations


def edge():
    """An apparently useful pawn on the final rank disappears on placement."""
    pieces = [unit("rook","black",0,0),unit("necromancer_king","white",0,7,max_hp=2),
              unit("bishop","black",1,4),unit("knight","white",2,2),unit("classic_king","black",7,7)]
    move = {"piece_id":pieces[3]["id"],"piece_type":"knight","color":"white","kind":0,
            "from":[2,2],"target":[1,4],"path":[[1,4]]}
    return dict(id="last_rank",position=position("white",pieces),move=move)


def controls():
    armed = []
    for label,options in (("granted",dict(type="bishop",granted_movement_types=["rook"])),
                          ("stunned",dict(stunned=True,stun_timer=2)),
                          ("unarmed",dict(attack_power=0))):
        q = probe(label,"queen",True)
        v, = [a for a in q["position"]["pieces"] if a["coordinate"]==[0,5]]
        v.update(options)
        armed.append(q)
    second = unit("rook","black",7,7)
    knight = unit("knight","black",6,7)
    armed.extend([edge(),probe("crossed","queen",True,[second]),probe("jump","queen",True,[knight])])
    # A ready Arakne can threaten a proposed pawn. Retain the original
    # penalty independently of successful direct blocking.
    spider = probe("spike","queen",True)
    source, = [a for a in spider["position"]["pieces"] if a["type"]=="classic_king"]
    source.update(type="arakne_king",max_hp=2,current_hp=2,coordinate=[3,6])
    spider["position"]["pieces"].sort(key=lambda a:a["coordinate"])
    armed.append(spider)
    for i in (1,2):
        forced = probe("two_"+str(i),"queen",True)
        blocker = unit("bishop","black",2,5,granted_movement_types=["rook"],attack_power=i)
        forced["position"]["pieces"].append(blocker)
        forced["position"]["pieces"].sort(key=lambda a:a["coordinate"])
        armed.append(forced)
    return armed+[dict(flip(t),id=t["id"]+"_flip") for t in armed]


def randomized(count=96):
    rng = Random(SEED)
    result = []
    for i in range(count):
        task = probe("sample_"+str(i),rng.choice([None,"rook","queen"]),True,
                     hp=rng.randint(1,2),power=rng.randint(0,3))
        pieces = task["position"]["pieces"]
        # Keep two choices available even in a crowded position.
        blocked = {tuple(p["coordinate"]) for p in pieces}|{(4,5),(5,3)}
        free = [(r,c) for r in range(8) for c in range(8) if (r,c) not in blocked]
        for r,c in rng.sample(free,rng.randint(0,23)):
            who = rng.choice(["black","white"])
            kind = rng.choice(["rook","queen","bishop","knight"])
            movement = rng.sample(["rook","bishop","pawn","knight"],rng.choice([0,0,1,2]))
            stun = rng.choice([0,0,0,0,1,2])
            pieces.append(unit(kind,who,r,c,granted_movement_types=movement,stunned=bool(stun),
                               stun_timer=stun,has_moved=True,attack_power=rng.randint(0,3)))
        pieces.sort(key=lambda a:a["coordinate"])
        result.append(task if i%2==0 else flip(task))
    return result
