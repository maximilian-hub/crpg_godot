# What ordinary Dupre knew at timeout

**Decision:** investigate a narrow fallback rule for a nonlethal hit that leaves
a *different* friendly major to be taken. Wraith 42 is a reproducible gameplay
case, not a synthetic or pressure-scheduler regression. Do not change live
weights, raise the clock, or credit all apparent recaptures on this evidence.

## Evidence, not hindsight

We selected eight actual recorded fallback turns from seven games where the
next player action removed a queen or rook, or damaged the CPU king. The
[manifest](dupre_fallback_cases.json) freezes the pre-move position AND both
played actions. This is a deliberately loss-enriched, all-Black sample, not a
blunder rate. Other frames in the same games can be good controls. Neither
reserved game was opened. Old exports often omit individual reply identities.
The timing claims below describe **current replays**, not the historical CPU.

Headless desktop Godot 4.5.2, serial, ordinary brain, restored recorded RNG,
partially reconstructed history, book off, recorded reply cap, five seconds.
The plain run has no observer. A separate observer records engine-clock time
only **after** Dupre commits a reply slot; it collects no extra board facts
inside search. Afterward, we independently resolve all legal replies to each
shortlisted root (and the historical root if legal), with the same core and
secondary-choice policy. Join by root, piece, kind, origin, destination and
entire path; preserve duplicate slot multiplicity for granted moves. An
evaluated board is not necessarily a fact the fallback retained. A missing
reply is not a good reply. A bounded score is not exact.

All eight traced decisions matched the corresponding uninstrumented move.
**1,510 committed slots reconciled against 4,836 settled legal reply slots
across 92 roots**, with no unresolved replay branches. Two diagnoses received
a second plain five-second run and an ordinary no-clock/no-cap reference.
The trace can alter how much fits: Cannon's move completed in the plain run
but not in the trace. No speed or rendering claims.

| Position (Black) | Plain five-second choice | What the board says |
|---|---|---|
| Wraith 42 | Bishop b4 hits king e1 | **Witnessed queen loss; credible unfinished rescues.** See below. |
| Minotaur 42 | Kh7–g8 | Witnessed queen loss, but the obvious queen trade has a lethal recapture trap. |
| Rhetorician 20 | Qg1xh2 | Keeps the queen against every reply. The old queen sacrifice no longer reproduces here at five seconds. |
| Quarterly 46 | Qc5–a5 | Keeps the queen; the one-pawn material dip is not a major blunder. |
| Cannon 16 | Mortar e3 | White can take the queen on e7; Black can take the white queen back. The plain search verified the shot under its reaction policy. Not an isolated fallback failure. |
| Slime 85 | Rf4–c4 | Qxc4 takes a rook, but Qg3xe1 takes a rook back. Do not veto on the first capture alone. |
| Slime 172 | Qa2–c4 | Dupre saw the hit from f8; **every shortlisted move** allows a king HP loss on a reply. No safer shortlisted HP alternative established. |
| Leviathan 17 | Kd7–d8 | Keeps all nine HP against every reply, unlike the recorded pawn push. |

### Wraith: not a failure to see the pawn

White has a Quarterly pawn on g4 with **granted bishop movement**. Black's
bishop hits the four-HP king on e1, leaving it on three HP. At **0.638 s**
the trace already includes g4xe6, taking Black's queen; that is also the reply
the human actually played. Starting material balance was −5; after the pawn
takes, −14. Across all legal immediate answers none wins and even the best
material answer (Bxg2) only brings it to −11. This is concrete loss, not just
a negative evaluation. There is real attacking compensation: in the saved
game the bishop subsequently drove White to one HP. It did not win that race.

Qe5 and Qxg4 were ordinary shortlisted material rescues, not moves added by
the audit. Both preserved Black's one-HP king **and queen** against every
immediate legal reply (58 and 52 slots). Qxg4 actually removes the granted
pawn. At decision time the bishop and Qe5 each had 8/58 replies covered
(8/19 vs 8/20 forcing). Both were UNCERTAIN with zero heuristic `known_loss`;
that number measures an evaluation delta, **not** observed material loss.
The fallback puts `king_attack` ahead of `material_obligation`. The existing
major-exchange safeguard tracks the attacking rook/queen itself, not a
queen elsewhere left behind by a bishop hit.

Both plain five-second trials chose the hit, as did the trace. Unlimited
ordinary Dupre chose **Qe5 in 31.8 s**, scoring it −126.4 vs −132.5 for the
hit; independently audited alternatives make the case, not that score alone.
This is evidence for a more selective judgment at timeout, **not** proof
Qe5 wins the game or that giving a queen for king damage is always wrong.

### Minotaur: don't fix the wrong problem

Both plain five-second runs and the trace chose Kg8. At 0.658 s the trace
already included Qf5xd6 taking Black's queen. No immediate answer wins or
wins back comparable material. But Black has only one king HP: ten of the
13 shortlisted alternatives/roots were refuted outright. Charge h2 and Qg6
also allow the queen to fall. Unlimited Dupre preferred **Qg6 in 6.4 s**.
After Qxg6, Kxg6 restores material to its starting balance; it is legal,
but **Rg1xg6 kills Minotaur immediately**. A separate rules replay settled
all 40 White replies to that recapture. Black needn't recapture; this is
not proof Qg6 loses by force. Keep this as a negative control for any rescue
rule, not a required Qg6 or Charge selection.

## Proposed next experiment (not a shipped policy)

Use ordinary breadth and the same five seconds. When a shortlisted direct
nonlethal hit competes with an actual rescue of a threatened major, observe
whether a *completed* opponent reply takes that major elsewhere. Test a
bounded preference for a positively supported rescue within the same fallback
risk tier. Never elevate a root just because fewer of its replies have been
examined. Preserve terminal wins, forced defenses, low-HP races and concrete
compensation; when evidence is insufficient, keep the existing decision.
Don't use optimistic partial scores or change the meaning of verified.
Gate on Wraith playing a queen-preserving move at five seconds, plus the
Slime exchange, lethal Minotaur recapture and existing king-hit controls;
only then test the untouched holdouts. No new recordings needed for this gate.

## Reproduce

From the game root with the original recordings available, set `GODOT` to
the executable and use a fresh directory. Keep timed runs serial:

```sh
out=$(mktemp -d)
for stage in plain trace audit; do
  python3 -B tools/review_dupre_fallback.py --godot "$GODOT" --out "$out" --stage "$stage" || break
done
for stage in repeat full; do
  python3 -B tools/review_dupre_fallback.py --godot "$GODOT" --out "$out" --stage "$stage" --cases wraith42 minotaur42 || break
done
python3 -B tools/summarize_dupre_fallback.py "$out"
"$GODOT" --headless --path . --script res://tools/check_dupre_minotaur_recapture.gd -- "$out/minotaur42.fixture.json"
```

The CSV printed by the summary includes the clock on observed harmful replies,
coverage, warnings, actual HP and material floors, and the best material answer
to **one** worst immediate material reply. Those floors can come from different
lines. The audit counts on-board material, not long-term positional value,
hidden cargo or the worth of sacrificing material for king HP. The Minotaur
continuation is an offline check, not added depth for the playing AI.
