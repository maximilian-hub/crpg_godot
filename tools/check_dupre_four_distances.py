"""Challenge exact four-piece distances with Godot and the earlier outcomes."""
import argparse
from collections import Counter
from pathlib import Path
from random import Random

from check_dupre_native import compare
import check_dupre_lessons as practice
import check_dupre_lessons_transfer as held
import dupre_classic_four as graph
import dupre_four_answers as game
from dupre_supplement import digest,read,require,save,sha

PLAN = graph.ROOT/"checks.json"
ARCHIVE = graph.ROOT/"review.json"
PLAYERS = ("previous","lookup","center","learned")


def sign(v):
    return (v>0)-(v<0)


def original(panel,extra,later):
    training = practice.lessons.development(panel,extra)
    test = held.verify_set(later)
    controls = practice.previous()
    controls["learned"] = read(practice.ARCHIVE)["choices"]
    for arm in PLAYERS: compare(set(training),set(controls[arm]))
    review = read(held.ARCHIVE)["cases"]
    compare(set(test),set(review))
    groups = {}
    for label,pool in (("development",training),("confirmation",test)):
        for k,q in pool.items():
            models = {p:controls[p][k] for p in PLAYERS} if label=="development" else review[k]["players"]
            groups[label+"/"+k] = label,q,models
    compare(1121,len(groups))
    return groups


def challenge(godot,out,tables,items):
    verdicts,summaries = {},{}
    for label in ("development","confirmation"):
        summaries[label] = {k:Counter() for k in PLAYERS}
    def judge(k,d,options):
        label,meta,models = items[k]
        compare(meta["root"],sign(d),k)
        previous = {game.name(c["action"]):c for c in meta["choices"]}
        compare(sorted(previous),sorted(options),k)
        for move,(distance,action,_) in options.items():
            v = previous[move]
            compare(v["action"],action,k)
            lo,hi = v["bounds"]
            require(lo<=sign(distance)<=hi,"Contradicted earlier bound "+k+"/"+move)
        details = {}
        for arm in PLAYERS:
            r = models[arm]
            v = options[r["move"]][0]
            compare(previous[r["move"]]["bounds"],r["bounds"])
            kept = sign(d)==sign(v)
            actual = "kept" if kept else "miss"
            status = r["status"]
            if status!="unknown": compare(status,actual,k)
            counts = summaries[label][arm]
            counts[actual] += 1
            counts["optimal"] += int(v==d)
            counts["uncertain_to_"+actual] += int(status=="unknown")
            if not kept:
                counts["win_to_hold" if not v else "win_to_loss" if d else "hold_to_loss"] += 1
            if kept and d>0: counts["extra_plies_on_wins"] += v-d
            details[arm] = v
        verdicts[k] = dict(root=d,optimal=[name for name,(v,_,_) in options.items() if v==d],choices=details)
    checks = game.inspect(godot,out,tables,{k:t["position"] for k,(_,t,_) in items.items()},judge)
    differences = {}
    for label in summaries:
        results = Counter()
        for k,v in verdicts.items():
            if items[k][0]!=label: continue
            kept = [sign(v["choices"][arm])==sign(v["root"]) for arm in ("previous","learned")]
            results["both" if all(kept) else "repaired" if kept[1] else "spoiled" if kept[0] else "neither"] += 1
        differences[label] = results
    print("Earlier bounds",checks["counts"],differences,flush=True)
    return dict(inputs=sha(items),checks=checks,panels=summaries,differences=differences,values=verdicts)


def promote(tag,reverse):
    def make(kind,side,r,c):
        color = game.COLORS[int(reverse)^side]
        return game.unit(kind,color,7-r if reverse else r,c,has_moved=True)
    pieces = [make("classic_king",0,3,0),make("classic_king",1,5,7),
              make(game.TYPES[tag[0]],0,1,5),make("pawn",1,6,2)]
    return game.position(game.COLORS[not reverse],sorted(pieces,key=lambda u:u["coordinate"]))


def sample(tables,report):
    plan = read(PLAN)
    compare(list(graph.FAMILIES),plan["families"])
    rng = Random(plan["seed"])
    choices,quotas,starts = {},{},{}
    for tag in graph.FAMILIES:
        group = report["families"][tag]["data"]
        cells = tables[tag]
        for mode,field,reverse in (("win","first",False),("loss","last",True)):
            key = tag+"/"+mode
            p = game.decode(tag,group[field],reverse)
            v = game.value(tables,p)
            compare(group["longest_win"] if not reverse else -group["longest_loss"],v,tag)
            choices[key] = starts[key] = p
        goal = {d:4 for d,n in [(1,"wins"),(0,"holds"),(-1,"losses")] if group[n]}
        found,seen = Counter(),set()
        for _ in range(200000):
            if found==goal: break
            i = rng.randrange(len(cells))
            v = cells[i]
            s = sign(v)
            if (v==graph.INVALID or (v==1 and group["longest_win"]>1) or
                found[s]>=goal.get(s,0) or i in seen): continue
            seen.add(i)
            p = game.decode(tag,i,bool(found[s]%2))
            compare(v,game.value(tables,p),tag)
            mirror = dict(p,pieces=[dict(m,coordinate=[m["coordinate"][0],7-m["coordinate"][1]])
                                    for m in p["pieces"]])
            compare(v,game.value(tables,mirror),tag)
            key = tag+"/sample/"+str(s)+"/"+str(found[s])
            choices[key] = p
            choices[key+"/mirror"] = mirror
            found[s] += 1
        quotas[tag] = {str(d):[found[d],n] for d,n in goal.items()}
        if tag.endswith("P"):
            for rev in (False,True): choices[tag+"/promotion/"+str(int(rev))] = promote(tag,rev)
    return choices,quotas,starts


def play(godot,out,tables,starts):
    current = dict(starts)
    lines = {}
    while current:
        following = {}
        def choose(k,d,options):
            p = current[k]
            require(d!=0,"Playing a theoretical draw")
            record = lines.setdefault(k,dict(initial=d,chooses=p["current_turn"],moves=[],changes=[]))
            compare(abs(record["initial"]),len(record["moves"])+abs(d),k)
            move,action,q = next((m,a,s) for m,(v,a,s) in options.items() if v==d)
            record["moves"].append(move)
            if abs(d)==1:
                compare(1,d,k)
                actor = record["chooses"]
                winner = actor if record["initial"]>0 else game.COLORS[actor=="white"]
                compare([True,winner],[q["battle"]["over"],q["battle"]["result"]],k)
                record["winner"] = winner
            else:
                require(not q["battle"]["over"] and game.three.back(game.value(tables,q))==d,k)
                following[k] = q
            if "promotion" in action or len(q["pieces"])<len(p["pieces"]):
                record["changes"].append(dict(ply=len(record["moves"]),promotion=action.get("promotion",""),
                                              remaining=len(q["pieces"])))
        data = game.inspect(godot,out,tables,current,choose)
        yield data,lines
        current = following


def review(godot,book,source,distances,trade,later,panel,extra,out):
    proof = graph.verify(book,source,distances,trade,later)
    out.mkdir(exist_ok=True)
    cells = game.tables(distances,source,proof)
    positions,quota,starts = sample(cells,proof)
    def test(k,d,options):
        if "/promotion/" in k:
            require(sum("promotion" in m for _,m,_ in options.values())>=4,"Missing promotion choices")
    fresh = game.inspect(godot,out,cells,positions,test)
    print("New sample",fresh["counts"],flush=True)
    history = challenge(godot,out,cells,original(panel,extra,later))
    stages,total,finished = [],Counter(),{}
    for checks,finished in play(godot,out,cells,starts):
        stages.append(checks)
        total.update(checks["counts"])
    compare(set(starts),set(finished))
    for k,v in finished.items(): compare(abs(v["initial"]),len(v["moves"]),k)
    print("Finishes",len(finished),total,flush=True)
    save(out/ARCHIVE.name,dict(solver=digest(graph.ARCHIVE),script=digest(Path(__file__)),index=digest(Path(game.__file__)),
         plan=digest(PLAN),sample=fresh,quota=quota,history=history,games=finished,
         steps=total,checks=sha(stages),earlier=digest(practice.ARCHIVE),later=digest(held.ARCHIVE)))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","distances","trade","later","panel","extra","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    review(*(getattr(args,k).resolve() for k in keys))
