# Dupré • When to look past the last move

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Checks](../../tools/dupre_native/exchange/checks.json) · [Exact ties](../../tools/dupre_native/exchange/ties.json) · [Timed decisions](../../tools/dupre_native/exchange/timing.json) · 21 December 2026

**Keep the five-ply [coverage player](native-coverage.md) with the final win check as the offline control.** Extra recaptures removed two bad queen forecasts but made the first move worse on many opening positions. Searching every reply when the king is in danger or a projectile is about to land found two real defenses a ply earlier. Keep this narrower idea for another trial. No candidate passed the adoption test. Live Dupré, game rules and the seven-second setting are unchanged.

## Which moves actually improved?

The [previous four decisions](../../tools/dupre_native/coverage/frontier.json) reproduced exactly. In Gambit, Black predicted Qxc3 at three plies and Qxd4 at five. Either queen could be taken immediately. Given a fresh turn, Black preferred a different move by 70 and 80 evaluation points. On Italian, Dupré still played both forecast captures.

We compared six searches using the same evaluation, public position, ordering and explicit win check. The [initial plan](../../tools/dupre_native/exchange/design.json) specified the first four rows. The [trade-down](../../tools/dupre_native/exchange/followup.json) and [danger](../../tools/dupre_native/exchange/danger.json) trials followed inspection of those results. These are development examples. Future adoption needs new positions.

After every legal first move of Italian and Gambit, the earlier player searched **every reply with a fresh, full window** to five plies. We graded each player's three- and four-ply choices against those 2,585 exact move scores on 63 positions. A tie for first earns full credit. Gap is the mean difference from the leader, in evaluation points, with ten points per pawn. Lower is better. The deeper comparison shares the evaluator and can miss tactics too. It estimates judgment on two related opening trees. It cannot establish best play.

| Policy after the horizon | Best at 3 | Mean gap | Best at 4 | Mean gap | Work through 5 on the original 22 boards |
|---|---:|---:|---:|---:|---:|
| 0 · Final win check | 52/63 | 3.02 | 50/63 | 3.17 | 1,570,015 |
| 1 · One recapture | 32/63 | 8.73 | 46/63 | 4.44 | 1,920,271 |
| 2 · Up to two recaptures | 47/63 | 4.29 | 33/63 | 6.98 | 2,047,635 |
| 3 · Up to two captures on any square, including after quiet moves | 50/63 | 3.33 | 38/63 | 5.56 | 8,009,844 |
| 4 · Up to two recaptures after a more valuable piece takes a cheaper one | 46/63 | 6.19 | 48/63 | 3.49 | 1,964,699 |
| 5 · Up to two replies to king danger or an imminent landing | 46/63 | 4.60 | 50/63 | 3.33 | 2,588,714 |

The original 22 boards are the union of the 14 supported packed positions and 12 depth controls, with four overlaps. Work is the cumulative number of resolved commands, including prompts, probes and earlier iterations. The [checks](../../tools/dupre_native/exchange/checks.json) break out improvements, regressions, worst gaps and each opening. **Every change increased the total gap at both depths.** None reached the requirement of a better independent decision with intact tactics, smaller gaps at both depths and no additional deadline misses.

## Why the rook wandered

At five plies the control's b5 in Gambit tied for first when every first move received five fresh opposing plies. The bad queen capture came later. All four capture variants chose Rb8 and predicted returning the rook to a8. The longer comparison placed Rb8 two pawns below the best first move. The danger variant chose Ng4, also among the longer search's leaders. This alone cannot validate its continuation.

The [tie audit](../../tools/probe_dupre_native_exchange.py) reopened the search window for every move. The four capture variants gave **23, 23, 24 and 25 moves** the same top score. Rb8 was the first in order. The control had four leaders. On Italian the control preferred Ng5 in a two-way tie. Bg5 did better against the longer defense. The current evaluator counts material, king HP and attacks on kings. It gives no direct credit for developing an idle piece or improving its position.

| Control depth on the 63 child positions | Multiple leaders | Misses | Misses an ideal tie-break could fully repair | Good choices with a worse tied alternative |
|---|---:|---:|---:|---:|
| 3 | 46 | 11 | 4 | 16 |
| 4 | 38 | 13 | 7 | 8 |

These are hindsight limits. A practical tie-breaker cannot see the deeper scores. Test a small placement feature or a deeper comparison of promising moves on new boards. Preserve correct tied choices as negative controls. A score returned as an upper bound is never enough evidence to displace the incumbent.

## Two defenses verified by the game rules

A fixed-seed screen used 96 five-piece boards with moved Classic kings, different HP and no special abilities. All six policies kept the 19 immediate wins. Of the other 77 boards, two changed result class between policies when judged against the longer search. We checked all 36 first moves on those two boards with a [Godot survival proof](../../tools/dupre_native/exchange/survival.gd). It uses legal actions, actual damage, the real next actor and terminal outcomes. It uses no evaluation scores. Surviving through six primary actions leaves later play open.

| Board | Control at 4, loses by 6 | All moves that can survive 6 | Danger at 4 | Work at 4 with danger vs control at 5 |
|---|---|---|---|---:|
| sparse30 · White Kg8 Rc1 against Ke5 Bg4 Rh3 | Kf8 | Rc6 | Rc6 | 12,685 vs 45,269 |
| sparse59 · Black Kh8 Ra2 against Ke5 Rd3 Nc8 | Ra5 | Ra6, Rf2 | Ra6 | 11,612 vs 83,577 |

The defender has one HP and the attacking king has two. Policies 3 and 5 found both defenses at four plies. The control also found both at five. Those two saves cost about 3.6× and 7.2× less work with the shorter danger search. We chose these positions for timing **after** seeing the differences. They do not estimate overall speedup. At four plies on the 77 boards, danger improved four choices and worsened four by the longer comparison. It tied the control at 58 best choices. Material gaps and forced losses have very different scales, so averaging their scores together would mislead.

Danger also found both [two-HP king advances and the White blast escape](native-depth.md) at three plies. This brought the original 22 first-move objectives from 19 to 22. Several objectives only test immediate safety and accept every legal opening move.

## Time, interrupted work and planning

The [clock driver](../../tools/time_dupre_native_exchange.py) rotated policies 0, 4 and 5 across 24 boards at three, four and five plies. Each combination used two runs capped at 840 resolutions, three at seven seconds without the work cap and one uncapped. There were 1,296 starting decisions in one headless batch on Intel macOS 12.6.5, Godot 4.5.2, Apple Clang 14. The book was off. The timer covers CPU setup to a playable thought, with execution and grading separate. All 648 clock trials finished on time. Per policy and depth, 69 completed the requested depth and three verified the same immediate win earlier.

| Policy | Distinct boards meeting objective at 3 / 4 / 5 on clock | At 840 commands | Slowest clock decision | Five-ply work on 24 |
|---|---|---|---:|---:|
| Control | 19 / 22 / 24 | 18 / 19 / 19 | 1.021 s | 1,698,861 |
| Trade-down | 19 / 22 / 24 | 18 / 19 / 19 | 1.287 s | 2,074,052 |
| Danger | 22 / 24 / 24 | 19 / 19 / 19 | 1.578 s | 2,780,479 |

At the 840 cap each policy completed five plies on only three boards. The time results include many small boards. Only 14/27 packed inputs and 3/8 development middlegames are supported. Synchronous desktop timings leave rendered pacing, device cost, 10× useful performance and human strength open.

**M4 remains open.** After saving the batch we played the Qb8 and f2 challenges. Each policy and depth got a fresh decision per challenge. All 18 found Bc8 or the queen promotion. Only trade-down at four plies forecast Qb8 and Bc8 in advance, in all three trials. The response was already available at three. Even with the right defense, Cannon 158 is lost within six. No player forecast a friendly mortar attack on Cannon 34. Quarterly 100, Wraith 42 and win44 still lack support.

## Search and rule checks

- The [search patch](../../tools/dupre_native/exchange/engine.patch) preserves the first two iterations. Starting at three, the same-square variants require an actual opposing casualty, a surviving capturer on the square and a change of actor. A nonlethal hit or a retained turn cannot manufacture a recapture. The broader variant also considers other targets, hits and Spike Burst. A possible lethal attack or a shell due at the next turn change triggers all legal replies at an active extension. The danger-only arm tests that trigger after quiet moves too.
- To decline a contested exchange at the current score, the player must resolve a legal quiet alternative that keeps the static score, changes actor and leaves no immediate direct king threat. Without one it considers all legal replies. This is a bounded heuristic. An apparently quiet move may still lose later. At most two extra primary actions and a final verified win can appear beyond the stated depth. All are charged. None raises depth credit.
- Deeper branches exposed a missing rule on entry to a turn. A mortar may kill several pieces and interrupt completion for Raise Dead. The [impact patch](../../tools/dupre_native/exchange/impact.patch) saves the acting side, switch and ordered casualties and recomputes legal squares after each choice. The live model emits two finish notifications when interrupted completion resumes, with one turn switch. The experiment matches that behavior. Eight positions with one or two casualties matched Godot on 12 primary commands, 570 choices, 4,144 events and 66 rejected answers. Mixed callers during a landing, reactions during a forced pass and overlapping promotion and reaction prompts remain unsupported. An unknown visited branch invalidates the result.
- The [exhaustive Godot comparison](../../tools/dupre_native/exchange/oracle.gd) matched all 144 root scores across two exchange boards and six policies, including the profitable rook sacrifice for a queen and the poisoned pawn. Release and sanitizer builds agreed on 144 search requests. The [CPU adapter](../../tools/dupre_native/exchange/player.gd) matched 216 uncapped decisions and 24 retained follow-ups. Ten interruptions just short of an iteration boundary preserved the completed work. Partial comparisons require two exact results at equal depth and receive no iteration score. The original GDScript horizon tests also passed.

## Reproduce

Use the [coverage prerequisites](native-coverage.md#reproduce) from the project root. Use fresh temporary output folders. Run timings alone. The verifier rebuilds the temporary extension, repeats the proofs and compares its deterministic results to the checked-in report. The timings will vary.

```sh
work="$(mktemp -d)"
python3 -B tools/run_dupre_native_coverage.py --godot "$GODOT" --out "$work/coverage"
python3 -B tools/probe_dupre_native_frontier.py --godot "$GODOT" --verified "$work/coverage" --out "$work/frontier"
python3 -B tools/run_dupre_native_exchange.py --godot "$GODOT" --coverage "$work/coverage" --out "$work/verified"
python3 -B tools/time_dupre_native_exchange.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/verified" --out "$work/clock"
python3 -B tools/probe_dupre_native_exchange.py --coverage "$work/coverage" --verified "$work/verified" --out "$work/ties"
python3 -B tools/test_dupre_native_exchange.py
"$GODOT" --headless --path . --script res://tools/test_dupre_horizon.gd
```
