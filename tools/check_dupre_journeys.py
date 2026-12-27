"""Reconstruct individual Wraiths from creation through every movement and impact."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as CONTROL
from dupre_engine_cases import group,resource
from dupre_restarts import ARCHIVE as ORIGINAL,ARMS,WRAITH
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import restore
from run_dupre_wraith_targets import integers

TRACE = WRAITH/"journey.gd"
PLAN = WRAITH/"journey.json"
ARCHIVE = WRAITH/"journeys.json"


def analyze(initial,turns):
    compare([],initial["autonomous_entities"])
    lives,active = {},{}
    board = initial
    for n,t in enumerate(turns,1):
        pieces = {p["id"]:p for p in board["pieces"]}
        damaged = []
        for event in t["events"]:
            k,v = event["kind"],event["data"]
            key = v.get("entity_id","")
            if k=="piece_damaged":
                damaged.append(v)
                continue
            if k=="autonomous_entity_added":
                compare("wraith",v["type_id"])
                require(key and key not in lives,"Reused pursuit")
                target = pieces[v["target_piece_id"]]
                require(target["color"]!=v["owner_color"],"Friendly target")
                lives[key] = dict(n=n,owner=v["owner_color"],initial=target["type"],target=target["id"],
                                  steps=0,first=None,last=None,exit="active",hit=None)
                active[key] = v["coordinate"]
            if k=="autonomous_entity_moved":
                compare(active[key],v["from"])
                require(v["from"]!=v["to"],"Empty movement")
                active[key] = v["to"]
                item = lives[key]
                item["steps"] += 1
                if item["first"] is None: item["first"] = n
                item["last"] = n
            if k=="autonomous_entity_removed":
                where = active.pop(key)
                lives[key].update(exit=v["reason"],end=n,at=where)
                require(v["reason"] in ("source_destroyed","target_destroyed","replaced",
                        "battle_finished","reached_target","invalid_target"),"Unexpected exit")
            capture = k in ("tile_effect_added","tile_effect_refreshed") and v.get("spawn_reason")=="wraith_projectile_capture"
            if capture or k=="autonomous_entity_removed" and v["reason"]=="reached_target":
                item = lives[key]
                require(item["hit"] is None and damaged and item["end"]==n,"Missing or duplicate impact")
                hit = damaged.pop()
                compare(item["target"],hit["piece_id"])
                compare(capture,hit["current_hp"]<=0)
                if capture:
                    compare(["target_destroyed",item["owner"],item["at"]],
                            [item["exit"],v["owner_color"],v["coordinate"]])
                victim = pieces[hit["piece_id"]]
                item["hit"] = dict(n=n,target=victim["type"],amount=hit["amount"],kill=capture,
                                   contact=item["last"]!=n,royal=victim["type"].endswith("_king"))
        board = t["settled"]
        present = board["autonomous_entities"]
        compare(active,{v["id"]:v["coordinate"] for v in present})
        for entity in present:
            item = lives[entity["id"]]
            compare(item["owner"],entity["owner_color"])
            # The Wraith follows its promoted target through a new id.
            new = entity["target_piece_id"]
            if item["target"]!=new:
                require(pieces[item["target"]]["type"]=="pawn","Unexpected substitution")
                item["target"] = new
    counts = Counter()
    victims = Counter()
    for v in lives.values():
        counts["launched"] += 1
        counts["steps"] += v["steps"]
        counts["moved"] += int(v["steps"]>0)
        counts["replaced"] += int(v["exit"]=="replaced")
        counts["replaced_before_motion"] += int(v["exit"]=="replaced" and not v["steps"])
        counts["active"] += int(v["exit"]=="active")
        if v["hit"]:
            h = v["hit"]
            victims[h["target"]] += 1
            counts["hits"] += 1
            counts["contact"] += int(h["contact"])
            counts["royal_hits"] += int(h["royal"])
            counts["captures"] += int(h["kill"])
        elif v["exit"]=="target_destroyed": counts["other_capture"] += 1
    compare(len(active),counts["active"])
    return dict(totals=dict(counts),victims=dict(victims),entities=lives)


def replay(godot,folder,start,rows):
    task = dict(id="game",position=start,moves=[t["played"] for t in rows])
    with TemporaryDirectory(dir=folder) as tmp:
        item, = integers(group(godot,Path(tmp)/"journey",[task],resource(TRACE)))
    compare("game",item["id"])
    turns = item["turns"]
    compare(len(rows),len(turns))
    for r,t in zip(rows,turns): compare(r["settled"],t["settled"])
    return dict(source=sha(task),replay=sha(turns),**analyze(start,turns))


def audit(godot,prior,restart,dismiss,out):
    out.mkdir(exist_ok=True)
    baseline = read(ORIGINAL)
    jobs = list(baseline["matches"])
    control = read(CONTROL)["series"]
    compare(baseline["series"],sha(control))
    versions = {"prior":digest(CONTROL)}
    matches,results = {},{}
    for label,folder in zip(("prior",*ARMS),(prior,restart,dismiss)):
        if label=="prior":
            expected = baseline
            seal = control
        else:
            path = WRAITH/(label+"-games.json")
            record = read(path)
            versions[label] = digest(path)
            expected = record["chases"]
            seal = record["series"]
        compare(seal,read(folder/"series.json"))
        compare(sorted(jobs),sorted(expected["matches"]))
        parts = {}
        total = Counter()
        for k in jobs:
            job, = read(folder/k/"in.json")
            info,rows = restore(folder,k,job)
            compare(seal["games"][k],info)
            start = job["position"]
            tag = sha([start,[t["played"] for t in rows],[sha(t["settled"]) for t in rows]])
            if tag not in results: results[tag] = replay(godot,out,start,rows)
            counts = Counter(results[tag]["totals"])
            earlier = Counter(expected["matches"][k]["totals"])
            compare([earlier["casts"],earlier["dismissals"]],[counts["launched"],counts["replaced"]])
            require(counts["steps"]>=earlier["moved_surviving"],"Lost a known step")
            parts[k] = dict(record=tag,totals=dict(counts),actions=len(rows),winner=info["last"]["result"])
            total.update(counts)
        matches[label] = dict(games=parts,totals=dict(total))
        print(label,dict(total))
    save(out/ARCHIVE.name,dict(inputs=versions,plan=digest(PLAN),script=digest(Path(__file__)),
         oracle=digest(TRACE),source=digest(ORIGINAL),matches=matches,trajectories=results))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","prior",*ARMS,"out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in paths))
