# Dupre: compact direct-attack queries

Originally rolled out to desktop sandbox only. M2 moved the uninstrumented mask onto every Dupre brain; the offline fixture benchmark retains `--attack-query=off` for the reference scan. No phone timing or strength claim. The authoritative rules still decide attackers and legality.

## What is compared

- **Off:** existing scan in Dupre's pure-core backend. **Scan:** instrumented reference using the equivalent core predicate over the same ordered pieces.
- **Flat:** a 64-cell array of movement-shape flags. Start at the target, look up potential sources on an empty board, and filter by the shape stored on each source square.
- **Mask:** one 64-bit source mask per ordinary movement shape, intersected with reverse-attack masks for the target. Blockers and suppression are still checked by the authoritative predicate. Candidate pieces are examined in original piece order, not bit order.

Only ordinary pawns, knights, bishops, rooks, queens, and Classic kings without grants get filtered. Every other piece is always a candidate, including multi-square kings; this avoids a second ability registry. Arakne paths, promotion and other legal-action identities never enter the index. One batch lives through a single synchronous evaluation (or hanging-major scan); none survives mutation, yield, undo, or a transition to a new position. The board-independent lookup tables last for the probe's lifetime. Instrumented counts retain only instance IDs and square bits, not positions.

## How to reproduce

From the game root, using Godot 4.5.2 and Python 3. The three diagnostic boards are packed fixtures; the holdout requires the Wraith vs. Minotaur recording in `saved_matches`. Supply a **new** output directory.

```sh
godot --headless --path . --script res://tools/test_dupre_attack_query.gd
python3 -B tools/compare_dupre_attack_queries.py --godot /path/to/Godot --out /tmp/dupre-query-run
```

The driver first compares every root's score/status, ordered reply trace, simulations, generated-action pass count and chosen move at 24 replies. Counted runs separate build/query time. Uninstrumented fixed-work trials rotate the three arms through each run order. Pick the lower median normalized **whole-turn active time** across equally weighted boards, not the fastest isolated query. Only then run paired seven-second decisions (three per arm/position) and exhaustively audit each distinct selected action's immediate replies using the existing replay harness. The held-back board is Minotaur frame 44 *before* its recorded action. The benchmark restores RNG and reconstructable history, not an exact private brain session.

Run the rendered test **after** the headless driver finishes, not simultaneously. Substitute `attack-flat-cycle` if the driver's choice was flat. The cycle rotates idle, production scan, and prototype three times in one sandbox process with a fresh brain and fixed seed per decision. The renderer, frame intervals, AI intervals, and reply counts are recorded, not inferred from headless slices.

```sh
godot --path . --log-file /tmp/dupre-query-frame.log tests/sandbox/dupre_frame_trace.tscn -- necro42 3000 9 timed breadth bounds-off attack-mask-cycle
python3 -B tools/compare_dupre_attack_queries.py --frames /tmp/dupre-query-frame.log
```

Repeat the rendered command with `wraith42` instead of `necro42` and a new log path for the corroborating frame test. This Wraith board is a different recording/position than the headless Wraith 14 case.
Add `--godot /path/to/Godot --out /tmp/new-frame-audit` to the frame summarizer to independently audit every distinct selected move from that window, preserving its full action path.

For a completed trial directory, `--out DIR` without `--godot` re-summarizes the saved outputs and emits `counts.csv` and `decisions.csv`. Query times omit diagnostic counting bookkeeping; whole-turn times include setup and scheduling. Distinct target squares are counted per position regardless of attacking color. First-reply latency is time to start resolving an opponent reply, not time to finish a verified root. The one-reply audit measures immediate damage/material, not long-term playing strength.

## Fixed-work results (Intel Mac, Godot 4.5.2)

| Saved position | Positions / direct queries | Distinct target squares per position | Scan / flat / masks, build + query (ms) | Production / flat / masks, median whole-turn active (ms) |
|---|---:|---:|---:|---:|
| Necromancer 42 | 223 / 1,846 | 8.0 | 336 / 194 / 103 | 1,774 / 1,664 / 1,606 |
| Wraith 14 | 105 / 880 | 7.6 | 142 / 42 / 42 | 893 / 813 / 821 |
| Slime 43 | 245 / 2,320 | 8.0 | 339 / 107 / 102 | 1,401 / 1,201 / 1,187 |

Three rotated untraced runs per cell for whole-turn times; one instrumented run per arm/board for component times. In the counted scan runs the scoped queries occupied about 18%, 16% and 24% of active turn time respectively; these are diagnostic shares, not predictions. At identical work the mask arm saved 9.5%, 8.1% and 15.3% of active time. It narrowly won the predeclared median-ratio comparison (0.905 vs 0.910 for flat); this does **not** establish a general bitboard advantage over arrays. The 24-reply trials retained every recorded trace entry, full root score/status, selected action, resolution, position-copy and legal-generation count.

## Seven-second decisions

Three pairs per board. Medians shown baseline → mask. Both arms chose the same native action in every pair.

| Position | Replies covered | Time to start first reply (ms) | Result | Full independent immediate replies audited |
|---|---:|---:|---|---:|
| Necromancer 42 | 100 → 101 | 407 → 421 | Unverified fallback, same king move | 53 |
| Wraith 14 | 201 → 201 | 637 → 637 | Unverified fallback, queen captures the checker | 52 |
| Slime 43 | 98 → 98 | 391 → 392 | Unverified fallback, same move | 52 |
| One-HP Minotaur 44 (holdout) | 42 → 42 | 469 → 428 | Verified, same b2–a1 king step as recorded | 29 |

No invalid root or unsettled audit; none of the selected moves permitted an immediate loss. The holdout completed naturally in 989 → 921 ms median; its active computation was 559 → 565 ms. Do not attribute that small wall-clock difference to faster calculation. Both arms timed out near seven seconds on the other three boards. Each had the same fallback rate (9/12) and verification rate (3/12).

Measured cooperative wait rose by roughly half a second per deadline-bound turn, while yield counts barely changed (Necromancer median 1,005 → 1,006, Wraith 1,014 → 1,015, Slime 1,013 → 1,013). That explains where much of the saved active time went **in this headless harness**; it does not prove that changing the live yielding schedule is safe.

## Desktop sandbox and correctness

Necromancer 42, 2560×1600, Intel Iris 6100, Godot mobile renderer on **macOS**, not an Android test. Nine runs rotated within one rendered session. Per-arm medians of run-level statistics:

| Arm | p95 / p99 frame (ms) | Longest AI compute interval (ms) | Worst individual frame across runs (ms) | Replies |
|---|---:|---:|---:|---:|
| Idle | 17.30 / 17.92 | — | 38.28 | — |
| Current scan | 28.11 / 42.26 | 50.70 | 96.82 | 26 |
| Masks | 25.19 / 32.95 | 33.09 | 74.39 | 28 |

All six active trials made the same unverified selection. No frame ceiling is implied. The sandbox logged an ObjectDB/resources-in-use warning at shutdown after emitting all nine traces.

The dedicated conformance sweep passed **10,752 ordered attacker-list comparisons**, for every target and both colors (plus unfiltered) with both geometries. Covers source bit 63, a moved blocker revealing a bishop, stun, granted movement, unknown types, an Archer with and without arrows, adjacent Rhetorician protection, and seven mixed-king roots plus two resolved children each (including Leviathan and Arakne). Every sweep also checked that explicitly exported authoritative state was unchanged.

On the separate Wraith 42 board, idle p95/p99 was 17.94/18.71 ms. Scan → masks: p95 **33.35 → 25.47 ms**, p99 **45.65 → 33.16 ms**, median longest compute interval **75.20 → 36.64 ms**, worst individual frame **115.34 → 91.69 ms**. Replies per run were **26/21/20 → 21/32/36**, all unverified. Both moves chosen in the window survived every immediate reply. The mask selection in all three runs (also selected twice by the scan) kept the queen against all 52 replies; the other scan selection let her be taken in its 58-reply audit. These are immediate material and HP floors, not proof of greater playing strength. The rendered Necromancer selection also survived its 54-reply audit. The default-path classic-core characterization passed 129 checks.

**Prototype decision: go for a limited desktop sandbox rollout as a responsiveness optimization; no-go for a broader rules rewrite or a claimed strength increase.** The desktop rollout and first decisive-reply study are documented in [Dupre: decisive replies](DUPRE_DECISIVE_REPLIES.md). No mobile or power-use measurements here.
