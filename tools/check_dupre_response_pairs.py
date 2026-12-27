"""Audit each full-game response trial relative to its original four games."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import dupre_grants as original
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as BASE, FIELDS
from check_dupre_restarts import ordering
from dupre_restarts import ARCHIVE as ORIGINAL, examine
from dupre_supplement import digest, read, require, save, sha
from dupre_trial_records import TOOL, checked, divergence, summary
from play_dupre_pairs import restore,series
from play_dupre_response_pairs import ARMS, RESPONSES, played


def answers(godot,out,policy,games,kind):
    """Test what the controller actually did, including every second Split.

    Start from the submitted primary. Compare with the actual response sequence
    and full successor, never with a later position in the forecast.
    """
    tasks,expected = [],{}
    for key,(job,turns) in games.items():
        p = job["position"]
        for n,t in enumerate(turns,1):
            event = t["played"]
            if any(a["kind"]==kind for a in event["choices"]):
                require(t["actual"]=="worker","Emergency needs a separate prompt audit")
                k = key+"/"+str(n)
                tasks.append(dict(id=k,position=p,moves=t["forecast"]["line"][:1],cost=50))
                expected[k] = event["choices"],t["settled"]
            p = t["settled"]
    changed = {}
    count = 0
    with TemporaryDirectory(dir=out) as tmp:
        rows = policy.advance(godot,Path(tmp),tasks)
    compare(list(expected),[r["id"] for r in rows])
    for r in rows:
        k = r["id"]
        v, = r["turns"]
        actual,child = expected[k]
        proposed = [{a:b for a,b in policy_answer.items() if a!="searched"} for policy_answer in v["answers"]]
        count += sum(a["kind"]==kind for a in actual)
        if actual!=proposed:
            changed[k] = dict(observed=actual,forecast=proposed)
        else:
            compare(child,r["position"])
    return dict(n=count,primaries=len(rows),different=changed,questions=sha(tasks),results=sha(rows))


def audit(arm,godot,book,direct,trial,source,run,out):
    prior = read(BASE)
    seal,all_jobs = series(book,direct,source)
    compare(prior["series"],seal)
    batch,jobs = played(arm,book,direct,trial,source,run)
    control = {k:prior["matches"][k] for k in jobs}
    compare(jobs,{k:all_jobs[k] for k in jobs})
    mode = RESPONSES.get(arm)
    header = dict(source=digest(BASE),trial=sha(batch),method=digest(Path(__file__)),
                  checker=digest(TOOL),module=digest(Path(mode.policy.__file__)) if mode else digest(ORIGINAL))
    kwargs = dict(lines=mode.policy.replay) if mode else dict(
        inspect_search=lambda q,r: ordering(arm,q["position"],r))
    matches,marks,_ = checked(godot,trial/"engine",out,run,header,batch,jobs,**kwargs)
    differences,before,after = {},{},{}
    for k,t in jobs.items():
        _,a = restore(source,k,t)
        _,b = restore(run,k,t)
        before[k],after[k] = (t,a),(t,b)
        differences[k] = divergence(a,b)
        compare(matches[k]["signal"]==control[k]["signal"],differences[k] is None)
        compare([control[k]["advice"],control[k]["seeds"]],[matches[k]["advice"],matches[k]["seeds"]])
    record = dict(header=header,series=batch,fields=FIELDS,matches=matches,evidence=marks,differences=differences,
                  summary=dict(prior=summary(control),trial=summary(matches)))
    if mode:
        record.update(replies=dict(prior=answers(godot,out,original,before,mode.kind),
                                   trial=answers(godot,out,mode.policy,after,mode.kind)))
        compare({},record["replies"]["trial"]["different"])
    else:
        observation = read(ORIGINAL)
        compare(observation["series"],sha(seal))
        fresh = examine(jobs,run)
        record.update(chases=fresh,totals=dict(prior=observation["totals"],trial=fresh["totals"]))
    save(out/(arm+"-games.json"),record)
    print(record["summary"],record.get("replies",record.get("totals")))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arm",choices=ARMS)
    keys = ("godot","book","direct","trial","source","run","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(args.arm,*(getattr(args,k).resolve() for k in keys))
