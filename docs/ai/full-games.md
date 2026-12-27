# Dupré • From the opening to the result

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Session log](session-2026-12-22.md) · [Openings desktop player](openings.md) · [Advanced match results](advanced.md#the-first-32-direct-games)

## 3d.3i.5a · Two real players

The [schedule](../../tools/dupre_engine/arena/pairs.json) includes all eight mirrors and four mixed matchups. Each pairing starts twice, swapping which side has opening advice. Both controllers get the same seed, Balanced pace and seven seconds per primary decision. The controllers actually submit their moves and any secondary choices to the game. A game still in progress after 120 primary actions counts as unfinished. These tests have neither a human opponent nor enough independent games to estimate playing strength.

The [original run](../../tools/dupre_engine/arena/stopped.json) stopped on game nine, action 18. The test assumed both sides would answer a Raise Dead prompt exactly as predicted in search. The live brain picked a legal but different square. The [second run](../../tools/dupre_engine/arena/observation.json) starts over with the same players. It records both decisions and checks every answer against its actual owner, legal choices and resulting board. Keep the first eight games as a reproducibility check only.

A repeated **position** includes side to act, piece identity, HP, castling and movement rights, last move, state counters, cooldowns, cargo, effects, random streams and order. Absolute turn numbers reduce to the time remaining for scheduled events and the phase within each four-turn cycle for Quarterly. A repeated **placement** uses only actor, pieces and squares. Two full cycles plus the next occurrence of the start position qualify. A loop counts as active at the cap only if the matching pattern continues to the last recorded board.

### 3d.3i.5a.2 · Established comparison

The [full replay](../../tools/dupre_engine/arena/matches.json) checked all 2,699 decisions, 116 secondary choices and 17,215 forecast lines through 67,516 commands. The rules tried 99,720 immediate opposing actions with 105,658 outcomes. One retained turn was graded separately. Every observed immediate winning opportunity was taken. The seven decisions exposing a direct defeat were all immediately followed by the winning move. See the independent check on the last few decisions before labeling any a mistake.

White won five, Black won two, 17 games reached the cap. Opening advice was on the winning side four times and the losing side three times. Only Quarterly had two completed games and White won both. Nine games ended in repeated placements. Six of those also repeated the full position. New Wraith IDs can prevent the strict comparison from picking up real stalls.

| First 16 actions per game | Advice enabled | Advice disabled |
|---|---:|---:|
| Decisions | 192 | 192 |
| Median through commitment | 306.8 ms | 565.0 ms |
| Total waiting | 123.19 s | 158.53 s |
| Book hits including recoveries | 81 | 0 |
| First developments by original knights and bishops | 50 | 31 |
| Rook moves | 5 | 13 |

Across all decisions the corresponding median waits were 529.5 and 537.4 ms. The longest recorded wait was 6.84 s. Zero emergency moves and zero recorded overruns. Four searches stopped on the clock. Two of those were in Classic during an interruption in system time. The game reported less than two seconds in both cases. Keep those turns for legal and decision review, and avoid interpreting these measurements as uninterrupted real-world waits. Aggregate recorded command time was 2,013.46 s for both players, with both short and full games included.

Of the first eight games repeated after the initial run, seven had identical action histories. In the Cannon exception the first change was White at primary 61 of the game, g1–e1 instead of g1–e3. The uninterrupted search completed seven plies using 5,266,836 resolutions. The second stopped at 4,151,209 and kept the completed six-ply answer. Check for changed clocks at the first difference in future paired games.

## 3d.3i.5b · What a player remembers

A [trial controller](../../tools/dupre_engine/loops/memory.patch) keeps the last 12 executed primary actions per player. From the fourth ply of the search onward the [trial search](../../tools/dupre_engine/loops/priority.patch) tries less-used root moves first at a recurrence. A tie can favor a new route. Every previous action remains legal and eligible. No bonus changes the evaluation. No change to the game's treatment of repetition is involved.

This comparison uses a narrower rule than the game report in some respects and a wider one in others. No active autonomous entity, no proposed opening move, no hidden random seed, same public state and the same Quarterly cost phase. Histories are local to each controller. Cancelled suggestions supply no evidence. Switching sides, replacing the player or loading a position clears the history. The [game trial](../../tools/dupre_engine/loops/games.json) gives **both** sides the same change. A shorter game or an escaped loop is useful information. Either player might have been the one who made a mistake.

The [587 controls](../../tools/dupre_engine/loops/limits.json) include the original supported and unsupported positions. [Controller checks](../../tools/dupre_engine/loops/ownership.json) cover both paces and sides, cancellations and forgetting. The [original-game comparison](../../tools/dupre_engine/loops/decisions.json) found 310 opportunities. All shared completed horizons gave identical scores. Of the 247 departures, 209 reached the same depth. On the other 38 the changed order caused Balanced to stop a ply earlier. Work fell from 260.66 to 220.54 million resolutions across those 310 requests, including repeat visits.

The game replayed 2,946 lines and evaluated 16,222 immediate outcomes across both actions on changed turns. No alternative newly exposed immediate defeat. The new choice on 11 visits allowed a worse immediate king HP outcome. These were **one** Minotaur situation, where White chose g5–f6 at six plies instead of d1–f3 at seven. Collapsing repeated occurrences left 18 board and move comparisons for fresh opposition. No strength estimate follows from 247 visits.

[Fresh resistance](../../tools/dupre_engine/loops/opposition.json) checked 36 resulting boards and 54 distinct replies. Repeating the search with seven plies after the reply left 14 comparisons level, three ahead and one behind. Gains and losses were inconsistent across the four horizons. White's Minotaur example recovered to the same score. In Arakne–Wraith, d7–d8 instead of d7–e6 at action 66 was level at five, then behind by 10, 20 and 10 evaluation units. Track this case in the longer games. The two +40 outcomes occurred on related turns in the same Quarterly–Minotaur game.

### 3d.3i.5b.2 · A full game on each side

[Repeat the 24 games](../../tools/dupre_engine/loops/games-checked.json) with both players using the new ordering. The first change came on a recurrence in six games. It came from a clock stop in one Cannon mirror at 61. The remaining 17 followed identical action histories.

| Across 24 games | Openings | Memory |
|---|---:|---:|
| Actions submitted | 2,699 | 2,683 |
| White wins / Black wins / unfinished | 5 / 2 / 17 | 5 / 3 / 16 |
| Exact cycles still running at 120 | 6 | 1 |
| Repeated placements still running at 120 | 9 | 4 |
| Moves straight back | 470 | 219 |
| Eligible visits | 310 | 32 |
| Missed immediate victories / late / errors | 0 / 0 / 0 | 0 / 0 / 0 |

In both Classic games Dupré got out of the loop, but neither game ended before 120. The Minotaur mirror and Arakne–Wraith also escaped exact cycles. Slime's king mirror found a new one. The extra result came from the Black Minotaur in the mixed Quarterly game. At 94 it advanced a pawn instead of moving its king. Promotion followed at 96 and victory at 104. An additional exposed king corresponds to the final losing turn in that game. The outcomes say little about strength until the player on each side and the quality of the defense have been examined separately.

Total wait across these runs was 2,013.46 s and 1,613.93 s respectively. The games visited different positions, lengths and clock conditions. Measure actual speed on repeated identical positions instead.

### 3d.3i.5b.3 · What changed where memory actually intervened?

[Check the old and new players](../../tools/dupre_engine/loops/outcomes-checked.json) on all 32 actual visits from the new series. Twelve produced a different move. All twelve used a previously untried primary. Every submitted board agreed with its forecast. Of the twelve pairs, six had also appeared in the original-game study. One pair reached the same board by two different Arakne routes. The player should be judged on the result of that move.

With fresh opposition ten comparisons were level on the last review. The Quarterly–Minotaur pawn push ended 40 units ahead, despite being 90 behind at the first review. The Arakne–Wraith move at 66 was 10 behind again. It was the **only** depth loss in these 32. A separate comparison at the seventh ply still preferred d7–e6 at 130 to d7–d8 at 120. Neither player exposed a new immediate loss or lost additional royal HP in this comparison.

### 3d.3i.5b.4 · Slime's four-move loop

In the Slime mirror with Black advice, White varied at 95 with Re3. After e4 the players entered a new cycle on g3, h3, g6 and h7. [Score every route](../../tools/dupre_engine/loops/slime-checked.json) at actions 103–106. The 112 legal first actions were all settled. Reopen seven plies after each one to get an independent eighth score. All shared scores agree after correcting for the actor. Godot replayed 812 lines in 3,415 commands.

| Action | Played | Predicted reply | Actual reply | Other moves tied at eight | Chosen again at nine |
|---|---|---|---|---:|---|
| 103 | Rh3–g3 | Bg6–f7 | Bg6–h7 | 13 | Yes |
| 104 | Bg6–h7 | Nd6xe4 | Rg3–h3 | 4 | Yes |
| 105 | Rg3–h3 | a6–a5 | Bh7–g6 | 11 | Yes |
| 106 | Bh7–g6 | Nd6xe4 | Rh3–g3 | 15 | Yes |

Each played move was the only top move at seven. White went from −10 at seven to −50 at eight. Black went from +50 to +10. Each player's search at seven predicted a different answer than the other player actually selected. This can happen when the opponent examines one more ply before choosing.

[At nine](../../tools/dupre_engine/loops/longer-checked.json) ordinary search preserved all four moves, with the same scores as at seven. The complete search for a separate exact value for each first move finished at nine only at 104, where Bg6–h7 was the only move best at both eight and nine. The other three ran out at 56 million transitions, after completing 11/27, 18/29 and 19/26 ninth-ply roots respectively. No evidence here of a missed forced escape. Keep this cycle for testing a position evaluator, stability of threatened pieces and the value of making progress. Moving a repeated action to the back of the list cannot dislodge a unique best move.

### 3d.3i.5b.5 · Did pushing the pawn force the win?

After Black's e3–e2, Godot checked all 40 White primary moves, 49 outcomes with prompts and 785 available Black actions. [Promotion or victory](../../tools/dupre_engine/loops/conversion-checked.json) was unavoidable. Black could promote to a queen on the next turn in 48 outcomes. The remaining one allowed immediate victory. Three gave Black both options.

After the actual White Kf2, Black had a forced win in nine. Kxe1 on 97 to remove the new queen still lost by 104. The original Kd3–e4 instead of e2 at 94 allowed a verified defense through 104. At the crucial White decision at 95, the full ten-ply question exhausted ten million transitions. [Resolve each White reply](../../tools/dupre_engine/loops/branch.json) separately before judging that turn.

### 3d.3i.5b.5a · The win is forced

**Black can force victory by action 104 following e3–e2 at 94.** At 95 White had 37 ordinary actions and three Quarterly grant targets with four choices each. [The proof](../../tools/dupre_engine/loops/branch-checked.json) treats all 49 settled responses individually. Four immediately allow a win on Black's next action. For every other option the verified continuation finishes within nine primaries. The earlier Kd3–e4 lets White survive past the same deadline.

Godot checked 4,134,080 primary actions and 453,363 prompt responses over 2,232,068 leaves. The most expensive individual response, Kg2, accounted for 1,219,818 commands. Each verdict was also reproduced under sanitizers. This is an offline proof for one significant departure, not advance knowledge available to the player. The pawn push first appeared as a tied seven-ply move with a much worse shallow recheck. Require this case in future memory and evaluation tests.

### 3d.3i.5b.6 · Preserve early search

[Delay the reordering](../../tools/dupre_engine/loops/late.json) until iteration seven. Earlier iterations determine Balanced's decision to try seven, so the first six should exactly reproduce the player without memory. The risk is a new stall when the player stops at six or the earlier order influences the seventh answer. Keep any decision that demands more real time separate from an equal-depth tie.

The [later version](../../tools/dupre_engine/loops/late-checked.json) kept the first six iterations identical to play without memory on all 342 visits. There were 334 different requests. Godot reproduced 2,508 lines and 10,600 commands. All 11,151 possible immediate replies to the changed decisions were checked, with no new immediate loss.

| Visits | Different moves from four | Different moves from seven | Lost depth from seven | Work without memory | Work from seven |
|---|---:|---:|---:|---:|---:|
| 310 original | 247 | 184 | 0 | 260,656,092 | 306,957,610 |
| 32 from actual memory play | 12 | 10 | 0 | 20,169,123 | 27,228,309 |

The price of restoring depth was 17.8% more work on the original visits and 35.0% on the later ones. Eleven repeats of one Minotaur position still expose the king to a hit. [Fresh opposition](../../tools/dupre_engine/loops/late-opposition.json) on 19 distinct changes showed no difference on 15 at the longer recheck. Two gains of 40 represent the same pawn breakthrough. One other change gained 10 and one lost 10. None held its advantage or disadvantage over every review. Among the 32 later visits the Arakne–Wraith move at 66 and the Minotaur departure at 76 stayed the same as without memory.

### 3d.3i.5b.7 · Count actual exits

[Repeat all 24 games](../../tools/dupre_engine/loops/late-games.json) with the deferred preference. Preserve the original openings, clocks and colors and compare the number of cycles still active at the cap, material, king danger and game results to both earlier players. Use `tools/dupre_late_games.py` to play, then grade the finished series with `--grade`.

The [completed comparison](../../tools/dupre_engine/loops/late-games-checked.json) includes the eight verified games from before the pause. Only complete records entered the 24 games. Each version played itself at Balanced with the same openings, colors and 120-action limit.

| Preference starts | No memory | Four | Seven |
|---|---:|---:|---:|
| Primary actions | 2,699 | 2,683 | 2,683 |
| Decisive games | 7 | 8 | 8 |
| Exact cycles at the limit | 6 | 1 | 2 |
| Repeated placements at the limit | 9 | 4 | 5 |
| Reversals | 470 | 219 | 299 |
| Exposed to immediate defeat | 7 | 8 | 8 |
| Missed immediate wins | 0 | 0 | 0 |
| Total wait in seconds | 2,013.5 | 1,613.9 | 2,138.5 |

The later order preserved ordinary depth on the previous fixed comparisons but let Arakne–Wraith repeat from action 62 as well as Slime–Slime from 99. It still broke four of the six original exact cycles. The number of visits with a previous move to consider fell from 310 to 98. Eighteen games kept every original submission, five first diverged on an actual return, and one Cannon game diverged on a clock cut at 61. The original player stopped after six and the later one completed seven. Twenty games matched the earlier memory trial. The additional Minotaur victory at 104 followed the [forced line](#3d3i5b5a--the-win-is-forced) starting at 94.

All later decisions were on time. With and without book access the medians were 579 and 576 ms, the 95th percentiles 2.22 and 2.20 seconds and the longest wait 5.57 seconds. Cumulative waits include different continuations, temperature and scheduling. Use matched positions for speed comparisons. The eight immediate dangers include the losing sides of eight decided games. Establish whether a defense was still possible before calling any one of them a blunder.

### 3d.3i.5b.8 · What if seven is no longer the last iteration?

The [first nine-ply test](../../tools/dupre_engine/advanced/visits-order.json) used the same preference from seven. Compare a position with its real history to the same position with no history. The 342 Balanced decisions include two actual work cuts. The 38 Maximum decisions reuse one history per distinct board.

| Prior visits | New route | Lost a ply | Work with no history | Work with history |
|---|---:|---:|---:|---:|
| 310 original | 180 | 34 | 294,823,718 | 304,120,521 |
| 32 later | 8 | 5 | 27,604,955 | 27,467,979 |
| 38 Maximum | 18 | 4 | 39,121,114 | 43,020,327 |

These 43 shallower decisions are four boards. In two Classic positions the knight left a cycle, but a different move order at seven made the next iteration look too expensive. In Slime and Quarterly–Minotaur the same move cost a ply. All 342 comparable visits still met or beat the earlier seven-ply player's depth.

[Fresh opposition](../../tools/dupre_engine/advanced/visits-order-opposition.json) found no lasting difference on the 18 distinct changes. The final recheck finished level on 15, down 10 on two, up 10 on one. One Minotaur board still gave up a king hit, a tradeoff visible 12 times. Keep this separate from an immediate loss.

Try preserving the entire normal search before testing a second move. An upper bound equal to the winning score is only a possible tie. Verify a replacement at the completed depth, charge the extra work and retain the original decision on interruption.

### 3d.3i.5b.8a · Confirm the tie after searching

Use the [completed search](../../tools/dupre_engine/advanced/ties.json) first. Keep its whole table. A candidate with an upper bound equal to the best score can be worse. Search that move again with a window from one unit below the score to the score. If this supplies a matching lower bound, the two bounds establish equality. Retain both the original line and the newly checked line. A separate counter charges the work. The limit is half the transitions already spent or 375,000 more, whichever is smaller. The ordinary work limit and the wall clock still apply.

A tie cannot displace an opening, a forced finish or a proven defense. For the new choice, exclude unresolved prompts and check that the king keeps its current health even after every immediate reply and prompt. This found Kh6 in the Minotaur game instead of Kf5, keeping the score without allowing a hit. Without the guard the new search repeated that tradeoff. Without checking advanced pawns early it spent its whole allowance at seven before reaching the forced pawn win at action 94. With that priority the winning push took one probe and 14,183 extra transitions.

The [standalone test](../../tools/dupre_engine/advanced/ties-checked.json) used the first available history for each of 38 distinct positions with the old seven-ply limit. All ordinary iterations, root tables, scores and lines matched the same searches without memory. On 32 the player checked alternatives. Seven reached the additional work cap. Nineteen changed decisions. Work rose from 24,352,097 to 28,105,612 transitions, 15.4% across this set of repeats.

On each change the [independent verification](../../tools/check_dupre_advanced_ties.py) scored every legal first move with a full window at the same depth. Both choices tied for best on all 19 boards. This cost 74,207,568 transitions for 513 options. Godot replayed the 19 new lines, 135 commands in all, and checked 582 replies. No lost king health. The original decision survived cuts at the beginning of confirmation and one step short. The replacement appeared at the exact cost on all 19. These tests verify equality under this search's evaluation and response assumptions. They cannot establish equal chances against a stronger player.

### 3d.3i.5b.8b · What does confirmation cost?

The first combined candidate used the opening order experiment and confirmed repetition ties after the search. On 380 paired tests, it changed 190 moves. The earlier order changed 204 but lost a ply 43 times and offered extra king damage 12 times. Confirmation eliminated both problems on the sample. The 380 comparisons overlap. They include multiple histories and paces on the same 38 boards.

The work total increased from 361,549,787 without history to 409,978,937 with history. The extra 13.4% is specific to this sample of returns. To check that tied scores were real, an independent full search inspected all 516 legal options at the completed depth across 17 distinct changes. All 17 held. The interruption test checked 51 work limits and the game checked 509 immediate replies. Repeat this with the final opening behavior and count how often the checks actually run in fresh games.

## 3d.3i.5c · Which square gets a Bone Pawn?

White's bishop had just moved from g2 to e4. Black's queen took it from e7. White raised a pawn on f3 to block the diagonal to the h1 rook. Search expected d5. Black could still choose among the six remaining squares, so there are 42 ordered pairs. The [reconstruction](../../tools/check_dupre_raise.py) drives both real CPUs, forces each legal first answer to reach the other prompts, then checks the settled boards against the pure game.

The [diagnostic controls](../../tools/dupre_engine/raise/protocol.json) include a simplified choice between protecting the king and a major piece. White's wounded Necromancer stands on f1 and a queen or rook on d1. Black rooks attack along the two files. After White's knight captures a bishop on e4, the Necromancer can raise a pawn on the d-file or the f-file. Saving the major piece allows …Rxf1 and immediately loses. A pawn on the f-file prevents that finish. A fresh two-HP Necromancer survives a one-damage hit. All three cases are also checked with the colors reversed. These are constructed diagnostics. The recorded game presented a different choice.

The [proposed correction](../../tools/dupre_engine/raise/rescue.json) retains a material rescue only when every direct attack on that piece vanishes. When available, a complete shield against currently lethal direct attacks comes first. A nonlethal hit, a cannon shot due later, a separate active ability or a stun about to expire needs further consideration by search. The proposal is local to Raise Dead. Active summon scoring and the rules for resolving a death are unchanged.

The first [rescue checks](../../tools/dupre_engine/raise/rescue-checked.json) passed 154 prompt positions with 1,071 legal placements. In the original examples the correction changed exactly the six unsafe responses and preserved the real f3 rescue and d3 reply. Across 334 test placements, the rules tried 7,170 immediate opposing actions with 7,864 outcomes including prompt branches. The real trial controller avoided immediate defeat whenever at least one placement held in the composed controls. This local result alone cannot establish which placement is best in the actual recorded game.

The [independent follow-up](../../tools/dupre_engine/raise/review.json) searched all 42 ordered placement pairs in each orientation. Each first square receives the lowest score the other player can secure with their own choice. **Only f3**, or f6 with the colors reversed, maximized that minimum at five, six and seven plies. The ordinary forecast d5 scored 10, −30 and 10. The live f3 scored 20, 0 and 20. Black’s actual d3 reply achieved the minimum after either first choice at all three depths. The threat to the h1 rook matters in this example. Neither search proves a win.

### 3d.3i.5c.3 · Effect on the move before the answer

Of the [587 fixed requests](../../tools/dupre_engine/raise/search-checked.json), 63 used Raise Dead. Only the internal search on Cannon 34 at 150,000 resolutions changed. It kept the same move, score and depth. Across all 430 decisions of the four affected games, six submitted primary choices changed, including the disputed move in the Necromancer mirror. Black now captures on e4 from f6 instead of e7. White is no longer facing a queen on the h1 diagonal. Check the entire sequence when fixing a prediction. A better forecast can make the original opportunity disappear.

One other decision, White advice in the mirror at 28, kept the original move but stopped on the pacing target after six plies instead of seven. No new immediate exposure on the six alternatives. The rules replayed 2,789 forecast lines in 12,250 commands.

The [fresh opposition test](../../tools/dupre_engine/raise/opposition.json) is conditional on the policy of each reviewer. With each reviewer's most adverse tested reply and seven fresh plies, the original forecast preferred three of the six new choices, tied on two and disliked one by a pawn. The revised forecast preferred five and tied on one. At action 18 both preferred the knight capture by a pawn at every tested horizon. At 30 in Classic–Necromancer with Black advice, both reviewers scored the change two pawns lower at seven, but the original reviewer saw only a one-pawn cost after renewal and the revised one saw none. No change was worse at every depth. Check progress and consequences in actual play.

### 3d.3i.5c.4 · Four new games

[Full replays](../../tools/dupre_engine/raise/rescue-games.json) · 408 decisions. Both mirror games reached action 120. Classic–Necromancer with White opening advice was unchanged through Black's win at 70. With Black advice, Black won at 98 where the previous game had reached the limit. No late or emergency decisions and no missed immediate wins.

The first change in the latter game was already visible at action 30. At six plies Black chose g5–c5 instead of c6–d4, with an estimate of +70 against the earlier +60. Follow-up play can turn an early improvement into a victory, but one different continuation cannot prove that this move forces a win. Black's last capture was a5–b4.

The original 47 Raise Dead placements in 31 primaries included one disagreement. The revised player matched **all 53 placements in 36 primaries**, including both responses on a single capture. The first mirror changed the capturing piece at 18, so the old rook rescue stays a separate test on the original board. Confirm the response again alongside Split in the integrated build.

## 3d.3i.5d · Let a Wraith move

The [four original Wraith games](../../tools/dupre_engine/restarts/baseline.json) reached capacity on 287 turns. Of 244 casts, 223 replaced a pursuit and 212 put a Wraith back on the same square against the same target. **209 restarted before the first step**, including 162 in the two mirrors and 47 in one Arakne game. In the other Arakne game the players repeated four primary actions 14 times without replacing any Wraith. An ordinary cycle and a Wraith reset need separate checks.

Each new pursuit has a new ID. To identify a repeating pursuit, [the diagnostic](../../tools/dupre_restarts.py) tolerates the allocation change and preserves actual targets, ownership, order and time to first movement. This comparison has no role in the game rules. The [two trial orders](../../tools/dupre_engine/restarts/protocol.json) put either identical restarts or all replacements after other actions when breaking ties at the root.

### 3d.3i.5d.1 · The same pursuit or any pursuit?

The [recorded board trial](../../tools/dupre_engine/restarts/decisions.json) covered all 287 opportunities in each of three players. The game checked 3,073 lines and 28,665 immediate outcomes. Both candidates kept the original depths and scores at the shared horizons. Neither gave away an immediate defeat. Trying identical restarts late removed every identical restart. **The total number of replacements remained at 223.** The wider preference avoided all 223 on the original boards.

[Fresh searches](../../tools/dupre_engine/restarts/opposition.json) covered 76 distinct resulting boards and 96 replies in 420 searches. After the reply and seven more plies, the narrow treatment scored the same on 28 of 29 comparisons and one pawn better on one. The broader one scored the same on 25, higher on three and a pawn lower on one. These differences moved around with depth. Run both candidates from the initial positions. Count actual Wraith steps and hits, as well as casts, replacements, unfinished games and cycles.

### 3d.3i.5d.2 · Count impacts

[Event replay](../../tools/dupre_engine/restarts/journeys.json) recovered all 12 games from the opening positions, including ten distinct trajectories. Every settled board matched the corresponding worker game. Each trial used the same four starts with 120 primary moves each. The last move of a Wraith still counts if it disappears immediately. A hit needs damage to the right target, including when that target moves onto the Wraith. A capture by a different piece does not count.

| Trial | Casts | Replacements | Before first step | Steps | Hits | King hits | Captures |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 244 | 223 | 213 | 46 | 6 | 0 | 6 |
| [Avoid identical restarts](../../tools/dupre_engine/restarts/restart-games.json) | 264 | 247 | 237 | 34 | 4 | 0 | 4 |
| [Try all replacements late](../../tools/dupre_engine/restarts/dismiss-games.json) | 37 | 0 | 0 | 163 | 17 | 2 | 15 |

The earlier count of 209 concerned identical restarts before movement. The 213 here include replacements with a different target or starting square. Changing the target can reproduce the same waste. Reject the narrow rule.

The broader preference changes only the search order. A replacement can still earn first place by scoring better. Of its 17 hits, 13 came from the two mirrors, including one hit on a king in each game. The other four came against Arakne. One Arakne game with an ordinary loop stayed identical under both trials. All games were unfinished. The new games had no late actions, immediate win missed or immediate royal exposure. Put the broad rule into the combined test. Greater activity is useful evidence of purpose. It does not establish which player is stronger.

## 3d.3i.5e · Where did the game get away?

The [first pass](../../tools/dupre_engine/arena/finishes.json) asked whether the eventual winner had a strategy to finish within the number of primary actions actually remaining. The game reconstructed 96,481 primary actions, 2,093 prompt answers and 49,693 terminal branches. It verified a forced win before **all seven final losing moves**, and on 50 of the 56 boards in the eight-action windows. The last losing move alone is a poor training example.

The other six need new evidence. In the Quarterly mirror with Black advice start at action 64. In Classic–Necromancer with White advice start at 63. In Cannon–Slime with White advice check 100 through 102. In Quarterly–Minotaur with Black advice start at 111. The whole window is forced in the other Quarterly mirror, the Cannon mirror with Black advice and the Minotaur mirror with White advice.

### 3d.3i.5e.2 · Give the defender control

The [follow-up](../../tools/dupre_engine/arena/resistance.json) tests those six points and moves back to the previous defense in each completely forced window. Each side chooses at its own prompts. A certificate has to show one successful move when its beneficiary plays and every legal response when the other side plays. Godot supplies the legal choices during replay. Surviving past a deadline is a limited result. A later forced loss could still be present. A search that runs out of work decides nothing.

### 3d.3i.5e.2 · Results

The [second pass](../../tools/dupre_engine/arena/resistance-checked.json) added 1,579,336 verified primary actions, 28,389 answers and 1,063,635 leaves across 12 questions. The game verified six forced wins and four defenses through the original deadline. Two searches remained open after ten million transitions each. Of the original 56 positions, 52 are now forced wins, three permit survival and one remains open. Extending three games by two earlier positions each gives 56 forced, four survivable and two open.

| Game and side with advice | Result before the action |
|---|---|
| Classic–Necromancer, White | Black already had a forced finish at 63. |
| Quarterly–Minotaur, Black | Black already had a forced finish at 111. |
| Quarterly mirrors | Black’s defense remains open at 64 with Black advice and 74 with White advice. Both ensuing positions are lost. |
| Minotaur mirror, White | Already lost at 102, ten actions from the end. |
| Cannon mirror, Black | At 90 Black could survive through 99 with Kb6. Rd6 scored even at seven plies but allowed a forced win. |
| Cannon–Slime, White | Survival was possible at 100, 101 and 102. At 102 Black chose Kb7 and allowed a forced win by 107. |

A recorded defeat can hide two distinct mistakes. The [depth check](../../tools/dupre_engine/horizon/finishes.json) asks whether searching farther cures the Cannon mistake. The next test isolates a choice inside the Slime rules.

### 3d.3i.5e.3 · A king blocked by its own pawns

The [independent check](../../tools/dupre_engine/arena/split-checked.json) at action 102 covered all seven primary defenses. The 100 ordered Split sequences give 98 distinct settled boards. The two hits on b6 from a7 or a6 converge after White hits a6 and Black places the pawns on b7 and a5 in either order. Only **Ka5** can resist through 107. If White then hits that king from b6, Black must use one Split pawn on a6 and the other on either a4 or b4, in either order. The ordinary policy fills a4 and b4 together, blocking both ways out. At b7 all 30 responses lose. No change limited to the tie between the initial actions would let Dupré play this defense correctly.

### 3d.3i.5e.4 · Leave room to flee

The [experimental response](../../tools/dupre_engine/flight/plan.json) considers exits only when a mobile one-HP Slime King gets the next move, is still directly threatened and has no winning pawn capture or good shield. The test projects the blockers and vacates the king’s square before checking attacks. It preserves the ordinary response when an active delayed entity, cargo or queued reaction complicates the turn. Enemy abilities can still defeat a geometric escape.

The [controller and search tests](../../tools/dupre_engine/flight/responses.json) covered 30 cases, 154 pending positions, 696 offered squares and 572 complete placements. The staged player, independent forecast and both native builds agreed. Only six answers changed, all in the escape case or its reflection, including second prompts after a forced first square. Godot replayed 87 lines. In both colors the unguided seven-ply search chose the defense. With every root scored exactly, Ka5 moved from a forecast of defeat in six to −110. The other six still predict defeat. White’s fresh seven-ply search still chose the hit but no longer forecast a win in five. The verified deadline and the search score measure different things.

### 3d.3i.5e.5 · Play it through

[Check every affected game](../../tools/dupre_engine/flight/search.json) from the beginning and replay the tactical point directly with both sides choosing again. Test all 587 fixed requests, every original Slime decision and fresh opposition. Distinguish a defense through the observed finish, a longer delay and a genuinely converted game. The installed Openings controller still uses the original Split policy.

The [replay](../../tools/dupre_engine/flight/search-checked.json) found no difference on the 587 fixed questions. Among 467 recorded decisions, work or other details changed on 39, the score changed on three and the first action changed on one, Black at 102. Seven plies switched from Kb7, with defeat forecast in six, to Ka5 at −110. [Renewing the search](../../tools/dupre_engine/flight/opposition.json) after each action gave two different answers. The player expecting the original placement sees a loss in five after **both**. The revised player sees a loss in five after Kb7, but scores Ka5 at −110, −110, −120 and −110 across the four reviews. The escape depends on which pawns the actual Slime controller will place.

### 3d.3i.5e.5d · Defense in real play

[Eight segments](../../tools/dupre_engine/flight/segment.json) from the same tactic in both colors, using both paces with each response policy. All four original players lost in six actions. All four revised players found the escape, placed the pawns, avoided immediate danger and survived 24 actions. The slowest revised primary took 410 ms. The four revised segments cost 2.31–2.42 seconds each in combined commitment waits. Each ran four times as long in actions as the original. The result verifies that the defense works across the controller handoff. A win and a lasting draw are both unproven.

### 3d.3i.5e.5e · From the starting position

[Four complete trials](../../tools/dupre_engine/flight/flight-games.json) ran to the 120-action limit with the revised Split controller. The game verified all 480 submissions and matched the simulation on all 17 placements in nine primaries. No emergency, deadline violation or missed immediate finish. Both mirrors and the other Cannon game played out identically to the 467-action comparison group. The repeated game still repeated.

The fourth game was the original loss to Cannon with White opening advice. It first changed on Black's action 102, from Kb7 to Ka5. After the hit at 103, Black placed pawns on a6 and b4. White had previously won on action 107. There was still no winner after 120 with the new policy. Keep a direct check for Ka5 and the two answers in addition to the continuous game. A different opening can remove the opportunity.

### 3d.3i.5e.5a · New contacts

[Generate](../../tools/check_dupre_flight_transfer.py) 128 crowded and open boards, then reverse ranks and colors. The enemy king cycles through the eight supported types. Hits come from six different types of piece. The [native test reader](../../tools/dupre_engine/flight/observe.cpp) starts with the board before the actual attack and replays the selected prefix. This permits testing Split in games with a Wraith King, whose pending internal state is deliberately ineligible as a direct public input. The game’s import rules stay intact.

The [study](../../tools/dupre_engine/flight/general-checked.json) checked 1,222 prompts covering 3,782 advertised options and 2,816 complete sequences. It made 2,444 calls to the real trial controller. Every observed answer and board matched the corresponding simulation. The two policies differ on 127 individual prompts when forcing prefixes, and on the played pair in 42 of the 256 positions. Those 42 come from 22 different base cases. Reversing color can change the order in which tied squares are offered.

Of those 42, the twelve positions allowing an immediate win by the defender still did. The trial avoided a forced loss in two primaries in both orientations of a Quarterly contact. Nothing got worse on this test. In the preselected first twelve changes per orientation, six of 24 avoided a loss within four primaries. These are the same two Quarterly cases plus both colors of a Slime and a Necromancer contact. Two still lost and sixteen still held through the four-action deadline. Godot checked 26,811 legal actions and 1,558 prompt answers. The [next pass](../../tools/dupre_engine/flight/alternatives.json) examines all remaining short losses and completes the four-ply comparison.

### 3d.3i.5e.5b–c · A retreat, a block or a capture?

[All four-ply comparisons](../../tools/dupre_engine/flight/alternatives-checked.json) are now checked. Of the 42 changed placements, 15 avoid defeat through the fourth primary and 23 survive in both versions. Four lose in both. In those four Godot verified a forced defeat within four even after trying every ordered placement. These are generated positions with some shared geometry. Counts measure the effect of a defense, not a win rate.

Of the full 256, six still lost within two. Four of these were forced whatever the placement. In both orientations of the other case the king could take an attacking queen. After the original Queen on a8 hits the Slime King on a7, placing a pawn on b8 blocks the second queen on d8. It lets the king reply Kxa8. Of twelve ordered placements, the six containing b8 avoid defeat through the second primary. [Longer review](../../tools/dupre_engine/flight/shelter.json) proved the attacker can win by the fourth after **all twelve**. The reverse position agrees. Keep this as a test for capture escapes and interference when a second independent case makes that change useful. Keep the current candidate narrow.
