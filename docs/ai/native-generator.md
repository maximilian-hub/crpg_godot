# Dupré • Compact board and legal actions

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Reference](native-reference.md) · [Results and build hashes](../../tools/dupre_native/generator.json) · 21 December 2026

**Phase 3d.2a passed.** Keep the C++ board and generator offline and start resolving commands. Every ordered action and every reconstructed input matched the Godot core on the tested slice. This experiment tests the moves available from a position. Computing the next position, choosing the strongest move and measuring decision time come later.

## What passed

| Positions | States | Actions | Of which abilities |
|---|---:|---:|---:|
| [Frozen replay states](../../tools/dupre_native/conformance.json) | 149 | 4,075 | 897 |
| [Targeted rule controls](../../tools/dupre_native_controls.py) | 30 | 737 | 469 |
| Additional generated boards | 256 | 8,381 | 2,277 |
| **Total** | **435** | **13,193** | **3,643** |

Every descriptor matched by piece ID, color, kind, origin, target, complete path and list order. Each detailed state also survived conversion into the compact board and back. The eight public roots matched their 92 first actions separately. The public importer also passed 284 additional positions. The other two tests use a stale history ID available only in detailed states. These public reads repeat existing positions and add no credit to the table.

The [driver](../../tools/dupre_native/generator.cpp) checks that the first-action probe agrees with the full list, that every emitted descriptor passes command validation and that copies generate the same order. It reuses a list on a terminal child and checks the parent bytes. A separate submission test accepted 165 valid commands, rejected 1,654 altered or blocked commands and left the states unchanged. All 32 malformed or unsupported inputs failed explicitly. The [regression suite](../../tools/test_dupre_native_generator.py) also resubmits the replaced pawn's ID for a winning knight move in both colors.

The 30 controls exercise both sides of specific rules. The 256 additional boards use seed 3120621, shuffled piece order, two to forty pieces and varied HP, power, stun, movement history and cooldowns. Some are artificial stress cases. The [Godot oracle](../../tools/dupre_native/generator_oracle.gd) computes their answers afresh using the authoritative core. Comparisons exclude player notes, new games and blind evaluation. The totals measure implementation agreement on this sample. They say nothing about win rate.

## Rules worth preserving

- The [board](../../tools/dupre_native/board.hpp) retains insertion order and a separate square index. The position codec sorts by square but the internal order differs on 94 frozen states. The [generator](../../tools/dupre_native/moves.cpp) scans squares in row order, then follows each piece's exact direction order and finally its ability targets. This preserves search tie breaks.
- A rook can damage a king without occupying the attacked square. After promotion the last move can still refer to the former pawn. Detailed states retain that ID. Public imports recover an ID only if the occupant matches the type and color, just as the game does. A stale ID prevents en passant.
- The core allows castling through attacks. A pawn's initial two-square move depends on its movement flag. Bone pawns have neither a double step nor en passant. The Cannon targets 2×2 anchors, including occupied anchors. A pending cooldown reset blocks a ready ability unless cooldowns are disabled.
- The [Necromancer rule](../../scripts/core/pure/necromancer_core_rules.gd) scans rows 0–6 for reach. Black also excludes file h when determining reach. White on the back rank alone has no summon targets. Black on its back rank alone can summon into empty squares on that rank. The paired controls preserve this asymmetry. Decide any change as a game rule and rerun both implementations.

## Boundary and limits

The board uses 1,232 bytes and each action uses six on this Intel Mac. The board is trivially copyable. An immutable per-request string table holds the original IDs. The byte count excludes that table, action buffers and transport. The generator needs no Godot calls or JSON at a search node. A move encodes one destination in its path and an ability has an empty path. Reject other routes until the representation supports them.

The [offline adapter](../../tools/dupre_native/codec.cpp) uses the locally installed cJSON 1.7.15 for the standalone comparison. It supports canonical version 5 public positions and the detailed replay envelope within the [pilot scope](../../tools/dupre_native/scope.json). It keeps three signed 64-bit random streams as exact decimal strings at the boundary. Unsupported mechanics, active reaction queues, invalid identities, overlapping occupants, out-of-range values and malformed routes fail explicitly. Storage limits include byte-sized HP, attack and piece timers, up to eight simultaneous mortars and 16-bit name handles. These limits apply to the prototype. The live game remains on its current core.

Apple Clang 14 built both optimized and AddressSanitizer plus UndefinedBehaviorSanitizer executables. Their complete comparisons agreed without sanitizer findings. The generator source also compiled to macOS x86_64 and arm64 objects and an iPhoneOS arm64 object. Only Intel macOS ran. Revisit the JSON dependency before choosing a shipping adapter. Linking the full pilot into the extension, executing on devices and measuring all transfer and search costs remain open.

## Reproduce

Run at the project root with Godot 4.5.2, Python, a C++17 compiler, pkg-config and libcjson. Set `GODOT` to the executable. The [runner](../../tools/run_dupre_native_generator.py) builds outside the game. Use the full command to test both optimized and sanitized builds. The independent checker accepts only the ordered action lists.

```sh
OUT="$(mktemp -d)"
python3 -B tools/run_dupre_native_generator.py --godot "$GODOT" --out "$OUT/run" --sanitize
python3 -B tools/check_dupre_native.py --legal "$OUT/run/release/legal.json"
python3 -B tools/test_dupre_native_generator.py
```

For the next stage keep these comparisons intact. Use the [request pack](native-reference.md#reproduce-from-the-game-root) to compare actual successors and ordered events. Exercise quiet and eventful resolution on the same parent. Exclude expected outputs and scripted continuations from any timed search.
