"""Apply the independently checked visit rule and verify its additional work."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_engine import ROOT as ENGINE,files
from check_dupre_late_memory import ARCHIVE as PRIOR,revise
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_grants import extra
from dupre_loops import frequency
from dupre_supplement import read,require,sha

ROOT = ENGINE/"advanced"
PATCH = ROOT/"ties.patch"
PLAN = ROOT/"ties.json"
ARCHIVE = ROOT/"ties-checked.json"
CHANGES = {"search.cpp","search.hpp","search_wire.cpp"}
CAP = 375000


def enable(folder):
    # Apply in a temporary copy. Some patch implementations leave a
    # backup for a hunk applied at an offset in the combined search.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in CHANGES: shutil.copyfile(folder/name,root/name)
        before = files(root)
        apply(root,PATCH)
        after = files(root)
        compare(CHANGES,{name for name in after if before[name]!=after[name]})
        for name in CHANGES: shutil.copyfile(root/name,folder/name)


def prepare(parent,src):
    compare(read(PRIOR)["version"]["source"],revise(parent,src))
    enable(src)
    return sha(files(src))


def normal(r):
    """Keep the completed search separate from the subsequent tie check."""
    if "variation" not in r: return r
    result = dict(r,line=r["iterations"][-1]["line"],resolutions=r["resolutions"]-r["variation"]["work"])
    # A bounded tie check can stop halfway through a Quarterly choice.
    # Check the actual grant counters under the interruption rule. They
    # include the extra search and do not belong to the completed tree.
    if r["variation"]["limited"] and "grant_work" in r:
        extra(dict(r,stop="work"))
        spent = result.pop("grant_work")
        pending = 4*spent["prompts"]-spent["choices"]-spent["pruned"]
        require(pending<=4*r["depth"],"Too many interrupted grant choices")
    return result


def inspect(r,history):
    if "variation" not in r: return
    meta = r["variation"]
    d = r["depth"]
    require(d>=7 and d==r["attempted"] and r["verification"]=="none" and
            r["stop"] in ("","target","work","clock") and history,"Unexpected variation")
    require(set(meta)=={"work","probes","limited","changed"} and
            all(type(meta[k]) is bool for k in ("limited","changed")) and
            all(type(meta[k]) is int for k in ("work","probes")),"Invalid variation fields")
    original = normal(r)
    limit = min(original["resolutions"]//2,CAP)
    require(0<=meta["probes"]<=len(r["root_rows"]) and 0<meta["work"]<=limit and
            original["resolutions"]>=r["iterations"][-1]["resolutions"],"Invalid variation work")
    if meta["limited"]:
        compare([limit,False],[meta["work"],meta["changed"]])
    before,after = original["line"][0],r["line"][0]
    require(frequency(history,before)>0,"Untried original")
    compare(meta["changed"],before!=after)
    compare(r["iterations"][-1]["score"],r["value"])
    if not meta["changed"]:
        compare(original["line"],r["line"])
        return
    require(r["status"]=="completed" and r["stop"] in ("","target") and meta["probes"] and
            frequency(history,after)<frequency(history,before) and len(r["line"])<=d,
            "Unconfirmed variation")
    matches = [row for row in r["root_rows"] if row["action"]==after]
    # Duplicated legal routes can follow a grant of native movement.
    require(matches and all(row["value"]==r["value"] and row["bound"]=="upper" for row in matches),
            "Variation lacks a matching upper bound")


def same(old,new,history):
    """Compare the entire ordinary search, including any attempted root."""
    inspect(new,history)
    if "variation" not in new:
        compare(old,new)
        return
    restored = normal(new)
    for k in ("depth","attempted","iterations","tables","root_rows","line","value","verification","resolutions"):
        compare(old[k],restored[k],k)
    compare(old.get("estimated_work"),new.get("estimated_work"))
    if new["stop"] not in ("work","clock"):
        compare([old["status"],old["stop"]],[new["status"],new["stop"]])
