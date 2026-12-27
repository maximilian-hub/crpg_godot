# Dupré • What lies beyond seven plies?

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Desktop comparison](session-2026-12-22.md#desktop-comparison) · [Openings](openings.md)

**Offline results.** The [timed comparison](#3d3j4a--completed-decisions-on-the-desktop) reached twenty on one constructed ending. A separate [Cannon test](#3d3j5a--a-defense-at-nine) found a useful defense at nine. The extra time on ordinary turns still needs to earn its place.

## 3d.3j.1 · A safe ceiling

The [experiment](../../tools/dupre_engine/horizon/protocol.json) starts from the tested Openings worker. Change one compile-time bound from seven to twenty. Keep the original request depth, move order, verification, evaluation and deadline controls for the regression. Each ply is one primary decision. A pass, a promotion selection or a separate check for a terminal action does not add a completed ply.

- The [original and larger binaries](../../tools/dupre_engine/horizon/limits.json) agreed on all 587 seven-ply requests, including interrupted searches. That is 193 positions at zero, 840 and 150,000 commands, plus eight fresh book proposals. Compare scores, iterations, complete routes and root bounds. Exclude elapsed time. The fixed transposition table now uses 14.25 MiB instead of 13.0625 MiB because each entry can store a longer continuation.
- An artificially constrained pair of knights has only one route each. The larger worker completed all 20 iterations in both colors under memory and undefined behavior checks. It reserved 168 future IDs per family for the longest requests and rejected overflow. We interrupted the search 30 times each by clock, work and cancellation around depths seven, nine and nineteen. No canceled answer survived. This exercises stack, storage and stopping behavior.
- On eight delayed Wraith fixtures, compare at eight, nine and ten plies. The [exhaustive game referee](../../tools/dupre_engine/horizon/clock.gd) covered 48 first moves, 34,256 simulated commands and 128 promotion selections. It agreed with both optimized and sanitizer builds. Further replay covered 123 forecasts and 890 commands.

## 3d.3j.2 · Same limit on simulated work

Give each arm up to six million resolutions, without a clock, book or soft pace target. The seven-ply player often stops well before the allowance runs out. **Equal limits do not imply equal work or wait.** [Selection before the run](../../tools/dupre_engine/horizon/sample.json) · [Full scores and depths](../../tools/dupre_engine/horizon/results.json)

| Positions | Count | Deeper | Reached 10 | Different first action | Work at seven | Work at twenty |
|---|---:|---:|---:|---:|---:|---:|
| Supported reference set | 24 | 11 | 5 | 0 | 44,607,995 | 132,000,054 |
| Sparse Wraith pursuits | 8 | 8 | 8 | 2 | 41,351 | 48,000,000 |
| Composed Classic endings | 8 | 8 | 6 | 2 | 438,299 | 48,000,000 |

On the reference set, five searches still ran out of work at six and six at seven. Two proven one-action wins stopped at one. The deepest was the promotion study at twelve. None of the four changes came from this set. Three controls stayed unsupported. Across the supported positions, the game checked 364 distinct lines and 2,486 commands. The first-action review included 855 replies, 29 prompts and six cases where the same player kept the turn.

The sparse positions show the effect of a smaller move tree. They include mirrored setups and deliberately restricted play. None of these counts support a claim about typical middlegame depth. A 19-ply iteration can see a terminal position earlier than that. A single variation is only one reply at each turn.

## 3d.3j.2b · The four changed moves

Settle the chosen first moves with Godot. For each of the eight distinct successors give the opponent up to 13 plies or six million commands. All eight completed 13 plies. Compare each overlapping score with its original exact value or valid bound, switching perspective and adjusting terminal distance. Exclude the three-ply comparison because only the original parent used the terminal check at that horizon. Godot replayed all 104 forecasts and 739 commands. [Plan](../../tools/dupre_engine/horizon/response.json) · [Scores and proof summaries](../../tools/dupre_engine/horizon/response-results.json)

**The Wraith wins on the fourteenth primary.** White could take the queen with axb3 or move the king from h1 to g2. In the other color the alternatives were …axb6 and …Kg8. Seven plies chose the queen. At eleven the engine preferred the king move. At thirteen its extra terminal check saw the loss on the following turn. The king move stayed first as the old capture caught up to the same score.

A separate solver proposed strategies. A [Godot referee](../../tools/dupre_engine/proofs/proof.gd) regenerated each legal option and checked every opposing continuation. Both choices in both colors allow the Wraith King to force victory by action 14. Each also lets the defender live through action 12. A [second proof](../../tools/dupre_engine/horizon/thirteen.json) closed the remaining gap through action 13. These two checks traversed 537,257 and 868,960 commands. They include the first move in the reported distance and start from its settled child. These examples establish awareness of the loss. Neither different move buys another turn.

**Two passers.** In both colors the longer search pushed the a-pawn two squares. At nine plies promotion gave an 80-point lead by the material evaluator. At ten the rival promoted too. On White’s earlier choice, Kc5, the opponent saw a temporary 80-point advantage at ten. By eleven both choices in both colors were level and stayed there through fourteen. This is a forecast, with no proven game outcome.

**Next decision.** Extra depth has substantial cost. First try to save that work when a two-action win is already available after a promotion or Quarterly grant. Then look for positions with a better decision under actual time limits, including stalled games and fresh tactical challenges. Keep the installed ceiling at seven while testing.

## 3d.3j.3a · Recognize a two-action win

The long searches exposed six positions where the second iteration had already found a win. An ordinary retained-turn check refused to rely on a prompt, and the broader strategy proof started at three decisions. We could use the full budget looking for a line we already had.

The [new verifier](../../tools/dupre_engine/planned/choice.patch) attempts three checked commands after an exact winning second iteration. Resolve the first action again. Verify the piece, owner, square and chosen promotion or grant. Require a settled nonterminal board with the same side to move. Resolve the actual second action, with no prompt, and require victory. All three commands count toward ordinary work. A controller interruption may return a completed line without a proof. A canceled request returns nothing.

| Winning plan in both colors | Old commands, White / Black | With proof, each |
|---|---:|---:|
| Promote to a knight | 76,261 / 74,178 | 109 |
| Promote to a queen | 46,708 / 47,604 | 99 |
| Grant knight movement to a rook | 363,469 / 394,910 | 464 |
| Promote a pawn pursued by a Wraith | 86,083 / 78,768 | 109 |

The full comparison caught the last row as an extra change. We expanded the tests to include both versions. The [587 requests](../../tools/dupre_engine/planned/checked.json) matched outside these eight boards at two budgets each. The original and new searches agree on the two iterations, including every route and score, and on the winning move. Every proof passed the separate Godot verifier. The [adversarial tests](../../tools/dupre_engine/planned/interruptions.json) include 180 corruptions, 24 proof work cuts, 56 clock cuts and 56 cancellations on a worker thread.

## 3d.3j.3b · Does the player get the benefit?

Run the unmodified Openings controller with the original library and with the candidate in a private test folder. Three trials per board per pace. Both are manual headless players with a seven-second budget and the book off. The [96 play-throughs](../../tools/dupre_engine/planned/timed.json) resolved the same moves, choices, intervening states and wins. In both pursuit cases the Wraith followed the new piece. All 192 actual actions met the clock with no emergency.

| 48 plays per build | Original | With proof |
|---|---:|---:|
| Work across first decisions | 7,007,886 | 9,372 |
| Median through first commitment | 53.17 ms | 5.59 ms |
| Median through answering the prompt | 53.86 ms | 6.23 ms |
| Longest first wait | 221.88 ms | 15.61 ms |
| Sum of first waits | 4.065 s | 0.305 s |
| Median to commit the separate winning follow-up | 7.40 ms | 7.14 ms |

**Adopt for integration testing.** On these selected finishes, 748× less simulated work translated to a 9.5× reduction in median wait. Setup, dispatch and the controller still have a cost. Actual play may rarely present a retained turn like this. The result gives no estimate of general middlegame speed or win rate. The playable release remains separate.

### Reproduce the short proof

Use the earlier Openings and baseline folders. Supply fresh outputs, including `HCHOICE`, `HGUARD`, `HCREVIEW`, `HCPLAY` and `HCCHECK`. Verify and compare the two offline results before the clock run. See the [short tests](../../tools/test_dupre_planned.py).

```sh
python3 -B -u tools/build_dupre_planned.py --godot "$GODOT" --book "$BSCREEN" --out "$HCHOICE"
python3 -B -u tools/guard_dupre_planned.py --book "$BSCREEN" --trial "$HCHOICE" --baseline "$SB" --out "$HGUARD"
python3 -B -u tools/check_dupre_planned.py --godot "$GODOT" --book "$BSCREEN" --trial "$HCHOICE" --baseline "$SB" --direct "$BMARK" --guard "$HGUARD" --out "$HCREVIEW"
python3 -B -u tools/time_dupre_planned.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --trial "$HCHOICE" --baseline "$SB" --out "$HCPLAY"
python3 -B -u tools/check_dupre_planned_clock.py --godot "$GODOT" --book "$BSCREEN" --trial "$HCHOICE" --baseline "$SB" --source "$HCPLAY" --out "$HCCHECK"
```

## 3d.3j.4 · Put both search limits on the clock

The [scheduled comparison](../../tools/dupre_engine/horizon/timed-plan.json) gives the original and extended ceilings the same seven seconds per primary decision. The 57 positions include the original 24 supported references, 16 additional studies and the last position of each of the 17 games still running at the cap. Run each position three times per ceiling per pace with the book off. A depth counts if at least two timely worker decisions reach it. Keep the actual submission on an interrupted deeper search and the depth of its last complete comparison separate.

### 3d.3j.4a · Completed decisions on the desktop

[Checked trial](../../tools/dupre_engine/horizon/timed-results.json) on the Intel development Mac with the book off. The real worker submitted all 684 decisions within seven seconds. Each row has three runs of each of the 57 boards. Count a depth only if the controller received at least two timely results with that many **completed primary decisions**. The two boards below five in every arm were immediate wins at one. Prompt choices, proof work and the unfinished next iteration add no depth.

| Pace and ceiling | ≥5 | ≥7 | ≥8 | ≥10 | ≥15 | 20 | Median | p95 | Total wait |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Maximum 7 | 55 | 48 | 0 | 0 | 0 | 0 | 300 ms | 6.72 s | 261.12 s |
| Maximum 20 | 55 | 52 | 40 | 22 | 14 | 1 | 6,712 ms | 6.74 s | 1,106.54 s |
| Balanced 7 | 55 | 43 | 0 | 0 | 0 | 0 | 244 ms | 2.91 s | 107.02 s |
| Balanced 20 | 55 | 43 | 25 | 17 | 10 | 0 | 824 ms | 3.95 s | 201.60 s |

| Position group | Boards | Maximum 20 at ≥8 / ≥10 / ≥15 | Balanced 20 at ≥8 / ≥10 / ≥15 |
|---|---:|---:|---:|
| Supported references | 24 | 12 / 5 / 0 | 7 / 3 / 0 |
| Of those, development middlegames | 6 | 1 / 0 / 0 | 0 / 0 / 0 |
| Additional Wraith pursuits | 8 | 8 / 8 / 8 | 8 / 8 / 8 |
| Additional Classic endings | 8 | 8 / 8 / 6 | 8 / 6 / 2 |
| Positions at the 120-action game cap | 17 | 12 / 1 / 0 | 2 / 0 / 0 |

The one twenty was a constructed blocked-pawn ending with four pieces. White's three results were 18, 20 and 20. All 16 extra studies reached at least ten at Maximum. Only one of the 17 unfinished games did. The six supported middlegames reached at least six in all four conditions by the two-of-three rule. One Maximum 7 run on Grant 27 completed just two. The two unsupported middlegames sit outside this panel. No representative middlegame rate follows from the 57 boards.

Maximum improved the reliable depth on 44 boards and Balanced on 25. Neither lost depth by that measure. A higher ceiling cannot itself make the seven-ply prefix cheaper. Only 40 of those 44 actually exceeded seven. Four gained a level within the original ceiling as timings varied. Maximum 20 hit the clock in 163 of 171 decisions and spent 4.24 times the total wait of Maximum 7. The longest commitment was 6.836 s. The [batch diagnostic](../../tools/dupre_engine/horizon/clock-gaps.json) found gaps of about 1,200 s and 25 s beyond recorded decision times in the first blocks of Maximum 7 and Balanced 20 respectively. The two-ply Grant 27 result came from the first of those. The timing evidence cannot identify the cause. Both blocks remain in the table. Neither belongs to Maximum 20. These are recorded waits through submission, excluding animation. They cannot establish sustained performance under load.

The review reconstructed 353 distinct worker requests and compared 384 shared board-and-depth results. Godot replayed 509 forecasts through 3,244 commands and examined 1,830 immediate outcomes. No prompt mismatch, emergency move or immediate loss appeared on this panel. The two Maximum arms used a better comparison from an unfinished iteration two and six times respectively. The table credits only the last completed iteration.

At Maximum, ten boards produced a different set of submitted actions, but on five of those the two sets overlap. Balanced changed five with no overlap. Both paces completely changed the same five boards, two mirrored pursuits, two mirrored pawn studies and one Classic–Necromancer game. A change in the action can also come from a better comparison during an unfinished iteration. Count each unique disagreement in [3d.3j.4b](../../tools/dupre_engine/horizon/clock-opposition.json), keeping the repetitions visible. The reviewed [Cannon defense](#3d3j5a--a-defense-at-nine) belongs to a separate test.

**Decision.** Keep the playable cap at seven. After fresh opposition, test selective extra time for decisions that can still change, including short tactical races. Compare to both the seven-ply control and the longer trial. Preserve the last completed decision and count every missed improvement. Limit extra waiting when a proven result already settles the choice.

Run [time_dupre_extended_depth.py](../../tools/time_dupre_extended_depth.py) once per fresh timing directory and use [check_dupre_extended_clock.py](../../tools/check_dupre_extended_clock.py) to reconstruct the searches and replay the results independently.

### 3d.3j.4b · What did the extra time buy?

The [review](../../tools/dupre_engine/horizon/clock-opposition-checked.json) took all ten different pairs of submitted actions on the 57 boards. All ten arose on Maximum. Balanced repeated five of them. From the 20 actual successor positions an independent run of the Openings engine searched at five, six and seven. After each distinct reply it searched afresh at six and seven, using the best reply found against each move. There were 23 replies and 106 searches. Godot checked 301 lines through 1,274 commands. No move newly exposed an immediate defeat or worse king damage.

| Different decision | Advantage of the higher ceiling after a reply and seven more plies | Interpretation |
|---|---:|---|
| Grant 27 | 0 | One short control in a batch with a clock gap. Both engines played g2–g3 at six. |
| Slime 27 | +10 | The higher ceiling had already chosen c5–b6 in the unfinished seventh. The seven-ply player could also find it. |
| Fork 14 | +40 | Both stopped at six. An exact comparison during the seventh put the queen on c7. The control also found this move once. |
| Later Wraith pursuit, both colors | 0, 0 | [Both choices lose at fourteen](#3d3j2b--the-four-changed-moves). This shorter review cannot see that far. |
| Two passers, both colors | +80, +80 | The pawn promotes first. The other promotes in reply. The [longer review](#3d3j2b--the-four-changed-moves) had both level by eleven. Check the exact outcome independently. |
| Necromancer mirrors | 0, 0 | One different answer came from a complete eighth iteration and one from a partial comparison. |
| Classic against Necromancer | 0 | Both paces changed from d2–e2 to d2–a2. The change at eight held at nine without an established gain. |

Values are evaluations for the original mover. Ten is a pawn. No pair favored the same choice strictly at every review depth. The three changes on the supported references were available within the original ceiling. The extra depth in the [separate Cannon case](#3d3j5a--a-defense-at-nine) has stronger evidence of value than any of these apparent gains.

**Decision.** Test a limited extension through nine for the known Cannon defense. Keep the seven-second deadline, the existing seven-ply player as control, and the twenty-ply build as a diagnostic. Use the old clock traces to estimate how many expensive eighth iterations can be avoided. Recheck the chosen policy with the actual controller.

### 3d.3j.4c · What would a shorter extension cost?

[Projection](../../tools/dupre_engine/advanced/budget-checked.json) from the [same worker logs](../../tools/review_dupre_budget.py) across the 57 boards and the four last defenses. There were 366 submissions at the twenty-ply setting, both paces and all three rounds. The table uses the 342 on the main panel. Count a board once it meets the threshold in two of three rounds.

| Rules on the same traces | Total search seconds for 171 trials | Median ms | Reached 7 | Reached 8 | Reached 9 |
|---|---:|---:|---:|---:|---:|
| Maximum through seven | 252.0 | 316 | 52 | 0 | 0 |
| Maximum through nine whenever possible | 644.8 | 6,699 | 52 | 40 | 26 |
| Maximum through twenty | 1,105.4 | 6,705 | 52 | 40 | 26 |
| Maximum with forecast from seven, cap nine | 275.7 | 651 | 52 | 25 | 22 |
| Balanced through seven | 113.9 | 206 | 43 | 0 | 0 |
| Balanced through nine, forecast from five | 136.0 | 474 | 43 | 25 | 22 |

Use the logged end of the last admitted comparison, including a real interrupted attempt if admitted. These are search time estimates. They omit other controller costs and cannot predict the cost of changing the engine. The direct seven-ply attempts in **4a** were separate runs.

At Maximum each extra comparison after seven must fit an estimate of 1.5 million cumulative transitions. The rule spends about 9% more total search time here. Always trying nine costs about 156% more. The affordable rule gives up four nine-ply boards and two Necromancer move changes relative to trying nine. Both changes drew level on review, including one case where a partial comparison could affect the choice. Keep the two interrupted submissions visible. The median more than doubles even under the affordable rule.

Of the 22 boards reaching nine in this projection, 14 were extra studies, seven were packed references and one was an unfinished game. No board in the six-position middle group even reached eight. In the four additional defenses both settings kept all six nine-ply Kb6 decisions. This is a reason to test the [two profiles](../../tools/dupre_engine/advanced/pace.json) in the worker. A common seventh iteration on the old traces still needs a fresh check for the combined player.

### 3d.3j.4d · A different stopping point for each pace

The [isolated test](../../tools/check_dupre_advanced_budget.py) adds the earliest soft stop to the native worker request. Balanced starts considering cost after five completed iterations, Maximum after seven. The optional mode is off without a positive target. All 587 previous outcomes reproduced exactly with the original requests, including book choices. The test rejected 14 malformed inputs and exercised 21 forecast thresholds and 14 hard work cutoffs.

[Actual calculations](../../tools/dupre_engine/advanced/pace-checked.json) on the original search with the enlarged ceiling. Both the 57 positions and the four defenses get up to six million transitions each, with the opening book and wall deadline disabled. An estimate controls whether the next level starts. A soft target can be exceeded.

| Run | Total transitions | Reached seven | Reached nine | Stopped for cost | Hard cuts | Of those, partial comparisons |
|---|---:|---:|---:|---:|---:|---:|
| Always try nine | 209,753,530 | 53 | 28 | 0 | 31 | 2 |
| Maximum | 83,605,613 | 53 | 24 | 29 | 6 | 1 |
| Balanced | 33,353,933 | 46 | 24 | 35 | 0 | 0 |

Two immediate wins in each row finished at one and count separately from ordinary depth. On the main 57 both profiles reached eight on 25 and nine on 22. They each kept the nine-ply Kb6 defense on the additional Cannon board. Compared with always trying nine, two Maximum moves and four Balanced moves changed. The shared completed iterations and root results agreed exactly. Godot replayed 425 different lines with 1,971 commands and checked 1,716 immediate replies. All 183 submissions passed the immediate safety check. Take these profiles into [the combined player](advanced.md#3d3n3--comparing-players-on-the-board) and measure actual waits.

## 3d.3j.5 · Can extra depth save a game?

The [four-position test](../../tools/dupre_engine/horizon/finishes.json) starts from two confirmed mistakes and two unresolved choices. [Full-game analysis](full-games.md#3d3i5e2--results) found the positions before this search experiment. Keep results separate from the 57-position sample.

### 3d.3j.5a · A defense at nine

At action 90 of the Cannon mirror with Black advice, Black has a rook, bishop and two pawns against a lone king. Yet White has the healthier king, a mortar in flight and immediate contact. There are 80 legal moves. The [offline check](../../tools/dupre_engine/horizon/cannon-checked.json) compares three consecutive completed depths in one unguided search. It also repeats the first eight with a full window for every action. Scores are from Black’s perspective.

| Plies | Normal cumulative transitions | Choice | Rd6 | Hit on b4 | Kb6 |
|---|---:|---|---:|---:|---:|
| 7 | 212,845 | Rd6 | 0 | −10 | −10 |
| 8 | 422,006 | Hit on b4 | −50 | −40 | −40 |
| 9 | 1,084,539 | Kb6 | ≤ −999,990 | −999,990 | −60 |

The original rook move and the eight-ply attack both give White a forced win by action 99. Kb6 can resist through that point. Godot checked all 310,452 commands in the certificate from the position after Kb6 and a further 1,434 after hitting b4. It replayed all ten distinct iteration lines. At nine the search used a terminal witness one further action along the losing alternatives. It earns nine completed plies. A defense beyond the deadline, and the player's ability to find all the later moves independently, are separate questions.

The next check uses three attempts at each pace and ceiling. Reuse a previously checked verdict only on the same settled board. Include all distinct new actions in the independent search for a win through the same deadline. A result on these selected defenses carries no win-rate estimate.


### 3d.3j.5b · The defense on a real clock

[Forty-eight decisions](../../tools/dupre_engine/horizon/last-defenses.json) · Three repetitions per ceiling and pace on each of the four positions. All came from the worker, within budget, with matching full submissions. Godot verified 31 lines and 161 commands. The previous finish serves as the time horizon for a defense. These are four selected positions with repeated timing.

| Position | Ceiling of seven | Ceiling of twenty | What happened |
|---|---|---|---|
| Cannon mirror at 90 | Rd6, seven | Kb6, nine Balanced and ten Maximum | All six Kb6 runs avoided forced defeat by 99. All six Rd6 runs allowed it. |
| Cannon–Slime at 102 | Kb7, seven | Kb7, nine and ten | All 12 allowed defeat by 107. [Changing the Split response](full-games.md#3d3i5e5d--defense-in-real-play) helped at seven. |
| Quarterly mirror at 64 | Bishop h1 to c1 at six on Balanced. Grant rook on Maximum at seven. | Same | The bishop move loses. The grant remained open after a fresh ten-million-transition challenge. |
| Quarterly mirror at 74 | Pawn h7 to c2, seven | Same at seven and eight | All 12 allowed the original forced finish. The existence of an earlier defense remains open. |

For Cannon at 90, Balanced found Kb6 in 732–866 ms, Maximum in 6,711–6,725 ms. Across these four positions the higher cap took the Balanced median from 191 to 698 ms and Maximum from 193 to 6,710 ms. A larger allowance has a real cost even when it improves one decision. Use the [57-position study](#3d3j4--put-both-search-limits-on-the-clock) to decide how to spend it.

### 3d.3j.5c · Do both sides follow through?

[Eight segments](../../tools/dupre_engine/horizon/cannon-games-checked.json) started before Black's action 90. Both sides used the actual controller with no opening advice, independently selecting a ceiling of seven or twenty plies. Godot verified 778 forecast lines and 3,425 commands. All 120 decisions reached the board inside seven seconds, with no emergencies. The last action studied is 113.

| Black ceiling | White ceiling | Maximum | Balanced |
|---|---|---|---|
| 7 | 7 | White won at 99 | White won at 99 |
| 7 | 20 | White won at 99 | White won at 99 |
| 20 | 7 | Still playing after 113 | White won at 109 |
| 20 | 20 | White won at 105 | White won at 109 |

Every seven-ply Black played Rd6 and lost at 99. With room to go deeper, all four played Kb6 and survived the original deadline. Three later lost. The first defense buys time. The continuation with no finish gives no evidence of a draw or a win.

The 33 Maximum decisions at the higher ceiling had a median wait of 6.71 seconds, with 25 taking over six seconds. The 35 Balanced decisions there had a median wait of 513 ms. The positions and lengths differ after play diverges. Use the matched clock comparison for performance claims. The wait on Black's action 104 at Maximum motivated the next study.

## 3d.3j.6 · When the loss is forced

The [proposed stopping rule](../../tools/dupre_engine/horizon/delay.json) needs two independent demonstrations. If the search predicts a loss in four actions, show that the opponent has a winning plan within four against **every** defense. Then show that the selected defense can keep the game going through three against **every** reply. Only both together justify ending the search with this move. In particular, reaching a losing line at the end of ordinary search is insufficient.

Try once after a completed comparison for a loss in two to six actions. Spend at most a quarter of the work already used, bounded between 64 and 65,536 transitions and charged to the existing deadline. Keep the last completed comparison if interrupted. Defer cases that need the proving side to pick a prompt answer. Allow all opposing prompts. The proof covers the submitted defense and optimal future choices. It does not guarantee that the player will find them on later turns.

Check the complete trees with Godot from public states. Measure both successful and unsuccessful attempts on the real clock. An earlier stop earns a proof of longest resistance and just the ordinary completed depth.

### 3d.3j.6a · How far to try?

The [first test](../../tools/dupre_engine/horizon/delay-checked.json) covered 587 regression requests plus 72 potentially losing turns from the 24 original games and eight Cannon continuations. These represented 52 distinct game requests. The seven attempts on the regression set had no effect on the selected move. Of 29 distinct attempts in the game sample, three proved the bound, all with one enemy reply remaining. The other 26 resumed the ordinary search. Every primary move was preserved.

| Match, action | Previous work | With proof, including both bounds |
|---|---:|---:|
| Minotaur mirror, 110 | 3,698 | 44 |
| Classic–Necromancer, 69 | 236,334 | 92 |
| Cannon–Slime, 106 | 24,593 | 79 |

Godot verified 35 proof commands ending at 20 leaves and checked 121 forecast lines. The instrumented build covered 436 deadline cuts, 436 cancellations and 80 work limits. These include 42 cut points inside the new check and four just before publication. Neither a partial proof nor a new budget was available after interruption.

The most expensive example remained. Black on action 104 of a Cannon continuation has 51 legal actions. Visiting each and one winning reply already costs 102, before confirming that the proposed defense survives the first action. The first allowance was only 64.

### 3d.3j.6b · Size the check to the board

The [revised rule](../../tools/dupre_engine/horizon/last.json) tries only losses in two primary actions. Reserve a minimum of four commands per legal move plus one, still capped at 65,536, and subject to all normal limits. Repeat the same comparison. On the real clock include every position where it tried, even if it failed.

The [fixed-work replay](../../tools/dupre_engine/horizon/last-checked.json) left every one of the 587 regression reports unchanged. Of the same 52 distinct game requests, the revised rule tried ten, proved all ten and kept all 52 moves. The ten requests came from nine different public boards and included 14 recorded decisions. Work on the ten fell from 13,945,462 to 2,218 simulated commands. Most of the saving comes from a few expensive searches. This is a deliberately selected sample of forced losses.

The 51-move Cannon position took 309 commands, down from 11,571,846. Of the 309, exactly 103 proved both bounds. Godot checked 703 proof commands over all ten pairs, with eight prompts and 363 leaves. All 50 additional budget cuts agreed between normal and instrumented builds. At the exact cost the proof appeared. Cutting one command earlier preserved the completed search without the claim.

### 3d.3j.6b · Waiting for the last defense

The [controller trial](../../tools/dupre_engine/horizon/delay-clock.json) covered every board on which the proof was attempted. Both engines could search to twenty. We repeated each of nine boards twice at each pace. All 36 paired decisions agreed, with time saved on every one.

| Pace, 18 comparisons each | Median before | Median with proof | Total before | Total with proof |
|---|---:|---:|---:|---:|
| Maximum | 6,711 ms | 13.77 ms | 120.799 s | 0.246 s |
| Balanced | 471 ms | 15.02 ms | 10.448 s | 0.256 s |

All 72 worker submissions arrived by the deadline. Every one still allowed a winning reply. On all 36 new searches the worker proved both that the selected move would survive the first action and that no defense survives the second. Godot replayed 18 distinct pairs of certificates with 1,156 commands and 600 leaves, including 16 prompts. The repeated clock runs reuse the same proof inputs within each pace. This is a gain in pacing on selected forced losses only. Keep the proof for the integration test. If either bound fails, the ordinary search must continue within the original limits.

After the [fixed comparison](../../tools/check_dupre_delay.py), time with [time_dupre_delay.py](../../tools/time_dupre_delay.py) and independently replay with [check_dupre_delay_clock.py](../../tools/check_dupre_delay_clock.py). Use the same game records and revised rule in both steps.

## Reproduce

Use a separate scratch folder for each output. Start from the [193-board baseline](engine.md), the [screened book](repertoire.md#reproduce) and the independent [proof solver](planning-return.md). The finder must match its own source build. The later book changes do not alter the referee. Run from the project root, supplying the same Godot binary and the corresponding `DUPRE_ENGINE_SOURCE` if using a restored historical solver. Compare each result with its archive before using it as the next input.

```sh
python3 -B -u tools/build_dupre_horizon.py --godot "$GODOT" --book "$BSCREEN" --out "$HBUILD"
python3 -B -u tools/check_dupre_horizon.py --godot "$GODOT" --baseline "$SB" --book "$BSCREEN" --direct "$BMARK" --trial "$HBUILD" --out "$HQUALIFY"
python3 -B -u tools/run_dupre_extended_depth.py --baseline "$SB" --book "$BSCREEN" --trial "$HBUILD" --out "$HTRIAL"
python3 -B -u tools/check_dupre_extended_depth.py --godot "$GODOT" --baseline "$SB" --book "$BSCREEN" --trial "$HBUILD" --source "$HTRIAL" --out "$HGRADE"
python3 -B -u tools/review_dupre_extended_depth.py --godot "$GODOT" --baseline "$SB" --book "$BSCREEN" --trial "$HBUILD" --source "$HTRIAL" --grade "$HGRADE" --finder "$FINDER" --out "$HPROOF"
python3 -B -u tools/check_dupre_survival.py --godot "$GODOT" --grade "$HGRADE" --finder "$FINDER" --out "$HPASS"
```

The [regression tests](../../tools/test_dupre_extended_depth.py) also check corrupted bounds, the unchanged seven-ply prefix, cost accounting and evidence provenance.
