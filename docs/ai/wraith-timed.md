# Dupré • Wraith under the seven-second clock

[Roadmap](../../AI_ROADMAP.md) · [Active work](current.md#wraith) · [Recorded trials](../../tools/dupre_native/wraith/timed/trials.json) · [Tests](../../tools/test_dupre_wraith_timed.py) · 22 December 2026

**Completed offline · 3d.3e.3c.2a · Wraith decisions**  
**Next · 3d.3e.3c.2b · Earlier kings under the same clock**

Keep the [50-point danger estimate](wraith-horizon.md) for further testing. It saved both colors in the eight-action knight trap even when the control reached the same depth. It still missed the longer queen trap. On all three recorded positions both workers finished five plies and played the same moves. The [signed preview](desktop-preview.md) and live game are unchanged.

## How the clock was measured

The [runner](../../tools/run_dupre_wraith_timed.py) used the two [verified workers](wraith-cost.md) with the same move order, differing only in the estimate. Each worker had seven seconds per primary decision, no work cap, a five-ply limit, the existing terminal check and no opening book. We used the packed public boards, seed 90210 and a fresh Godot 4.5.2 headless process for each build in each batch on the Intel Mac. The second batch reversed the build order and the trials within each group.

The [observer](../../tools/dupre_native/wraith/timed/observer.gd) measured from just before Think to the board's primary-action commit. This includes setup, queueing, worker search, return, validation and submission. The native search gives back about 50 ms for handoff. Prompt resolution, later forced passes, animation and rendering are outside this interval. We checked each resulting board against the pure core. Latency in the rendered preview or on a phone remains unmeasured.

| Two batches combined | Control | With estimate |
|---|---:|---:|
| Recorded decisions reaching five plies | 18/18 | 18/18 |
| Fresh White replies reaching five plies | 6/6 | 6/6 |
| Defensive turns reaching five plies | 56/56 | 56/56 |
| Forced-pass stress decisions reaching four plies and stopping during five | 4/4 | 4/4 |
| Committed within seven seconds | 84/84 | 84/84 |
| Emergency decisions | 0 | 0 |

These are repeated decisions on a small panel. They establish reproducibility on these boards. They cannot establish a win rate, typical depth across the roster or the frequency of emergency play.

## Three recorded positions

Each original board appears three times per build per batch. Times below are medians over the six trials per build, rounded to milliseconds. All 36 initial moves passed the independent immediate safety check.

| Board | Executed move in both builds | Control | With estimate |
|---|---|---:|---:|
| Wraith 43 | Queen a7 takes f7 | 410 ms | 526 ms |
| Fork 14 | Queen d8 takes c7 | 328 ms | 422 ms |
| Wraith 42 | Bishop b4 hits the king on e1 | 249 ms | 334 ms |

The slowest recorded decision took 1.231 seconds. The candidate's median across these boards shifted from 574 ms in the first batch to 290 ms in the second. The control shifted from 332 to 323 ms. A separate timing check ran all six board orders in adjacent pairs, alternating which build ran first. Each pair also included the fresh reply. The same decisions and settled states recurred. The candidate finished the three initial moves sooner in four pairs and later in two. Keep the [earlier CPU measurements](wraith-horizon.md) and budget for added evaluation cost. These timings do not establish a speed advantage.

### Wraith 42

Black's bishop hit exposed the queen on e6. An independent Godot enumeration of 58 legal replies and 67 settled outcomes found **no immediate loss** for Black. The g4 pawn could take the queen using granted bishop movement.

Black forecast d7–a7. With a fresh seven seconds White played **Ke1–f1** in all 12 main trials, leaving the queen on the board. White's new forecast ended with d7–d8=Q. We executed the first White reply and replayed the forecast separately. The queen surviving that reply carries no strategic grade. The longer trade remains open.

## Which traps did the full clock fix?

Both workers made a fresh decision each turn against the [same king shuffle](wraith-horizon.md#why-the-first-move-matters). Each row covers White and Black in both batches. Survival ends at the scheduled hit.

| Trap | Control survived | With estimate survived |
|---|---:|---:|
| Knight bait, six actions | 4/4 | 4/4 |
| Knight bait, eight actions | 0/4 | 4/4 |
| Queen bait, six actions | 4/4 | 4/4 |
| Queen bait, eight actions | 0/4 | 0/4 |

With only [840 resolutions](wraith-cost.md) the control also lost both shorter knight cases. Five completed plies and the extra immediate win check reached the sixth action. In the longer knight test the control took the knight. The candidate walked **h1 → g2 → f3 → e4 → d5** as White and **h8 → g8 → f8 → e8 → d8** as Black. Both builds finished five plies on every decision in these games. Adding clock time alone cannot extend that cap. Keep the [rejected heavier estimate](wraith-horizon.md) out of the candidate because it introduced other losses.

## Consecutive turns expose wasted time

In two [constructed positions](wraith-limits.md#consecutive-turns-and-search-cost), a stunned Wraith King repeatedly passes. All five decisions belong to the other side. In all eight initial searches, the completed fourth ply plus an immediate win check found a five-action winning line. The workers still searched a fifth ply until the clock stopped them. They returned the completed fourth-ply decision. There were zero alpha-beta cutoffs.

Across those eight searches **38,508,445 of 41,486,237 resolutions (92.8%)** went into the unfinished iteration. This fraction measures work, not elapsed time. Both sides committed in 6.957–6.972 seconds. These deliberately extreme boards are excluded from the recorded-position results.

A separate [play-through](../../tools/dupre_native/wraith/timed/retained.gd) gave the candidate a fresh search after every pass on the same live board. It won both times. Black's five decisions accumulated 27.829 seconds to commit and White's 27.888 seconds. For the penultimate move in each game the two-ply iteration already showed the win in under 4 ms on the search clock. The worker spent nearly seven seconds on each of those moves.

**Follow-up experiment.** Check whether a completed winning line can end search early when every remaining decision belongs to Dupré and a replay verifies a terminal win through automatic passes. Require certainty about prompt ownership and outcomes, exclude chance and hidden assumptions, and keep cancellation and deadline handling. A winning score alone is insufficient. Use a fresh decision after each actual pass. Compare wins, time to commit and alternative faster wins against the current worker before changing any stopping rule.

## Verification and reproduction

The archived results include the two paired batches, the separate consecutive-turn games and the adjacent timing checks. We compared completed iterations against 70 distinct standalone requests. For clock stops we checked the completed depth, full root table, score and chosen line. Godot independently replayed and rescored 304 distinct forecasts covering 872 actions. The unfinished iteration received no depth credit.

Use the pinned Intel Mac toolchain and fresh external output directory. Supply the [worker](wraith-worker.md#reproduce) and [cost trial](wraith-cost.md#reproduce) output directories. Each new run retains its measurements locally. The regression tests check the archived observations.

```sh
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_timed.py --godot "$GODOT" --worker "$WORKER_RUN" --cost "$COST_RUN" --out "$work/timed"
PYTHONPATH=tools python3 -B -m unittest test_dupre_wraith_timed
```
