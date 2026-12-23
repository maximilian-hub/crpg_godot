"""Check the rules-only development controls before measuring either search."""
import os
import tempfile
import unittest
from pathlib import Path

from dupre_supplement import invoke, read, sha

PANEL = Path("tools/dupre_danger_controls_v1.json")
LOCK = "fcf736a554105be57b735f65b7cc44eb7f5fc2bfd0a02f909009c1e935534669"


def mirror(move):
    return move[0]+str(9-int(move[1]))+move[2]+str(9-int(move[3]))


class DangerControls(unittest.TestCase):
    def test_frozen_survival_sets(self):
        data = read(PANEL)
        self.assertEqual(sha(data),LOCK)
        self.assertEqual(len(data),12)
        for kind,counts in [("block",(28,2,1)),("net",(9,7,3)),("stun",(3,3,1))]:
            for hp in (1,2):
                w,b = [data[f"{kind}_{hp}_{side}"]["roots"] for side in ("white","black")]
                self.assertEqual((len(w),sum(r["holds_two"] for r in w),sum(r["holds_four"] for r in w)),
                                 counts if hp==1 else (counts[0],)*3)
                self.assertCountEqual([(mirror(r["move"]),r["holds_two"],r["holds_four"]) for r in w],
                                      [(r["move"],r["holds_two"],r["holds_four"]) for r in b])
                for r in w+b:
                    self.assertEqual("refutation" in r,not r["holds_four"])
                    self.assertTrue(r["holds_two"] or not r["holds_four"])

    @unittest.skipUnless(os.environ.get("GODOT"), "Set GODOT for the rules replay")
    def test_legal_routes_and_witnesses(self):
        data = read(PANEL)
        examples = dict(block=["f5b1 h1b1 a1b1","f5f1 h1f1 a1b1 f1b1"],
                        net=["b5d6 h4h1 a1b1 h1b1"],stun=["c3c4 d4c2 f3f4 c2a1"])
        tasks = []
        for name,board in data.items():
            kind,hp,side = name.split("_")
            lines = examples[kind]
            if side=="black":
                lines = [" ".join(map(mirror,line.split())) for line in lines]
            tasks.append(dict(id=name,side=side,position=board["position"],lines=lines))
        with tempfile.TemporaryDirectory() as tmp:
            rows = invoke(os.environ["GODOT"],Path(tmp),"validate",tasks)
        for row in rows:
            name = row["id"]
            self.assertCountEqual(row["legal"],[r["action"] for r in data[name]["roots"]])
            kind,hp,side = name.split("_")
            if kind=="block": self.assertFalse(row["lines"][0][-1]["winner"])
            enemy = "black" if side=="white" else "white"
            self.assertEqual(row["lines"][-1][-1]["winner"],enemy if hp=="1" else "")


if __name__=="__main__":
    unittest.main()
