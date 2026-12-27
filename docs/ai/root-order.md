# Dupré • Which equal move survives fresh play?

[Roadmap](../../AI_ROADMAP.md) · [Cannon 34](planning-return.md#3d3h1b--is-the-exam-right-to-ask-for-a-shot) · [Session record](session-2026-12-22.md) · 23 December 2026

## 3d.3h.3a · Test the previous best first

After a queen exchange and a summon on b7, the lab player saw both keeping the a8 rook and spending it on a mortar attack as worth +50 to Black. That is five pawns on this evaluator. Static priority tried the attack first. Its high score then let the search stop early on many alternatives. This matters when reading the search report. An upper bound of +50 on another move can hide a worse result. Only a full comparison established that saving this rook really did tie.

The [experiment](../../tools/dupre_engine/root-order/protocol.json) changes one ordering rule. Give the previous completed iteration's leader a full comparison before the other initial actions. An improvement can still replace it. Test this after [two](../../tools/dupre_engine/root-order/early.patch) or [four](../../tools/dupre_engine/root-order/late.patch) iterations. No move disappears, promotions retain their choices, and a refuted leader gets no preference.

| Commands resolved, millions | Original | After two | After four |
|---|---:|---:|---:|
| 190 supported starts at five | 3.215 | 3.047 | 3.107 |
| 48 longer, Maximum | 60.978 | 54.400 | 54.371 |
| Same starts, Balanced | 12.185 | 11.454 | 11.508 |
| Same starts, Quick diagnostic | 4.730 | 4.505 | 4.958 |
| 327 public starts at five | 29.140 | 26.955 | 27.573 |
| Rook decision alone, seven | 6.793 | 6.713 | 6.717 |

Both versions cut work by **10.8% at Maximum** at the same completed depths. At Balanced both added a ply on Gambit and Charge 48. Quick had mixed results. Starting early gave up a ply on Slime 27. The later start reached further on three positions and cost 4.8% more in total. Quick is a diagnostic setting. Three unsupported starts remained unsupported.

- The [fixed-work screen](../../tools/dupre_engine/root-order/screen.json) replayed 2,887 forecasts covering 9,458 actions. Across 203 distinct critical decisions and 8,267 possible reply outcomes there were no immediate losses.
- The [open-window check](../../tools/dupre_engine/root-order/ranks.json) revisited 99 starts, 1,794 tables and 62,463 root entries. The reported bounds and exact selections held. The two variants changed 83 and 52 first actions respectively in the 327 public positions. These adjacent frames are correlated.

## 3d.3h.3b · Follow the changed decisions

For the [paired games](../../tools/dupre_engine/root-order/contests.json), hold the opening choice fixed and let the two players take turns for ten more primary actions on a real Godot board. Then exchange players and repeat. Use Balanced's existing work target for play. Reassess both resulting boards from the initial actor's perspective with the original search at up to seven. Only a terminal position counts as a game result.

| Relative assessment after the continuation | After two | After four |
|---|---:|---:|
| Higher under both assignments | 5 | 4 |
| Lower under both | 2 | 1 |
| Equal under both | 4 | 2 |
| One higher, one equal | 2 | 3 |
| Opposite directions | 3 | 3 |

There were 14 distinct starts, 29 decision pairs and [116 continuations](../../tools/dupre_engine/root-order/games.json). None reached a game result. Godot independently replayed 812 forecasts and 5,177 actions. Some comparisons reuse the same position under different pace settings.

**Rook decision.** Both challengers chose Ra7. The old attack allowed bxa8 every time. With the players exchanged, saving the rook scored +10 on both lines versus −30 and −40 for the old choice. In Bones 24 and Gambit the alternatives favored ...b5, which also held up better in the Maximum comparisons. The later version's ...d5 in the public position dev.223 scored one pawn lower under both assignments. The earlier version's Wraith 43 improvement came with an unresolved pursuit. A longer match and stronger independent resistance could change these conclusions.

## 3d.3h.3c · Controller comparison

Use the [clock protocol](../../tools/dupre_engine/root-order/clock.json) on the same headless Intel Mac. Test both lab speeds, three orders, 24 packed starts and separate pursuit and proof controls. Track exact changes to Wraith escape routes as well as survival against the fixed king shuffle. Independently replay each new route in full. A different safe path still changes the decision log.

| Profile, 72 packed commitments | Seven plies | Median | 95th percentile | Slowest | Total |
|---|---:|---:|---:|---:|---:|
| Maximum, original | 55 | 364 ms | 6.89 s | 6.91 s | 153.64 s |
| Maximum, after two | 56 | 206 ms | 6.89 s | 6.96 s | 141.39 s |
| **Maximum, after four** | **59** | **201 ms** | 6.89 s | 6.89 s | **133.22 s** |
| Balanced, original | 39 | 340 ms | 1.93 s | 3.17 s | 36.51 s |
| Balanced, after two | 45 | 211 ms | 1.35 s | 2.48 s | 30.60 s |
| Balanced, after four | 45 | 278 ms | 1.47 s | 1.85 s | 31.66 s |

Each row includes six immediate wins at one ply. All the remaining 66 reached at least six. Across [990 controller commitments](../../tools/dupre_engine/root-order/timed.json) there were zero emergencies, late moves or new immediate losses. The pure referee checked 443 distinct completed forecasts covering 1,859 actions, two short proofs, 1,417 reply outcomes and the full escape sequences for all 144 Wraith play-throughs. The early version took a different escape route 24 times. All survived the same shuffling resistance.

**Take forward the four-iteration delay.** Its Maximum totals improved on all three rotations. Cannon 34 finished seven plies three times instead of zero but still chose Qd6. Fork 14 finished seven twice instead of once. The original middlegame target stayed at five of eight on Maximum, including the two unsupported cases in the denominator. Balanced gained a ply on Charge 48 and Gambit. Its aggregate time improved by 13%, driven by one slow control batch. The first two Balanced batches were slightly slower than their controls. Keep the work comparison separate from that timing result.

The Maximum improvement, coverage of the original defenses, smaller set of changed choices and reduced downside under tight budgets favor the later start. It saved the rook in all three Maximum trials. Balanced already did that. Before offering a new player, repeat the planning, proof, cancellation and delivery checks on the combined engine. Both ordering variants still spend almost the entire clock on some positions.

## Reproduction

Use the [lab source and public fixtures](engine.md), the archived finish revision and the held b7 board described in [Planning return](planning-return.md). Run from the project root with Python 3 and the same Godot and compiler. All trials use separate external directories.

1. Build both versions with [build_dupre_root_order.py](../../tools/build_dupre_root_order.py). Run [the screen](../../tools/dupre_root_order.py), then [replay](../../tools/check_dupre_root_order.py) and [full comparisons](../../tools/probe_dupre_root_order.py).
2. Run [the matched continuations](../../tools/dupre_root_contests.py) using the same inputs. The public positions stay local.
3. Run [the actual clock trials](../../tools/time_dupre_root_order.py) without concurrent heavy work. Grade the sealed files with [check_dupre_root_clock.py](../../tools/check_dupre_root_clock.py). Recheck the published evidence using [the regression tests](../../tools/test_dupre_root_order.py).
