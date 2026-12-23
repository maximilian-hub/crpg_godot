# Dupré • Native Wraith positions and moves

[Roadmap](../../AI_ROADMAP.md) · [Godot reference](wraith-reference.md) · [Evidence](../../tools/dupre_native/wraith/targets/checks.json) · [Fast checks](../../tools/test_dupre_wraith_targets.py) · 22 December 2026

**Historical generator control.** The [successor](wraith-pursuit.md) resolves actions offline. This earlier build can read a Wraith position and list its moves. Godot supplies the resulting boards in this experiment. The installed [six-king preview](desktop-preview.md) continues to use regular Dupré for Wraith. Native play coverage stays at 19 of 27 packed boards and 5 of 8 development middlegames.

## What matched

| Comparison with Godot | Result |
|---|---|
| Original, timer-shifted and constructed roots | 48 positions, 830 ordered actions including 112 abilities |
| Every settled result after a move or choice | 1,566 positions, 29,542 replies including 5,448 abilities |
| CPU ticket, worker copy and live move lookup | 68 positions, 948 routes |
| Rejection during import | 31 malformed positions and all 116 pending Wraith choices |
| Search boundary | 66 Wraith positions at one ply, five plies, zero work and zero time, all 264 declined |
| Older positions | Same fixed-work decisions and refusals on all 27 packed boards, same mixed-reaction results including 425 root scores |

The comparison checks exact piece IDs, action kinds, source, destination, intermediate landings and duplicates. It also round-trips the position, piece order, history and private settlement fields. The address and undefined behavior sanitizers were enabled for generation and replay. **The 29,542 replies are independent tests of move generation.** A successful search still needs to produce those 1,566 states itself.

## Which target is legal?

A Wraith King with a single projectile cannot select that target again. With two projectiles, the oldest will be replaced on a new summon, so its target is eligible. The newest target stays protected. The native [generator and codec](../../tools/dupre_native/wraith/targets/targets.patch) keep the actual sequence. In the White control, reversing two otherwise identical pursuits switches the available non-king target between the rook on e6 and the bishop on g7. Both versions still allow the opposing king. The mirrored Black tests also pass.

Engulfed targets occupy a pursuit slot. They cannot be selected on the board. Two tests swap which target was stored first, changing whether the Slime King can be selected. Each side can have two pursuits. A stress position combines four projectiles, eight mortars and 64 marks. Marks keep their ID by square and their source through the unique owning Wraith King. The two mortar-only boards keep the original impact order and still score 0 and −10 respectively.

The [diagnostic worker](../../tools/dupre_native/wraith/targets/inspect.cpp) sends back the copied position and legal routes through the real background queue. The [test controller](../../tools/dupre_native/wraith/targets/worker.gd) checks each route against the live action list. A separate ordinary worker explicitly declines Wraith at search entry. This prevents a short budget from handing out a move before any resolution. We exercised these direct tickets in isolation. The emergency selections were never submitted.

## Cost on the six supported kings

The first implementation grew the board from 1,608 to 1,800 bytes. [Packing four flags and the movement-grant count](../../tools/dupre_native/wraith/targets/packing.patch) brought it to 1,536 bytes on the Intel Mac. Actions remain eight bytes. Returning a separate temporary on the Wraith refusal path also caused Clang to copy the whole result on ordinary moves. The current resolver returns its existing result on that path. The extra copy disappeared in the optimized compiler output.

The final build matched all 10,438 legal actions on 366 additional boards, including 80 combinations of movement grants and flags. It also reproduced the previous 182-transition replay. The [first timing batch](../../tools/dupre_native/wraith/targets/cost.json) and [independent rebuild](../../tools/dupre_native/wraith/targets/repeat.json) used identical executable hashes. Each measured pass ran the same 19 supported boards at five plies with the same decisions, bounds and 1,922,267 simulated commands. We warmed both engines and alternated which went first.

**Possible slowdown.** Median paired times were 18.4% and 3.7% higher respectively. Individual ratios ranged from 0.67 to 1.52. Across all 12 pairs the new code used 36.03 seconds versus 34.92 seconds, 3.2% more total search time. This measures time inside completed searches on existing kings. It gives no Wraith strength estimate. Repeat after resolution is implemented. If the cost persists, compare dispatching ordinary boards to the unchanged engine before adopting this in the preview.

## Remaining limits

Only settled Wraith positions are admitted. The importer requires positive integer timers and at most one mark per square. It rejects unsupported effects, duplicate targets, wrong ownership, unknown IDs and over-capacity inputs. A valid Wraith command returns unsupported without changing the board or emitting events. Illegal commands remain rejected. A separate control completes one ply and loses the entire decision at two plies when a descendant would overflow its turn counter.

**Follow-up completed** · The [pursuit experiment](wraith-pursuit.md) added effect IDs, movement, contact and continuation. Keep this earlier build for its original legal-move and refusal tests.

## Reproduce

Run from the project root. The full run uses the same Intel Mac, Godot 4.5.2, Apple Clang and cJSON as the mixed-reaction build. It reconstructs the prior sources and checks their fingerprint, compiles both players in a fresh directory, regenerates the oracle from packed fixtures and compares deterministic results. It requires no retained build directory, saved games or installed preview.

```sh
python3 -B tools/test_dupre_wraith_targets.py
GODOT="$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot"
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_targets.py --godot "$GODOT" --out "$work/targets"
```

Keep `src/tools/dupre_native` and `oracle/grade.out` in that output for differential testing. Use the [runner](../../tools/run_dupre_wraith_targets.py) and [fixtures](../../tools/dupre_wraith_targets.py) to repeat a comparison. The full run writes the raw paired timings separately from the deterministic transcript checks.
