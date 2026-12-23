"""Offline checks for the pinned native pilot, without access to any game exports."""
import unittest
from copy import deepcopy
from pathlib import Path
from statistics import median

import check_dupre_native as audit
import run_dupre_native_reference as ref
import run_dupre_native_transfer as bridge
from dupre_supplement import digest, read, sha


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = read(audit.REFERENCE)
        cls.scope = read(ref.SCOPE)
        cls.lock = read(audit.LOCK)
        cls.data = audit.frozen()
        cls.rows = {r["id"]:r for r in cls.data["rules"]}

    def test_sources(self):
        self.assertEqual(self.scope,self.ref["protocol"]["scope"])
        for path,value in self.lock["sources"].items():
            self.assertEqual(digest(Path(path)),value,path)
        for name,value in self.ref["protocol"]["tools"].items():
            path = ref.ROOT/name
            self.assertEqual(digest(path if path.exists() else Path("tools")/name),value,name)

    def test_counts_and_public_boundary(self):
        totals = {k:sum(v[k] for v in self.lock["counts"].values())
                  for k in ("roots","transitions","options","rejections","events")}
        self.assertEqual(totals,dict(roots=92,transitions=182,options=36,rejections=23,events=1036))
        reqs = audit.requests(self.data["rules"])
        for req in reqs:
            self.assertEqual(set(req),{"id","position","reject","reject_options","lines"})
            for steps in req["lines"].values():
                self.assertTrue(all(set(s) in ({"action"},{"option"}) for s in steps))
            self.assertTrue(all(isinstance(x,str) for x in req["position"]["random_states"].values()))
            if req["id"] in self.scope["timed"]:
                self.assertEqual(sha(req["position"]),self.ref["cases"][req["id"]]["snapshot"])

    def test_generator_panel(self):
        states,actions = audit.legal_panel(self.data["rules"])
        self.assertEqual(len(states),149)
        self.assertEqual(len({sha(s) for s in states}),len(states))
        self.assertEqual(sum(map(len,actions)),4075)
        self.assertEqual(sum(a["kind"]==1 for group in actions for a in group),897)
        self.assertTrue(all(a["kind"]==0 for r in self.rows.values() for a in r["initial"]["legal"]))
        for state,group in zip(states,actions):
            self.assertNotIn("legal",state)
            if state["choice"] or state["position"]["battle"]["over"]:
                self.assertFalse(group)
        changed = deepcopy(actions)
        i = next(i for i,g in enumerate(changed) if any(a["kind"]==1 for a in g))
        changed[i] = [a for a in changed[i] if a["kind"]==0]
        with self.assertRaisesRegex(ValueError,"length mismatch"):
            audit.compare(actions,changed,"legal")

    def test_pairs_and_work(self):
        cases = self.ref["cases"]
        planned = ref.requests(dict.fromkeys(cases,{}),self.scope)
        self.assertEqual(len(planned),36)
        for n,c in cases.items():
            rows = c["samples"]
            self.assertEqual([r["id"] for r in rows],[p["id"] for p in planned if p["id"].startswith(n+".")])
            self.assertEqual(c["median_us"],median(r["elapsed_us"] for r in rows if "costs" not in r))
            for r in rows:
                self.assertEqual("costs" in r,r["id"].endswith(".1"))
                if "costs" not in r:
                    continue
                self.assertEqual(sum(r["costs"].values()),r["elapsed_us"])
                self.assertEqual(sum(r["core"].values()),r["costs"]["primary"]+r["costs"]["choice"])
                self.assertEqual(r["copies"],r["primary_count"]+r["choice_count"])
                self.assertEqual(r["copies"],c["work"])
                self.assertEqual(r["choice_count"],13 if n=="cannon158" else 0)
            s = self.data["search"][n]["search"]
            self.assertEqual((s["depth"],s["value"],s["resolutions"]),(3,c["value"],c["work"]))
            self.assertEqual(s["line"],read(ref.FILTERED)["comparison"][n]["line"])
        self.assertEqual(self.data["search"]["cannon158"]["search"]["extension"]["wins"],639)

    def test_independent_repeat(self):
        repeat = read(ref.ROOT/"repeat.json")
        audit.compare(self.ref["protocol"],repeat["protocol"])
        self.assertNotEqual(self.ref["outputs"],repeat["outputs"])
        self.assertEqual(set(self.ref["cases"]),set(repeat["cases"]))
        for n,case in repeat["cases"].items():
            first = self.ref["cases"][n]
            for k in ("signature","snapshot","value","work","move"):
                audit.compare(first[k],case[k],n+"."+k)
            self.assertEqual([s["id"] for s in case["samples"]],[s["id"] for s in first["samples"]])
            self.assertEqual(case["median_us"],median(s["elapsed_us"] for s in case["samples"] if "costs" not in s))
            for s in case["samples"]:
                if "costs" in s:
                    self.assertEqual(sum(s["costs"].values()),s["elapsed_us"])
                    self.assertEqual(sum(s["core"].values()),s["costs"]["primary"]+s["costs"]["choice"])
                    self.assertEqual(s["copies"],case["work"])

    def test_choice_and_scope_guards(self):
        for fault in ("owner","option","scope","rng"):
            with self.subTest(fault=fault):
                row = deepcopy(self.rows["cannon158"])
                step = row["lines"]["forecast"][1]
                if fault=="owner":
                    step["state"]["choice"]["owner"] = "black"
                if fault=="option":
                    step["answers"].pop()
                if fault=="scope":
                    step["state"]["position"]["pieces"][0]["type"] = "fool_king"
                if fault=="rng":
                    step["state"]["position"]["random_states"]["lunacy"] = "0"
                with self.assertRaises(ValueError):
                    audit.verify_case(row,self.scope)

    def test_strict_candidate_comparison(self):
        line = self.rows["cannon158"]["lines"]["impact"]
        for fault in ("path","legal","id","clock","impact","type","length"):
            with self.subTest(fault=fault):
                changed = deepcopy(line)
                if fault=="path":
                    changed[0]["command"]["action"]["path"].clear()
                if fault=="legal":
                    changed[0]["state"]["legal"].reverse()
                if fault=="id":
                    changed[0]["state"]["piece_order"].reverse()
                if fault=="clock":
                    changed[3]["state"]["position"]["autonomous_entities"][0]["custom"]["landing_turn"] += 1
                if fault=="impact":
                    changed[-1]["events"].pop()
                if fault=="type":
                    changed[-1]["state"]["position"]["battle"]["over"] = 1
                if fault=="length":
                    changed.pop()
                with self.assertRaisesRegex(ValueError,"candidate"):
                    audit.compare(line,changed,"candidate")

    def test_search_comparison(self):
        base = self.data["search"]["italian"]
        for field in ("value","depth","resolutions"):
            changed = deepcopy(base)
            changed["search"][field] += 1
            with self.assertRaisesRegex(ValueError,field):
                audit.compare(base,changed)

    def test_transfer(self):
        result = read(ref.ROOT/"transfer.json")
        sources = result["build"]["sources"]
        for path in (bridge.DRIVER,bridge.BRIDGE,Path(bridge.__file__)):
            self.assertEqual(sources[path.name],digest(path))
        self.assertEqual(set(result["cases"]),set(self.scope["timed"]))
        for n,c in result["cases"].items():
            self.assertEqual(c["snapshot"],self.ref["cases"][n]["snapshot"])
            self.assertEqual(c["repeats"],100)
            self.assertGreaterEqual(c["p95_us"],c["median_us"]["total"])
        bad = {"a":dict(bytes=1,samples=[[1,2,3,7]]*100)}
        with self.assertRaises(ValueError):
            bridge.summarize(bad,{"a":{}})


if __name__=="__main__":
    unittest.main()
