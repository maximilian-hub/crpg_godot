"""Check experimental worker results, including an independently verified three-ply win."""
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_engine_cases import group, resource
from dupre_finish import JUDGE, evaluate
from dupre_pace import estimate
from dupre_supplement import require, sha
from run_dupre_challenger import stable
from run_dupre_deeper_timed import committed, record
from run_dupre_wraith_worker import check_row
from time_dupre_minotaur import LINES
from time_dupre_pace import extra_request, verify


def inspect(row,p,limit,expected,proofs):
    """Only the full offline response contains each pair of moves. Verify
    those in Godot and compare all remaining fields to the actual worker."""
    f = row["forecast"]
    if row["actual"]=="emergency":
        return verify(row,p,limit,expected,False)
    if f["verification"]=="reply_win":
        committed(row,p)
        compare(["completed","","worker","",1],[f["status"],f["stop"],row["actual"],row["reason"],row["calls"]])
        require(3<=f["depth"]<7 and f["verified_replies"]>0,"Invalid verified depth")
        compare(f["depth"],f["attempted"])
        check_row(row,p,{k:v for k,v in expected.items() if k!="proof"})
        key = sha([row["public"],expected["line"],expected["proof"]])
        proofs[key] = (row["public"],expected)
        return
    require("proof" not in f and "verified_replies" not in f,"Leaked incomplete proof")
    # An unsuccessful proof can cost more than just replaying the main line.
    if f["stop"]=="target" and f["resolutions"]-f["iterations"][-1]["resolutions"]>len(f["line"]):
        committed(row,p)
        cost = f["resolutions"]
        costs = [it["resolutions"] for it in f["iterations"]]
        require(0<limit and 5<=f["depth"]<7 and f["depth"]==f["attempted"] and
                f["status"]=="completed" and f["verification"]=="none" and f["value"]==999997
                and 0<cost-costs[-1]<=f["replay_work"],"Unexplained pacing cost")
        costs[-1] = cost
        goal = cost if cost>=limit else min(estimate(costs),2**53-1)
        compare(goal,f["estimated_work"])
        require(goal>limit or cost==limit,"Premature pacing stop")
        compare("target",expected["stop"])
        check_row(dict(row,forecast=dict(f,stop="")),p,dict(expected,stop=""))
        return
    verify(row,p,limit,expected,False)


def confirm(engine,requests,proofs,lines):
    """Replay a set of explicit (board, live game, soft target) triples."""
    queries = {}
    for _,game,target in requests:
        job = extra_request(stable(game),target)
        if job: queries[job["id"]] = job
    answers = dict(zip(queries,run(engine,list(queries.values()))))
    results = []
    for p,game,target in requests:
        row = stable(game)
        job = extra_request(row,target)
        inspect(row,p,target,answers[job["id"]] if job else None,proofs)
        f = game["forecast"]
        note = record(game)
        note.update(verification=f.get("verification",""),verified_replies=f.get("verified_replies",0),
                    replay_work=f.get("replay_work",0),target=target)
        results.append(note)
        for it in f.get("iterations",[]):
            ident = sha([row["public"],it["line"],it["score"]])
            lines[ident] = (row["public"],it)
    return results


def replay(godot,out,proofs,lines):
    work = 0
    verdict = []
    if proofs:
        tasks = [dict(id=k,position=p,move=r["line"][0]) for k,(p,r) in proofs.items()]
        verdict = group(godot,out/"witnesses",tasks,resource(JUDGE))
        compare(list(proofs),[r["id"] for r in verdict])
        for r in verdict: work += evaluate(proofs[r["id"]][1],r)
    records = []
    data = [dict(id=k,position=p,moves=it["line"],cost=50) for k,(p,it) in lines.items()]
    for i in range(0,len(data),128):
        records.extend(group(godot,out/("lines"+str(i)),data[i:i+128],resource(LINES)))
    compare(list(lines),[r["id"] for r in records])
    for row in records:
        it = lines[row["id"]][1]
        compare([int(it["score"]),len(it["line"])],[row["score"],len(row["turns"])])
    return dict(lines=len(records),actions=sum(len(r["turns"]) for r in records),certificates=len(verdict),
                verified_replies=sum(len(r["replies"]) for r in verdict),proof_work=work,proof=sha(verdict),
                transcript=sha(records))
