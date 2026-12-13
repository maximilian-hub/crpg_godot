import unittest

from review_dupre_fallback import identity
from summarize_dupre_fallback import join


class DeadlineEvidence(unittest.TestCase):
    def setUp(self):
        self.a = {"piece_id":"p", "from":[0,0], "target":[1,1], "kind":0, "path":[[1,1]]}
        self.other = dict(self.a, path=[[0,1],[1,1]])
        self.t = dict(source=1, fallback_usec=190, deadline_roots=[
            dict(action=self.a, index=0, total=2, covered=1)],
            committed=[dict(index=0, reply=self.a, usec=185)])
        self.audit = dict(source=1, audit=[dict(self.a, unsettled=0, reply_count=2,
            reply_facts=[dict(reply=self.a, facts=[4,1,0,2]), dict(reply=self.other, facts=[0,0,-9,2])])])

    def test_unseen_punishment_cannot_be_used_as_deadline_evidence(self):
        _, _, events = join(self.t, self.audit)[0]
        self.assertEqual([(t, identity(e["reply"]),e["facts"][0]) for t,e in events], [(185,identity(self.a),4)])

    def test_reject_late_or_uncommitted_witness(self):
        self.t["committed"][0]["usec"] = 191
        with self.assertRaises(ValueError): join(self.t, self.audit)
        self.t["committed"].clear()
        with self.assertRaises(ValueError): join(self.t, self.audit)

    def test_reject_wrong_caster_or_unsettled(self):
        self.t["committed"][0]["reply"] = dict(self.a, piece_id="q")
        with self.assertRaises(ValueError): join(self.t, self.audit)
        self.t["committed"][0]["reply"] = self.a
        self.audit["audit"][0]["unsettled"] = 1
        with self.assertRaises(ValueError): join(self.t, self.audit)

    def test_granted_move_duplicate_slots_need_matching_authoritative_multiplicity(self):
        self.t["committed"].append(dict(index=0, reply=self.a, usec=189))
        self.t["deadline_roots"][0]["covered"] = 2
        with self.assertRaises(ValueError): join(self.t, self.audit)
        slots = self.audit["audit"][0]["reply_facts"]
        slots[1] = slots[0].copy()
        self.assertEqual(len(join(self.t, self.audit)[0][2]), 2)
