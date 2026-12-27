# Dupré • The Minotaur and its opponent

[Roadmap](../../AI_ROADMAP.md) · [Session comparison](session-2026-12-22.md) · [Build](engine.md) · 23 December 2026

## 3d.3g.1–2 · One search, eight kings

The [native simulation](../../tools/dupre_engine/minotaur/changes.diff) now knows Charge and Retaliating Rage. The search can see both armies' actions. It considers attacking a friendly unit, the difference between breaking through a target and staying in place, a wall stun, a hidden danger from damaging the enemy king and a counterattack that sets off another counterattack. The immediate-win check can find victories from friendly collisions and chain reactions.

Coverage on the 27 packed positions increased from 22 to 24. Rhetorician on Debate 33 and Queen 20, and Leviathan on Giant 22 remain outside this build. Neither new position belongs to the eight middlegames, where coverage stays at six. The [search comparison](../../tools/dupre_engine/minotaur/search.json) preserves all 186 answered five-ply requests and 44 longer requests per profile from the previous seven-king pacing build. Both subsequent forced-pass repairs survive as well.

| [Compared against Godot](../../tools/dupre_engine/minotaur/rules.json) | Result |
|---|---|
| 72 mirrored examples, 60 generated cases, 15 opening armies and two public positions | All 3,748 legal actions, 4,545 transitions and 28,905 events matched. Optimized and sanitizer builds agreed. |
| Unfinished decisions | All 143 Split, 38 Raise Dead, eight movement grant and six promotion prompts matched. Rejected 493 incorrect commands. Rolled back 12 exhausted counters. |
| Immediate victories on those 149 boards | Found 72/72. Excluded 43 unresolved commands from the immediate-win count. |
| Immediate victories on 4,174 distinct settled successors | Found 1,200/1,200 in 129,325 legal actions. Excluded 3,070 unresolved commands. |

**Rules issue parked separately.** In a constructed position with a stunned Wraith King, automatic pursuit during a forced pass hits the Minotaur. Rage kills the Wraith King. Godot switches sides again and emits a second battle end. The [two-color controls](../../tools/dupre_minotaur.py) preserve the current event stream, including this case. Address the repeated event in the core and the simulation together, then requalify affected releases. A change to the shared core invalidates existing preview manifests. Pursuit still follows a promoted target.

## 3d.3g.3 · Would Dupré see the point of a strange move?

On Win 44 Black has one immediate win, **Re8–e1**. Dupré found it every time. On Charge 48, 21 of Black's 22 legal actions let White win immediately. The only way to delay defeat is **Charge from h8 into Black's own knight on b8**. Black did this in all nine trials.

The [independent analysis](../../tools/dupre_engine/minotaur/proof.json) covers all 1,445 White replies and 2,099 outcomes across the 22 choices, with 11,552 resolutions in Godot. After the Charge, White has 66 moves and 96 outcomes including grants. **Qd6 and Qd8 each force victory** against every one of Black's 23 replies. Surviving one turn and saving a game are different achievements. Black already has a lost position.

With a fresh budget and only the resulting board, White switched from Qxg7 at one ply to Qg8 at two and Qd6 at three. Every timed trial kept Qd6. This discovery qualifies as a tactical regression check. The setup was identified after inspecting the position and earns no prospective M4 credit.

| [Controller median](../../tools/dupre_engine/minotaur/play.json) over three rotations | Black delays defeat | White finds Qd6 | Black wins on Win 44 |
|---|---:|---:|---:|
| Maximum | 1,528 ms, depth 7 | 6,887 ms, depth 6 | 13 ms, depth 1 |
| Balanced | 473 ms, depth 6 | 619 ms, depth 6 | 13 ms, depth 1 |
| Quick | 45 ms, depth 5 | 230 ms, depth 5 | 11 ms, depth 1 |

The [controller trial](../../tools/dupre_engine/minotaur/play-protocol.json) also played both forcing lines, six king escapes per pace and charges that win or lose in each color. All 117 decisions committed in seven seconds without emergency play. The independent replay covered 259 distinct forecasts and 958 primary actions. On the 15 new starting pairs Balanced reached six in all 30 decisions, seven in 26 and a median of 372 ms through commitment. These are related positions on the development Mac, with the book off.

## 3d.3g.3b · What happens if there is no time?

These are deliberate interruptions. None of the preceding 117 decisions needed this rescue.

- **[Native fallback](../../tools/dupre_engine/reserve/checks.json).** When no iteration has finished, spend no extra simulated moves. Use immediate damage, Rage risk, simple escape geometry, incoming mortars and grant cost. On 4,323 boards, immediate self-defeats fell from eight to zero and immediate wins rose from 959 to 961. The [independent review](../../tools/dupre_engine/reserve/review.json) considered 54,171 replies on all 33 changed boards. Thirty-one newly survive the next reply. No previous escape or immediate win was lost.
- **[Interrupted before depth one](../../tools/dupre_engine/reserve/checks.json).** Across all 290 work limits below the first completion on the eight danger boards, 290 immediate self-defeats became 262 escapes and 28 losses on the next reply. Those 28 limits are on a single position where every move loses. Both builds agreed on completed two-ply searches. Both optimized and sanitizer checks agree.
- **[Controller emergency](../../tools/dupre_engine/reserve/controller.json).** When the clock expires before search starts, there is no native answer. Keep immediate wins first. If next to a Minotaur at one HP or facing an unfavorable Minotaur duel, prefer an empty retreat away from attack and incoming fire. Godot checks the projected board with the origin vacated. No second search on the main thread. Seven escapes out of eight, up from [three](../../tools/dupre_engine/reserve/play.json). No avoidable losses. Actual seven-ply and native zero-work responses remain unchanged on these eight boards.
- **[Rejected broader retreat](../../tools/dupre_engine/reserve/wide-retreat.json).** Simply stepping away gave up two wins by the healthier Minotaur. [Rechecking every adjacent case](../../tools/dupre_engine/reserve/extended.json) produced 27 changed choices out of 73. All 27 now survive a reply. The two wins remain. Godot checked 43,824 replies to all alternatives on the changed boards.

Both fallback types remain unverified and carry zero completed plies. No general guarantee against other tactical losses. On two generated Cannon boards the live model filled in the default scheduled cooldown of four. Godot independently confirmed identical actions and outcomes before the controller comparison.

## Reproduce

Follow the [baseline instructions](engine.md#reproduce) for `work`, `GODOT` and the clean starting engine in `$work/base`. Each invocation writes to a fresh directory. Use the Mac development toolchain for exact binary and transcript comparisons.

```sh
python3 -B tools/test_dupre_minotaur.py
python3 -B tools/test_dupre_reserve.py
python3 -B tools/dupre_engine_snapshot.py --baseline "$work/base" --revision minotaur --out "$work/m-source"
export DUPRE_ENGINE_SOURCE="$work/m-source"
python3 -B tools/build_dupre_engine.py --out "$work/m" --drivers checks replay generator --godot "$GODOT"
python3 -B tools/build_dupre_engine.py --out "$work/m-debug" --drivers replay checks --sanitize
python3 -B tools/check_dupre_minotaur.py --godot "$GODOT" --baseline "$work/base" --engine "$work/m" --sanitized "$work/m-debug" --out "$work/m-rules"
python3 -B tools/check_dupre_engine_search.py --godot "$GODOT" --baseline "$work/base" --engine "$work/m" --out "$work/m-search" --new boundary.white boundary.black charge48 win44
python3 -B tools/time_dupre_minotaur.py --godot "$GODOT" --baseline "$work/base" --engine "$work/m" --rules "$work/m-rules" --out "$work/m-play"

python3 -B tools/dupre_engine_snapshot.py --baseline "$work/base" --revision reserve --out "$work/r-source"
export DUPRE_ENGINE_SOURCE="$work/r-source"
python3 -B tools/build_dupre_engine.py --out "$work/r" --drivers checks --godot "$GODOT"
python3 -B tools/build_dupre_engine.py --out "$work/r-debug" --drivers checks --sanitize
python3 -B tools/check_dupre_reserve.py --godot "$GODOT" --rules "$work/m-rules" --before "$work/m" --source "$work/m-source" --engine "$work/r" --sanitized "$work/r-debug" --out "$work/risks"
python3 -B tools/review_dupre_reserve.py --godot "$GODOT" --rules "$work/m-rules" --before "$work/m" --source "$work/m-source" --engine "$work/r" --out "$work/risks-review"
python3 -B tools/time_dupre_reserve.py --godot "$GODOT" --out "$work/original" --engine "$work/r" --risks "$work/risks"
python3 -B tools/check_dupre_emergency.py --godot "$GODOT" --out "$work/controller" --engine "$work/r" --risks "$work/risks"
python3 -B tools/review_dupre_emergency.py --godot "$GODOT" --rules "$work/m-rules" --engine "$work/r" --out "$work/retreat"
unset DUPRE_ENGINE_SOURCE
```
