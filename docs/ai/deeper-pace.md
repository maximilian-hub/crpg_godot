# Dupré • How much thought is worth waiting for?

[Roadmap](../../AI_ROADMAP.md) · [Previous comparison](deeper-table.md) · [Timing plan](../../tools/dupre_native/deeper/pace/protocol.json) · [Independent review](../../tools/dupre_native/deeper/pace/resistance-protocol.json) · 23 December 2026

**3d.3f.4 · Offline**

## A pause between finished iterations

If an iteration takes the whole clock and cannot finish, the best available move is often the one Dupré had several seconds earlier. Sometimes an incomplete iteration does buy a better move. Dupré can switch if two exact scores from the same deeper comparison justify it. This makes it important to check what is lost as well as what is saved by stopping sooner.

All three profiles run the same [search](../../tools/dupre_native/deeper/pace/pace.patch) with a seven-ply cap. Each tries to complete at least five plies unless a win is verified, time runs out, the job is cancelled, a hard work limit arrives, or a rule is unsupported. Maximum then keeps going. Balanced aims for 1,500,000 resolutions per decision. Quick aims for 500,000. A resolution includes the cost of resolving a prompt or trying a terminal witness. The soft goal never confers extra time.

After a complete fifth or sixth iteration, call its cumulative resolution count Rₙ. Estimate the next cumulative cost by rounding Rₙ × Rₙ₋₁ ÷ Rₙ₋₂ up to the next integer. This uses the previous growth into a depth of the same parity as the one we want to attempt. Search costs commonly alternate between a cheap and an expensive additional ply. When already at the target, or the prediction exceeds it, return the completed result. If an admitted iteration runs longer than projected the hard deadline still applies. An interrupted search records its real completed depth. A prediction earns no depth credit.

## Measuring the result

All timing profiles use the same optimized library, no book, the real controller, and 125 ms of the original seven seconds reserved for handing back the move. The previous trials allowed 50 ms. Use the maximum profile in these rotations as the direct control for pacing. Record both target stops and visits beyond the soft goal. Include the full set of eight development middlegames in the denominator. Grant, Bones, Italian, Gambit, Slime and Wraith are supported. Giant and Debate are still missing.

## Same tree until the pause

[Fixed requests](../../tools/dupre_native/deeper/pace/work.json) on the narrower table matched the earlier worker with no target on all 193 five-ply and 51 long requests. The figures here show the 22 supported starts without a wall limit.

| Profile | Won in one | Stopped at 5 | Stopped at 6 | Reached 7 | Resolutions | Different first moves vs maximum |
|---|---:|---:|---:|---:|---:|---|
| Maximum | 1 | 0 | 0 | 21 | 57,873,128 | — |
| Balanced | 1 | 0 | 8 | 13 | 10,487,562 | Slime 27, Bones 24, Gambit |
| Quick | 1 | 6 | 6 | 9 | 3,642,052 | Those three and Italian |

The [guard](../../tools/dupre_native/deeper/pace/interrupts.json) checked the smallest possible soft target at 2,483 early interruptions. It preserved every response classification, including 366 losing ones. All 144 threshold and work-limit tests matched the optimized and sanitizer builds. Eight invalid requests were refused. A [substitute clock](../../tools/dupre_native/deeper/pace/boundaries.cpp) tested 48 deadline cuts and 64 cancellations around the two new stopping points, including cancellation on the actual final timestamp. A cancellation discarded the result. The 48 hard work tests preserved the deepest completed answer or yielded to the soft goal when enough work was available.

## Three rotations on the Intel Mac

The [timed reports](../../tools/dupre_native/deeper/pace/clock.json) record 66 first decisions per profile. The verified Race win ends at one ply. All other starts reached five within seven seconds. The two unavailable middlegames stay in each coverage denominator.

| Profile | At least 6 | At least 7 | Middlegames at 6 | Middlegames at 7 | Median | p95 | Maximum | Total wait |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Maximum | 63 | 57 | 6/8 | 5/8 | 324 ms | 6.89 s | 6.89 s | 133.40 s |
| Balanced | 63 | 39 | 6/8 | 1/8 | 297 ms | 1.16 s | 1.83 s | 26.57 s |
| Quick | 45 | 27 | 3/8 | 0/8 | 114 ms | 318 ms | 485 ms | 8.98 s |

Balanced saved 80.1% overall and 81.8% on the six supported middlegames. Its 24 pauses used the complete sixth iteration. Italian ran over the soft goal, still finishing seven. Quick reached six on exactly half of the supported middlegames, below the majority required by the protocol. Slime 27 went over the lower work goal. The six hard clock stops all occurred at maximum, spending 51.1 million resolutions on unfinished iterations. Neither paced player started an iteration it could not finish on these starts.

Including the follow-ups there were 531 committed decisions. Zero late moves, zero deadline replacements, and 18 reserve responses on the two previously unsupported forced-pass fixtures. All played pursuit defenses matched the verified responses. The same worker library and public positions were used for each profile. The [timing verifier](../../tools/time_dupre_pace.py) checks the whole submitted choice and every credited iteration against a separate deterministic call. Godot replayed 350 distinct forecasts through 1,341 actions and 1,288 immediate outcomes on 34 settled positions. None exposed an immediate king loss.

On two follow-ups the engine spent one resolution after stamping the completed iteration. It was testing whether a predicted win depended on another player's decision. That proof stopped at the change of actor. The first accounting check treated all work as if it had occurred before the stamp. The [new regression](../../tools/test_dupre_pace.py) includes the paid prefix in the projection and rejects unexplained work. The decisions and clock readings were preserved.

## 3d.3f.4b · Let the other player object

After saving all original choices, the [review](../../tools/dupre_native/deeper/pace/resistance.json) gave the earlier, independently compiled seven-ply engine each changed position after the move, without the candidate's search history or clock. These scores are for the **opponent**, so lower is better for the player we are evaluating. Within a cell the order is **Maximum / Balanced / Quick**. Ten points are roughly the material value of a pawn. These are correlated estimates from the same evaluator.

| Position | Committed first choices | Four more plies | Five more | Six more |
|---|---|---|---|---|
| Slime 27 | c5–b6 / c5–f2 / c5–f2 | −260 / −250 / −250 | −210 / −220 / −220 | −260 / −250 / −250 |
| Bones 24 | d8–b6 / b7–b5 / d8–a5 | −40 / −60 / −60 | −20 / −40 / −20 | −60 / −60 / −60 |
| Italian | c1–g5 / c1–g5 / h2–h3 | −20 / −20 / −10 | 10 / 10 / 10 | −20 / −20 / −10 |
| Gambit | d8–c7 / d8–e8 / d8–e8 | 0 / 0 / 0 | 10 / 10 / 10 | −10 / 0 / 0 |
| Wraith 42, response | d7–a7 / g4–e6 / e1–f1 | −180 / −170 / −210 | −130 / −130 / −130 | −220 / −210 / −220 |

The first Wraith move was b4–e1 in all nine starts. Keeping a queen carries no credit here. Maximum held a ten-point lead over Balanced on three of the five comparisons at the longest follow-up. At five further plies Balanced led on two and tied on the others. None of these differences establishes a forced improvement. Godot replayed 36 lines and 180 actions from 12 distinct children.

Each profile also faced six fresh challenges, three of each type. All nine Cannon forecasts included Qb8 and all nine replied Bc8 when challenged. All nine promotion cases made a queen after f3–f2. None predicted that pawn push. Godot verified 11 distinct challenge lines in 39 actions. The same independently established safety and immediate-win objectives held. No Cannon 34 forecast contained a friendly special action. Promotion already worked at less depth, and Win 44 still needs Minotaur. The [M4 planning target](../../tools/dupre_m4_protocol.json) remains open.

**Keep both Maximum and Balanced.** Use Maximum as the strength reference. Balanced qualifies for the next desktop play tests as a speed option. It dramatically shortens the longest turns but gives up some seventh plies on congested boards. Keep Quick as a comparison. The work goals were calibrated on this Intel Mac. They carry no rating and imply no particular latency on mobile. Retain the original clock ceiling. Do not change the live campaign from this evidence.

## Reproduce

Use the proof and table folders from the [cache comparison](deeper-table.md#reproduce) and fresh output directories. The trial and challenge runs use the real controller. Run each alone. The review uses your locally measured decisions and seals them before issuing challenges. Checks on the original archived observations remain separate.

```sh
python3 -B tools/test_dupre_pace.py
python3 -B tools/dupre_pace.py --proof "$work/proof" --previous "$work/table" --parent table --arm deep --out "$work/pace"
python3 -B tools/check_dupre_pace.py --godot "$GODOT" --proof "$work/proof" --engine "$work/pace" --out "$work/pace-guard"
python3 -B tools/time_dupre_pace.py --godot "$GODOT" --proof "$work/proof" --engine "$work/pace" --out "$work/clock-pace"
python3 -B tools/review_dupre_pace.py --godot "$GODOT" --proof "$work/proof" --engine "$work/pace" --clock "$work/clock-pace" --out "$work/review"
```
