# What should Dupré check at the edge of the search?

[Current work](current.md) · [Prior timeout experiment](ordering.md) · [King danger results](../../tools/dupre_horizon_results.json) · [Exchange results](../../tools/dupre_exchange_results.json)

**Keep king danger in contention for a wider offline test.** Keep live Dupré unchanged. Reconsider the exchange rule when a missing recapture can be shown to change the move in an independent game.

## Reassessment under M4 v2

The original test treated saving Wraith's queen as a success. [That trade remains unresolved](../../tools/DUPRE_QUEEN_TRADE.md). The requirement came from our protocol. The recording had no issue note. Under the [current evidence policy](../../AI_ROADMAP.md#which-evidence-counts), both moves must survive the immediate replies. Neither earns a point for the queen decision.

| Same three seven-second trials | Plain | King danger |
|---|---:|---:|
| Scored tasks passed in each trial | 8/9 | 9/9 |
| Immediate safety checks passed in each trial, including Wraith | 10/10 | 10/10 |
| Cannon defense found | 0/3 | 3/3 |

The [reassessment test](../../tools/test_dupre_horizon.py) uses the archived decisions and independent reply checks. We changed the scoring after seeing the results. All three trials repeated the same boards. Freeze new, independent cases before claiming a playing improvement. The timing, original target counts and ratios below preserve the historical experiment.

## Why these tests

One quiet queen move is enough to refute the apparently profitable bishop capture on Cannon 158. On Wraith 42 a bishop can keep taking HP off the enemy king while allowing the queen to be taken. The public challenger saved the queen three times in the previous deadline experiment, yet an earlier [selective search](../../tools/DUPRE_TERMINAL_LEAF.md) preferred the bishop. Were different move ordering, timeout decisions or extra tactical search responsible?

Compare two pairs separately. In both, give each engine all legal primary actions, tactical ordering, the cheap evaluator, distance to a terminal result, and the [same timeout rule](../../tools/dupre_pair_probe.gd). Stop after three primary decisions or at the first limit. Each forecast records actual actors, full routes, prompt choices and resolved outcome. A fourth action in the forecast can be a tactical continuation. It never counts as four completed plies.

1. **Plain versus king danger.** After exactly three decisions, check whether the actual next actor can finish the game with a plausible direct hit. Screen with the existing damage and geometry checks, regenerate legal actions and score a win only after the core settles it. A hit that leaves the king alive gets no bonus. A miss leaves the ordinary evaluation in place. The [screen](../../tools/dupre_terminal_leaf.gd) can miss a combined kill, delayed effect or unusual target.
2. **King danger versus short exchanges.** Keep that check. After a capture that actually replaced a piece on its square, allow the next actor to stop at the static estimate or recapture on that square. Allow one further countercapture. Rebuild legal actions in the resulting position each time. Recheck immediate wins after each capture. Let the settled actor maximize or minimize. Stopping is an evaluation option, never a real pass. Restrict this [experiment](../../tools/dupre_exchange_probe.gd) to ordinary captures that remove the victim, excluding royal targets. The estimate can be optimistic when the actor must move or answer a threat elsewhere.

Every attempted continuation uses the same transition budget. Expiry or a failed resolution interrupts the comparison. A partial switch needs two exact individual values at the same depth and a strict improvement. A fully searched iteration remains available. The search never opens another window to resolve a tie. The [independent grader](../../tools/grade_dupre_horizon.py) pays for fresh open-window checks separately, after locking the decisions.

## What happened on the board

**Cannon 158.** The plain three-ply search plays Bxe4 at −140. Checking immediate king danger reveals Bxe4 Qb8 Bf5 Qxe8, a loss in four under the search policy. Ba6 becomes best at −190 and survives every setup in the separate two-opposing-turn probe. The ordinary line expected a different reply. The extended search expects the queen to take the bishop on a6, with a further choice on b7. A separate fresh decision after Ba6 Qb8 finds Bc8. The longer forecast shows why this delays defeat. Qxc8, Kd7 and Qxd7 finish the line. This is a useful defense. It earns no new M4 plan.

**Wraith 42.** The plain line Qxg4 Bxe4 followed by hitting the king on e1 scores −170. That forecast leaves the Wraith king exposed to the bishop on e4. With king danger enabled, recapturing on e4 with the queen instead scores −180. Hitting the king with the bishop on the first move, losing the queen on e6 and hitting the king again also scores −180. The bishop comes first. The search only had an upper bound for the queen move. Replaying both roots separately with completely open windows proves the tie. More time at this same horizon cannot settle it.

Track queen retention separately. The sacrifice takes two king HP and threatens a combined kill. White has ways out. This single position cannot justify changing the relative price of material and king damage.

**Minotaur.** The charge to b8 passes the immediate survival test. The king-danger search also shows a later losing line through f7–d6, g7–d4 and d6–b8. Distinguish surviving the immediate reply from saving the game.

## How much did it cost?

The first table uses the uncapped transition totals through all three iterations. Extra resolutions are included in the totals. The timed columns count actual decisions meeting the test in the separate seven-second trials. Each pair has its own king-danger control. The second control reproduced every fixed-work result and completed value from the first.

| Board | Plain | King danger | With exchanges | Extra exchange attempts | First pair, plain → king | Second pair, king → exchange |
|---|---:|---:|---:|---:|---|---|
| Cannon 158 | 783 | 2,832 | 3,272 | 167 | 0 → 3 | 3 → 3 |
| After Ba6 Qb8 | 737 | 908 | 917 | 9 | 3 → 3 | 3 → 3 |
| Wraith 42 | 3,989 | 4,544 | 4,555 | 11 | 3 → 0 | 0 → 0 |
| Queen 20 | 1,337 | 1,337 | 1,327 | 3 | 3 → 3 | 3 → 3 |
| Poisoned rook | 301 | 303 | 341 | 5 | 3 → 3 | 3 → 3 |
| Fork 14 | 2,981 | 2,981 | 3,206 | 166 | 3 → 3 | 3 → 3 |
| Charge 48 | 586 | 671 | 671 | 57 | 3 → 3 | 3 → 3 |
| Win 44 | 1,332 | 1,332 | 1,332 | 0 | 3 → 3 | 3 → 3 |
| Original pawn race | 100 | 109 | 109 | 0 | 3 → 3 | 3 → 3 |
| Quarterly 100 | 299 | 364 | 364 | 0 | 3 → 3 | 3 → 3 |

- **First pair.** Three plies completed in 30/30 plain decisions and 29/30 with king danger. Median Cannon think time rose from 0.79 to 3.74 seconds. The 680 direct confirmations on Cannon also changed the tree and cutoffs, so they explain only part of the additional work. Ba6 required 2,832 transitions compared with [19,441 for full depth four](ordering.md) in the earlier tactical-order experiment. The two searches have different leaf rules. This comparison concerns the cost of finding one move.
- **Second pair.** Both completed 26/30 third iterations. In the ten uncapped positions the engine generated 788 further legal lists and attempted 418 exchange actions including 30 countercaptures. Work rose from 15,381 to 16,094 transitions. Fork 14 changed the forecast from c7–h2 to c7–a5 after d8–c7 and c4–b5. No completed first move changed. The Wraith line ends in a king hit that leaves the bishop in place. No contested landing square changes hands on that hit.
- **Deadline.** All timed choices used completed iterations. In the first pair only the plain Wraith runs at 840 transitions used the partial handoff. The worst measured CPU overrun was 3.53 ms in the first pair and 51.72 ms in the second. A cooperative check cannot interrupt a single slow core action. No late iteration earned credit.
- **Time to the same answer.** Use the first completed iteration from which the final passing move remained selected, including its route and choices. Take the median per board then the geometric mean of control time divided by candidate time for shared timed solves. The ratios were 1.01× on 8/10 boards and 0.89× on 9/10 respectively. Each arm solved 9/10 positions in every timed batch. No general speedup or playing strength estimate follows.

The [native tests](../../tools/test_dupre_horizon.gd) compared every root value and the entire optimal set with unpruned references on two small Classic boards under all three leaf rules. Normal windows chose a member of the optimal set. All 73 checks passed across 4,668 reference transitions. Separate positions demonstrated an X-ray retake, declining a poisoned pawn, a retained actor and interruption during the exchange. The [original checks](../../tools/test_dupre_terminal_leaf.gd) passed 1,120 checks including nonlethal damage, hit abilities and cutoff handling. These tests cover specific mechanics. The real positions still depend on a fixed prompt policy.

## Protocol

Godot 4.5.2 headless on the Intel Mac, game revision `88458b9`. The two scorecards pin code and fixture digests. Use ten packed development positions, including the derived Qb8 challenge and a constructed poisoned rook capture. These positions overlap earlier development work. No fresh player games entered the experiment.

For each pair, run two deterministic 840-transition batches, three serial seven-second batches with rotating board order and alternating arm order, then one run without either limit to the declared horizon. Count every earlier iteration. Disable the book. Start with the production public snapshot and execute the choice through the CPU. Reconstruct the completed forecasts and every individually exact root line through the core. Time CPU thinking including setup and packaging. Exclude animation, replay and independent verification. Record wall time, generation and evaluation times, and the number of attempted transitions. Synchronous headless calls provide no rendered frame pacing or mobile estimates.

Grade every distinct played move through immediate replies and nested choices. Require both tactical saves, the Minotaur charge, both immediate wins and Quarterly survival through the pending impact. Record Wraith's queen outcome separately from safety. Check Cannon against all setups. After Qb8 require survival against all immediate replies. Report agreement with Ba6 and Bc8 separately. Reject taking d5 in the poisoned rook fixture. Retain the ordinary handoff for comparison when a partial selection changes the played move. No target or expected action is sent to the search.

## Reproduce from the project root

Use a fresh directory. The first pair uses the original king-danger check. The second repeats that arm independently. Run serially. Both graders require committed outputs for every batch.

```sh
out="$(mktemp -d)"
python3 -B tools/run_dupre_horizon.py --godot "$GODOT" --out "$out/royal"
python3 -B tools/run_dupre_exchange_pilot.py --godot "$GODOT" --out "$out/exchange"
python3 -B tools/grade_dupre_horizon.py --godot "$GODOT" --out "$out/royal" --report "$out/royal_grade"
python3 -B tools/grade_dupre_horizon.py --godot "$GODOT" --out "$out/exchange" --report "$out/exchange_grade"
"$GODOT" --headless --path . --log-file "$out/leaf.log" --script res://tools/test_dupre_terminal_leaf.gd
"$GODOT" --headless --path . --log-file "$out/horizon.log" --script res://tools/test_dupre_horizon.gd
python3 -B tools/test_dupre_horizon.py
```
