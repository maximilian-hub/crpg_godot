# Dupré • Background search and the desktop sandbox

[Roadmap](../../AI_ROADMAP.md) · [Current trial](current.md) · [Synchronous control](native-quarterly.md) · [Worker results](../../tools/dupre_native/worker/checks.json) · [Sandbox results](../../tools/dupre_native/desktop/smoke.json)

**21 December 2026 · Adopt the worker for desktop testing.** The game loop kept running through the five-ply search. Both repeated comparisons preserved every decision, including promotions, grants and the action after a retained turn. The normal game and sandbox still use the existing brains. The experimental host runs only under the developer harness.

## What changed for the player

On this Intel Mac, synchronous search blocked the main loop for up to 1.53 seconds. The largest gap during a background decision was 59 ms. A hitch that long could be visible. The headless test has no display, so rendered games remain the next test.

Each row below contains **17 clock decisions and six fresh retained decisions**. In every row, 16 initial decisions completed five plies and one verified a win earlier. Each row used 1,566,738 resolutions including choices and retained decisions. All decisions finished within the seven-second ceiling. The book was off. The build used Godot 4.5.2, Apple Clang 14 and macOS 12.6.5 on x86-64.

| Run order | Game-loop ticks during thought | Worst gap | Gaps over 50 ms | Median decision | Slowest decision | Total decision time | Peak process memory |
|---|---:|---:|---:|---:|---:|---:|---:|
| Synchronous 1 | 0 | 1,531 ms | 6 | 7.1 ms | 1.531 s | 3.05 s | 190.90 MiB |
| Worker 1 | 497 | 17 ms | 0 | 16.5 ms | 1.355 s | 3.31 s | 191.24 MiB |
| Worker 2 | 530 | 59 ms | 1 | 20.3 ms | 1.608 s | 3.69 s | 190.25 MiB |
| Synchronous 2 | 0 | 1,281 ms | 6 | 7.9 ms | 1.281 s | 2.79 s | 190.50 MiB |

The [meter](../../tools/dupre_native/worker/player.gd) samples process-frame callbacks between the CPU's thinking signals and counts the intervals at both ends. A blocking call contributes one gap. These measurements exclude presentation, action execution and the independent forecast replay. The CPU clock spans the full think call. Peak resident memory covers each whole process, including both loaded libraries and the separate 840-command controls. The four peaks overlap too closely to estimate the worker's own memory cost. The largest worker gap fell between two callbacks during Mortar 119, well after submission and before pickup. Its cause is unknown.

**The gain is responsiveness.** Waiting for a frame to pick up an answer costs time, especially on easy boards. Across the two clock runs the worker spent about 20% more total time deciding. The sample is too small to estimate a general speed penalty. The work cap produced the same 13,311 resolutions per arm including retained turns, the same partial comparison in Gambit and just one five-ply root per run. Keep it diagnostic. Coverage remains 17/27 packed positions and 3/8 development middlegames. These tests give no new evidence of tactical strength, a 10× search speedup or human win rate.

## What protects the board

- The [CPU](../../tools/dupre_native/worker/cpu.gd) and [turn checks](../../tools/dupre_native/worker/ticket.gd) stay on the main thread. They capture a settled public position using the existing public chance policy. Only copied UTF-8 data and limits cross into the [native worker](../../tools/dupre_native/worker/worker.cpp). A single private worker serves one preview board per process. Another request cannot displace an active job. Explicit cancellation invalidates its token immediately, even when the native search is still unwinding.
- The deadline starts before CPU setup. The worker charges queue time and reserves 50 ms for handoff. The main loop discards undelivered results when 10 ms or less remain. OS stalls, suspension or a delay in the next callback can still push a turn past its target. A 180 ms Mortar control returned a completed three-ply prefix in 146 and 142 ms. A separate one-millisecond budget was already too small for setup. No native job began in that case.
- A missing library, exhausted budget or unsupported search can use a labeled emergency move. The CPU preselects a legal command, prefers an apparent immediate king kill and rechecks legality. It does no defensive search. Slime 27 tested an unsupported root. A deliberately extreme turn counter on Italian completed one ply and rejected the second. That rejection discarded the whole search. The preselected move has no depth credit. The eventual preview must show the fallback and keep the original player available for other pairings.
- A stale or canceled decision cannot take that fallback. Check board and CPU identity, side, generation, seed state, revision and settlement. Recheck the actor, piece ID, kind, origin, target and every landing against current legal actions. Only identical duplicates on a granted piece share a representative. Recheck after thought-clearing UI callbacks. Deferred promotions and grants belong to one execution and one live prompt. If control changes after an action has already begun, the new owner must answer the outstanding prompt. The test uses an independent answer and counts stale answers separately.

## Verification

The [runner](../../tools/run_dupre_native_worker.py) verifies frozen inputs and replays each forecast through the independent rules and live model. Each arm ran both limits twice in opposite order. The 34 root decisions and 12 retained actions per run agreed after removing timing fields, down to root bounds, work, policy choices and the action actually played. The two 16-action Classic and Quarterly mirror openings reproduced the [original game hashes](../../tools/dupre_native/quarterly/mirror.json), including the repeated rook moves.

Both passes of the [30 lifecycle controls](../../tools/dupre_native/worker/lifecycle.gd) succeeded. The longest observed drain for an interrupted request without replacement was 6.73 ms. An immediate replacement produced exactly one action. Active extension unload took 0.49 and 0.37 ms. No stale move or choice was submitted. The [standalone stress test](../../tools/dupre_native/worker/stress.cpp) ran 100 replacements under AddressSanitizer with UndefinedBehaviorSanitizer and 100 more under ThreadSanitizer. It also covered cancellation after completion, malformed input, expiry before pickup, single-use results and shutdown during search.

The [test host](../../tools/dupre_native/desktop/host.gd) attaches the preview before the actual desktop scene enters the tree. The [headless rehearsal](../../tools/dupre_native/desktop/smoke.gd) played b3 and ...Nc6 with Think, Execute and Step. It undid and redid both moves, preserved compact attribution on ordinary frames and round-tripped notes on both frames through the record codec in memory. The record includes the library and pure-rules source fingerprints, development label, actual player, depth, timing, stop and fallback reason. After discarding a manual thought and resetting, a simulated human e4 triggered an automatic ...Nc6. Only Black received the AI credit. A knight underpromotion and an unsupported Slime position also passed. No saved matches were accessed.

The 44 Python checks and 1,412 Godot assertions passed. A separate [CPU fixture](../../tests/headless/cpu_player_characterization.gd) had leaked 1,056 starting pieces and one unattached pawn. Disposing the discarded armies and freeing that test pawn cleared the verbose shutdown warnings about leaked objects. The worker and sandbox checks also exited without leak warnings.

## Next test

Run a rendered development build from a clean installation. Check long frames around setup, background work and move presentation. Exercise repeated games, idle resource use, change of controller during a prompt, restart and exit. Make the active player and any emergency action visible. Verify the ordinary game still starts without a library. The worker privately links cJSON and the temporary dylib lists only system dependencies. That check leaves packaging, licensing, code signing, clean-machine loading, Apple Silicon and mobile performance open.

## Reproduce

Use the [coverage setup](native-coverage.md#reproduce) with the pinned Intel Mac toolchain, the static cJSON archive and a new temporary directory. The first two commands rebuild the controls. Avoid other heavy processes during measurement. Keep the library outside the project.

```sh
work="$(mktemp -d)"
python3 -B tools/run_dupre_native_coverage.py --godot "$GODOT" --out "$work/coverage"
python3 -B tools/run_dupre_native_quarterly.py --godot "$GODOT" --coverage "$work/coverage" --out "$work/check"
python3 -B tools/run_dupre_native_worker.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --out "$work/worker"
python3 -B tools/probe_dupre_native_desktop.py --godot "$GODOT" --coverage "$work/coverage" --worker "$work/worker" --out "$work/scene"
python3 -B tools/test_dupre_native_worker.py
```

The last command checks the archived evidence and scoring logic. The worker and desktop commands actually run Godot. Their output directories contain the full transcripts. Compare decisions separately from timing and local binary hashes.
