"""Keep the Advanced experiment traceable to its independently measured changes."""
import unittest

from dupre_advanced import ENGINE,PLAN,SOURCES,combine_unit
from dupre_supplement import read


class Sources(unittest.TestCase):
    def test_qualified_inputs(self):
        self.assertEqual("3d.3n",read(PLAN)["phase"])
        for key,(label,lookup) in SOURCES.items():
            path = ENGINE/(label+".json")
            if key=="defense" and not path.exists(): continue
            data = read(path)
            for name in lookup.split("."): data = data[name]
            self.assertRegex(data["source"],r"^[0-9a-f]{64}$")

    def test_no_precedence_for_collisions(self):
        src = "a\nb\nc\n"
        first = src.replace("a","A")
        last = src.replace("c","C")
        self.assertEqual("A\nb\nC\n",combine_unit("f",src,dict(start=first,end=last)))
        with self.assertRaises(ValueError):
            combine_unit("f",src,dict(start=first,end=src.replace("a","B")))
        with self.assertRaises(ValueError):
            combine_unit("f",src,dict(start="one\n"+src,end="two\n"+src))
        with self.assertRaises(ValueError):
            combine_unit("f",src,dict(start=src.replace("a\nb","step"),end=src.replace("b","other")))

    def test_preserve_both_disjoint_orders(self):
        src = "entry\nexit\n"
        changes = dict(pursuit="entry\nif replace\nexit\n",memory="entry\nif tried\nexit\n")
        self.assertEqual("entry\nif replace\nif tried\nexit\n",combine_unit("search.cpp",src,changes))

    def test_rook_looks_at_prior_before_later_root_orders(self):
        before = ("        if (root) {\n"
                  "            if (it != ordered.begin()) std::rotate(ordered.begin(),it,it+1);\n")
        close = "        }\n"
        after = "        for (const Ranked &r : ordered) {\n            next();\n"
        body = "            try_development(prior);\n"
        src = before+close+after
        later = {k:"        if ("+k+") {\n            order();\n"+close for k in ("pursuit","memory")}
        changes = dict(leader=before+body+close+after)
        for k,v in later.items():
            changes[k] = before+close+v+after
            self.assertEqual(changes[k],combine_unit("search.cpp",src,{k:changes[k]}))
        self.assertEqual(before+body+close+later["pursuit"]+later["memory"]+after,
                         combine_unit("search.cpp",src,changes))

    def test_wire_names_agree(self):
        for path,q,sep in (("search.hpp","",", "),("search_wire.cpp",'"',",")):
            def sequence(*args):
                return "before\n"+sep.join(q+t+q for t in ("strategy_win",*args))+" };\nend\n"
            arms = dict(classic=sequence("tablebase"),defense=sequence("longest_defense"))
            self.assertEqual(sequence("tablebase","longest_defense"),combine_unit(path,sequence(),arms))
            extra = "        if (r.defense_work) value\n        if (r.verification == Verification::longest_defense) {\n"+"write\n"*9+"}\n"
            arms["defense"] = sequence("longest_defense").replace("end\n",extra+"end\n")
            if path=="search_wire.cpp":
                self.assertEqual(sequence("tablebase","longest_defense").replace("end\n",extra+"end\n"),
                                 combine_unit(path,sequence(),arms))
            else:
                with self.assertRaises(ValueError): combine_unit(path,sequence(),arms)
            arms["defense"] = sequence("wrong")
            with self.assertRaises(ValueError): combine_unit(path,sequence(),arms)


if __name__=="__main__":
    unittest.main()
