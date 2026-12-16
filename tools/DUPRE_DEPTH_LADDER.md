# M3: offline Dupre depth ladder

This is a search experiment, not another selectable brain. Run from the game root:

```sh
python3 -B tools/run_dupre_depth_exam.py --godot "/path/to/Godot" --out /tmp/dupre-depth-new
```

Use a fresh directory. `--stage checks` builds the frozen inputs and runs the oracle and fault/budget tests; `trials` runs 24 serial decisions after the checks; `grade` grades those saved decisions separately. Individual headless runs accept `--script res://tools/dupre_depth_exam.gd -- FIXTURE trial cheap tactical 3 7000 -1` (depth, milliseconds, primary-action work cap; -1 disables a budget). No Godot realtime scene, live board, opening book, extra cores, native code or phone measurements. The result is computation time in a synchronous headless process, **not seven seconds of cooperatively scheduled sandbox thinking**.

## What is exact?

At a completed depth the value is exact **for the full legal primary move set, selected leaf evaluator, imported RNG and Dupre's secondary-choice policy**. It isn't a prediction against every possible human promotion, summon placement, or random outcome. The search follows the actual next actor after the pure core settles reactions and forced passes. Root side stays the evaluator's perspective. No quiescence, pass-as-a-move, transposition cache or shortlist. Terminal scores use the existing rules result.

Iterative deepening reports the last completed depth, not the deepest leaf touched. A fail-low competitor may have only an upper bound, not an exact tie. At a deadline the ordinary result is the last completed line; a concrete terminal enemy reply can disqualify its first move. A replacement is explicitly unverified and has no exact score. Crossing the deadline while an action settles cannot commit its evaluation. Positions with unsupported/unsettled choices stop the iteration. This does not claim protection against threats it never reached.

**Cheap scoring:** from the root actor's perspective, 50 points per king HP, 10 × the existing material table per non-king, and a single 10-point deduction per directly attacked king (symmetrically). No mobility generation, delayed-threat bonus, movement imitation, or king-specific strategy. The static arm uses the existing detailed pure-core static evaluator with the shared attack mask, not the entire production policy/search. Tactical order sorts the native legal list with the existing reply classifier; native order leaves it unchanged.

## What was checked?

- A separate exhaustive minimax visitor on the immediate win, corrected promotion race, defended pawn capture, and a compact mixed Necromancer board. Depths 1–3, both evaluators, native/tactical/reverse/deterministically shuffled order. Full-window root scores must match **every** oracle root, including all ties. Standard alpha-beta must return the same value and an optimal, replayable principal variation. The retained-turn fixture goes through the same tests.
- Distinct initial forced pass, retained turn, real Raise Dead reaction with synthetic deadline on return, interrupted first/later iterations, a failed transition, and an immediate-loss veto discovered during an interrupted deeper search. Each fixture checks serialized initial rules state, including RNG, for mutation. The tests inject interruption deterministically; they do not rely on sleeping.
- Raw files preserve native action IDs and full paths, candidate bounds, last-iteration roots reached, completed lines, cumulative work and leaf/ordering timers. Each timed line is saved before the outside rules grader sees it. Cannon's multi-turn grader is bounded survival, not a game-theoretic win. The Wraith grader measures the material floor across legal immediate replies, not the best continuation of a whole game. Frozen holdouts were not used.

## Matched work and matched depth

On 313 identical small-panel leaves (fresh copy for each arm, copy time excluded, alternating call order), cheap scoring took 28.69 ms total vs 274.20 ms for static: **9.56× for this leaf operation**, not for a game turn. At the same completed depth, evaluator changes can also change pruning; use the leaf measurement to separate those effects.

| Four small boards, cumulative depths 1–3 | Leaves | Primary transitions | Total search ms |
|---|---:|---:|---:|
| Static / native | 1,251 | 1,453 | 1,665 |
| Static / tactical | 830 | 984 | 1,247 |
| Cheap / native | 675 | 832 | 383 |
| Cheap / tactical | 399 | 521 | 255 |

Tactical ordering alone reduced work with both scores without changing the exact minimax value. It was not uniformly faster: on the tiny promotion fixture with cheap scoring it visited 42 leaves in either order and took longer to sort. One serial matched-depth run per arm per board; time ratios here are descriptive, not confidence intervals.

## Seven-second test and decision

Three trials per cell on the same Mac/Godot as M1; one serial headless process per decision. Depth capped at three even when time remained. Triples are **completed** depths. [Machine-readable scorecard](dupre_depth_m3_results.json) includes elapsed and overrun times, principal lines, completed iterations, work counters and independent grades.

| Evaluator / order | Cannon 158: depth; decision | Wraith 42: depth; decision |
|---|---|---|
| Static / native | 2,2,2; Bxe4 | 1,1,1; Bxg2 |
| Static / tactical | 2,2,2; Bxe4 | 2,2,2; Bxg2 |
| Cheap / native | 3,3,3; Bxe4 | 2,2,2; Bxe1 |
| Cheap / tactical | 3,3,3; Bxe4 | 3,3,2; Qxg4 twice, Bxe1 once |

- **Cannon:** Ba6 was admitted and considered in every trial; none chose it or predicted Ba6/Qb8/Bc8. Cheap/tactical had a median 1.02 s depth-three decision versus 5.18 s cheap/native. The two orders can produce different equally scored lines: the native arm even predicts Qb8 but cannot see the subsequent terminal hit at depth three. Independent replay: Bxe4 is safe against immediate loss in 62 replies but Qb8 refutes it across all 58 Black answers. The counterexample is four plies, not three. This moves the problem beyond mere root admission.
- **Wraith:** in the two completed cheap/tactical depth-three trials the predicted line was Qxg4, Bxe4, Bxe1. The independent grader confirms all 52 immediate replies leave Black a queen. With only depth two completed it returns Bxe1; the granted pawn captures the queen g4xe6. Bxg2 from the static arms also allows that reply. Production M1 saved the queen in 3/3 seven-second trials. Do not replace its tactical safeguards with a depth guarantee.
- All timed decisions returned completed iteration scores; unfinished deeper scores were discarded. Maximum observed wall-budget overrun was 8.01 ms. This is not a frame-pacing guarantee. No comparative Elo, rendered speedup, general playing-strength or 10× turn claim.

**Go for offline M4, no-go for replacing Dupre.** First compare the unchanged cheap/tactical challenger at depths three and four on Cannon; grade survival and demand a replayable answer to Qb8, not just a high score. Keep Wraith's clock-limited queen loss as a hard regression for any proposed replacement. Distinguish failing to finish the needed depth from finishing it and still misunderstanding the position before tuning the evaluator or adding selective extensions.
