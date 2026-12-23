# Dupré • The native search pilot

[Roadmap](../../AI_ROADMAP.md) · [Active work](current.md) · [Frozen reference](native-reference.md) · [Rules](native-settlement.md) · 21 December 2026

**The native pilot cleared the 5× desktop threshold in both runs.** On the Italian opening the same three-ply decision took about 11–12 ms through the CPU. On the mixed Cannon position it took about 8 ms. Proceed to a controlled depth experiment. Keep live Dupré unchanged.

## Same decisions, different cost

[First batch](../../tools/dupre_native/timing.json) · [Fresh process repeat](../../tools/dupre_native/timing_repeat.json) · [Timing procedure](../../tools/time_dupre_native_search.py)

The two batches used the same optimized library on Intel macOS 12.6.5, Godot 4.5.2, Apple Clang 14 and cJSON 1.7.15. In each process, 96 headless CPU decisions ran serially. Each adjacent pair used the same board and seed, fresh players, no book, rotating board order and alternating first player. Each board had two pairs at 840 charged transitions, three with a seven-second clock and three with both caps removed at depth three. All decision signatures repeated across processes.

The table gives median **uncapped CPU wall time in milliseconds** for each batch. Each ratio divides the GDScript median by the C++ median for that board. Work includes primary commands, prompt answers, confirmations and fourth-action witnesses.

| Board | Work | GDScript | C++ | Gain | GDScript repeat | C++ repeat | Gain |
|---|---:|---:|---:|---:|---:|---:|---:|
| Italian | 2,591 | 5,001.1 | 11.32 | 442× | 5,712.8 | 11.60 | 492× |
| Cannon 158 | 2,804 | 3,993.7 | 8.04 | 497× | 4,495.9 | 7.64 | 589× |
| Knight trap, white, 1 HP | 319 | 249.3 | 3.06 | 81× | 251.5 | 4.22 | 60× |
| Knight trap, black, 1 HP | 375 | 278.9 | 3.56 | 78× | 358.5 | 2.61 | 137× |
| Knight trap, white, 2 HP | 282 | 194.6 | 3.06 | 64× | 381.4 | 3.62 | 105× |
| Knight trap, black, 2 HP | 268 | 157.6 | 2.32 | 68× | 295.6 | 2.51 | 118× |

The geometric means were 134.93× and 175.70× on six common solves. Both players returned the full frozen decision in **18/18 seven-second trials in each batch**. The fivefold pilot threshold applied independently to Italian and Cannon. Small controls vary substantially and could not pass the pilot on their own.

The outer timer covers CPU think, including legal generation, snapshot, import, conversion both ways, the native call, plan matching and thought creation. It excludes process startup, extension loading, actual play and independent replay. The native call alone took a median 4.04 ms on Italian and 3.97 ms on Cannon across the six uncapped runs each. The rest of the decision still costs time. Native iteration timestamps are internal progress. A player can use the result only once the whole call returns. The test is synchronous and measures no rendered waiting or frame pacing.

**A practical limit surfaced.** At the same 840-command limit both players still chose d3–d4 on Italian and d3–e4 on Cannon after completing two plies. At depth three they switched to c1–g5 and d3–a6 respectively. The [independent Cannon analysis](../../tools/DUPRE_CANNON_BA6.md) found d3–a6 was the only defense at that horizon. A fixed low work cap would throw away the extra speed. Keep it as a repeatable diagnostic and give the strongest experimental player room to deepen within the clock. The opening preference remains ungraded.

These ratios compare equivalent searches with the filtered GDScript challenger. The [original performance target](../../AI_ROADMAP.md) uses a different baseline and requires representative quality checks. Four of six boards are variants of one small tactic. The timing panel supplies no evidence about additional depth, broad king coverage, stronger play against humans or a general 10× campaign gain.

## What runs where

The [offline player](../../tools/dupre_native/player.gd) sits behind the existing CPU decision path. Godot generates the live legal list and constructs a public snapshot with the usual replacement random streams. It sends one position and three limits to a temporary [GDExtension](../../tools/dupre_native_extension.py). The C++ loop never receives a case name, recording, human comment, expected move, history hint or hidden seed. The extension returns its decision, line, work and diagnostics in one response. The CPU matches the route against its legal list, checks the revision and revalidates the move at execution.

[Evaluation and ordering](../../tools/dupre_native/judgment.cpp) and [search](../../tools/dupre_native/search.cpp) use the [compact board](../../tools/dupre_native/board.hpp) and [silent resolver](../../tools/dupre_native/resolve.cpp). The [JSON adapter](../../tools/dupre_native/search_wire.cpp) handles the boundary. Search owns no Godot objects or parser nodes. The test harness independently reconstructs forecasts using the authoritative core, executes the chosen action and compares the resulting position and prompts. The game and export presets are unchanged.

- Score from the starting player's perspective. Minimize or maximize according to who actually acts after settlement. A forced pass can give the mover another primary decision.
- Compare all legal starting moves with alpha-beta. Keep the first best action on ties. An upper bound cannot replace an exact incumbent on equality. Earlier wins and later losses score better.
- Explore the four direct promotion choices inside the move. Charge each answer separately. Raise Dead uses the policy of the king who owns the prompt. Its forecast is conditional.
- At the three-ply frontier, look for a lethal fourth action only when it could change the comparison. Count a win only after resolving it. That check gives no fourth ply of completed search.
- A work or clock stop normally returns the last complete decision. A proven immediate loss can invalidate a one-ply choice. A partial third iteration may change the move only under the reference's [two exact scores rule](../../tools/dupre_pair_probe.gd). A fallback or partial comparison carries no search score. An unsupported branch or cancellation invalidates the decision.

## Evidence before timing

The [recorded checks](../../tools/dupre_native/search.json) cover both an optimized build and one with AddressSanitizer and UndefinedBehaviorSanitizer. Both used Apple Clang 14 and the same Godot 4.5.2 references. The driver regenerates inputs from the public pack and synthetic controls. It verifies the input sets and Godot outputs against fixed hashes before comparing C++.

| Check | Agreement |
|---|---|
| [Scores and tactical order](../../tools/dupre_native/judgment_oracle.gd) | 149 frozen states, 286 additional boards and 116 search samples. All 3,306 scores matched at three distances for both sides. All 16,733 actions matched in order, identity, class, priority and tie index. |
| Direct attacks | All 602,176 piece and square pairs matched, including 31,545 attacks. The lethal screen identified the same 109 threatened positions and 137 candidate actions. |
| Prompt policy | All 13 selected answers and 72 Raise Dead option scores matched. Diagnostic option scores use hundredths. Selection uses unrounded values. |
| [Search by iteration](../../tools/dupre_native/search_oracle.gd) | 54 queries, 111 attempted iterations, 770 root rows and 10,840 charged transitions. Exact agreement on lines, scores, bounds, work, cutoffs, vetoes and extensions. Includes interrupted prefixes. |
| Handoff | 13 completed decisions, 24 previous iterations retained, 13 unverified fallbacks and four partial comparisons. Five interrupted decisions also ran through the CPU. |
| Live model in the lab | All six full decisions matched the packed reference through execution. Both mirrored underpromotions selected a knight, kept the turn, searched again and verified the win. Twelve [negative controls](../../tools/dupre_native/handoff.gd) blocked stale revisions, canceled plans and altered paths. |
| Failure handling | Eight pre-canceled searches, eight expired deadlines and seven unsupported or malformed requests behaved as expected. In one case a legal first iteration completed, then an opponent promotion queued Raise Dead. The entire request was rejected. |

The pilot accepts settled decisions in the [declared slice](../../tools/dupre_native/scope.json) only. It rejects deeper requests, unplayable roots and unsupported nested effects. Classic, Cannon and Necromancer positions in the panel do not establish coverage of every interaction among those kings. Cancellation tests cover the native cancellation flag before work and the CPU after think. The synchronous test bridge has no in-flight cancellation channel. The full extension requires a host C++17 toolchain and cJSON. No rendered play, device, packaging, thermal or unseen-game results are implied.

## Reproduce

Use the [generator prerequisites](native-generator.md#reproduce) on the pinned Intel Mac and set `GODOT` to the Godot 4.5.2 executable. The [parity runner](../../tools/run_dupre_native_search.py) compiles both command-line builds and the temporary extension outside the project. Keep the resulting directory for the [paired runs](../../tools/time_dupre_native_search.py). Each timing process rechecks the sources, original host, engine, runtime, parity results and compiled library before play. A fresh build can have a different binary hash.

```sh
OUT="$(mktemp -d)"
python3 -B tools/run_dupre_native_search.py --godot "$GODOT" --out "$OUT/full"
python3 -B tools/check_dupre_native.py --search "$OUT/full/candidate.json"
python3 -B tools/time_dupre_native_search.py --godot "$GODOT" --parity "$OUT/full" --out "$OUT/first"
python3 -B tools/time_dupre_native_search.py --godot "$GODOT" --parity "$OUT/full" --out "$OUT/repeat"
python3 -B tools/test_dupre_native_search.py
```

The harness archives digests and per-decision timings. Raw inputs, observations, compiler products and Godot logs remain in the temporary directory. The [regression tests](../../tools/test_dupre_native_search.py) can recheck the native decisions without loading Godot. Rebuild the full comparisons after changing any rule, scoring or search source. Keep this pilot's evidence available for the next experiment.
