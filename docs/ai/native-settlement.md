# Dupré • Resolving a command on the compact board

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Native comparison](native-reference.md) · [Move generator](native-generator.md) · [Results and hashes](../../tools/dupre_native/settlement.json) · 21 December 2026

**Phase 3d.2b passed for the pilot.** The [C++ resolver](../../tools/dupre_native/resolve.cpp) can execute a legal move or answer a prompt, return the next position and report a pending choice or a terminal result. Use it for the offline search prototype. The Godot core remains authoritative. Native search speed, additional depth and strength against players remain unmeasured.

## Evidence

| Comparison | Successful transitions | Ordered events | Invalid commands rejected |
|---|---:|---:|---:|
| Eight frozen replay positions and continuations | 182 | 1,036 | 23 |
| 28 paired rule controls | 178 | 1,262 | 22 |
| 116 states from the filtered search | 265 | 1,640 | 1 |
| 245 generated boards with legal moves | 1,053 | 8,681 | 119 |
| **Total** | **1,678** | **12,619** | **165** |

Each row counts executed commands, including alternative answers and repeated prefixes. The table excludes the second build, silent repeats and separate attempts to resume a choice. Eleven of 256 generated boards had no move to submit. These are development checks, including artificial stress positions. They offer no independent evidence of playing strength.

The [runner](../../tools/run_dupre_native_settlement.py) gave the [native executable](../../tools/dupre_native/replay.cpp) public roots and commands, or a detailed parent and commands. Native code enumerated all legal first actions on the frozen roots and all immediate answers to each prompt. The checker compared the original [frozen transcript](../../tools/dupre_native/conformance.json) and freshly computed Godot outcomes. Every comparison includes status, identity and paths, HP, clocks, history, actor, random streams, pending options and owner, resulting legal list, terminal outcome and ordered event payloads. The resolver ran with events and silently from the same unchanged board. Its input remained byte-identical. Optimized and sanitized builds agreed.

### What matters for play

- A nonlethal attack records the attempted destination while leaving the attacker in place. A capture removes the victim, then moves the attacker. En passant can remove a piece on another square. Castling reports both landings in the order the game expects.
- Promotion creates a fresh identity with movement history unset. All four answers, a forced pass and the winning second action by the same player matched. The extra controls include a draw after six consecutive passes and a lethal mortar impact during a pass.
- Firing the Cannon records a three-round delay. Its cooldown depends on enemy occupancy at launch. The tests cover escaping and remaining in the blast, both kings dying together and a second shot launched while the first is airborne. Two cases revealed a serialization bug. Position export now sorts IDs lexically, including `entity_1000` before `entity_999`. Resolution retains launch order. Synthetic incoming shots use integer landing turns, matching what the core creates when firing.
- A summoned Bone Pawn can act on its next turn. A pawn created by Raise Dead has a sickness timer that depends on who just moved. The opponent's pawn must still be stunned after the imminent turn switch.

### An extension for identical Necromancers

The [original scope](../../tools/dupre_native/scope.json) excluded nested reactions beyond the original branches. In the generated boards, 11 of 499 first commands opened **two Raise Dead reactions to one capture**. The initial prototype reported all 11 as unsupported. The new comparison adds this specific queue shape while preserving the frozen pack.

The core emits queue events in piece order. The opposing Necromancer chooses first regardless of that order. After the first summon, compute the acting Necromancer's options again. In the open-square controls each of eight first choices leaves seven options. With a single free square the first player takes it and the second reaction finishes unresolved. The [paired tests](../../tools/dupre_settlement_controls.py) exercise both colors. Separate replay from the four pending states matched all 18 first answers and their continuations. All 499 generated commands now agree, including the 11 original gaps.

### Inside the reference search

The [observer](../../tools/dupre_native/settlement_oracle.gd) replayed the six public three-ply decisions. Each score, work count, depth and primary forecast matched the filtered player. It retained the first three and every 97th eligible visit per ply, plus pending choices, deduplicated per search. The sample contains 19 positions at ply one, 29 at two, 58 at three and ten pending choices. Each settled sample tests a legal action and, where available, a distinct capture and ability. Every available answer is exercised at a choice. These are alternative probes from visited positions. They need not have been searched by the original player.

## Implementation limits

The [repeat of the generator comparison](../../tools/dupre_native/generator_settlement.json) preserved all 13,193 ordered actions and every rejection. The diagnostic for a malformed queue is more specific. The [board](../../tools/dupre_native/board.hpp) now occupies 1,240 bytes on Intel macOS, up eight bytes for the second caller. An action still takes six bytes. The immutable name table, action lists and optional event buffers are separate. The replay harness reserves 32 consecutive pairs of possible piece and entity IDs per request. Siblings use independent copies of the counter. The core uses no JSON or Godot calls during resolution.

A rejected command and a legal command outside the pilot have distinct statuses. Neither returns a partially changed board or partial events. The [negative tests](../../tools/test_dupre_native_settlement.py) include promotion with another pending reaction and a mortar opening a reaction partway through turn entry. More general queues, other king families and chance remain outside this comparison. Treat an unsupported branch as an incomplete search. Never discard it as though it were illegal or scored.

Apple Clang 14 built the host tests with optimization and with AddressSanitizer plus UndefinedBehaviorSanitizer. The resolver source also compiled to macOS x86_64 and arm64 objects and an iPhoneOS arm64 object. Only Intel macOS ran. No shipping library or live player was changed.

## Reproduce

Use the [generator prerequisites](native-generator.md#reproduce) and a fresh build directory. The runner records input and source hashes before invoking Godot. No player recordings are read.

```sh
OUT="$(mktemp -d)"
python3 -B tools/run_dupre_native_settlement.py --godot "$GODOT" --out "$OUT/run" --sanitize
python3 -B tools/check_dupre_native.py --candidate "$OUT/run/release/candidate.json"
python3 -B tools/test_dupre_native_settlement.py
```
