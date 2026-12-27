"""Reproduce the late pacing test on either the control or the combined search."""
import base64
import json
import zlib

from build_dupre_engine import ROOT as ENGINE, files
from build_dupre_horizon import replace
from check_dupre_native import compare
from dupre_native_coverage import request
from dupre_supplement import read, save, sha

ROOT = ENGINE / "advanced"
PLAN = ROOT / "pace.json"
ARCHIVE = ROOT / "pace-checked.json"
DEFENSES = ROOT / "defenses.json"
PRIOR = ENGINE / "horizon/last-defenses.json"
KEY = "twenty/maximum/round1-1"
CANNON = "save.cannon-cannon-black"


def pack(folder, path):
    data = [read(folder/"complete.json"), read(folder/KEY/"in.json")]
    raw = json.dumps(data, separators=(",", ":")).encode()
    save(path, dict(zlib=base64.b64encode(zlib.compress(raw, 9)).decode()))
    compare([item["position"] for item in data[1]], [q["position"] for q in defenses(path)])


def defenses(path=DEFENSES):
    """Check all four game excerpts back to the recorded player comparison."""
    raw = zlib.decompress(base64.b64decode(read(path)["zlib"], validate=True))
    series, jobs = json.loads(raw)
    compare(read(PRIOR)["series"], sha(series))
    compare(series["marks"][KEY]["jobs"], sha(jobs))
    compare(4, len(jobs))
    return [request("save."+item["id"], item["position"], depth=9, work=6000000)
            for item in jobs]


def enable(src):
    # The final player keeps editable source. These substitutions reconstruct
    # the exact independent trial, including when visit history is enabled.
    changes = {
        "search.hpp": [
            ("    int target = 0; // optional soft resolution goal, zero for maximum search",
             "    int target = 0; // optional soft resolution goal, zero to disable\n"
             "    int pace_from = 5; // first completed iteration eligible for a forecast stop")],
        "search.cpp": [
            ("if (!limits.target || depth < 5 || depth >= limits.depth)",
             "if (!limits.target || depth < limits.pace_from || depth >= limits.depth)"),
            ("(limits.target && limits.exact_roots))",
             "limits.pace_from < 5 || limits.pace_from > max_depth ||\n"
             "            (limits.pace_from != 5 && (!limits.target || limits.pace_from > limits.depth)) ||\n"
             "            (limits.target && limits.exact_roots))")],
        "search_wire.cpp": [
            ('    const auto target = cJSON_GetObjectItemCaseSensitive(v,"target");',
             '    const auto target = cJSON_GetObjectItemCaseSensitive(v,"target");\n'
             '    const auto pace = cJSON_GetObjectItemCaseSensitive(v,"pace_from");'),
            ('cJSON_GetArraySize(v) != 5 + (exact!=nullptr) + (target!=nullptr)',
             'cJSON_GetArraySize(v) != 5 + (pace!=nullptr) +\n'
             '            (exact!=nullptr) + (target!=nullptr)'),
            ('    if (target) limits.target = limit(v,"target",0,1000000000);',
             '    if (target) limits.target = limit(v,"target",0,1000000000);\n'
             '    if (pace) {\n'
             '        if (!limits.target) throw std::invalid_argument("missing work target");\n'
             '        limits.pace_from = limit(v,"pace_from",5,limits.depth);\n'
             '    }')]
    }
    for name, edits in changes.items():
        path = src / name
        code = path.read_text()
        for before, after in edits:
            code = replace(code, before, after)
        path.write_text(code)
    return sha(files(src))


def settings():
    config = read(PLAN)["settings"]
    compare(["maximum", "balanced"], list(config))
    for pace, floor in (("maximum", 7), ("balanced", 5)):
        compare(dict(depth=9, target=1500000, pace_from=floor), config[pace])
    return config
