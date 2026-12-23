# Dupré • Can mobility break the opening ties?

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [First playtest review](first-preview-review.md) · [Source and compiler fingerprints](../../tools/dupre_native/mobility/checks.json) · 22 December 2026

**Park both experiments. Keep the repaired preview.** Both changes removed the repeated rook moves in a Classic opening. Neither consistently improved decisions when the opponent received a fresh search. The second nearly doubled the number of commands simulated. The next engineering step is Slime coverage.

## What changed on the board

We played the first eight moves of a Classic mirror three times with the book off, giving each player its own new position after every move. The [replay](../../tools/dupre_native/mobility/mirror.json) used five plies and no clock. Godot verified the actual choices and resulting positions.

| Player on both sides | First three moves | What happened next |
|---|---|---|
| Repaired preview search | 1.b3 Nc6 2.a3 Nf6 3.e3 e6 | Black spent moves five through eight on Rb8, Ra8, Rb8, Ra8. |
| Prefer immediate mobility on quiet ties | 1.e3 e6 2.Nc3 Nc6 3.Bd3 Qg5 | Black took the queen to e5, f6 and h6. |
| Evaluate both armies' mobility at the horizon | 1.e3 e6 2.Qg4 Nc6 3.Bb5 a6 | The bishop retreated to e2 and White moved the queen again on move five. |

This was a diagnostic after the comparisons. Each variation removed the symptom and introduced other questions about repeated moves. The players had no opening book, personality or extra history preference. No game ran to completion.

## How to read the comparisons

One mobility point is one distinct destination of a friendly bishop or knight, including captures. Two different knights can each use the same square. Duplicate routes by one piece count once. The [Godot oracle](../../tools/dupre_native/mobility/oracle.gd) uses the original mover's analysis actions on the settled board, with the opponent still on turn. Stunned pieces and abilities contribute nothing.

We froze 28 new openings with 14 turns per color, including four Quarterly Initiative mirrors. The earlier Italian and Gambit parents, their 63 children and two 16-action mirrors were separate controls. Before the second experiment we froze another 16 positions, eight per color, including four Quarterly mirrors. We screened layouts for duplication. Positions from related openings remain correlated.

- At three and four plies, a hit means the candidate chose any leader in the original **five-ply** table. Each first move received its own full search window. An upper bound cannot establish equality. The score shortfall is the total distance from the five-ply leaders over the panel. A pawn is worth 10. A smaller total can hide individual regressions.
- At five plies, for each changed choice in the new panels and mirrors, we settled both alternatives and gave the opponent a **fresh five-ply search** with the original evaluator. Better and worse refer to the original mover's perspective. This tests a pair of moves, without proving either is best. The two reference searches share an evaluator, horizon limits and assumptions for prompts.
- These are deterministic offline comparisons. Work counts resolved commands including earlier iterations. Neither proposal advanced to the seven-second worker test, M4 qualification or rendered play. No strength claim follows from the counts.

## Trial 1 • Prefer the most mobility now

[Design](../../tools/dupre_native/mobility/design.json) · [Results](../../tools/dupre_native/mobility/assessment.json) · [Runner](../../tools/probe_dupre_mobility.py)

When the original leader is quiet, prefer a tied quiet move that maximizes the mover's mobility after settlement. Retain the original order on equal counts. Do not replace captures, promotions, abilities, castling, multi-landing moves or terminal results. Exclude hazards and interrupted turns.

| Panel and depth | Original hits → trial hits | Total shortfall | Changed | Better / worse |
|---|---:|---:|---:|---:|
| 28 new, three | 16 → 15 | 130 → 150 | 8 | 1 / 2 |
| 28 new, four | 17 → 12 | 130 → 170 | 18 | 1 / 5 |
| 63 older, three | 52 → 51 | 190 → 200 | 2 | 0 / 1 |
| 63 older, four | 50 → 50 | 200 → 200 | 3 | 0 / 0 |

At five plies 22 of the new boards had multiple leaders and 18 offered multiple quiet choices to replace a quiet leader. Thirteen changed. With fresh defense, **four improved, eight tied and one worsened**. The four-knight position gained a pawn's worth by playing Bc4 instead of returning the knight to b1. On the Quarterly center position ...d5 gave up a pawn's worth compared with ...Qc7. Both original opening parents reached a deeper leader, including the Italian improvement from Ng5 to Bg5. The Classic mirror improved two of 13 changes and tied the others. Quarterly improved two of seven, tied four and worsened one.

An important distinction emerged on the four Classic rook positions. When each was presented independently, the preference chose ...a6 every time. Each alternative scored the same as the rook move under fresh defense. A pawn move can open one more square without achieving useful progress.

The [optional playtest comparison](../../tools/dupre_native/mobility/excerpts.json) used only the previously frozen public positions. It changed 20 of 49 distinct decisions, four of six flagged and 16 of 43 unflagged. All four early ...Rb8 choices changed to ...e6. The ...Nxc2 knight offer and the Cannon ...e6 exception remained sole leaders. No annotations selected the winning move. These positions were excluded from the adoption criteria.

## Trial 2 • Evaluate the position at the end of each line

[Separate design](../../tools/dupre_native/mobility/leaf.json) · [Native experiment](../../tools/dupre_native/mobility/leaf.patch) · [Results](../../tools/dupre_native/mobility/leaf_results.json) · [Runner](../../tools/probe_dupre_mobility_leaf.py)

Turn off the first rule. At each nonterminal leaf, compare both sides' mobility. Multiply the existing score by ten, then add the difference capped at ±49. The smallest distinct primary evaluations are now 100 apart. Terminal scores retain their original distances. Ordering and depth are unchanged. All 725 selected commands across 145 boards and depths one through five remained in the original exact leader sets. Godot replayed the 290 principal lines and independently agreed with native mobility counts on their endpoints and a separate duplicate-grant control.

| Panel and depth | Original hits → trial hits | Total shortfall | Changed | Better / worse |
|---|---:|---:|---:|---:|
| 16 additional, three | 9 → 11 | 90 → 60 | 6 | 3 / 0 |
| 16 additional, four | 10 → 10 | 80 → 80 | 6 | 1 / 1 |
| 28 earlier, three | 16 → 17 | 130 → 120 | 11 | 3 / 2 |
| 28 earlier, four | 17 → 15 | 130 → 150 | 20 | 2 / 4 |
| 63 older, three | 52 → 53 | 190 → 170 | 5 | 1 / 0 |
| 63 older, four | 50 → 50 | 200 → 190 | 13 | 4 / 3 |

At five plies nine of the 16 additional positions changed. With fresh defense, **one improved, six tied and two worsened**. In the Quarterly fianchetto, Nc3 scored 20 better than Bxb7. After 1.b4 e5, e3 let Black answer ...Bxb4 and scored 10 worse than c3. On the earlier 28, three improved and three worsened. The two original mirrors together improved four and worsened none. Looking only at those mirrors would have overstated the benefit.

The original alpha-beta searches used 20,936,661 commands. The new evaluator used 40,497,460 across the same 145 boards, **1.93× the work**, before charging for generating the extra mobility information. In the Classic mirror alone work rose from 1,433,522 to 5,150,376. Finer score differences can prevent early cutoffs. These runs establish the cost in commands, without isolating the causes of each cutoff or measuring a wall-time ratio.

## Controls to carry forward

On the two pinned-knight boards the only proven survivors through the opposing action were h3 or h4 for White, h6 or h5 for Black. Developing the knight exposes the king on the first rank. Both experiments also retained the [two verified six-action defenses](native-exchange.md#two-defenses-verified-by-the-game-rules). Preserve the improved bishop, the b4 pawn loss and the Quarterly disagreement when testing new approaches.

For future opening work, try a bounded deeper comparison of a few genuine ties or a separate opening repertoire filtered by tested defenses. Raw destination counts do not distinguish a safe square from an invitation to lose a piece. Keep variety and personality distinct from demonstrated strength. Continue the roadmap with Slime first.

## Reproduce

Use the [promotion repair and exchange builds](first-preview-review.md#reproducing-the-checks) on the development Mac. Each command uses fresh temporary output. The first run writes the exact comparison tables for the second. The third replays the three actual openings. The fast tests only read project evidence.

```sh
python3 -B tools/probe_dupre_mobility.py --godot "$GODOT" --quarterly "$work/check" --exchange "$work/exchange" --worker "$work/repaired" --out "$work/mobility"
python3 -B tools/probe_dupre_mobility_leaf.py --godot "$GODOT" --worker "$work/repaired" --control "$work/mobility" --out "$work/leaf"
python3 -B tools/probe_dupre_mobility_mirror.py --godot "$GODOT" --worker "$work/repaired" --leaf "$work/leaf" --out "$work/mirrors"
python3 -B tools/test_dupre_mobility.py
```

The first command accepts an optional `--public` file containing the prior review's public snapshots keyed by game and frame. The runner verifies the complete public input hash before extracting openings. Omit it to reproduce all primary comparisons without access to private playtests.
