# Dupré • Breaking quiet rook loops

[Roadmap](../../AI_ROADMAP.md) · [Active trials](current.md) · [Opening study](repertoire.md) · [Earlier mobility experiments](minor-mobility.md)

## 3d.3i.3d.2 · Try a different move first

The Classic player at seed 19 played …Ra7, …Rg8 and …Rh8 on successive turns. Each rejected a weaker suggestion from the book. On all three boards another option tied the rook at seven plies and again against a fresh reply. The earlier mobility experiments often gave the queen too much freedom and failed to improve the later positions. Try a smaller change.

The [two experiments](../../tools/dupre_engine/development/protocol.json) change only how Dupré orders moves when starting from the actual board. The game still decides legality. From the fourth pass onwards, through round 12 and with at least 24 pieces present, try either of the following inside the group with no existing tactical or special priority.

- The [rook experiment](../../tools/dupre_engine/development/rook.patch) postpones ordinary quiet rook moves. A direct threat, ability or capture keeps its priority.
- The [bishop experiment](../../tools/dupre_engine/development/bishop.patch) looks first at a central pawn advance opening the diagonal of a friendly bishop on its home square.

Both preserve the relative order of the remaining moves. A recommendation or the previous best move still goes first when that rule applies. Skip the change altogether while a Wraith or mortar is in flight or a Slime is carrying a piece. Neither experiment changes a score. The first move attaining the best score can win a real tie. A bound alone cannot replace it.

| Black's turn | Opening player | Rook later | Bishop path | Best after renewed defense |
|---|---|---|---|---:|
| 4 | …a6 | …a6 | …e6 | 0 |
| 5 | …Ra7 | …d6 | …d6 | 0 |
| 6 | …Rg8 | …b6 | …d5 | 0 |
| 7 | …Rh8 | …b6 | …e6 | 0 |

Each row starts on the board **after the original preceding moves**. These columns are independent choices. The last two …b6 moves cannot form a playable sequence. Zero is an equal forecast by this evaluator.

All selected moves shared first after renewed defense. The search stayed consistent with the full set of exact scores through seven plies. The pure game replayed 66 lines and 331 commands. All zero, one and 32 unit searches matched the previous results. With advice, the rook experiment used 3.9% more work and the bishop experiment used 11.7% more. Without advice, costs rose 2.4% and fell 11.4% respectively. [Checked choices and costs](../../tools/dupre_engine/development/diagnosis.json)

## 3d.3i.3d.3 · How much else changes?

Replay all 608 decisions from the 38 opening games and all 194 earlier human-game trials. The original 692 distinct requests and results reproduced exactly, including the limit reached on each of the 24 interrupted searches. The [wider screen](../../tools/dupre_engine/development/screen.json) checks shared completed scores, root actions, decision depth, direct safety and actual work. For any disagreement the [defense study](../../tools/dupre_engine/development/challenge.json) gives the responder a fresh search with no advice. An improvement in these examples still needs a test in actual sequences.

[Across the wider panel](../../tools/dupre_engine/development/screen-results.json) every completed comparison at a common depth kept its score and legal root moves. The first three iterations matched exactly. A change in the first move can affect what fits in the next iteration.

| On 692 distinct requests | Original | Rooks later | Open a bishop |
|---|---:|---:|---:|
| Selected a rook | 35 | 16 | 21 |
| Different primary from the original | — | 23 | 91 |
| Shallower / deeper | — | 1 / 5 | 2 / 5 |
| Reached seven plies, excluding 162 book hits | 208 | 212 | 210 |
| Work in millions of commands | 552.02 | 560.03 | 551.10 |
| Extra work when completed depths matched | — | +928,540 | −5,534,750 |
| Different actions on 608 opening turns | — | 16 | 79 |
| Different actions on 194 historical trials | — | 13 | 20 |

The game settled 196 first moves from 97 disputed requests. Both alternatives kept immediate king safety and HP in all comparisons. The tests covered 6,326 replies with 313 prompts, and 4,504 distinct forecasts with 18,776 commands. Fewer rook moves alone cannot earn promotion. All 11 depth disagreements and all 97 changed questions remain available in the evidence. Check what happens to the actual choices after the opponent responds.

## 3d.3i.3d.4 · Let the other player answer

Give the original Openings search every distinct position after a disagreement. Remove the book and soft target. Let it respond at five, six and seven plies. For each distinct response, restart from the settled board with six plies to check consistency, then seven. Keep the least favorable continuation for the player who made the disputed move. The last column samples three possible defenses. Other moves could be better.

| Trial | After five | After six | After seven | After a fresh seven |
|---|---:|---:|---:|---:|
| Rook later, 23 changes | 3 / 19 / 1 | 0 / 21 / 2 | 4 / 18 / 1 | 2 / 20 / 1 |
| Bishop path, 91 changes | 2 / 86 / 3 | 0 / 82 / 9 | 3 / 67 / 21 | 10 / 71 / 10 |

Each cell counts worse / equal / better scores against the unmodified move. These are questions, including different budgets and advice on the same board. The 91 changes go to 85 distinct successors for that candidate. [All replies and score changes](../../tools/dupre_engine/development/challenge-results.json) cover 196 unique positions, 294 defenses and 1,176 searches. The pure game replayed 3,430 lines and 14,392 commands. Neither preference had a deficit at every horizon on any question. No king kill appeared.

The narrower question is more useful. **All 15 times the bishop preference replaced a rook with a different piece, the renewed comparison tied.** Of 19 rook replacements with the explicit postponement rule, 17 tied, one gained ten points and one lost ten. For example, …Qe7 in place of …Rb8 in the Quarterly mirror tied twice, then fell behind by 20 and ten. …a6 instead of …Rh8 in an earlier game gained ten at the last check. The bishop preference also had ten final deficits elsewhere, each a pawn by this evaluator. Its two largest final gains were both e3, in the Quarterly and Necromancer mirrors. This leaves plenty of uncertainty about actual play.

**Decision.** Give the bishop preference the first test of uninterrupted play. It directly helps development, costs slightly less work in this sample and kept all 15 replacements level on renewal. Keep the rook rule as an alternative. Compare new positions after the first divergence, including adverse examples, before any adoption. The installed player still uses its original ordering.

## 3d.3i.3d.5 · Does the opening actually develop?

**Leave the broad preference out.** [Both players](../../tools/dupre_engine/development/sequences-checked.json) played all 38 starting conditions through the first 16 primary actions. Both sides in each game used the same version. All 1,216 decisions passed immediate king safety, all controller answers agreed, and neither player needed an emergency move. The longest measured wait was 6.752 seconds.

| Across 38 games | Openings | Open a bishop |
|---|---:|---:|
| Bishops or knights developed by action four | 45 | 30 |
| By action eight | 72 | 58 |
| By action 16 | 112 | 98 |
| Rook moves | 28 | 15 |
| Rook moves without a direct attack on the rook | 22 | 11 |
| Moving the same rook again | 9 | 2 |
| Immediate rook reversals | 2 | 1 |
| Accepted book moves | 137 | 125 |
| Total wait in seconds | 616.2 | 638.0 |

Count a minor once, on its first completed move from its starting square. The preference encouraged clearing paths with pawns. In 12 games it changed White's very first move from b3 to e3. Across the 22 changed games, **none of the first differences replaced a rook**. Most of the subsequent reduction in rook moves happened on different boards. Waiting for each army to develop exposed a tradeoff that testing isolated decisions missed.

All 22 divergent games ended the test on different boards. Restarting the ordinary evaluator at six and seven on the 43 distinct end positions produced swings in both directions. Both sides had the change, so a gain for White cannot be credited to the new player. Six games tied at both depths. The rest deserve the same caution as the [earlier reply test](#3d3i3d4--let-the-other-player-answer).

## 3d.3i.3d.6 · What if the rook actually leads?

The [narrower test](../../tools/dupre_engine/development/leader.json) uses the move Dupré is about to play. If a quiet unpressed rook leads after six plies early on a crowded board, try a developing move with a matching score or bound first at seven. Immediately try the rook again. A bound admits the move to the test. It earns no bonus. Exclude active pursuits, scheduled Cannon shots and stored Slime pieces. Keep all original book and clock checks.

The [fixed-work comparison](../../tools/dupre_engine/development/leader-checked.json) kept the first six iterations and all shared full scores across 692 requests. Nineteen reached seven with a rook leading. Work changed on 13 and the move changed on eight. The total work increase was 232,920 transitions out of 552,022,629, about 0.04%. Depth and all 162 accepted book moves held. Seven rook decisions became something else, one central pawn decision became a rook move. The game checked 3,740 lines and 585 immediate replies to the 16 different choices. All eight comparisons tied at the end of renewed defense. Several differed by a pawn earlier. None showed a consistent gain or loss.

Repeat all 38 openings against the previous 38 controls. Check the whole sequence for a return of the same rook, lost development, altered timing, a missed finish or an exposed king. Even a move-order change can redirect an entire game.

### 3d.3i.3d.6b · Try the order in Advanced

Retest the same [692 packed requests](../../tools/dupre_engine/development/combined-positions.json) with [two assembled players](../../tools/check_dupre_advanced_development.py). Only the rook test differs. The [plan](../../tools/dupre_engine/development/combined-plan.json) keeps the 24 earlier work cuts and gives all other searches a ceiling of six million transitions. Apply the new pacing estimates to the original book advice. Count every changed decision, depth and common search result. Test the actual 38 opening sequences with the isolated change separately to see which effects persist in play.

The [combined test](../../tools/dupre_engine/development/combined-checked.json) reached the seventh search with a rook leading 21 times. Fourteen searches changed work and nine changed decisions. Eight went away from a rook. All common scores, depths and 162 book decisions held. Work fell slightly from 559,000,431 to 558,945,795 transitions. Godot checked 812 replies. All nine tied after renewed opposition with no king health regression.

One interruption is worth isolating. With the original Quarterly limit of 7,403,181 transitions the player without this change completed a partial comparison in favor of e5. The new order missed that comparison and kept Ra7 from six. Its immediate material floor was two units worse. Compare an approach that waits for the normal search to finish and confirms an equal developing alternative using the [same method as memory](full-games.md#3d3i5b8a--confirm-the-tie-after-searching).

### 3d.3i.3d.6c · The opening sequences

In [38 repeated starts](../../tools/dupre_engine/development/leader-games.json), the order change saw 113 developing minor moves and 19 rook moves through 16 primary actions per game. Openings had 112 and 28. Repeat rook moves fell from nine to five and immediate reversals from two to zero. Seven sequences diverged. All 608 worker decisions were on time and survived the direct reply check, including the 135 book exits.

The clocks can affect much more than the preference. In the Maximum Quarterly mirror without advice, the third primary changed from e3 after seven plies to a3 after six. It stopped at 1,559,738 transitions in 6.76 seconds when the reference had completed 4,893,195 in 5.01 seconds. The rook rule had no opportunity to decide that turn. Keep the fixed-work result above as the causal comparison. The games tell us about playability and downstream consequences.

### 3d.3i.3d.7 · What if development can wait until after search?

The [follow-up](../../tools/dupre_engine/development/after.json) keeps the exact first choice until a developing move proves it can match that score. Use only unpressed quiet rook decisions in the first eight turns with at least 24 pieces. Begin after six complete plies. Skip proposed openings, repeats, active pursuits, stored pieces, pending shots and solved positions. An undeveloped bishop or knight gets first consideration. A central pawn can also open a bishop's diagonal.

The [test](../../tools/check_dupre_after_rook.py) replays the earlier 692 questions at both search settings. It runs the earlier player again on every intervention and checks the entire ordinary answer set against the archived results, including the interruptions. Every switch must pass a full independent score of each legal alternative, the game's immediate responses, the original time and work constraints, and a fresh defense.

[At seven](../../tools/dupre_engine/development/after-checked.json), nine of the 692 decisions changed. Six completed seven plies, three completed six. Four developed bishops, three developed knights and two played d7–d5. The ordinary search still stopped on the same 24 work limits, including four partial comparisons. The extra checks cost 876,242 resolutions across the panel, **0.16%** beyond the previous 552,022,629.

Independent searches scored all 263 legal options in the nine positions. All nine alternatives matched. The check interrupted each one at the final unit of work and one short. Godot replayed 69 lines and checked 600 replies to the two sets of moves. A fresh defense and renewed search found eight equal scores and one shortfall of ten points, with no new immediate loss or damage. This measures security and search cost. Count development and later reversals in games.

On the [combined build](../../tools/dupre_engine/development/after-combined.json), the same nine changed after one extra completed ply on one of those decisions. All 692 retained their ordinary depth and completion status. Total work went from 559,000,431 to 559,895,562, again 0.16% extra. The 263-option independent recheck required a further 46,136,947 in the lab. Both sides of the 18 interruption tests behaved as expected. The renewed responses agreed with the seven-ply comparison.

### 3d.3i.3d.7b · What changed in the 38 starts?

The [submitted moves](../../tools/dupre_engine/development/after-games.json) show a larger difference across play than the nine individual positions. Through 16 actions per game, minor development went from 112 to 120, rook moves from 28 to 12, unpressed rook moves from 22 to seven and repeat rook moves from nine to two. All 608 actions met the time limit and passed the immediate reply test. Median wait was 447 ms and maximum 6.72 seconds.

Eight post-search changes occurred across six starts. The first developing choice did not cost a ply on any of them. Two other games differed first in a clock cutoff. Both Maximum Quarterly games stopped during depth seven. In the new run, both had time to score the competing action, changing the grant with the book on and playing e5 with the book off. Replaying the eight additional choices required another 61 lines and 265 commands. Count the whole run when assessing play. Attribute the choice to development only when a confirmed tie changed it.

### 3d.3i.3d.8 · After a declined opening

The remaining quiet reversal came in a Classic mirror at Balanced, seed 19. Black played Ra7, Rg8 and Rh8 on primary decisions 10, 12 and 14, then Nc6 on 16. At the three rook decisions he had separately declined e5, e5 and d6. The presence of a suggestion had blocked any further review even though the actual move followed ordinary search.

The [next test](../../tools/dupre_engine/development/declined.json) keeps accepted book moves and all normal matches intact. Require the ordinary leader **and** the developing move to differ from the proposal. Keep the book veto in effect. Confirm the full score before switching. A candidate change at all three Classic decisions would still represent only one opportunity to change the game.

### 3d.3i.3d.8a · Score every choice

The [isolated build](../../tools/dupre_engine/development/declined-checked.json) and [combined build](../../tools/dupre_engine/development/declined-combined.json) each examined the same 692 questions, including 288 proposals. All 162 book exits held and the ordinary iteration results were unchanged. Five additional choices took effect. All five matched the prior score when every legal first move was scored separately, 96 options in all. Four were at seven plies and one at six. Each build passed ten cuts, replay of 39 lines and checks against 385 replies. Renewed defense produced four equal scores and one ten-point deficit without new damage or immediate loss.

The combined build spent 536,465 extra transitions over 559,895,562, just under 0.10%. The independent equal-score checks cost another 16,646,540 in the lab. The earlier nine confirmations and these five together cost about 0.26% of the comparison without either development rule. The work counts refer to this mixed panel. Individual interventions can cost a larger fraction of a turn.

In the Classic example, Black now plays Nc6 on primary action 10, then Nxd4, Nc6 after White attacks with c3, and d6. The return to c6 preserves the captured pawn gain. The original rook trip had achieved no capture. A count of all reversals without the capture and threat context would miss the difference.

### 3d.3i.3d.8b · Which rule goes into Advanced?

Use [confirmation after search, including declined proposals](../../tools/dupre_engine/development/declined-games.json). Compare all four seven-ply runs through 16 primary decisions per game. Each uses 38 starts and 608 worker decisions. These are openings with both players using the same rule. Only the last two versions use post-search confirmation.

| Rule | Minor development | Rook | Unpressed rook | Same rook again | Immediate rook reversal | Book exits |
|---|---:|---:|---:|---:|---:|---:|
| Openings | 112 | 28 | 22 | 9 | 2 | 137 |
| Try development earlier in the move order | 113 | 19 | 13 | 5 | 0 | 135 |
| Confirm after search, skip proposals | 120 | 12 | 7 | 2 | 1 | 136 |
| Confirm after search, allow declined proposals | 120 | 7 | 2 | 1 | 0 | 131 |

The last two sets of played moves differed in three games. In the two Classic mirrors Black first played Nc6 or Nf6 instead of Ra7. In Arakne against Cannon, Black played e6 instead of Ra7. These were the only three times a declined proposal changed the actual move. All three proposals stayed declined. The lower book count reflects the subsequent positions. All 12 confirmations together needed 92 additional forecast lines and 397 commands to replay. All 608 decisions passed the immediate reply check and the seven-second clock. Median wait was 492 ms, maximum 6.72 seconds.

The Classic games had promising moments and a warning about measuring success. In seed 88 Black took White's queen at the very end of the old sample. Material was nine points better on that exact frame. Renewed play gave both versions the same pair of scores. In Arakne against Cannon the new line gave White 10 and 20 more evaluation points in the two renewed searches. Count the reduction in rook shuffling as a behavioral gain. Establish playing strength separately in longer games.

## Reproduce

Use the original `BSCREEN`, `BMARK`, `BMIRR`, `PUBLIC` and `BHIST` from the [opening study](repertoire.md#reproduce). The optional public panel requires the original seven exports. Keep local intermediate positions outside the project. Supply fresh output directories for these commands.

```sh
python3 -B -u tools/build_dupre_development.py --godot "$GODOT" --book "$BSCREEN" --out "$JBUILD"
python3 -B -u tools/check_dupre_development.py --godot "$GODOT" --book "$BSCREEN" --trials "$JBUILD" --direct "$BMARK" --source "$BMIRR" --out "$JFIRST"
# Use the checked diagnostic archive before starting the wider comparison.
for player in prior rook bishop
do
  python3 -B -u tools/dupre_development_cases.py --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --public "$PUBLIC" --history "$BHIST" --trials "$JBUILD" --out "$JPLAY" --label "$player"
done
python3 -B -u tools/check_dupre_development_cases.py --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --public "$PUBLIC" --history "$BHIST" --trials "$JBUILD" --godot "$GODOT" --data "$JPLAY" --out "$JREVIEW"
# Compare the computed results with the archived screen before renewed defense.
python3 -B -u tools/review_dupre_development.py --godot "$GODOT" --book "$BSCREEN" --source "$JREVIEW" --out "$JCHALLENGE"
```
