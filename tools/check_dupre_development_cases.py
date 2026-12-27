"""Compare full-width choices and decision quality on the original recorded questions."""
from collections import Counter
from pathlib import Path

from build_dupre_book import players
from build_dupre_development import ARMS, ROOT, engines
from check_dupre_book_play import safety
from check_dupre_development import DIAGNOSIS
from check_dupre_native import compare
from check_dupre_root_order import inspect
from dupre_development_cases import CONTROL, INPUTS, PLAN, arguments, cases, recover, verify_answers
from dupre_grants import advance, extra, name, replay
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"screen-results.json"
CHECKER = Path("tools/dupre_development_cases.py")


def results(folder,player,label,links,jobs):
    info = read(folder/(label+".json"))
    compare([label,digest(PLAN),digest(CHECKER),digest(DIAGNOSIS),digest(player/"checks"),sha(jobs)],
            [info[k] for k in ("label","study","tool","diagnostic","binary","inputs")])
    compare(links,info["links"])
    answers = recover(player,jobs)
    compare(info["answer"],sha(answers))
    if label==CONTROL: verify_answers(answers,links)
    return answers


def validate(q,r,lines):
    extra(r)
    key = q["id"]
    d = r["depth"]
    require(r["status"] in ("completed","last_completed","partial_comparison") and d>=4
            and r["verification"]=="none" and len(r["iterations"])==d and len(r["tables"])>=d,
            "Review unexpected status "+key)
    if q["work"]>=0: require(r["resolutions"]<=q["work"],"Exceeded cutoff "+key)
    legal = None
    for i,it in enumerate(r["iterations"]):
        roots = r["tables"][i]
        actions = inspect(roots,it)
        if legal is None: legal = actions
        require(legal==actions,"Dropped a legal action "+key)
        p = q["position"]
        lines[sha([p,it["score"],it["line"]])] = p,it,False
    if r["stop"]=="book":
        require("opening" in q and d in (5,6) and d==r["attempted"] and len(q["position"]["pieces"])==32,
                "Shortcut eligibility")
        proposal = {k:v for k,v in q["opening"]["action"].items() if k!="color"}
        compare(proposal,r["line"][0])
        for j in (d-2,d-1):
            first = r["tables"][j][0]
            compare(["exact",proposal],[first["bound"],first["action"]])
            require(0<=r["iterations"][j]["score"]-first["value"]<=(10 if j==d-2 else 0),
                    "Shortcut on a losing comparison")
    last = r["iterations"][-1]
    if r["status"]=="partial_comparison":
        # A direct comparison is evidence for one move. It has neither
        # a published line score nor a completed extra iteration.
        pair = r["pair"]
        old,new = pair["prior"],pair["alternative"]
        compare([d+1,None,"exact","exact"],[pair["depth"],r["value"],old["bound"],new["bound"]])
        compare([last["line"][0],[new["action"]]],[old["action"],r["line"]])
        require(new["value"]>old["value"] and old in r["tables"][d] and new in r["tables"][d],
                "Unproved partial comparison "+key)
    else:
        compare([last["score"],last["line"]],[r["value"],r["line"]])
    return legal


def compare_player(q,prior,result,lines):
    # A move inside the exact optimum can change even when its score
    # does not. Every complete iteration must still agree in value.
    compare(prior["iterations"][:3],result["iterations"][:3])
    compare(prior["tables"][:3],result["tables"][:3])
    before = validate(q,prior,lines)
    require(before==validate(q,result,lines),"Changed legal moves "+q["id"])
    for a,b in zip(prior["iterations"],result["iterations"]): compare(a["score"],b["score"])
    if min(prior["depth"],result["depth"])>=6:
        compare(prior["stop"]=="book",result["stop"]=="book")
    if result["stop"]==prior["stop"]=="book":
        compare([prior["depth"],prior["line"][0]],[result["depth"],result["line"][0]])
    def view(r):
        a = r["line"][0]
        p = q["position"]
        u, = [v for v in p["pieces"] if v["id"]==a["piece_id"]]
        shortcut = r["stop"]=="book"
        return dict(move=name(a),kind=u["type"],value=r["value"],depth=0 if shortcut else r["depth"],
                    checked=r["depth"] if shortcut else 0,selection=r["status"],
                    stop=r["stop"] or r["status"],work=r["resolutions"],line=sha(r["line"]))
    return view(prior),view(result)


def counts(items):
    totals = {}
    for label,group in items.items():
        totals[label] = dict(n=len(group),work=sum(r["work"] for r in group),
             depth=Counter(str(r["depth"]) for r in group if not r["checked"]),
             book=Counter(str(r["checked"]) for r in group if r["checked"]),
             stops=Counter(r["stop"] for r in group),selection=Counter(r["selection"] for r in group),
             pieces=Counter(r["kind"] for r in group))
    return totals


def analyze(jobs,links,control,contenders):
    lines,changes,starts,stats = {},{},{},{}
    rows = {k:{} for k in [CONTROL,*contenders]}
    for label,results in contenders.items():
        for tag,q in jobs.items():
            a,b = control[tag],results[tag]
            old,new = compare_player(q,a,b,lines)
            rows[CONTROL][tag] = old
            rows[label][tag] = new
            if a["line"][0]==b["line"][0]: continue
            entry = changes.setdefault(tag,{})
            for arm,result in ((CONTROL,a),(label,b)):
                move = result["line"][0]
                key = sha([q["position"],move])
                starts[key] = dict(id=key,position=q["position"],moves=[move],cost=50)
                entry[arm] = key
    for sample,ids in (("distinct",list(jobs)),("sequence",[v for k,v in links.items() if k.startswith("sequence/")]),
                       ("game",[v for k,v in links.items() if k.startswith("game/")])):
        stats[sample] = counts({label:[arm[k] for k in ids] for label,arm in rows.items()})
        for label in contenders:
            values = stats[sample][label]
            pairs = [(rows[CONTROL][i],rows[label][i]) for i in ids]
            values.update(changed=sum(a["move"]!=b["move"] for a,b in pairs),
                          shorter=sum(a["depth"]>b["depth"] for a,b in pairs),
                          longer=sum(a["depth"]<b["depth"] for a,b in pairs),
                          same_depth_work=sum(b["work"]-a["work"] for a,b in pairs if a["depth"]==b["depth"]))
    return rows,changes,starts,stats,lines


def safety_tests(godot,out,starts):
    (out/"first").mkdir()
    settled = advance(godot,out/"first",list(starts.values()))
    checks,after = {},{}
    for frame in settled:
        key = frame["id"]
        sample = starts[key]
        p,m = sample["position"],sample["moves"][0]
        answers = [{k:v for k,v in a.items() if k!="searched"} for a in frame["turns"][0]["answers"]]
        played = {k:v for k,v in m.items() if k not in ("grant","promotion")}
        played.update(color=p["current_turn"],choices=answers,winner=frame["result"],next=frame["position"]["current_turn"])
        checks[key] = p,dict(played=played,settled=frame["position"]),0
        after[key] = frame["position"]
    facts,info = safety(godot,out,checks)
    return facts,info,after


def grade(godot,book,direct,source,public,history,trials,data,out):
    links,jobs = cases(book,direct,source,public,history)
    prior = results(data,players(book)[0],CONTROL,links,jobs)
    challengers = {k:results(data,player,k,links,jobs) for k,player in engines(trials,book).items()}
    rows,changes,starts,stats,lines = analyze(jobs,links,prior,challengers)
    print("New decisions",len(changes),"choices",len(starts),"lines",len(lines),flush=True)
    out.mkdir()
    facts,summary,after = safety_tests(godot,out,starts)
    save(out/"positions.json",after)
    print("Checked safety",summary,flush=True)
    (out/"audit").mkdir()
    assertions = replay(godot,out/"audit",lines)
    changed = {k:dict(actor=jobs[k]["position"]["current_turn"],
                      players={a:dict(rows[a][k],board=b,risks=facts[b]) for a,b in conditions.items()},
                      samples=[label for label,v in links.items() if v==k]) for k,conditions in changes.items()}
    depths = {k:{a:r[k] for a,r in rows.items()} for k in jobs if len({r[k]["depth"] for r in rows.values()})>1}
    return dict(script=digest(Path(__file__)),study=digest(PLAN),cases=digest(CHECKER),diagnosis=digest(DIAGNOSIS),
                inputs=sha(jobs),answers={k:digest(data/(k+".json")) for k in (CONTROL,*ARMS)},links=sha(links),
                positions=sha(after),rows=sha(rows),stats=stats,changed=changed,depths=depths,
                safety=summary,replay=assertions)


if __name__=="__main__":
    parser = arguments()
    for k in ("godot","data"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = grade(*(getattr(args,k).resolve() for k in ("godot",*INPUTS,"data","out")))
    save(args.out/ARCHIVE.name,result)
    print(result["stats"]["distinct"])
