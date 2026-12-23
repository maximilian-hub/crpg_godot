# Dupré • Recognizing a scheduled Wraith win

[Roadmap](../../AI_ROADMAP.md) · [Full decisions](wraith-play.md) · [Previous misses](wraith-pursuit.md) · [Evidence](../../tools/dupre_native/wraith/frontier/checks.json) · [Fast checks](../../tools/test_dupre_wraith_frontier.py) · 22 December 2026

**Use the new filter and ordering in the next offline search experiment.** The filter recovered all 20 original Wraith wins and preserved the four direct wins. Wraith play is still disabled in the worker. The [signed preview](desktop-preview.md) and live defaults are unchanged.

## Why replacing a Wraith sometimes wins

In the original position the oldest Wraith is about to kill the opposing king. Replacing it discards the win. In a new test, two Wraiths need the same mark. The older one spends it reaching a rook. Replacing that shot leaves the mark available for the younger Wraith to finish the king. This is the **only** winning action of six. Reversing the two projectiles makes the other five actions win instead.

The White version of the `contact` test has a single winning move, **Rb7–g7**. Black's Wraith on g7 kills the rook on contact. That creates a Black mark on g7. White's Wraith steps from f6 onto the mark, spends it for an immediate second step and kills the one-HP Black king on h8. The mirrored Black position works the same way. Neither test gives the native player a preferred move.

## What the shortcut proves

At a search leaf Dupré can look one primary action further for an immediate victory. The [filter](../../tools/dupre_native/wraith/frontier/screen.patch) bounds possible damage from the move, the surviving pursuit and relevant mortars. It checks whether the target is reachable through connected marks and allows captures, contact or an earlier projectile to create a missing link. It accounts for later timers when forced passes could advance the clock. Some impossible wins deliberately pass this cheap test.

Only the [resolver](wraith-pursuit.md) can supply a win. It executes a legal action with the real activation order. A pending choice stays unresolved. Even when every promotion option would win, promotion alone supplies no terminal result. Full search can follow the answers later. This extra check never earns another completed ply.

The [test driver](../../tools/dupre_native/wraith/frontier/inspect.cpp) calls the engine's actual frontier code with both score signs. It checks the reported action, terminal distance, static value when there is no win and number of resolutions. On starting positions it also tests alpha-beta cutoffs and interruption by cancellation, clock and work before the decisive resolution. It calls the ordering and fallback functions separately. No Wraith move is submitted to a game.

## Results

| Comparison | Starting positions | Follow-up positions |
|---|---:|---:|
| Public boards | 118 | 5,692 |
| Legal actions resolved by Godot | 1,490 | 100,163 |
| Pending choices excluded from wins | 174 | 2,604 |
| Winning moves covered by the previous filter | 4/106 | 10/112 |
| Winning moves covered by the new filter | 106/106 | 112/112 |
| Boards where an actual winning move was found | 34/34 | 28/28 |
| Candidate actions if all are checked | 132 | 148 |
| Resolutions until the first win or exhaustion | 57 | 64 |
| Same stopping rule without filtering, in legal order | 1,334 | 99,799 |

The 118 positions include all 78 from the previous experiment and [40 new paired controls](../../tools/dupre_wraith_frontier.py). The follow-up panel takes every settled, playable Wraith successor after all answers, deduplicated by public position. The [Godot comparison](../../tools/dupre_native/wraith/frontier/oracle.gd) independently imports those boards and resolves every legal primary. It checks the ordered legal list, pending choices and immediately winning actions against the native result. The harness enumerates all winning moves for coverage even though the real shortcut stops at the first witness.

The work comparison counts calls to the resolver. It excludes geometry, generating legal lists and ranking. Elapsed search time still needs a separate measurement. These positions share ancestry and contain intentionally difficult examples. They give no player win rate or rating.

## Move ordering and emergency selection

| Version | Starting boards with a win ranked first | First winning move, summed ranks on those 34 boards | Winning fallback when no score is available |
|---|---:|---:|---:|
| Previous | 20/34 | 73 | 20/34 |
| Filter alone | 20/34 | 73 | 20/34 |
| [Summon priority](../../tools/dupre_native/wraith/frontier/order.patch) | 29/34 | 64 | 29/34 |
| [Contact and impact priority](../../tools/dupre_native/wraith/frontier/hints.patch) | 34/34 | 34 | 34/34 |

The first ordering change treats summoning as setup and defers replacing a due shot at the king. The second gives possible lethal impacts priority, accounts for the earlier projectile that could create a mark, and puts a one-HP king's lethal landing last. It distinguishes an attack that stays put and a capture that destroys the Wraith's source before contact. The ordering weights never enter static evaluation. An emergency move receives no score.

On the starting boards, three previous first choices lost immediately. These were a king move and two Slime Engulfs. The final ordering avoided all three. Across follow-up boards, all four versions already put a win first on all 28 boards with a win. That demonstrates why the filter and ordering need separate tests. The previous filter could omit those moves at a leaf even when full search would try them first.

The follow-up positions also exposed a regression in the simpler adjustment. Of the 66 actions that lost immediately, the previous order put one first on 10 boards and the simple adjustment did so on 11. The final version put none first. The fallback chose a losing move on 10, 10 and zero boards respectively. The full order changed on 35 starting and 783 follow-up boards. These checks concern terminal outcomes of the current command only. They say nothing about the quality of the opponent's next reply.

## Boundaries and reproduction

The [comparison runner](../../tools/run_dupre_wraith_frontier.py) reconstructs the [pinned resolver](wraith-pursuit.md), the filter alone and both ordering experiments. The diagnostic compiles separately from the worker. The final optimized and sanitized diagnostics agreed. Full replay matched all 7,102 transitions, including choices, on the starting boards. The earlier six kings retained their fixed-work results. A separate control still invalidated the entire decision when a descendant was unsupported.

All 544 direct Wraith requests and 136 background tickets were refused as intended. Both overlapping mortar controls kept their previous scores of 0 and −10. The diagnostic uses separate names for the new controls because the earlier worker suite already had a board called `first` for each color.

Use the same Intel Mac, Godot 4.5.2, Apple Clang and cJSON as the preceding experiment. Run from the project root. The runner needs no recordings or installed preview.

```sh
python3 -B tools/test_dupre_wraith_frontier.py
GODOT="$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot"
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_frontier.py --godot "$GODOT" --out "$work/frontier"
```

For the next trial use the [staging function](../../tools/dupre_wraith_frontier.py) and verify the resulting source fingerprint against the archive. Keep this comparison intact when enabling search in the next build.
