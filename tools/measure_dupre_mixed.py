"""Check the cost of carrying the queue on positions both engines support."""
import argparse
from pathlib import Path
from statistics import median

from run_dupre_mixed import ARCHIVE, compare, digest, native, prior, read, require, save, sha, stable


def measure(handoff,mixed):
    original = read(prior.MATERIAL)["build"]["control"]["compiler"]
    candidate = read(ARCHIVE)["build"]["compiler"]
    compare(original["binary"],digest(handoff/"checks"))
    compare(candidate["binary"],digest(mixed/"checks"))
    earlier = read(mixed/"prior/in.json")
    compare(read(prior.OPENING/"worker.json")["protocol"]["batch"],sha([
        {k:v for k,v in t.items() if k not in ("arm","context","staged")} for t in earlier]))
    named = {t["id"]:t["position"] for t in earlier if t["work"]==-1}
    for t in read(mixed/"combined/in.json"):
        if t["id"] in ("grant27.0","slime27.0"):
            named[t["id"]] = t["position"]
    require(len(named)==19,"Expected 17 earlier boards and two Slime positions")
    tasks = [dict(position=p,depth=5,witness=True,work=-1,ms=-1) for p in named.values()]

    def sample(folder):
        rows = native(folder/"checks","search",tasks)
        require(all(r["status"]=="completed" and not r["stop"] for r in rows),"Unfinished search")
        return sha(stable(rows)),sum(r["resolutions"] for r in rows),[r["iterations"][-1]["elapsed_us"] for r in rows]

    ref,commands,_ = sample(handoff)
    compare((ref,commands),sample(mixed)[:2])
    pairs = []
    for i in range(6):
        arms = [("old",handoff),("queue",mixed)]
        if i%2:
            arms.reverse()
        pair = {}
        for name,folder in arms:
            decisions,work,times = sample(folder)
            compare((ref,commands),(decisions,work))
            pair[name] = times
        pairs.append(pair)
        print(i+1,sum(pair["old"]),sum(pair["queue"]),flush=True)
    ratio = median(sum(p["queue"])/sum(p["old"]) for p in pairs)
    return dict(source=digest(Path(__file__)),old=original["binary"],queue=candidate["binary"],
                boards=list(named),inputs=sha(tasks),decisions=ref,commands=commands,pairs=pairs,ratio=ratio)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("handoff","mixed"):
        parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    result = measure(args.handoff,args.mixed)
    save(args.mixed/"cost.json",result)
    print(result["commands"],"commands per run. Median paired time ratio",result["ratio"])
