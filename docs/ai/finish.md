# Dupré • When the search can stop

[Roadmap](../../AI_ROADMAP.md) · [Charge 48](minotaur.md) · [Session comparison](session-2026-12-22.md) · 23 December 2026

## 3d.3g.3c · Victory after an opponent reply

**Keep the short proof.** On the board after Black charged into its own knight, White found Qd6 at three plies. In earlier trials, Maximum spent the remaining clock trying to reach seven. Now a separate check makes the winning move, generates all 23 legal defenses, and verifies a winning command on every resulting board. This takes 47 extra resolutions on top of 6,236 to find the move. It saves almost the entire wait on this particular turn.

| [Matched play](../../tools/dupre_engine/finish/play.json) | Before, median | After, median | Before, median work | After, work |
|---|---:|---:|---:|---:|
| Maximum | 6,890 ms | 24 ms | 9,452,538 | 6,283 |
| Balanced | 622 ms | 20 ms | 845,788 | 6,283 |
| Quick | 236 ms | 27 ms | 303,318 | 6,283 |

Three rotated runs of each staged seven-second player on the development Intel Mac. The clock runs through actual board commitment. Both builds played Qd6 in all nine trials. The post-change depth is three, compared with six, six and five previously. The earlier exit certifies the result. At this speed, frame scheduling affects the ordering of medians.

**Scope.** All 126 decisions were on time without an emergency. The two Wraith examples also benefited. Four other positions kept identical moves, depths and work across the three profiles. In those controls the time differences went both ways. In particular Black still spends time on Charge 48 itself. No general speedup or strength credit from this comparison.

## What has to be true

- Finish a complete iteration at three or more plies and hold an exact first move with a three-action victory score. Skip this shortcut in the exhaustive root diagnostic. Never stop early on a predicted loss.
- [Replay](../../tools/dupre_engine/src/search.cpp) the first action from the submitted public board. Reject any unrecognized change in random streams. Require the opponent to get a move. Preserve the older proof for a single player taking consecutive turns.
- Generate every legal reply again, including repeated routes from grants. Requiring a reply prevents treating an empty list as proof. Establish one fully resolved win against each. For the published line, the exact reply and finish must work. The quick threat estimate can guide the check. Only the resolver can establish victory.
- A player can walk onto a Wraith and lose [on the defense itself](../../tools/dupre_engine/finish/terminal.json). Record the completed win with no further move. The published three-action variation must still reach the third action. Reject a draw, a defender victory, a missing response or a pending choice on any required path. A grant or promotion can change a forecast. A policy answer cannot settle this proof.
- Charge all attempts to the same budget. If interrupted, preserve the last completed iteration without a proof label. Cancellation discards the whole choice. The command-line driver returns the individual defenses and finishes. The playing worker reports their count and the amount of work.

## Checks

The [independent judge](../../tools/dupre_engine/finish/judge.gd) generated all defenses and all winning answers using Godot. The [verification suite](../../tools/dupre_engine/finish/checks.json) tested 11 positive positions with 111 replies and six false lines across both colors. In the knight trap, ten of eleven replies to the apparent setup lose immediately. One knight capture spoils that three-action win. The remaining false lines include pending grants and promotions. This deliberately says nothing about victory beyond that horizon.

The sanitized diagnostic forced 495 clock cutoffs, 506 cancellations and every one of 231 work limits during the proof. It tested damaged lines, wrong bounds, refutations, incomplete depth and exhaustive comparisons. Optimized and sanitizer builds agreed on 19 cases. On the earlier panel all 51 longer requests per profile were unchanged and 191 of 193 shorter requests were identical. Both Wraith cases had the same score, move and variation, with work down from 160 to 70. Every legal early answer was independently checked.

This is a regression test for a discovered tactic. The broader M4 planning exam and the 10× useful performance target remain separate.

## Reproduce

Use the [Minotaur setup](minotaur.md#reproduce) through the reserve build. Godot 4.5.2 and the recorded compiler are needed for historical binary comparisons.

```sh
python3 -B tools/dupre_engine_snapshot.py --baseline "$work/base" --revision finish --out "$work/f-source"
export DUPRE_ENGINE_SOURCE="$work/f-source"
python3 -B tools/build_dupre_engine.py --out "$work/f" --drivers checks replay generator --godot "$GODOT"
python3 -B tools/build_dupre_engine.py --out "$work/f-debug" --drivers replay checks --sanitize
python3 -B tools/check_dupre_finish.py --godot "$GODOT" --baseline "$work/base" --before "$work/r" --source "$work/r-source" --engine "$work/f" --guard "$work/f-debug" --out "$work/full"
python3 -B tools/time_dupre_finish.py --godot "$GODOT" --baseline "$work/base" --before "$work/r" --source "$work/r-source" --engine "$work/f" --out "$work/clock"
python3 -B tools/test_dupre_finish.py
unset DUPRE_ENGINE_SOURCE
```
