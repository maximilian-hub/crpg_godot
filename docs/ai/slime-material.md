# Dupré • How much is a swallowed piece worth?

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Slime rules](native-slime.md) · [Reproducible results](../../tools/dupre_native/cargo/checks.json) · 22 December 2026

**Keep the original offline Slime evaluator.** Giving a swallowed piece its full value helped a few short searches. By four plies both builds picked the same move on every board that reached that depth. The change missed the [advance criteria](../../tools/dupre_native/cargo/design.json). The playable preview, normal game and opening book are unchanged.

## What the experiment measured

Engulf takes a piece off the board temporarily. The fast evaluator stops counting that piece until it returns. The [trial](../../tools/dupre_native/cargo/material.patch) continued counting its ordinary material value for the piece's owner. Neither side received attacks or moves for a stored piece. Both players used the same rules, prompt policies, terminal checks, search depth, move ordering and clock. A pawn is worth 10 points. A queen is worth 90.

We [froze](../../tools/dupre_native/cargo/freeze.json) 12 situations, each with two variations and both colors, before scoring. These 48 positions include a rescue, delayed pawn progress, a durable rook, a corner escape, an exposed carrier, promotion on release, a blocked release, Split, pursuit, release timing and granted movement. We also ran four earlier queen examples, twelve tactical controls and the two packed middlegames. Mirrors, variations and repeated searches on the same board share evidence.

For every different first move, Godot played it and settled the prompts. Each build then received just the public position and five new plies to find the best continuation it could. The next actor can be either side. We compared both alternatives from the original mover's perspective. A gain requires both searches to prefer the new choice strictly. The engines share almost all their code and their assumptions about reactions. Agreement provides evidence within this horizon. It cannot prove long-term advantage.

| Search limit | Fresh gains | Fresh losses | Changes on earlier queen boards | Changes on tactical or packed boards |
|---|---:|---:|---:|---:|
| 1 ply | 10 | 2 | 2 gains | 0 |
| 2 plies | 8 | 2 | 2 gains | 0 |
| 3 plies | 2 | 0 | 0 | 0 |
| 4 plies | 0 | 0 | 0 | 0 |
| 5 plies | 0 | 0 | 0 | 0 |
| 840 commands | 3 | 0 | 0 | 0 |

The 31 disagreements led to 42 distinct positions and 84 fresh searches. The command limit is a separate test of interruption. It exhausted the budget at different depths on different boards. Four immediate wins ended at one ply for both players. The other 62 finished five plies without a work cap. All 66 final decisions and scores matched even though 11 forecasts differed later in the line. At depth five the exact scores of 22 alternatives changed on four boards, the armored rook and two-HP queen in both colors.

## What changed in play

- **An enemy queen with two HP.** The Slime can hit her directly or swallow her. At depths one and two the original evaluator preferred Engulf by 90. The trial scored a tie and played the direct hit. At five plies both preferred the hit by 90. Full credit removed the short-lived reward for hiding the queen. The trial also made the opposite assumption, that an immobilized piece is worth as much as an active one.
- **A friendly pawn on e5.** At one and two plies the trial swallowed it. The original moved the king from d6 to c6. Both fresh searches rated swallowing one pawn worse, −100 against −90. By five plies both moved to c7. Black reproduced the result. This was the only fresh situation that got worse at the shorter depths.
- **A rook with two HP.** At 840 commands both builds had finished three plies. The original swallowed the rook. The trial hit it. Both fresh defenses scored the direct hit 40 points better. This held in both colors. The third change under the cap involved a delayed release and a knight retreat in the Black layout. Its mirror had already reached four plies. All three trial choices matched the eventual five-ply decisions.
- **Avoiding defeat.** In two mirrored situations the trial avoided a forecast loss earlier. In another it merely delayed the predicted loss. The table counts a later defeat as a better search score. None of these examples warrants a win claim.

After the primary result we [specified a separate check](../../tools/dupre_native/cargo/children.json) of all 98 positions one move beyond the two packed middlegames. Both players finished five plies on every position. Five later lines changed. No first move or final score changed. These positions come from two games and carry no weight in the original decision.

## Cost and correctness

On the 66 boards the original simulated 746,180 commands and the trial 738,205, about 1.1% fewer. On the 98 follow-up boards the counts were 13,454,542 and 13,445,950, a difference under 0.1%. These counts exclude the separate searches that opened every first move to a full scoring window.

| Headless Intel Mac, Godot 4.5.2 | Move by both | Original median | Trial median |
|---|---|---:|---:|
| Quarterly Initiative vs Slime, White | g2–g3 | 320 ms | 330 ms |
| Slime vs Arakne, Black | Bc5–b6 | 228 ms | 225 ms |

All 24 timed decisions reached five plies inside seven seconds. Each cell is six runs across two batches with order varied. Time includes setup and return of a playable decision. The CPU then executed the move and the harness verified the result. The small differences run in opposite directions. These two positions give no reliable speed, frame pacing or mobile estimate.

- The [independent Godot search](../../tools/dupre_native/cargo/search.gd) matched both 840-command traces on all 66 boards and two additional boards with both Slimes carrying pieces. Separate full-window searches verified the winning first move and score at each completed depth.
- The [replay](../../tools/dupre_native/cargo/replay.gd) checked 760 lines from the main panel, all 84 fresh continuations and 196 forecasts from the extra positions. It distinguishes a moving pawn's promotion from a released pawn's choice.
- Godot checked 724 first-move options for survival through the next action, allowing prompt owners to choose. Both players passed all 132 selected-move checks apiece across short and full searches, including after fixing the actual prompt policy. In both corner tests only Engulf avoided immediate defeat. It still lost later in the search.
- Both builds preserved the two knight underpromotions and two five-action forced wins. The trial reproduced both ordinary and capped searches with address and undefined-behavior sanitizers.

**When to revisit.** Keep the short tests for devices or difficulties that frequently stop at two or three plies. Reopen evaluation for the strongest player when a fresh full-depth decision demonstrably misjudges release timing, a blocked exit or the loss of activity while carrying. Test that specific cost against the rescue and delay controls. Proceed to the planning and controller checks using the original Slime worker.

## Reproduce

Start with the verified directories from the [Slime build](native-slime.md#reproduce). Use a new temporary output path outside the project. No private recordings are required.

```sh
python3 -B tools/run_dupre_cargo.py --godot "$GODOT" --verified "$work/check" --slime "$work/slime" --out "$work/cargo"
python3 -B tools/test_dupre_cargo.py
```

The [runner](../../tools/run_dupre_cargo.py) builds two isolated workers. It verifies source fingerprints, deterministic evidence and played decisions against the archive. Times, memory observations and binary hashes remain local measurements. Nothing is installed.
