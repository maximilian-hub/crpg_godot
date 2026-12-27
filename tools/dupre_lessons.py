"""Learn a tiny quiet-move preference from independently proved ordering pairs."""
import argparse
from collections import Counter
from itertools import combinations
from math import exp, fsum, log1p
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import ROOT as ENGINE, compile_driver, files
from check_dupre_four import ARCHIVE as FIRST
from check_dupre_four_transfer import ARCHIVE as OTHER, verify_set
from check_dupre_native import compare
from dupre_supplement import digest, read, require, save, sha

ROOT = ENGINE/"lessons"
PLAN = ROOT/"plan.json"
HEADER = ROOT/"features.hpp"
DRIVER = ROOT/"features.cpp"
ORDER = ROOT/"order.hpp"
ARCHIVE = ROOT/"fit.json"
TYPES = ("pawn","knight","bishop","rook","queen")
NAMES = ("king_edge","rival_edge","between_kings","king_to_own","king_to_other",
         "rival_to_ours","rival_to_own","guards","guarded","loose","target","vulnerable",
         "attacks_king","freedom","rival_freedom","facing_major","with_major","pawn_rank",
         "other_rank","king_promotion","king_stop","rival_stop","rival_promotion",
         "pawn_blocked","other_blocked","major_king_distance")
RIDGE = 0.02
PRECISION = 4096


def development(panel,extra):
    old = read(panel/"four-inputs.json")
    compare(read(FIRST)["sample"],old["sample"])
    compare(old["sample"]["decisions"],sha(old["boards"]))
    new = verify_set(extra)
    compare([186,428],[len(old["boards"]),len(new)])
    result = {**old["boards"],**new}
    compare(614,len(result))
    return result


def place(p,move):
    """Derive post-move geometry only for quiet legal root choices."""
    if move["kind"] or "promotion" in move or "grant" in move or len(move["path"])!=1: return None
    if any(v["coordinate"]==move["target"] for v in p["pieces"]): return None
    side = p["current_turn"]
    coordinates = [None]*6
    changed = False
    for v in p["pieces"]:
        own = side==v["color"]
        royal = v["type"]=="classic_king"
        square = v["coordinate"]
        i = 2*int(not royal)+int(not own)
        require(coordinates[i] is None and v["has_moved"] and not v["granted_movement_types"] and
                not v["stunned"] and v["current_hp"]==v["max_hp"]==v["attack_power"]==1,"Unsupported training case")
        if not royal: coordinates[4+int(not own)] = TYPES.index(v["type"])
        if v["id"]==move["piece_id"]:
            require(own and not changed and move["from"]==square,"Wrong projected piece")
            changed = True
            r,c = square
            a,b = move["target"]
            if royal and max(abs(a-r),abs(b-c))!=1: return None
            if v["type"]=="pawn" and (a in (0,7) or c!=b or a!=r+(-1 if side=="white" else 1)): return None
            square = move["target"]
        r,c = square
        coordinates[i] = (r if side=="white" else 7-r)*8+c
    require(changed and None not in coordinates and len(set(coordinates[:4]))==4,"Invalid quiet projection")
    return tuple(coordinates)


def projected(boards):
    cells = {}
    labels = {}
    for k,row in boards.items():
        actions = []
        for c in row["choices"]:
            signature = place(row["position"],c["action"])
            if signature is not None:
                actions.append((cells.setdefault(signature,len(cells)),c["bounds"]))
        labels[k] = (row["kind"],actions)
    return cells,labels


def read_features(exe,cells):
    text = "".join(" ".join(map(str,k))+"\n" for k in cells)
    p = subprocess.run([exe],input=text,text=True,capture_output=True,timeout=90)
    require(not p.returncode and not p.stderr,p.stderr[-800:] or "Feature check failed")
    scales,*rows = [tuple(map(int,line.split())) for line in p.stdout.splitlines()]
    compare(len(cells),len(rows))
    require(len(scales)==len(NAMES) and min(scales)>0,"Bad scales")
    for r in rows:
        require(len(r)==len(scales) and all(abs(a)<=b for a,b in zip(r,scales)),"Feature overflow")
    return scales,rows


def pairs(options,features):
    # Higher guaranteed outcome must beat the other's highest possible
    # outcome. Do not turn a bound or an overlap into an exact label.
    for (i,(a,b)),(j,(c,d)) in combinations(options,2):
        require(-1<=a<=b<=1 and -1<=c<=d<=1,"Malformed outcome")
        if a>d: left,right = i,j
        elif c>b: left,right = j,i
        else: continue
        yield tuple(x-y for x,y in zip(features[left],features[right]))


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def solve(matrix,vector):
    # Positive definite Hessian (L2 penalty). Small enough for a plain
    # factorization, independent of Python numerical packages or threads.
    n = len(vector)
    for i in range(n):
        pivot = matrix[i][i]
        require(pivot>0,"Singular fit")
        for j in range(i+1,n):
            ratio = matrix[j][i]/pivot
            vector[j] -= ratio*vector[i]
            for k in range(i+1,n): matrix[j][k] -= ratio*matrix[i][k]
    for i in reversed(range(n)):
        vector[i] = (vector[i]-dot(matrix[i][i+1:],vector[i+1:]))/matrix[i][i]
    return vector


def fit(blocks,scales):
    """Minimize equally weighted per-position pair loss. No intercept."""
    n = len(scales)
    samples = Counter()
    require(blocks and all(blocks),"No training pairs")
    for choices in blocks:
        for pair in choices: samples[pair] += 1/(len(choices)*len(blocks))
    points = [(tuple(a/s for a,s in zip(d,scales)),v) for d,v in samples.items()]
    weights = [0.0]*n
    for iteration in range(20):
        gradient = [RIDGE*w for w in weights]
        hessian = [[RIDGE if i==j else 0.0 for i in range(n)] for j in range(n)]
        for x,v in points:
            margin = dot(weights,x)
            z = exp(-abs(margin))
            p = (z if margin>0 else 1)/(1+z)
            w = v*p
            s = w*(1-p)
            for i,xi in enumerate(x):
                if not xi: continue
                gradient[i] -= w*xi
                row = hessian[i]
                coeff = s*xi
                for j in range(i+1): row[j] += coeff*x[j]
        if max(map(abs,gradient))<1e-10: break
        for i in range(n):
            for j in range(i): hessian[j][i] = hessian[i][j]
        step = solve(hessian,gradient)
        weights = [a-b for a,b in zip(weights,step)]
    else: raise ValueError("Unconverged preference")
    raw = [w/s for w,s in zip(weights,scales)]
    quantized = [round(PRECISION*w) for w in raw]
    ceiling = sum(abs(a)*s for a,s in zip(quantized,scales))
    require(0<ceiling<10000000,"Saturated preference")
    return raw,quantized,iteration


def metrics(blocks,weights,precision=1):
    ordered = Counter()
    quality,loss = [],[]
    for block in blocks:
        values = [dot(v,weights)/precision for v in block]
        ordered.update("right" if v>0 else "wrong" if v<0 else "tie" for v in values)
        quality.append(sum(1 if v>0 else 0.5 if v==0 else 0 for v in values)/len(values))
        loss.append(fsum(max(0,-v)+log1p(exp(-abs(v))) for v in values)/len(values))
    return dict(positions=len(blocks),comparisons=sum(ordered.values()),order=dict(ordered),
                balanced=round(fsum(quality)/len(blocks),7),loss=round(fsum(loss)/len(blocks),7))


def learn(labels,scales,features):
    examples = {k:list(pairs(options,features)) for k,(_,options) in labels.items()}
    useful = {k:v for k,v in examples.items() if v}
    report = {}
    for family in (*sorted({f for f,_ in labels.values()}),"all"):
        training = [v for k,v in useful.items() if labels[k][0]!=family]
        test = [v for k,v in useful.items() if family=="all" or labels[k][0]==family]
        raw,coeff,count = fit(training,scales)
        profile = metrics(test,coeff,PRECISION)
        report[family] = dict(training=len(training),iterations=count,weights=coeff,
                              real=metrics(test,raw),fixed=profile)
        print(family,len(training),profile,flush=True)
    return dict(training=sha(examples),useful=len(useful),report=report)


def constants(weights):
    compare(len(NAMES),len(weights))
    return ('#pragma once\n#include "features.hpp"\nnamespace dupre::lesson {\n'
            'constexpr Features weights = {{'+','.join(map(str,weights))+'}};\n}\n')


def train(panel,extra,entry_build,out):
    out.mkdir(exist_ok=True)
    data = development(panel,extra)
    cells,labels = projected(data)
    parent = entry_build/"src"
    with TemporaryDirectory(dir=out) as tmp:
        results = []
        for sanitizer in (True,False):
            exe,info = compile_driver(Path(tmp),sanitizer,sources=["-I",parent,DRIVER],name="features")
            results.append(read_features(exe,cells))
        compare(*results)
    scales,features = results[0]
    estimates = learn(labels,scales,features)
    model = estimates["report"]["all"]["weights"]
    path = out/"weights.hpp"
    path.write_text(constants(model))
    stamp = dict(first=digest(FIRST),other=digest(OTHER),plan=digest(PLAN),code=digest(Path(__file__)),
                 header=digest(HEADER),driver=digest(DRIVER),order=digest(ORDER),
                 parent=sha(files(parent)),compiler=info["compiler"],output=digest(path))
    result = dict(stamp=stamp,names=list(NAMES),scales=list(scales),regularization=RIDGE,
                  precision=PRECISION,positions=len(data),quiet=sum(len(v) for _,v in labels.values()),
                  distinct=len(cells),labels=sha(labels),features=sha(features),**estimates)
    save(out/ARCHIVE.name,result)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("panel","extra","entry_build","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    train(*(getattr(args,k).resolve() for k in keys))
