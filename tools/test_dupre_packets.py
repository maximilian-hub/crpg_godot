"""Keep the deadline, actual diagrams and full ordered continuation together."""
import unittest
from unittest.mock import patch
from check_dupre_packets import compare_routes,inspect_resume


def diagram(piece):
    return "w"+piece+"0"*63


def packet(boards,left=3,line=None):
    return dict(board=boards,left=left,route=[1,-2,2,1] if line is None else line)


class Packets(unittest.TestCase):
    def test_identical_backups_share_space(self):
        a,b = [diagram(x) for x in "AB"]
        result = compare_routes([packet(a),packet(b),packet(a)],[packet([a,b])])
        self.assertEqual((result["raw"],result["diagrams"],result["groups"]),(3,2,1))
        self.assertLess(result["after"],result["before"])

    def test_equal_diagram_can_have_multiple_legal_continuations(self):
        a = diagram("A")
        alternatives = [packet(a),packet(a,left=4),packet(a,line=[2])]
        self.assertEqual(compare_routes(alternatives,alternatives)["groups"],3)
        with self.assertRaises(ValueError): compare_routes(alternatives,alternatives[:2])

    def test_no_losses_or_advertised_extra_answers(self):
        a,b,c = [diagram(x) for x in "ABC"]
        raw = [packet(a),packet(b)]
        for bundle in ([],[packet(a)],[packet([a,b,c])],[packet([a,b],left=4)],
                       [packet([a,b],line=[2,-2,2,1])],[packet([b,a])],
                       [packet([a,a,b])],[packet(a),packet(b)]):
            with self.subTest(bundle=bundle),self.assertRaises(ValueError):
                compare_routes(raw,bundle)

    def test_oversized_collection_is_not_a_single_envelope(self):
        a = packet(diagram("K"))
        with self.assertRaises(ValueError): compare_routes([a]*2049,[a])
        indexed = [packet(diagram("K"),line=[x]) for x in range(1,258)]
        with self.assertRaises(ValueError): compare_routes(indexed,indexed)

    @patch("check_dupre_packets.check.diagram",return_value=diagram("K"))
    @patch("check_dupre_packets.check.run")
    def test_reject_one_strategy_before_accepting_another(self,run,_):
        d = diagram("K")
        msg = dict(position={},carry=[packet(d,line=[2]),packet(d,line=[1])])
        info = dict(tokens=[1],latest=1,depth=3,search=0,audit=1)
        ok = dict(status="completed",stop="continue_win",verification="extended_win",value=999999,
                  depth=0,iterations=[],extension_win=info,resolutions=1,line=[dict(grant="pawn")])
        bad = dict(status="open",work=0,audit=1)
        both = dict(ok,extension_win=dict(info,audit=2),resolutions=2)
        run.return_value = [bad,ok]
        self.assertEqual(inspect_resume(None,msg,both,[1]),1)
        self.assertEqual([x["carry"] for x in run.call_args.args[2]],[[v] for v in msg["carry"]])
        for combined in (dict(both,resolutions=1),dict(both,line=[dict(grant="rook")]),
                         dict(both,extension_win=dict(info,audit=3))):
            with self.assertRaises(ValueError): inspect_resume(None,msg,combined,[1])
        for results in ([bad,bad],[ok,ok],[dict(bad,work=1),ok]):
            run.return_value = results
            with self.assertRaises(ValueError): inspect_resume(None,msg,both,[1])


if __name__=="__main__": unittest.main()
