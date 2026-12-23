# Dupré • Keeping Wraith search affordable on earlier kings

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#wraith) · [Worker results](../../tools/dupre_native/wraith/cost/checks.json) · [Tests](../../tools/test_dupre_wraith_cost.py) · 22 December 2026

**Completed offline · 3d.3e.3c.1 · Worker checks and cost on earlier kings**  
**Next · 3d.3e.3c.2 · Seven-second trials**

Carry the [50-point estimate](wraith-horizon.md) into timed play. Use the Wraith engine whenever either king is a Wraith King. For other supported matchups, test the earlier engine with [ordered reactions](mixed-reactions.md). That combination recovered the extra CPU cost on the earlier kings in this experiment. Keep the signed six-king preview installed and the live defaults unchanged.

## A defense the worker plays to the end

We held the later move order fixed and tested three disposable workers. The control used the previous evaluation. The second added the 50-point estimate of danger to a hunted king. The third added the same estimate and a choice of engine at the start of each request.

Each of [eight games](../../tools/dupre_native/wraith/cost/rounds.gd) kept one live board and its controllers. Dupré got 840 resolutions and a fresh decision each turn. Only the opponent's king shuffle was scripted. Godot executed both sides and replayed every step in the pure core. The 28 defensive turns per worker matched the [earlier standalone games](wraith-horizon.md#why-the-first-move-matters), including the work and depth of each decision.

| Test | Later move order alone | With estimate | With estimate and separate engines |
|---|---:|---:|---:|
| Survived the six- or eight-action knight trap | 0/4 | 4/4 | 4/4 |
| Survived the same traps with queen bait | 1/4 | 1/4 | 1/4 |
| Unsafe decisions at 2,483 matched limits | 1,289 | 530 | 530 |
| Unsafe decisions at 107 additional limits | 0 | 0 | 0 |
| Unsafe at 840 units on 134 earlier positions | 0 | 0 | 0 |

White escaped the longer knight trap by walking **h1 → g2 → f3 → e4 → d5**. The worker completed 4, 3, 3 and 4 plies. In the queen tests only Black survived the shorter trap. Survival means reaching the end of the tested attack alive. The rest of the game is open.

The 759 saves come from repeated searches at different interruption points on the same boards. Both versions with the estimate preserved every previously safe limit, including the extended range around the [rejected 100-point version](wraith-horizon.md). Both fixed the two Slime failures at 10–32. The remaining 530 failures and the queen bait stay in the tests. No win rate follows from these counts.

## Cost on the six earlier kings

The [timer](../../tools/time_dupre_wraith_cost.py) used the same 19 positions as the [earlier timing study](wraith-pursuit.md#cost-on-earlier-kings-remains-open). Every pass completed the same **1,922,267 resolutions** at a five-ply cap and matched the entire timing-independent search output, including scores, bounds and root tables. The six-king baseline uses the standalone search corresponding to the signed preview. The ordered-reaction baseline includes the later simultaneous prompt work.

Each batch warmed four binaries, balanced their order over eight rounds, then reversed position order for the second half. The last batch reversed the build labels as well. Values are median changes in paired process CPU and elapsed search time. Negative values mean less time for the same work.

| Comparison | [Initial](../../tools/dupre_native/wraith/cost/cost.json) CPU / elapsed | [Separate engines](../../tools/dupre_native/wraith/cost/dispatch.json) CPU / elapsed | [Repeat](../../tools/dupre_native/wraith/cost/repeat.json) CPU / elapsed |
|---|---:|---:|---:|
| Shared with estimate vs six-king preview search | +8.9% / +8.0% | +9.4% / +0.4% | +7.4% / +6.4% |
| Shared with estimate vs ordered reactions | +7.2% / +5.5% | +7.1% / +4.6% | +11.2% / +11.9% |
| Shared without estimate vs ordered reactions | +10.7% / +8.5% | — | — |
| Separate vs shared with estimate | — | −10.4% / −10.9% | −8.9% / −9.8% |
| Separate vs six-king preview search | — | −2.6% / −1.5% | −1.7% / −3.6% |

Across all 24 pairs the shared candidate used more CPU than the six-king baseline 21 times, with a median increase of 8.3%. The cost was visible even without the estimate in the first batch. This experiment cannot isolate its cause to a particular field or branch.

Across the 16 direct comparisons, separate engines used **9.4% less CPU** at the median and won 15 pairs. Elapsed search fell **9.8%** at the median and improved in 13 pairs. Against the ordered-reaction baseline CPU was essentially even, with eight pairs in either direction. Treat small differences against the earlier engines as noise. The practical result is that ordinary positions can keep their earlier speed.

These are standalone observations on the Intel Mac. Child CPU includes startup, decoding, search and output. The elapsed clock covers search only. Neither includes Godot rendering, worker scheduling or the delay a player experiences. No depth, strength or mobile gain is claimed.

## What the extra route costs

The [prototype](../../tools/dupre_native/wraith/cost/dispatch.patch) validates the position and checks both king types once per request. A Wraith King can summon later even if no projectile currently exists. The ordinary search is eligible only because these rules cannot introduce a new Wraith King partway through a line. Revisit that assumption if a future power changes the roster.

The [builder](../../tools/dupre_wraith_cost.py) compiles the ordered-reaction sources in their own namespace. The engines have different internal board layouts. Only the immutable request, original submission time and cancellation flags cross the boundary. The earlier engine decodes the same request again. No rejection triggers a retry or a fresh clock.

The disposable library grows from 325,024 to 502,664 bytes, an extra 177,640 bytes. Two implementations can drift. Keep this as a comparison build. Before shipping, prefer generating both specializations from shared rules and require the decision and cost checks again.

## Execution and failure checks

- The two workers with the estimate produced identical timing-independent records. Each of the three workers passed the [earlier 2,771 standalone comparisons](wraith-worker.md) including 14 retained decisions and eight explicit refusals. The tested failures continued to discard the whole forecast.
- All three matched on 72 worker decisions across 19 ordinary and 17 additional reaction positions, at 840 units and with the work cap removed. The reaction set includes the two mortar controls also used in the earlier panel. Checks included grant owners, promotions, both Split placements, both Raises, selected paths and the settled board. The hunted pawn remained targeted after promotion.
- Per worker, 53 interruption tests, 140 missing-library cases and 140 expired requests preserved the [emergency labels and outcomes](wraith-worker.md#which-player-actually-chose-the-move). On the 134 graded boards the reserve missed 11 immediate wins and made 13 unsafe moves. Native zero work found all 34 immediate wins and made 14 unsafe moves. At 840 units all 34 wins remained and every graded choice passed.
- Address and undefined-behavior sanitizers covered 100 replacements in each direction between Wraith and ordinary searches per build, 600 total. Each run also checked expired submission time, malformed input, stale tokens and shutdown.

## Reproduce

Use the pinned Intel Mac toolchain and Godot 4.5.2 from the project root. Supply completed [worker](wraith-worker.md#reproduce) and [horizon](wraith-horizon.md#reproduce) output directories as `WORKER_RUN` and `HORIZON_RUN`. The first command rebuilds the two ordinary references directly from the pinned sources. The [worker runner](../../tools/run_dupre_wraith_cost.py) verifies the earlier inputs and compares the new results with the archive. Run the timers separately without competing jobs. Keep the fresh timings in the temporary directories.

```sh
work=$(mktemp -d)
python3 -B tools/dupre_wraith_cost.py --out "$work/ref"
python3 -B tools/run_dupre_wraith_cost.py --godot "$GODOT" --worker "$WORKER_RUN" --horizon "$HORIZON_RUN" --mixed "$work/ref/mixed" --out "$work/trial"
time_wraith_batch() {
  python3 -B tools/time_dupre_wraith_cost.py --worker "$WORKER_RUN" --horizon "$HORIZON_RUN" --mixed "$work/ref/mixed" --handoff "$work/ref/six" "$@"
}
time_wraith_batch --out "$work/initial"
time_wraith_batch --split "$work/trial/split" --out "$work/dispatch"
time_wraith_batch --split "$work/trial/split" --reverse --out "$work/repeat"
PYTHONPATH=tools python3 -B -m unittest test_dupre_wraith_cost
```
