# Dupré • What happened to the 10× target?

[Roadmap](../../AI_ROADMAP.md) · [Original audit](../../DUPRE_AI_AUDIT.md) · [Planning return](planning-return.md) · 23 December 2026

## 3d.3h.4a · Compare the archived decisions

**The four-ply control beat 10× on three shared successes. Maximum spent most of that gain looking further ahead.** Both versions also solved a defense that the original Dupré missed. Two unresolved questions and the small, familiar sample keep the general target open.

| Outcome both players achieved | Original Dupré | Four plies, both runs | Maximum, both runs |
|---|---:|---:|---:|
| Race, immediate win | 24.42 ms | 3.14 / 3.43 ms | 7.10 / 4.08 ms |
| Cannon 44, immediate win | 176.07 ms | 14.29 / 16.37 ms | 13.68 / 16.28 ms |
| Quarterly 100, survive through impact | 549.31 ms | 9.80 / 14.99 ms | 315.60 / 319.13 ms |
| Sum of the three medians | 749.81 ms | 27.24 / 34.79 ms | 336.38 / 339.49 ms |
| Original time divided by new time | 1× | **27.53× / 21.56×** | **2.23× / 2.21×** |
| Geometric mean across the three ratios | 1× | 17.50× / 14.11× | 4.26× / 4.81× |

The [pinned audit](../../tools/dupre_audit_results.json) used seven seconds per decision on the Intel Mac. Each time in the table is the median of three actual attempts. The historical clock covers thinking and cooperative waits. The later timer runs through CPU commitment and charges the lab for the handoff as well. Every board hash and historical move path matched. The [lab worker](lab.md) uses public random streams, newer rules, a different evaluator, a different choice policy and native search. This is a retrospective comparison of outcomes. It cannot isolate the effect of one change or substitute for an equal-engine timing study. The four-ply arm is a temporary control. Maximum is playable.

## What the timings leave out

- **Cannon 158.** Bxe4 failed to survive the required two enemy decisions. Qb8 refutes it. Both new players chose Ba6 and independently answered Qb8 with Bc8. The new [strategy checks](planning-return.md#3d3h1c--prove-both-sides-of-the-loss) show that optimal play still leads to defeat. This counts as one new defensive success and contributes zero to the speed ratio.
- **Cannon 34.** Original Dupré's Ke7 gave the Cannon King a useful firing lane. The lab preferred Qd6 and failed to forecast the requested shot. The opening of that lane is a real difference. The later [pressure study](planning-return.md#3d3h1b--is-the-exam-right-to-ask-for-a-shot) leaves the overall quality unsettled.
- **Wraith 42.** Original Dupré saved the queen. Both lab depths permitted its capture. The king lived. The exchange remains ungraded under [M4 v2](../../tools/dupre_m4_protocol.json). We give no speed credit here.

That is **three of four objectively graded positions for the original and four of four for both lab depths**, with two other positions reported separately. The immediate pawn capture remained below 10× even in the faster arm. The original pawn race cannot test promotion. Campaign pace still needs the wider set of difficult middlegames, observations across devices and total wait in real encounters.

[Method](../../tools/dupre_engine/gain/protocol.json) · [Results with both timers](../../tools/dupre_engine/gain/diagnostic.json) · [Historical outcomes](../../tools/dupre_planning_baseline.json). Recompute directly from the archived trials with `python3 -B tools/check_dupre_gain.py` and `python3 -B tools/test_dupre_gain.py`. The original clock measurements remain fixed.

## 3d.3h.4b · The harder archived boards

**At five plies, the combined player cleared both the immediate tactical test and the longer comparison on all 11 supported boards, in all three runs.** Its median through commitment across 33 turns was 140 ms. This is the strongest evidence so far for a fast campaign setting. It is a development result on one computer. A wider claim still needs the seven unsupported boards, fresh positions, tests of actual plans and sustained play.

| Separate group | Original reference, sum | Four plies | Five plies | Balanced | Maximum |
|---|---:|---:|---:|---:|---:|
| Original difficult decisions, 3 of 8 supported | 15.891 s | 87 ms | 299 ms | 2.068 s | 10.367 s |
| Same outcomes, ratio of sums · geometric mean | | 183.70× · 159.89× | **53.12× · 54.94×** | 7.69× · 7.50× | 1.53× · 1.72× |
| Later depth sample, 6 of 8 supported | 39.450 s | 179 ms | 822 ms | 4.659 s | 21.464 s |
| Same outcomes, ratio of sums · geometric mean | | **2 failures** | **47.97× · 51.07×** | 8.47× · 9.42× | 1.84× · 2.18× |
| Additional defenses, 2 of 2 supported | 14.016 s | 85 ms | 587 ms | 1.071 s | 13.777 s |
| Same outcomes, ratio of sums · geometric mean | | **1 failure** | **23.88× · 23.88×** | 13.09× · 17.33× | 1.02× · 1.02× |

Use the sums of the per-position medians. The original audit retained just **one** historical thinking time for each of its eight boards. The supplemental archive has three elapsed times per position. We rotated the order and logged three new seven-second trials per arm and board through CPU submission, including the regular player of today. Four and five are temporary limits. The [combined player](combined-search.md) at Balanced and Maximum can spend the savings on deeper search. No book or animation. The old side gets the benefit of its shorter timing boundary. These are different implementations on the same Intel Mac.

| Player, 33 attempts each | Total wait | Median | Longest | Passed all three on time |
|---|---:|---:|---:|---:|
| Today's regular player | 207.20 s | 7,007 ms | 7,021 ms | 1/11 |
| Four plies | 1.19 s | 35 ms | 89 ms | 8/11 |
| Five plies | 5.32 s | 140 ms | 366 ms | 11/11 |
| Balanced | 30.94 s | 784 ms | 3,024 ms | 11/11 |
| Maximum | 138.48 s | 4,251 ms | 6,894 ms | 11/11 |

The last column includes quality. Today's regular player exceeded seven seconds 23 times. Two of its decisions also came in below the best other regular choice on that board. Every native submission arrived on time without a reserve move. Compare conservatively against **both** the earlier result and the strongest fresh regular result, including late submissions.

- **Original audit.** Both Minotaur positions and Necromancer's active foothold. No double counting Charge 48. The same losing continuation after the Charge counts as parity only. No credit for either Leviathan position, Nimzo recovery, Quarterly Philidor or the earlier queen hit.
- **Later sample.** Grant 27, Wraith 43, Slime 27, Bones 24 and the constructed Italian and Gambit openings. Debate 33 and Giant 22 outside coverage.
- **Additional controls.** Fork 14 and Mortar 119. Check both rooks and king HP against every reply to the fork. Four plies failed this test and the later comparisons on Slime and the Gambit. Keep the failed positions in the timing table.
- **Independent checks.** Seal the decisions before comparison. Replay all 23 distinct actions in the pure game, require exact command and prompt agreement, keep any immediate win and prevent an immediate loss through every opposing command and choice. Replay 205 forecasts containing 806 primary commands. Verify the short win against 23 defenses.
- **Longer forecasts.** For each resulting position, give the same searcher three, four, five and six further primary actions with no time or work limit. Require the median at the last two horizons to be at least as good from the original mover's perspective and no new forecast defeat at either. The two horizons reduce odd/even effects. They still share the candidate's evaluator and assumptions. Checking the line in the rules proves its execution. An ordinary forecast carries no proof of optimal play.

[Protocol](../../tools/dupre_engine/gain/wider.json) · [All 18 inputs, coverage, judgments and cost ratios](../../tools/dupre_engine/gain/wider-results.json). Use [time_dupre_wider.py](../../tools/time_dupre_wider.py) with the [combined build](combined-search.md), the signed lab, the finish reference and a fresh output directory. Pass the same arguments plus a new `--grade` directory to [check_dupre_wider.py](../../tools/check_dupre_wider.py). The original records remain fixed. A rerun generates new timings.

## 3d.3h.4c · What an opponent can actually punish

**Keep five as a candidate for fast play. Avoid a blanket penalty for exposing a large piece.** We took every position where a native decision fell below a reference or exposed an additional major piece. The [follow-up](../../tools/dupre_engine/gain/disputes.json) includes ten distinct first decisions on four boards, then 15 positions with a fresh search at each of five and six plies. A new search followed the predicted continuation in 15/20 comparable cases. All 150 unique forecasts replayed, including 548 commands. These checks informed the next experiments and did not change the earlier grades.

- **Fork 14.** Four and six plies preferred Bxc4 over Qxc7 by ten points, one pawn. Both values were exact at those depths. Bxc4 lets the knight take the rook on a8 or hit the king on e8. Recapturing the knight restores three material points, leaving a deficit of three after Nxa8. After Nxe8 the king remains at three HP instead of four. Qxc7 removes the knight, protecting both rooks and king health through 52 replies and 94 outcomes. After the rook-powered pawn goes from b2 to b5, the new five- and six-ply searches both chose Bxc4. The order matters. The two deepest conditional values after Qxc7 were −80 and −10, compared with −70 and −50 after Bxc4. At the shorter horizon a projected queen loss distorted the comparison. An extra ply alone offers no guarantee.
- **Grant 27.** After g3, ...Qxf3 or ...Qxf1 gives two unguarded major targets. In both cases the queen on d1 can take the intruder immediately. In all four new forecasts this moves the material balance from −5 to +4. White still has four HP. That one exchange explains the misleading exposure count. The longer lines still favor the opponent. No forced win claimed.
- **Slime 27.** The shorter choice g4–f3 trailed c5–b6 by five points on the two-depth measure. The separate opponent reply and fresh search left that half-pawn difference intact. No forced defeat.
- **Gambit.** The four-ply ...Bb4 decision trailed ...Ng4 by 15 points. After Qa4 or a3 the renewed six-ply evaluation was −10 in each line. After ...Ng4 and Bxe7 it was −20. The ordering is unstable. Keep the earlier failure recorded and do not tune to it.

[Witnesses, exact prompt trees and renewed continuations](../../tools/dupre_engine/gain/disputes-results.json) · [Review tool](../../tools/review_dupre_wider.py). To revisit this archive, use its original sealed live input as `--source`, the same combined build as `--folder`, `--godot` and a fresh `--out`. Run `python3 -B tools/test_dupre_wider.py` for archive, arithmetic, ownership and tactical checks.
