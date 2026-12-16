# Does Dupre distinguish losing now from losing later?

This is an **offline challenger** experiment, not a change to either sandbox layout. The [original M4 exam](DUPRE_FORESIGHT_EXAM.md) found a defect in terminal scoring: after **Ba6 Qb8**, the challenger knew it was losing, but scored all 55 legal actions equally. It spent a turn on a mortar and lost to Qxe8, even though blocking with Bc8 would make White work for the win.

## What changed

The flat reference uses +1,000,000 / 0 / −1,000,000 for a win, draw or loss. The experimental scorer subtracts one per primary action from a terminal win and adds one per primary action to a terminal loss. Draws stay zero; nonterminal positions use the same evaluator. Distance is measured from the current search root, not the match start. A retained action counts; a reaction or automatic pass inside its resolution does not. The winning side therefore prefers to finish sooner, and the losing side prefers to resist longer. This adds no extra depth, no survival bonus for ordinary positions and no knowledge of this particular defense.

## Reproduce

From the project root, using a fresh output directory per arm:

```sh
python3 -B tools/run_dupre_m4.py --godot "/path/to/Godot" --out /tmp/dupre-distance-run --distance
```

Omit `--distance` to reproduce the flat reference. The runner pins the arm for staged decisions, independent shallower searches, fresh follow-ups and grading. The fixed Qb8 check is a separate decision with no clock; neither its answer nor any future reply is supplied to the timed panel. Outputs preserve the action paths, scores, completed depths and the distinction between prediction and adaptation.

## Findings

At completed depth four on the Qb8 control, **Bc8 scores −999,996; mortar d6 scores −999,998**. Both root values are exact. The principal line is Bc8, Qxc8, Kd7, Qxd7. The new preference works: Black does not waste the one move that makes White find a second attack. It does **not** imply Black can save the game. The exhaustive small-board oracle agrees across both evaluators and four ordering schemes; separate checks cover an immediate versus delayed win, draws, retained turns, forced passes, invalid resolutions and interruptions.

| Seven-second decision, three trials each | Archived flat reference | Distance arm |
|---|---:|---:|
| Cannon 158: found Ba6 at the original decision | 0/3 | 0/3 |
| Cannon 34: forecast a useful delayed shot | 0/3 | 0/3 |
| Wraith 42: saved the queen | 1/3 | 2/3 |
| Quarterly 100: survived the pending impact | 3/3 | 3/3 |
| Two immediate wins: took the win | 6/6 | 6/6 |
| Corrected race: chose the first promotion | 3/3 | 3/3 |

The archived flat run and this rerun are **not** an interleaved speed trial. On Wraith the actual choice at each completed depth is unchanged: two plies gives up the queen; three saves it. Do not credit the scoring fix with improved Wraith strategy. On the original Cannon root, both arms completed depth three in 783 transitions and depth four in **19,441**; observed depth-four times were 22.38 s and 18.36 s respectively. On the separate Qb8 follow-up, distinguishing terminal distances actually **increased** completed depth-four work from 3,393 to 5,941 transitions (4.46 s historical vs 6.53 s in the uncapped control). Unequal terminal values can require more work to prove the best move.

**Decision:** keep distance scoring for the next offline challenger; no sandbox rollout. Given enough time at the *original* root, Cannon chooses Ba6 and earns the exam's plan credit: its forecast withstands the immediate test, it adapts to the alternative Qb8 by independently choosing Bc8 in 6.51 s, and the independent depth-three root is refuted. It did **not** predict Qb8, prove a draw, or find Ba6 under the seven-second clock. In the actual timed panel none of the three motifs earned added-plan credit, and one Wraith trial failed the safety gate. See the [complete distance scorecard](dupre_terminal_distance_results.json) and [flat reference](dupre_m4_results.json).

Next M5 experiment: try searching the previous completed iteration's principal line first as an **ordering hint only**. Measure transitions to the same completed depth and exact value, time to Ba6 and Qxg4, and whether the seven-second decisions improve. If it does not materially reduce that work, stop and profile the cost per transition rather than adding more scoring features.

Completed: [previous-line-first results](DUPRE_PV_ORDER.md). The follow-up became cheaper, but neither original target needed fewer transitions.
