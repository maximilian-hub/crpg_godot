# Dupré • Wraith actions and consequences

[Roadmap](../../AI_ROADMAP.md) · [Current trial](current.md#wraith) · [Godot reference](wraith-reference.md) · [Build and results](../../tools/dupre_native/wraith/pursuit/checks.json) · [Tests](../../tools/test_dupre_wraith_pursuit.py) · 22 December 2026

**Adopt the native resolver for offline experiments.** Starting with a public board, it now produces the same Wraith moves, consequences and replies as Godot across the two test sets. The [installed preview](desktop-preview.md) still uses regular Dupré for Wraith. The new engine deliberately refuses Wraith search at entry.

## A win the search would miss

A White Wraith is on g7, due to hit the one-HP Black king on h8. White's king is on e1. Any of its five ordinary moves wins immediately. White can also summon another Wraith targeting h8. That removes the oldest projectile, the one about to hit, and restarts the chase three rounds later.

The [isolated comparison](../../tools/probe_dupre_wraith_frontier.py) ran the existing move order and immediate-win filter against all 1,156 starting actions. It compared the filter with completed primary wins in Godot. It used no search scores and assigned no win to a pending choice.

| Mirrored controls | Immediate wins in Godot | Found by the filter | Move ranked first |
|---|---:|---:|---|
| Capture the opposing Wraith King, with and without extra cleanup | 4 | 4 | Winning capture |
| Let a Wraith finish the opposing king | 10 | 0 | Replace the winning projectile |
| Let a Wraith finish a Slime King carrying another target | 10 | 0 | Replace the winning projectile |

The [diagnostic](../../tools/dupre_native/wraith/pursuit/frontier.cpp) calls the actual candidate and ordering functions. The filter looks for a direct lethal attack or Spike Burst. A scheduled impact can make an unrelated king step lethal. The ordering function sees a targeted king and treats a summon like an attack. These are separate problems. Full exploration can still resolve the win even if it tries the wrong move first. The shortcut at the search horizon cannot find a move it never tests.

The [next experiment](wraith-frontier.md) recovered these wins offline. Keep the [observations](../../tools/dupre_native/wraith/pursuit/frontier.json) as a baseline. These are deliberately related test positions. They establish a failure mechanism and give no estimate of its frequency in games.

## What was compared

| Panel | Boards | Starting actions | Transitions including answers | Events | Legal replies | Rejected commands |
|---|---:|---:|---:|---:|---:|---:|
| [Reference](../../tools/dupre_wraith.py) | 48 | 830 | 1,682 | 11,928 | 29,542 | 212 |
| [Additional controls](../../tools/dupre_wraith_pursuit.py) | 30 | 326 | 4,988 | 35,690 | 74,667 | 706 |
| Total | 78 | 1,156 | 6,670 | 47,618 | 104,209 | 918 |

The [earlier generator](wraith-targets.md) received the resulting boards from Godot. Here the native replay starts at each public position, generates every legal primary and follows every option at all 762 prompts. Comparison covers exact state, legal order, identity, health, event order, queue, choice owner, history, counters and random streams. Both engines compare silent and eventful execution, check the parent survives unchanged and reject invalid answers. Replay and generation used address and undefined behavior sanitizers.

The three packed boards produced 168 actions with **zero** projectile moves. The three separate copies with timers advanced produced 168 projectile moves, including 118 nonlethal hits. The mirrored controls cover tied paths, detours, chains through enemy marks, impact before mark consumption and terminal damage.

Four scripted lines add 54 commands outside those totals. They start with no projectiles or marks. Both colors summon in round 11, advance in rounds 14, 17 and 20 and kill the rook on the third activation. The other pair targets a pawn. Promotion changes the target to `piece_1001`, the first activation kills that queen in round 14 and the new mark is `effect_1002`. The projectile keeps its original identity and deadline throughout.

## Rules that affected the implementation

- The [resolver](../../tools/dupre_native/wraith/pursuit/pursuit.patch) allocates pieces, entities and marks from a shared state counter. A refresh keeps its ID and can change ownership. A third summon replaces the oldest from that source. Removing earlier mortars preserves the remaining entity order.
- Route selection compares activation count, then distance, with deterministic square ordering. After consuming a mark the projectile recalculates its next step. A killing hit can remove several pursuits, including one targeting stored cargo.
- A capture marks the victim's square. En passant separates that square from the landing. Castling records both landings before checking the rook and then the king. A lethal hit on Skitter's first landing cancels its second step. Release checks contact before promotion.
- A reaction can interrupt a primary action, pursuit before the switch or a mortar after the switch. Each answer resumes the correct phase. A forced pass creates its own action context. The tests cover two queued revivals, a revival followed by a mortar and another revival, a pass that triggers Split or Raise Dead and a revival followed by a pass. Godot can emit two finish notifications for one interrupted completion. The native trace preserves those events and switches turns only as often as Godot does.

## Boundaries and cost

The importer rejected 31 malformed boards and all 762 external pending snapshots. Internally generated prompts are playable within replay. Eight counter exhaustion checks rolled back with no events. A separate search control completed one ply, then discarded the decision at two plies on reaching an unsupported descendant. A mortar that queues a reaction during the forced-pass loop remains [unsupported](mixed-reactions.md). Ordinary Wraith impacts during a forced pass are covered.

All 384 direct Wraith search attempts were refused, including zero time or work at entry. The real background queue declined all 96 Wraith tickets. Two separate mortar orders still returned scores of 0 and −10. Earlier results matched across 366 additional generation boards, the 182-transition replay, the mixed-reaction searches and fixed work on all 27 packed boards. Native play coverage remains 19/27 and 5/8 development middlegames.

## Cost on earlier kings remains open

A single phase field records where a reaction interrupted the turn. This keeps the board at 1,536 bytes and an action at eight bytes. Effect names are reserved only when a Wraith King is present.

The [first batch](../../tools/dupre_native/wraith/pursuit/cost.json) and [repeat](../../tools/dupre_native/wraith/pursuit/repeat.json) warmed the same two binaries, then alternated the order over six pairs each. The baseline is the earlier mixed-reaction build. Each pass searched the same 19 boards to five plies, performed 1,922,267 resolutions and returned identical decisions, scores and bounds. These boards exercise the six earlier kings.

The median elapsed time per pair rose 27.1% in the first batch and fell 0.6% in the repeat. Across all 12 pairs, cumulative search time was 37.83 seconds with Wraith support and 33.35 seconds for the baseline. The [repeat timer](../../tools/time_dupre_wraith_pursuit.py) also measured user and system CPU time for the entire child process, including startup and JSON. Its median paired increase was 3.8%. The first batch lacked that measurement. Keep both results and compare ordinary positions on a dedicated path before rollout. These results give no estimate of Wraith search depth or playing strength.

## Reproduce

Use the project root, the same Intel Mac, Godot 4.5.2, Apple Clang and cJSON as the preceding experiment. The runner stages the pinned sources into a fresh directory and uses the packed fixtures. No recordings or preview installation are needed.

```sh
python3 -B tools/test_dupre_wraith_pursuit.py
GODOT="$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot"
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_pursuit.py --godot "$GODOT" --out "$work/pursuit"
python3 -B tools/time_dupre_wraith_pursuit.py --build "$work/pursuit"
python3 -B tools/probe_dupre_wraith_frontier.py --build "$work/pursuit"
```

The [runner](../../tools/run_dupre_wraith_pursuit.py) checks deterministic results against the archive and saves fresh timing data separately. The [extended oracle](../../tools/dupre_native/wraith/pursuit/oracle.gd) restores integer mortar timers after JSON import. Keep `src/tools/dupre_native`, `oracle/grade.out` and `extended/grade.out` for the next comparison.
