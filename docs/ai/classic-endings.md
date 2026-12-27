# Dupré • Solved Classic endings

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Search beyond seven](extended-depth.md) · [Session results](session-2026-12-22.md)

## 3d.3k.1 · A standard for long-range play

A king and a rook against a king can take 34 primary actions to force the finish. How can we tell if a player with a seven-second clock throws away a win, chooses a longer win, or faces a defense that holds forever? In a small enough family of positions, we can answer those questions exactly without relying on either the player's opinion or Dupré's evaluation.

The [study](../../tools/dupre_engine/endings/plan.json) covers one ordinary 1-HP Classic king on each side with at most one additional ordinary piece. Both players can move into attacks. Winning requires actual victory under this game's rules. Positions with neighboring kings matter. Pawn movement depends on move history, and all promotion choices are separate options within one primary. Castling rights survive even if the opposing king currently blocks the lane.

The [solver](../../tools/dupre_engine/endings/solve.cpp) uses the native game's move generation and resolution. It begins with every position that allows victory in one action, follows legal moves backward and counts distance to victory. An attacker needs one winning option. A defender must lose after **every** option before a forced loss can be recorded. Pick the shortest win and longest resistance. A **hold** means either side can avoid defeat indefinitely from this position with correct play. Repeated play still has no automatic result in the game.

### Results

The [solved table](../../tools/dupre_engine/endings/solution.json) covers 2,445,656 positions. Of those, 1,466,804 have a forced result. The counts below use the perspective of the side to act. Each row includes both players to move and positions that may rarely occur. The extra piece plays as White in storage. Reversing ranks and colors covers a Black extra piece.

| Extra piece and rights | Winning | Can hold | Losing | Longest forced finish in plies |
|---|---:|---:|---:|---:|
| None | 840 | 7,224 | 0 | 1 |
| Queen | 276,024 | 22,176 | 201,768 | 18 |
| Rook without castling | 276,024 | 22,176 | 201,768 | 34 |
| Rook with castling | 134 | 6 | 108 | 30 |
| Bishop | 90,100 | 407,872 | 1,996 | 19 |
| Knight | 73,372 | 426,084 | 512 | 29 |
| Pawn that has moved | 183,288 | 77,520 | 114,168 | 56 |
| Pawn with initial double move | 29,532 | 15,794 | 17,170 | 56 |

The forward verifier rebuilt 28,117,983 edges for each color orientation using the checked command path. It verified each state's distance against its children. For each hold it required an option that maintains the hold and no way to win outright. The graph and forward checks share native rules. The [separate Godot rules check](../../tools/dupre_engine/endings/rules.json) took 296 positions, including the earlier rook problem, all families, both actors, both orientations, unusual rights and long wins. Optimized and instrumented replay agreed on all 2,640 legal primaries, 24 promotion options after six moves, 13,294 events and 22,106 listed replies. Of 296 cases, 142 had just one optimal action at the best distance. These positions are a deliberately mixed test, with no claim about the frequency of such endings in the campaign.

## 3d.3k.2 · An offline player

The [trial](../../tools/dupre_engine/endings/trial.json) checks the exact answer only on the actual root. It uses a [compact index](../../tools/dupre_engine/endings/lookup.hpp) and a generated read-only table. Use diagonal and rotational symmetries for the four ordinary major and minor pieces. With a pawn, preserve the ranks. With castling, keep both sides distinct because the king starts on file e. The [builder](../../tools/build_dupre_ending_trial.py) reproduced all 2,580,480 slots, including invalid entries. The table occupies 565,504 bytes. The experimental desktop worker grew from 360,488 to 917,808 bytes.

[The player](../../tools/dupre_engine/endings/root.inc) evaluates every legal move and every promotion through the checked resolver. It verifies agreement with the stored parent result. It never orders the game to stop. The real controller must still submit the move and respond to the prompt. A solved decision is identified separately, with zero ordinary search depth. The caller may expect a different result after an opponent makes a mistake.

The [comparison](../../tools/dupre_engine/endings/player.json) matched all 2,658 legal option scores against the rules sample in 2,664 commands and preserved the 587 previous controls. The [interruption test](../../tools/dupre_engine/endings/stops.json) tripped 184 deadlines and 184 cancellations across both colors at every clock read during lookup. No interrupted attempt delivered a solved result. No support for extra HP, altered attack power, active effects, other king types, additional pieces, pending prompts or hidden state that changes play.

A first controller check reproduced a 56-action victory from White Kh6 and a moved a2 pawn against Black Kg8, Black to move. Both Kf8 and Kf7 offered maximal resistance. After Kf8 the pawn promoted to a queen on action 42. White's king went from d7 to e8 to finish on action 56. A Black knight ending also finished at the predicted 29. Keep the larger test separate.

### 3d.3k.2b · What larger ceilings can recover

[Ordinary search](../../tools/dupre_engine/endings/comparison.json) on 148 distinct study inputs, six million transitions per decision. Grading uses all legal first actions in the exact solution. A player can still win after choosing a slower route. Exact distance matters separately. A lost position keeps the same outcome on every legal move, even a move that fails to delay defeat.

| Position | Seven plies, kept / optimal | Up to twenty, kept / optimal |
|---|---:|---:|
| 63 wins | 59 / 48 | 62 / 51 |
| 50 holds | 49 / 49 | 49 / 49 |
| 35 unavoidable losses | 35 / 19 | 35 / 22 |
| All 148 | 143 / 116 | 146 / 122 |

Nine actions changed. Three recovered wins, six improved exact distance and none regressed on either measure. The sets overlap. Two regained pawn wins share the same geometry with different initial pawn rights. In those positions h7–g6 leads to a forced win in 55. The third remained winning in 49 rather than the shortest 37. Both engines still let one bishop win slip away and turned a defensible bishop ending into a loss, even at eleven and twelve plies respectively.

The higher ceiling used 549,953,160 transitions versus 4,373,518. It reached twenty on 32 studies and hit the work ceiling on 79. The remaining 37 stopped early with a verified result. This is a particularly good case for exact knowledge. Neither these sparse endings nor the unlimited wall time represent a campaign middlegame.

### 3d.3k.2c · Play to the finish

[The real controller](../../tools/dupre_engine/endings/games.json) made 1,584 decisions by lookup. These covered 592 isolated decisions, 24 paired timing checks and 968 moves in 28 finishes. At both paces it played fourteen starts, seven families and both orientations. It met the predicted result and distance in all 28, including eight promotions. The two paces agreed on every played sequence. Godot independently checked 6,419 replies. An immediate reply win was possible exactly when optimal resistance left two moves until defeat.

| Family | Queen | Rook | Bishop | Knight | Moved pawn | Initial pawn | Castling right |
|---|---:|---:|---:|---:|---:|---:|---:|
| Primary actions to finish on these starts | 18 | 34 | 19 | 29 | 56 | 56 | 30 |

| Timing set | Balanced median / p95, ms | Maximum median / p95, ms |
|---|---:|---:|
| Paired originals, 12 per pace | 13.38 / 20.54 | 15.32 / 23.65 |
| Same inputs with lookup | 4.82 / 7.22 | 5.19 / 9.33 |
| Isolated, 296 per pace | 3.01 / 6.79 | 3.25 / 6.72 |
| Finishes, 484 per pace | 6.62 / 10.88 | 6.82 / 11.07 |

No emergency moves or waits over seven seconds. In this trial the maximum commitment wait with lookup was 24.77 ms. The endgame result is ready for a combined trial restricted to the same eligible roots. Scores use a separate solved-result flag and never count towards ordinary ply depth. Keep this independent of decisions about four-piece exchanges.

## 3d.3k.3 · Recognize a trade before playing it

A solved three-piece ending is most useful when deciding whether to go there. In a [four-piece search](../../tools/dupre_engine/endings/entry.json) the player can stop at a covered position and back up its exact result and distance. Keep one real reply to a first action where available for immediate defeat checks. A completed seven-ply search can now have a two-action forecast and a remaining distance. Those extra moves earn no search depth or root verification.

### 3d.3k.3a · Check every short decision

Godot [exhausted](../../tools/dupre_engine/endings/entry-rules.json) 128 contacts with both colors, every pair of ordinary piece types, en passant, castling, promotions and adjacent kings. There were 2,110 options, 34,116 replies and 24 additional prompts. The 164 direct entries led to 80 wins, 76 holds and eight losses. Another 24 actions won immediately. The normal search and a test with a full score for each first action agreed on the best score. All 3,580 exact rows and all bounds passed.

The [interruption checks](../../tools/dupre_engine/endings/entry-limits.json) covered 2,590 clocks, 2,590 cancellations and 1,104 work cuts in four-piece searches. Another 1,459 bounded requests matched under sanitizers, including one switch during a partial comparison. The new code passed all 296 solved roots. Six of 587 earlier controls probed the solution. The two escape positions could now see defeat at distance 30 and the promotion could see victory at 25. Every choice and depth stayed the same.

### 3d.3k.3b · Did it help?

[Seven plies](../../tools/dupre_engine/endings/exchanges-checked.json) with no clock limit. Both versions took all 24 immediate wins and all 46 other available direct winning entries. The extension reduced transitions from 6,243,478 to 3,829,318, a 38.7% saving in this deliberately favorable sample. Godot replayed 918 distinct forecasts, 3,541 commands. Independent lookup confirmed 594 scored endpoints across all iterations. Fourteen moves changed. Eight passed up a hold to keep playing with four pieces. Two went the other way.

### 3d.3k.3c · Resolve the alternatives

Three trades shorten forced wins by two actions. Taking a queen with the king instead of the rook in either corner example changes a win in 31 to 29. Black's Qxe4 in the other case wins in 11 instead of 13. The remaining eleven pairs all hold with best play.

To check this, [solve the relevant positions](../../tools/dupre_engine/endings/trade-proof.json) twice. Give any four-piece promotion outside the graph to one side and then the other. If the answers agree the actual game must have that result. Across four families we checked 8,804,496 indexed states and 122,125,548 transitions before refinement. Some symmetric states repeat. The first calculation left two mirrored bishop cases open. We already knew the rook versus bishop answers. Giving the pawn the real option to promote to a rook closed both cases. Every previously established result survived [the second calculation](../../tools/dupre_engine/endings/trades-checked.json). The other promotion choices still have bounds. These are diagnostic graphs only.

### 3d.3k.4a · A more difficult test

[Select positions by their proven outcomes](../../tools/dupre_engine/endings/four.json), before consulting either search. Give Dupré a mix of winning and holdable positions, with at least one possible mistake and no immediate victory. Keep any indeterminate outcome visible. This is a test of decisions outside the initial contacts.

[All 768 candidate positions](../../tools/dupre_engine/endings/four-checked.json) were checked in Godot, including 8,850 options and 160 promotion choices. Excluded 246 immediate wins, 133 with no proven mistake and 203 beyond the predeclared quotas. Six additional bishop wins would have filled the last quota. The 186 decisions are a test of the effect of a trade on subsequent play, without assuming that the material leader can win.

| Seven plies | Proven outcome kept | Proven error | Uncertain | Work |
|---|---:|---:|---:|---:|
| Solved roots only | 172 | 7 | 7 | 6,178,265 |
| Look up trades during search | 168 | 11 | 7 | 5,066,716 |

Of 42 new choices, 36 kept the outcome, one left an uncertain result, one entered uncertainty and four lost holdable pawn endings. No confirmed recovery. **Withhold interior lookup from playable builds.** Keep the root-only solution separate.

### 3d.3k.4b · How much did the extra depth help?

[Every miss](../../tools/dupre_engine/endings/misses-checked.json) had at least one correct move tied for best in a full comparison of every first action at seven. In `pawn.0.145825`, White Ka3 with an e4 pawn faces Kd7 with an e7 pawn. Only Kb4 holds. Looking up the later exchanges gave zero to Ka4, Kb4, Kb3 and Kb2. The search chose Ka4. The original player had given it −10 and chose Kb4. The solved move was correct at the leaf. Treating an uncertain material balance as equal to that outcome lost the game at the earlier decision.

With a six-million work cap on the ordinary player, all eight pawn cases had the correct outcome after 18–20 plies. One needed twelve before it first found the right answer. All three rook versus bishop positions were still wrong at 9–11. These eleven searches used 60,999,216 transitions. They do not measure the cost or benefit of the same limit over the full test.

## 3d.3m.1 · Choosing among equals

A [separate exact score](../../tools/dupre_engine/endings/ties-checked.json) for every primary exposed 118 ties in the usual search and 94 with trade lookup. Of these, 19 and 17 respectively contained both a proven mistake and a proven correct move. Resolve the equal actions with Godot and try each simple preference. The table counts known recoveries and new known losses only.

| First move preference | Ordinary, recovered / spoiled | With trades, recovered / spoiled |
|---|---:|---:|
| Nearer the center | 5 / 1 | 9 / 0 |
| Nearer the pawns | 3 / 0 | 7 / 0 |
| Both | 4 / 1 | 8 / 0 |
| Nearer every non-king | 4 / 0 | 8 / 0 |

The best development result still moved from certainty to uncertainty three times, with one change the other way. Keep the 186 positions for development. The 17,215,684 transitions for all exact rows with trades are too expensive as a general answer. Test the same center preference by ordering, verify the complete values and require a separate unseen test before drawing a conclusion.

### 3d.3m.1b · Test at normal search cost

On the same development set, [ordinary alpha-beta with a new order](../../tools/dupre_engine/endings/center-checked.json) gave the central king preference priority only on the seventh iteration at the root. Every move remained available and the search still had to establish the same best value. It reproduced the choices from the exact root review using 5,879,132 transitions instead of 17,215,684. That is 16.0% more than the default order with exchange lookup and 4.8% less than the original search.

| Seven plies on the same 186 | Proven outcome kept | Proven error | Uncertain |
|---|---:|---:|---:|
| Solved roots only | 172 | 7 | 7 |
| Exchange lookup | 168 | 11 | 7 |
| Exchange lookup with center priority | 175 | 2 | 9 |

Five known errors recovered against ordinary search, nine against exchange lookup. No known regressions on this set. Four previously correct moves entered uncertainty compared with ordinary search and two uncertain answers became correct. The remaining two mistakes were rook versus bishop. Twenty of the 128 earlier contacts chose a different move. Every fixed request among the 587 controls stayed identical to the exchange player. Godot replayed 1,234 lines containing 3,839 commands. The trial matched an instrumented build on 1,450 short limits including 11 partial comparisons.

### 3d.3m.1c · Check other files

[Separate confirmation plan](../../tools/dupre_engine/endings/confirmation.json) · Keep the three builds fixed, solve the a-, b- and c-file study graphs, and exclude earlier rook studies under all eight board symmetries. Require proven alternatives on both sides of the outcome boundary. Report individual losses even if a larger number of recoveries hides them in the total. Any new confirmed loss keeps this trial offline.

[Candidate construction](../../tools/dupre_engine/endings/transfer-inputs.json) covered 2,112 starts, 23,314 options and 476 promotion choices. The predeclared rules excluded 696 immediate wins, 363 without an established mistake and 625 above quota. The [428 remaining decisions](../../tools/dupre_engine/endings/confirmation-checked.json) held the seven-ply limit constant.

| Player | Kept | Missed | Unknown | Transitions |
|---|---:|---:|---:|---:|
| Solve three pieces at the root only | 395 | 19 | 14 | 13,189,163 |
| Recognize a trade in the tree | 389 | 22 | 17 | 10,393,058 |
| Recognize a trade and prefer the center | 404 | 7 | 17 | 12,276,658 |

Taken alone, recognizing the trades cost 21.2% less work and caused six new pawn mistakes. Center priority with trade lookup cost 6.9% less than ordinary search. It recovered 13 known errors, made one new one, moved eight correct positions into uncertainty and brought five uncertain answers back to proven results. The three replays totaled 7,022 lines and 25,918 commands, including overlap across players. These counts are for positions with a proven choice between different outcomes.

| Family | Positions | Ordinary errors | Trade errors | With center priority |
|---|---:|---:|---:|---:|
| Bishop and pawn | 107 | 2 | 0 | 1 |
| Knight and pawn | 105 | 0 | 0 | 0 |
| Opposing pawns | 108 | 16 | 21 | 4 |
| Rook and bishop | 108 | 1 | 1 | 2 |

**Decision** · Keep this rule offline. The new error against ordinary search cost a forced win. White has Kd5 and Rh1 against Black Kb8 and Bb6. At seven plies Kc6 and Ke5 both appear worth +30. Kc6 keeps the win and attacks the bishop. Ke5 allows a hold. Another win lost compared with trade lookup alone required Ba5–b6, the sole winning action. The center player moved its king from c5 to d4. This was already a miss in ordinary search. Keep the 614 total studies as development data from now on. Test whether [a small preference learned from solved outcomes](lessons.md) can distinguish moves that a single rule treats alike.

## Reproduce the solution

Use the measured Openings build for `BOOK`. Run these commands from the project root with fresh output paths. Keep the generated table, worker and raw games outside the repository. Match the resulting summaries to the checked-in records before continuing to the next stage.

```sh
python3 -B tools/solve_dupre_endings.py --book "$BOOK" --out "$TABLE"
python3 -B tools/check_dupre_endings.py --book "$BOOK" --godot "$GODOT" --source "$TABLE" --out "$RULES"
python3 -B tools/build_dupre_ending_trial.py --godot "$GODOT" --book "$BOOK" --source "$TABLE" --out "$TRIAL"
python3 -B tools/check_dupre_ending_trial.py --godot "$GODOT" --book "$BOOK" --source "$TABLE" --trial "$TRIAL" --baseline "$BASELINE" --direct "$DIRECT" --out "$TESTS"
python3 -B tools/check_dupre_ending_stops.py --book "$BOOK" --trial "$TRIAL" --out "$TESTS"
```
