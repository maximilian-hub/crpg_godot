# One decision before the loss

We revisited the 11 endings from [the last-defense study](DUPRE_LAST_DEFENSE.md)
where Dupre had **no** immediate escape at his final decision. One own turn
earlier, **six boards still had a defense, five did not**. Today's ordinary
Dupre allowed the recorded setup on all six, both at five seconds and with
the clock and reply cap disabled. This is a sample of recorded losses, not
an estimate of how often Dupre blunders.

Here a **defense** means: play the proposed move; for *every* legal enemy
reply that leaves the game live, have at least one answer that survives *all*
immediate enemy replies. Winning or drawing within the sequence also counts.
This proves survival of the next two enemy turns, not survival of the game.
No four-ply search was added to Dupre.

| Dupre / frame (opponent) | Five seconds | Uncapped | Recorded enemy setup | Alternative surviving every setup |
|---|---|---|---|---|
| Slime 196 (Arakne, 200-turn game)† | Engulf b7 | same | Qc8 | None |
| Slime 158 (Quarterly) | h4 | same | Rh8 | None; Engulf h5 answers Rh8 but loses to Rg7 |
| Wraith 54 (Quarterly) | Rf8 | summon on d2 | granted pawn takes on a7 | **Rb7** (68 setups) |
| Wraith 17 (Minotaur)† | Nd5 | same | king hits e8 | King attacks e7 (33) |
| Cannon 156 (Necro, long game) | Kc4 | same | Bf1 | Kb6 (59) |
| Necro 68 (Arakne) | Kxg4 | same | Rh4 | **Kg6** (57) |
| Quarterly 108 (Cannon) | Kf2 | same | Qe2 | None; Kh2 fails to the Cannon's move to c8 |
| Quarterly 92 (Necro)† | pawn a4–d4 | same | bone pawn e7 | None |
| Cannon 158 (Necro) | Be4 | same | Qb8 | Ba6 (61) |
| Arakne 130 (Rhetorician) | a5–b7 | same | b3–b5 | a5–a6 (56) |
| Leviathan 51 (Arakne) | c4–e3 | same | e1–e3 | None; c4–e5 fails to h3–g5 |

Each alternative is a witness, not necessarily the only or best move. For
all 22 ordinary decisions, the chosen move survived every immediate reply but
the recorded setup left no escape. All 11 uncapped decisions completed with
no invalid or incomplete candidates. “Verified” means verified to Dupre's
existing horizon, not that the king is safe on the turn after that.

† After replaying the recorded move and setup, eight simulated positions
matched both exported snapshots. Three differed: Slime 196 in the king's
custom state, Wraith 17 in the projectile's custom state, Quarterly 92 in one
piece's coordinate. Their results describe today's replay from the recorded
pre-move board; don't assume the historic continuation was identical. Both
highlighted cases matched exactly.

## Two distinct failures

**Wraith 54 — a useful move never reached search.** The one-HP king is on
a8. White's a6 pawn has rook and knight movement grants. Rb7 lets the king
take that pawn after it captures on a7: all 51 immediate replies then leave
Black alive. Rb7 also has a defense to every other setup. The raw policy
ranked it 25th of 36; it was absent from the 18 searched moves. Dupre didn't
overlook the pawn advance itself: in the uncapped summon line he scored it as
a completed, forcing reply, but failed to recognize the resulting forced loss.
When searched in isolation, Rb7 scored −120.7 versus −585.8 for the ordinary
completed choice (higher is better).

Counterfactual: append just Rb7 as the 19th ordinary candidate, without
giving it a policy bonus or more time. At completion Dupre **switches to
Rb7**, verified. At five seconds he **still plays Rf8** (two trials, both
unverified). Admission matters, but admission alone is not a viable timed
patch. To repeat, use stages `admit-five` and `admit-full` with
`--cases android_player_QI_v_dupre_wraith.54 --choice b8-b7` after `setup`.

**Necro 68 — a useful move was searched and lost on score.** Dupre could move
his one-HP king to g6, or capture a pawn on g4. He finished both: 57 replies
after Kg6, 55 after Kxg4. He even examined Rh4 in both lines. The completed
worst-reply scores favored the capture, 168.9 to 140.2. Yet after Kxg4 Rh4
every legal answer loses; after Kg6 there is a defense to every setup.
A bigger shortlist alone cannot fix this case.

**Next experiment:** start with Necro 68, where no new candidate is needed.
Try an offline, bounded check after a reply leaves a one-HP king threatened:
does any legal defense escape an immediate terminal hit? Stop on the first
escape; report a forced loss only if every defense has an actual losing
witness. Treat incomplete work as unknown. Compare the chosen move at five
seconds and at matched work, not just at completion. Use the five
already-lost boards as controls against false promises of safety. Test Wraith
54 separately as a nomination problem; resist broadening every shortlist or
searching all moves four plies deep.

Completed experiment: [Can Dupre recognize a forced king loss at the leaf?](DUPRE_KING_NET.md).

## Reproduce and interpret

First run the last-defense study. From the project root, with the Godot
executable, its resulting summary path, and a fresh output directory:

```sh
for stage in setup classify five full report; do
  python3 -B tools/review_dupre_previous_defense.py --stage "$stage" \
    --godot "$GODOT" --last "$LAST_DEFENSE_SUMMARY" --out "$STUDY_OUT" || break
done
```

The offline checker uses 296 legal root paths, not just the shortlisted
moves. It tries all immediate replies and the recorded setup first. For
surviving candidates it tries every legal enemy setup, stopping on the first
forced loss, or on the first defense that passes the full test. An illegal
recorded setup alone does not clear a root. Failed resolution, an unhandled
extra turn, or an empty nonterminal set is not proof. Native path/piece
identity, captured RNG, reconstructed recent history, ordinary search
settings except the explicit limits, and normal secondary-choice policies
are preserved. The book is off. Human reaction choices, alternative random
outcomes, and longer wins are outside the test. The report checks fixture
hashes and the decision/audit legal sets before joining its results.
