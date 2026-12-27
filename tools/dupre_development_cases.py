"""Recover identical search inputs from the two previously graded opening panels."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_book import players
from build_dupre_development import ARMS, ROOT, engines
from check_dupre_book_games import track
from check_dupre_book_history import RECORDS, REPORT as GAMES, play as earlier
from check_dupre_book_play import question
from check_dupre_development import DIAGNOSIS
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_supplement import digest, read, require, save, sha
from time_dupre_book_games import CLOCK, play

CONTROL = "prior"
INPUTS = ("book","direct","source","public","history","trials")
PLAN = ROOT/"screen.json"


def cases(book,direct,source,public,history,*,records=RECORDS):
    header,games = play(book,direct,source)
    compare(read(CLOCK)["seal"],sha(header))
    scene = {}
    for k,g in games.items():
        for n,turn in enumerate(track(g)[1],1):
            scene[k+"/"+str(n)] = turn
    info,past,_,_ = earlier(None,None,None,book,direct,source,public,records,history)
    compare(read(GAMES)["header"],info)
    compare([608,194],[len(scene),len(past)])
    jobs,links = {},{}
    for group,items,archive in (("sequence",scene,CLOCK),("game",past,GAMES)):
        queries = {}
        for k,(p,t,target) in items.items():
            require(t["actual"]=="worker" and t["reason"]=="","Unexpected fallback "+k)
            q = question(t,target)
            tag = q["id"]
            compare(jobs.setdefault(tag,q),q)
            queries[tag] = q
            links[group+"/"+k] = tag
        compare(read(archive)["verified"]["inputs"],sha(queries))
    compare(802,len(links))
    return links,jobs


def verify_answers(answers,links):
    for group,archive in (("sequence",CLOCK),("game",GAMES)):
        selected = {tag:answers[tag] for k,tag in links.items() if k.startswith(group+"/")}
        compare(read(archive)["verified"]["answers"],sha(selected))


def recover(base,jobs):
    values = run(base,list(jobs.values()))
    compare(len(values),len(jobs))
    return dict(zip(jobs,values))


def collect(book,direct,source,public,history,trials,out,label):
    reference = read(DIAGNOSIS)
    compare(reference["builds"],read(trials/"builds.json"))
    require(label==CONTROL or label in reference["follow"],"Arm failed diagnosis")
    links,jobs = cases(book,direct,source,public,history)
    control = players(book)[0]
    choices = engines(trials,book)
    folder = control if label==CONTROL else choices[label]
    print("Checking",label,len(jobs),"distinct searches",flush=True)
    answers = recover(folder,jobs)
    if label==CONTROL: verify_answers(answers,links)
    out.mkdir(exist_ok=True)
    stats = dict(depth=Counter(str(r["depth"]) for r in answers.values()),
                 stops=Counter(r["stop"] or r["status"] for r in answers.values()),
                 proofs=Counter(r["verification"] for r in answers.values()),
                 work=sum(r["resolutions"] for r in answers.values()))
    save(out/(label+".json"),dict(label=label,study=digest(PLAN),tool=digest(Path(__file__)),
        diagnostic=digest(DIAGNOSIS),binary=digest(folder/"checks"),inputs=sha(jobs),
        answer=sha(answers),links=links,stats=stats))
    print(stats)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in (*INPUTS,"out"):
        parser.add_argument("--"+k,required=True,type=Path)
    return parser


if __name__=="__main__":
    parser = arguments()
    parser.add_argument("--label",choices=(CONTROL,*ARMS),required=True)
    args = parser.parse_args()
    collect(*(getattr(args,k).resolve() for k in (*INPUTS,"out")),args.label)
