"""Public development boards and controls for the offline Arakne experiment."""
from dupre_native_controls import position, unit
from dupre_native_depth import DEPTH

COVERAGE = DEPTH.parent/"coverage"
INVENTORY = "res://tools/dupre_native/coverage/inventory.gd"
BRANCHES = "res://tools/dupre_native/coverage/branches.gd"
OPENINGS = ("italian","gambit")


def controls():
    rows = []
    for side,other,home in (("white","black",7),("black","white",0)):
        def add(label, enemy, *pieces, disabled=False, at=(3,3), **fields):
            spider = unit("arakne_king",side,*at,current_hp=2,max_hp=2,**fields)
            board = position(side,sorted([spider,enemy,*pieces],key=lambda u:u["coordinate"]),disabled)
            rows.append(dict(id=label+"_"+side,position=board))

        far = unit("classic_king",other,7-home,4)
        # The same final square can castle, Skitter or have several routes.
        add("castle",far,unit("rook",side,home,0),unit("rook",side,home,7),at=(home,4))
        for hp in (1,2):
            # Disable ordinary damage. Only Spike Burst can win the one-HP case.
            add("spike"+str(hp),unit("classic_king",other,2,3,current_hp=hp,max_hp=2),attack_power=0)
        rival = unit("necromancer_king",other,7-home,4,current_cooldown=3)
        # Erasing the bishop shifts the caster in the piece array. The
        # opponent owns the reaction and its summon can be next to Arakne.
        add("raise",rival,unit("bishop",other,2,2),unit("pawn",side,4,4))
        add("waiting",far,unit("queen",other,3,2),current_cooldown=1)
        add("disabled",rival,unit("rook",other,2,2),disabled=True,current_cooldown=1)
    return rows


def request(name, board, depth=5, work=-1, ms=-1):
    return dict(id=name, position=board, depth=depth, work=work, ms=ms, witness=True)


def objective(name, board):
    # A narrowly defined tactical test. Neither opening has a preferred move.
    win = name.startswith(("knight_", "queen_")) or name=="race"
    horizon = 1 if name=="race" else 4 if name=="cannon158" else 2
    return dict(id=name,position=board,win=win,horizons=[horizon])


def notation(a):
    from dupre_supplement import coordinate, move
    tag = move(a)
    if len(a["path"])==2:
        tag = tag[:2]+"-"+coordinate(a["path"][0])+"-"+tag[2:]
    return tag+("="+a["promotion"] if "promotion" in a else "")


def complete(s, depth):
    return (s["status"]=="completed" and not s["stop"] and s["depth"]==depth and
            len(s["iterations"])==depth and bool(s["line"]))


def early_win(s):
    return (s["status"]=="completed" and s["verification"]=="won" and not s["stop"]
            and s["depth"]==1 and len(s["line"])==1 and s["value"]==999999)


def check_play(t,row,expected):
    from check_dupre_native import compare
    from dupre_supplement import require
    from time_dupre_native_depth import raw
    name = t["id"]
    compare(t["position"],row["public"],name+".public")
    s = row["search"]
    require(row["id"]==name and s["execution_matches"] and s["legal"]==len(expected["tables"][0])
            and s["stop"] in ("","work","clock"),"Incomplete execution "+name)
    require(row["elapsed_us"]>=s["setup_us"]+s["elapsed_us"] and
            s["elapsed_us"]==s["call_us"]+s["prepare_us"]+s["return_us"],"Invalid spans")
    if s["stop"]=="clock":
        require(t["ms"]>=0 and s["depth"]<t["depth"],"Unexpected deadline")
        compare(expected["iterations"][:s["depth"]],raw(s)["iterations"])
    else:
        compare({k:v for k,v in expected.items() if k!="tables"},raw(s),name)
        if s["stop"]=="work":
            require(t["work"]==s["resolutions"],"Wrong cap")
        else:
            require(complete(s,t["depth"]) or early_win(s),"Unfinished result")
    if name.startswith(("knight_","queen_")) and not s["stop"]:
        follow = row["follow"]["search"]
        require(early_win(follow) and follow["execution_matches"] and s["line"][1:]==follow["line"],
                "Retained win failed")


def route_key(a):
    # Use this only inside one position. Color is the current actor.
    return (a["piece_id"],a["kind"],tuple(a["from"]),tuple(a["target"]),
            tuple(map(tuple,a["path"])),a.get("promotion"))


def opening_requests(branch):
    from dupre_supplement import move, require
    tasks = {}
    for x in branch["samples"][0]["steps"]:
        p = x["state"]["position"]
        action = x["command"]["action"]
        key = move(action)
        require(x["status"]=="completed" and p["current_turn"]!=action["color"] and
                not p["battle"]["over"] and key not in tasks, "Invalid Classic child")
        tasks[key] = request(key,p)
    return tasks
