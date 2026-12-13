# Why Cannon Dupre misses Ba6 (frame 158)

**Not a timeout.** The only move that keeps the one-HP Cannon King alive
through the next two enemy turns ranks ninth of 14. The normal shortlist
contains six. Adding Ba6 alone does not fix the decision; neither does adding
it alongside the experimental trap check. No gameplay change from this study.

## What the bishop does

Black's king is on e8, its bishop is on d3, and White's queen is on b6.
After **Ba6 Qb8**, Black has 55 legal answers. Only **Bc8** survives all
immediate replies: it blocks the queen's line to e8. The other 54 lose.
After the played **Bxe4 Qb8**, all 58 answers lose; after **Bf1 Qb8**, all
54 lose. These are authoritative legal actions including the armies'
abilities, not orthodox chess checkmate assumptions.

Ba6 also passes the separate test against **all 61** legal White replies,
not just Qb8. It is unique at this horizon: of the 13 alternatives, four
allow an immediate loss, and the other nine lose to Qb8. This is evidence
of a survival resource, not a claim that Black can win the endgame.

## Where it disappears

1. **Shortlist.** Ba6 scores −16.374 in the move policy. The queen really
   can take the undefended bishop on a6. The policy charges −4.5 for the
   attacked destination and −12 for newly exposing an undefended bishop
   (the moved bishop itself counts). Moving away from the center contributes
   −0.4; the weighted endgame contribution is +0.526. The policy doesn't
   see the future interposition. That is not evidence to weaken hanging-piece
   penalties everywhere.
2. **Tactical score.** Append just Ba6, preserving all six normal roots,
   their ordering, and the budget. Both at seven seconds and without
   limits, Dupre examines all 61 replies to it and still picks Bxe4.
   Qb8 is examined on all three bishop lines, and ties for the worst score
   on each. It is classified as quiet, as is the later, noncapturing Bc8
   block; ordinary quiescence doesn't extend that block. The engine sees
   the queen move without distinguishing a forced loss from a survivable
   check. The 7.57-point advantage it assigns Bxe4 over Ba6 exceeds its
   five-point tactical selection margin.
3. **Final choice after a refutation.** Enable the offline single-proof
   reserve *and* admit Ba6. The experiment proves Bxe4 loses, and Ba6 now
   has the **best** completed search score (−652.26). But Bf1 (−654.99)
   is only 2.73 points behind. Within five points Dupre picks by adjusted
   policy; Bf1 wins that comparison (+0.168 vs −16.374, no repetition
   penalties). The one proof was spent on Bxe4. Bf1 is not proved safe
   against the same queen threat just because Bxe4 was refuted.

| Root | Policy rank | Qb8 in isolated traversal | Completed worst score | After Qb8 |
|---|---:|---:|---:|---|
| Bxe4 | 1 | 37/62 | −644.69 | No defense |
| Bf1 | 2 | 36/61 | −654.99 | No defense |
| Ba6 | 9 | 37/61 | −652.26 | Only Bc8 holds |

| Search arm | Seven seconds | Natural completion | Ordinary replies |
|---|---|---|---:|
| Production | Bxe4 | Bxe4 | 367 |
| Admit Ba6 only | Bxe4 | Bxe4 | 428 |
| Offline proof reserve only | Bf1 | Bf1 | 306 |
| Reserve + Ba6 | Bf1 | Bf1 | 367 |

All eight decisions finished with no incomplete or invalid candidates. The
seven-second runs used the ordinary 4,096 work cap; natural completion had
both limits off. Recorded RNG and reconstructed own history, book off.
Secondary choices use the simulation's policies, not all possible human
choices. The native replay of the recorded root and reply matched both
archived positions. No mobile or overall strength claim.

## Next experiment

Use a proved loss as an **alarm about a particular reply**, not as proof about
another board. When Qb8 refutes Bxe4, can an offline recovery pass find the
omitted Ba6 and the legal Bc8 block, and distinguish Bf1 from Ba6? Try
testing the witnessed threat against prospective replacements, starting
with immediate hits, captures of the attacker and interpositions. Re-match
the reply on each settled board; an unavailable reply or an unexamined defense
is not evidence of safety. Include the four immediate-loss alternatives here,
the Quarterly 108 example where a *different* setup wins, and the Wraith
forcing-coverage control. Measure at seven seconds and matched work before
proposing a live change. Do not globally widen the shortlist, discard the
policy margin, or increase depth on the basis of this one game.

Completed offline: [witnessed-threat recovery](DUPRE_ALARM_RECOVERY.md)
found Ba6 without a replay hint and retained the distinction between an
answer to Qb8 and proof against every other setup.

From the project root, using a fresh output directory:

```sh
python3 -B tools/review_dupre_cannon_ba6.py --godot "$GODOT" --out "$STUDY_OUT"
```

The driver reads the saved match, checks its position/action fingerprint,
and emits full trials and independent audits. The named-move admission is
an explanatory counterfactual, not a way for a live brain to discover Ba6.
