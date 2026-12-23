# Dupré • Knowing when a win is settled

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#wraith) · [Measurements](../../tools/dupre_native/wraith/wins/trials.json) · [Regression tests](../../tools/test_dupre_wraith_wins.py) · 22 December 2026

**Complete offline · 3d.3e.3c.3 · Verified wins across consecutive turns**  
**Next · 3d.3e.3d.1 · Wraith preview readiness and fallback boundaries**

## Decision

**Carry the switchable early exit into the offline preview review.** In two constructed endings the defender can only pass. Dupré used to spend almost seven seconds on each of four moves after finding the win. Verifying the whole sequence brought the median wait for all five moves from **27.87 s to 0.88 s**. The same side won with the same moves in all four pairs. Keep the unchanged [shared worker](wraith-roster.md) for comparison. Live Dupré and the installed six-king preview are unchanged.

Only those two starts qualified in a scan of 511 positions. No start among the 327 prior playtest snapshots qualified. The result addresses campaign pacing in an extreme case. Ordinary speed, the 10× target against the original baseline, planning strength and win rate still require separate evidence.

## What the player waits for

The [runner](../../tools/run_dupre_wraith_wins.py) used the shared [50-point Wraith worker](wraith-cost.md) on the same Intel Mac in both arms. Every move got its own seven-second ceiling, a five-ply cap, the usual immediate win check, no book and no fixed work limit. Each batch used a fresh headless Godot 4.5.2 process per build. The second reversed both worker order and board order.

| Batch | Attacker | Usual search | Verified exit | Same moves |
|---|---|---:|---:|---|
| Forward | Black | 27.844 s | 1.132 s | 5/5 |
| Forward | White | 27.880 s | 0.621 s | 5/5 |
| Reverse | White | 27.946 s | 1.145 s | 5/5 |
| Reverse | Black | 27.853 s | 0.422 s | 5/5 |

Times sum the five intervals from starting Think to the board committing each primary. They include worker setup, polling and submission. They exclude animation, rendering and time between turns. Across the four pairs, cumulative wait fell 97.0% and resolutions fell from 101,296,940 to 1,775,048. Running first cost more in both batches for the new worker. The range matters more than small differences between colors.

All 40 decisions came from the worker. All 20 with the early exit committed within budget. **One of the 20 control decisions missed by 17 ms.** White's third decision in the reverse batch started worker submission at 19.1 ms. The worker call lasted 6,966.4 ms. Think returned at 7,002.1 ms and the move committed at 7,017.0 ms. Preserve this miss and measure the time through commit again in rendered play. There was no emergency move.

## Why the search may stop

Black moves its rook from e6 to e8, then attacks the king on e1 four times. In the reflected case White moves from e3 to e7 and attacks e8 four times. A stunned king with no available move passes after each of the first four actions. These turns all maximize the same side's score, leaving the usual alpha-beta search with no opposing branch to cut off.

The [diagnostic](../../tools/dupre_wraith_wins.py) ran the unchanged search first. Godot independently replayed the selected multi-action wins from every completed iteration. It checked each actor, prompt, pass, random stream and terminal result. The full search found the same lines with no shorter win, both at the starting positions and at all six subsequent positions where multiple actions remained.

| Actions remaining | Completed plies at exit | Additional terminal action checked | Replay cost in resolutions |
|---:|---:|---:|---:|
| 5 | 4 | 1 | 5 |
| 4 | 3 | 1 | 4 |
| 3 | 3 | 0 | 3 |
| 2 | 2 | 0 | 2 |
| 1 | 1 | 0 | 1, existing immediate win check |

On Black's first decision verification took the total to 360,394 resolutions, against 8,449,245 for an unconstrained fifth ply. White needed 384,064 against 9,367,716. The five-action forecast at depth four earns four plies of search credit. A verified line establishes a way to win within the supported rules. The search makes no general claim that this route is fastest.

The [patch](../../tools/dupre_native/wraith/wins/retained.patch) defaults off and applies only to an external build. It checks a completed iteration with a complete root table. The selected move must have an exact score matching victory at the claimed distance. Replaying a copy of the submitted board must show a legal action by the original player at every step, no pending choices or promotions, no change of random streams and an actual win on the final action. A policy answer cannot establish certainty. An unsupported transition discards the search. A clock or work stop during replay retains the last completed result without a verification claim. Cancellation invalidates the result.

**Only the first action goes to the board.** After every pass the [controller](../../tools/dupre_native/wraith/timed/retained.gd) submits the new public position for a fresh decision. Both builds produced identical settled boards. Independent Godot replay checked 26 distinct timed forecasts covering 56 actions.

## Where the shortcut stayed off

| Initial positions | Count | Existing immediate wins | Wins involving a prompt | Wins involving an opposing turn | New early exits |
|---|---:|---:|---:|---:|---:|
| Earlier kings and mixed controls | 34 | 1 | 6 | 0 | 0 |
| Wraith panel including overlapping impacts | 134 | 34 | 6 | 2 | 2 |
| Bait positions | 16 | 0 | 0 | 0 | 0 |
| Prior development snapshots | 327 | 3 | 0 | 4 | 0 |

These are panel entries, including related positions and reflections. Each multi-action column classifies a position by its first winning forecast, with priority given to an eligible line if one appears later. Godot replayed 68 winning forecasts across iterations. No sealed games, human judgments or suggested moves entered the search.

- Of the 509 other starts, 499 returned identical complete search records after removing timing. Ten incurred a combined 18 extra resolutions for rejected replays. All 509 preserved moves, scores, depths and root tables. At a fixed limit of 840 resolutions all 511 preserved line, value, status, stop reason, depth and verification. Other tight work limits could still shift on a rejected replay.
- Reducing the stun timer to one on both penultimate positions gave the defender a move. The first rook attack remained legal. The king could escape or take the rook. Both searches reached five plies and made no win claim. Both unsupported mortar reactions during a forced pass still discarded the result.
- Changing all three random streams preserved the eight verified decisions. The [sanitized checks](../../tools/dupre_native/wraith/wins/guards.cpp) rejected fabricated bounds, illegal continuations, promotion assumptions, early or missing terminals, a changed actor and a stream mismatch. The two-color checks covered cancellation and 16 simulated deadlines. Separately, 200 worker replacement cycles passed.
- At 44 work limits, eight stopped before finishing the winning iteration, 28 stopped before verification finished and eight verified with exactly enough work. No interrupted replay claimed a verified win.

## Reproduce

Use the pinned Intel Mac toolchain, the [worker run](wraith-worker.md#reproduce) and the [cost trial](wraith-cost.md#reproduce). Supply the hash-locked public snapshots from the [first review](first-preview-review.md) with `--public` to include the additional 327 entries. Omitting that option runs the 184 remaining entries and both timed endings. Keep the raw output outside the project. The archive retains aggregate results and hashes for the development snapshots.

```sh
work="$(mktemp -d)"
python3 -B tools/run_dupre_wraith_wins.py --godot "$GODOT" --worker "$WORKER_RUN" --cost "$COST_RUN" --out "$work/wins"
PYTHONPATH=tools python3 -B -m unittest test_dupre_wraith_wins
```

Each new trial validates the controlled results against the archive and retains its own clock observations. Before considering a preview update, check the combined worker's support boundaries, controller changes and frame pacing against the six-king release. Keep the longer queen bait loss and the unresolved Wraith 42 trade visible in that review.
