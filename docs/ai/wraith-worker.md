# Dupré • Wraith decisions in the background worker

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#wraith) · [Standalone results](wraith-limits.md) · [Evidence](../../tools/dupre_native/wraith/worker/checks.json) · [Tests](../../tools/test_dupre_wraith_worker.py) · 22 December 2026

**Keep the later move ordering for the next offline comparison.** On the White knight trap, the worker escaped at 139 resolutions. The original needed 157. At the previously observed interruption at 153, the revised worker played **Kg2** and survived. The original captured the knight on b3 and lost. We reproduced the difference through Godot's actual CPU and board.

The [build script](../../tools/dupre_wraith_worker.py) enabled Wraith only in disposable copies of the worker. The installed [six-king preview](desktop-preview.md), regular Dupré and gameplay rules are unchanged. These are fixed amounts of search work. Seven seconds was a ceiling. The results do not establish a speedup or an odds-of-winning estimate.

## What changed with the search order?

The [later order](../../tools/dupre_native/wraith/limits/pair.patch) starts after two completed plies. When a one-HP king is beside its pursuer, Dupré rechecks his previous choice and tries king escapes earlier. An incomplete third iteration may change his move only after the comparison has two exact root scores. It earns no extra completed depth or published score.

We replayed every limit from the [paired comparison](../../tools/dupre_native/wraith/limits/pair.json) in the workers. One resolution pays for a primary action or an answer. The 2,483 comparisons on 22 at-risk boards include deliberately early stops.

| White defense | First safe limit, original | First safe limit, revised | Newly safe limits |
|---|---:|---:|---:|
| Knight bait | 157 | 139 | 18 |
| Reflected knight bait | 149 | 131 | 18 |
| Bishop bait | 176 | 160 | 16 |
| Rook bait | 236 | 220 | 16 |

Unsafe decisions fell from 1,357 to 1,289. The revised order saved 68 limits on these four related boards and lost no previously safe limit. Black's knight trap still needs 86. The Slime king in either color still escapes at nine, loses from 10 through 32, then escapes at 33. The reflected Slime positions lose from zero through 22 and recover at 23. Keep those mirrors because they exposed the regression in the [rejected earlier order](wraith-limits.md#an-earlier-escape-can-cost-another-defense).

## Which player actually chose the move?

The [CPU ticket](../../tools/dupre_native/worker/ticket.gd) sets aside a legal move before asking the worker. It prefers an immediate win recognized by the CPU, then a normal move. This reserve can play if setup exhausts the budget, a completed result arrives too late, the library is missing or search refuses the position. A response from a worker with **zero work** still uses native move ordering. Its unverified choice is a separate decision.

The [independent Godot check](../../tools/dupre_native/wraith/limits/oracle.gd) covered 124 original boards and ten variations. It checked survival through two primary actions, extended to four on the delayed traps. It uses the actual owners of decisions and treats a draw as survival. The primary and any selected promotion are graded. A safe plan can still depend on subsequent play. Each row below uses the same 134 boards once. Both workers gave the same totals.

| Decision source | Immediate wins chosen out of 34 | Boards with a losing choice |
|---|---:|---:|
| CPU emergency reserve | 23 | 13 |
| Worker, zero work | 34 | 14 |
| Worker, 840 resolutions allowed | 34 | 0 |

On the White ambush, **Kd2** loses immediately while four legal king moves win. The reserve chose Kd2. It also failed the immediate safety test on Wraith 42 and its shifted timer. The native fallback saved those three positions but lost four others that the reserve saved. Both failed on ten boards. A wholesale switch between fallbacks would introduce losses. Keep both sets when testing an inexpensive safety check. The 840-unit result says nothing about how often an emergency will occur on a real clock.

We forced a zero-millisecond budget and separately removed the worker library. Both paths produced identical moves, choices and settled states on all 140 inputs, including six further execution and refusal controls. The first made no worker calls. The second reported a missing worker. In a separate test we held a ready reply past its deadline and saw the same reserve on the two knight traps. The reports distinguished emergency play from a native fallback and from regular Dupré.

## What crossed the worker boundary?

Each build made **2,771 comparisons** with its standalone executable. They include 14 second decisions on retained turns. The [runner](../../tools/run_dupre_wraith_worker.py) resubmitted the actual public snapshot and work cap. It compared every shared field, including paths, promotions, search lines, scores, bounds, earlier iterations and work counters. Elapsed times and the standalone-only root tables were excluded. Eight requests per build explicitly refused. The other 2,763 matched and executed as worker decisions.

- Both Minotaur roots refused at zero and 840 work. On the two forced-pass boards, limits one and two returned the first completed iteration. At three and 840 the worker discovered an unsupported mortar Split during a pass. It discarded everything including the previous score. Only the labeled CPU reserve played.
- The [Godot player](../../tools/dupre_native/wraith/worker/player.gd) checked a single committed primary, the requested prompt owners, actual answers, independent core replay and the resulting board. Including the 140 expired cases, each build executed 2,911 primaries and observed 143 prompt answers. Reversing mortar order preserved two White Splits and two Black Raises but changed the final Raise square and the search value from 0 to −10.
- A hunted pawn promoted to a knight in each color. After the opponent passed, the worker made a fresh choice and won with **Nb8–a6** or **Nb1–a3**. The Wraith followed the knight's new ID. When the outgoing controller was interrupted during promotion and the replacement picked a rook, pursuit followed the rook. Separate tests preserved queen by default before the promotion search finished.
- The [interruption tests](../../tools/dupre_native/wraith/worker/interrupt.gd) exercised 53 cases per build. They covered active cancellation, replacement, stale or tampered results, automatic play, shutdown and changes of side, seed, controller or board. Cancelling before either Split placement or Raise left the prompt to the replacement. A separate C++ test under address and undefined-behavior sanitizers passed 100 replacement cycles per color per build, 400 total in one pass.

A clean build reversed the worker order and the fixed decision batches. The deterministic records matched. The separate missing-library and interruption tests retained their original order. All totals above count one pass.

## Reproduce

Run from the project root on the pinned Intel Mac toolchain with Godot 4.5.2, Apple clang and static cJSON. Supply the Godot executable in `GODOT`. Each run needs a new directory outside the project. The [archive](../../tools/dupre_native/wraith/worker/checks.json) holds source identities, result digests, cases and counts. Temporary builds retain the raw commands and replies.

```sh
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_worker.py --godot "$GODOT" --out "$work/forward"
python3 -B tools/run_dupre_wraith_worker.py --godot "$GODOT" --out "$work/reverse" --reverse
PYTHONPATH=tools python3 -B -m unittest test_dupre_wraith_worker
```

Next, test a scheduled hit beyond the immediate win check. During timed trials count missing, expired and refused decisions separately, and preserve the safety cases above before changing the reserve.
