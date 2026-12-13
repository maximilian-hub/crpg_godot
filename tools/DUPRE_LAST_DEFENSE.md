# Did Dupre have a last defense?

Across 25 saved exports, 13 distinct non-book Dupre decisions were immediately
followed by an opponent victory. On today's rules, **11 of the 13 had no
one-reply escape**: for each legal root we found a legal winning response.
Don't attribute those losses to the last move. Investigate the previous
Dupre decision, starting with an identifiable threat and a concrete alternative.
That follow-up is now complete: [One decision before the loss](DUPRE_PREVIOUS_DEFENSE.md).

| Avoidable ending | Legal roots | Sole surviving move | Before (5 s / uncapped) | After (5 s / uncapped) |
|---|---:|---|---|---|
| First match against Leviathan, frame 44 | 24 | Kd7–d8; survives 60 replies | Kd8 / Kd8 | Kd8 / Kd8 |
| Quarterly Initiative vs. Minotaur, frame 48 | 22 | Charge h8–b8; survives 66 replies | Rh6 / Rh6 | Charge / Charge |

Minotaur had one HP. White's queen on f7 had a knight movement grant and
could kill on h8. The saved game played Nb8–a6. Before the patch today's
Dupre refuted all 12 shortlisted candidates, then picked an unsearched Rh6
(0.50 s timed / 0.43 s uncapped). Neither move stops Qxh8. The remaining
legal defense was to charge through Black's **own** knight. The ordinary
CPU acceptability filter had excluded it before ranking. Dupre now considers
it only for a lethal direct attack and a projected landing without a lethal
direct hit; his Minotaur policy counts the allied damage as a cost. Normal
candidate selection and authoritative verification still apply. The verified
Charge took 1.77 s / 1.88 s. These are individual headless decisions, not a
speed or playing-strength benchmark. The change does not establish a win.

## Reproduce

From the project root:

```sh
python3 -B tools/review_dupre_last_defense.py --godot /path/to/Godot --out /tmp/dupre-last-defense-new
```

Use an empty output directory. The script finds consecutive gameplay frames,
deduplicates position/action/reply and reconstructed decision context, writes
fixtures, and audits **every legal root**, including its native path. One
settled winning reply refutes it. A nonterminal root with the opponent to move
can survive only after **all** legal replies settle without an opponent win;
a failed or empty examination is not proof. Terminal results and retained
turns are reported separately. The two boards with defenses are also replayed
through normal Dupre at five seconds and at natural completion, reply cap off
in both. The original recordings are not edited.

This sample contained 391 root paths, 4,589 settled opposing replies and no
failed simulations. The before/after legal-root audit results were identical.
The analysis uses current rules, recorded RNG where available and Dupre's
usual choice policies. It does not enumerate every possible human reaction
choice, random outcome, or later continuation. Private opening state cannot
be restored; decision replays disable the book and reconstruct recent own
history. This is an outcome-selected set, not a blunder-rate estimate.
