# Dupré • Restoring the opening repertoire

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Design principles](../../AI_DESIGN_NORTH_STAR.txt) · 23 December 2026

**Give the strongest player an opening preference and a tactical veto.** An opening is a suggestion on the current board. A player can start with the same family twice, take a different branch in response to the opponent, and leave theory early if the position demands it. We use the existing repertoire and opponent policy. The campaign and installed Dupré Lab retain their previous behavior.

## 3d.3i.1 · What is in the book?

The [runtime book](../../assets/data/openings/dupre_openings_runtime.json) contains 48 families. The [original player](../../scripts/ai/dupre_ai_brain.gd) draws a compatible family uniformly and then chooses among acceptable moves within it. Several families have multiple eligible first moves. Counting the families that contain a move would overstate its frequency.

| First move | Eligible families | Chance for White | Distinct Black replies | Through the new check | Original Black probability retained |
|---|---:|---:|---:|---:|---:|
| e4 | 26 | 47.74% | 11 | 9 | 94.23% |
| d4 | 22 | 34.20% | 9 | 9 | 100% |
| Nf3 | 11 | 9.90% | 4 | 4 | 100% |
| c4 | 6 | 5.03% | 11 | 8 | 87.12% |
| f4 | 1 | 1.04% | 8 | 1 | 12.50% |
| b3 | 1 | 1.04% | 7 | 7 | 100% |
| b4 | 1 | 1.04% | 10 | 10 | 100% |

Classic mirrors. White retains all seven first moves in the experiment. The probability column for Black measures how often the original proposal would pass the new test if the opponent played the listed move. The ordinary search can choose any legal move after a rejection. In the original book Black replies ...e5 to e4 with probability 50%, and ...Nf6 to d4 with probability 52.92%. A seed makes a particular selection repeatable.

**Coverage.** The [protocol](../../tools/dupre_engine/repertoire/protocol.json) used the game's ordinary board presets for all 64 ordered pairs of the eight supported kings. We included every White start and Black decisions after e4 and d4, plus Black replies to the other five first moves in Classic mirrors. All 197 positions passed the existing opening compatibility check. With seed 90210, the original policy made a proposal on 173 and prioritized Wraith pressure on all 24 others. The median for the original proposal work including the tactical map was 12 ms when it selected a move and 87 ms on those Wraith decisions. The 197 positions share most of their layout.

**Check all recommendations.** We matched the family descriptors, legal paths and actors against the game and compared 39,996 search entries to complete root tables. Across 1,768 distinct direct suggestions on their respective boards, the regular alpha-beta search returned 1,639 upper bounds at four and 1,575 at five. Of these, 695 and 525 respectively had the same numeric value as the winner but a worse score when fully checked. A cutoff can prove a move cannot be better and leave open whether it is worse. Use an exact comparison before treating a move as tied.

**Independent rules.** Including ten additional search leaders, the pure game checked 52,044 replies and 52,075 outcomes with prompts. No direct king damage or defeat at this horizon. On 134 candidates the opponent could take a pawn's worth. Counting the first material swing as a certain loss would reject ordinary exchanges and gambits. Another 1,816 engine forecasts covering 6,250 primaries replayed successfully.

[Direct results](../../tools/dupre_engine/repertoire/direct.json) · [Original controller survey](../../tools/dupre_engine/repertoire/probe.gd) · [Pure replies](../../tools/dupre_engine/repertoire/cover.gd)

### Challenge the approval rule

For every Classic recommendation and the ten extra leaders, let the opponent reply with five, six and seven more plies. This gives 77 initial choices, with different defenses in 31 cases. Settle all 109 distinct responses and renew the original side's search with six and seven more plies. The equal-horizon continuation matched the value every time. The longer fresh forecasts sometimes changed the ranking. These are conditional comparisons with a shared evaluator. No forced result follows from an ordinary score difference.

| Allow a suggestion if… | Classic suggestions kept | Best later score in set | One pawn behind | Two pawns behind |
|---|---:|---:|---:|---:|
| No added test | 67 | 40 | 26 | 1 |
| Tied for first at four | 38 | 23 | 14 | 1 |
| Tied for first at five | 33 | 23 | 10 | 0 |
| First at five or six, close at previous depth | **55** | 32 | 23 | 0 |

For each candidate, use its worst renewed seven-ply score against the observed replies. Compare to the best such result for that board among the recommendations and additional search choices. Every number is in evaluation units, with ten points to a pawn. The choices and these exploratory cutoffs use the same development set. Test actual play separately.

- After **1.b4 Nc6**, ...Nc6 was tied through six plies. At seven, 2.b5 chased the knight and the choice trailed the leading move by 20 points. After renewed play against both 2.b5 and 2.c3 the deficit relative to ...e6 was ten. No proven knight loss.
- After **1.c4 b5**, ...b5 tied at four. It trailed at five, six, seven and eight. The renewed challenge put it two pawns behind the best alternative tested. Keep this negative example.
- After **1.f4**, the approval rule kept just one option. This is the largest loss of variety. Preserve the full record and test a longer look before widening the rule.

[All 109 responses](../../tools/dupre_engine/repertoire/defenses.json) · [Search comparison](../../tools/dupre_engine/repertoire/screen-results.json). All 1,302 distinct conditional lines matched the rules across 5,208 commands.

## 3d.3i.2a–b · Suggest, verify, then commit

1. Use the live family and policy, including urgent wins, defenses, valuable pieces, king abilities and imminent hazards. Observe the opponent's actual move. A ticket works on a private opening session and saves the tentative random draw. A canceled thought leaves both unchanged.
2. Pass one ordinary legal move to the worker. At four through six plies search this command first with a full window if it remains eligible. Compare every legal root at each depth. A faster proven win takes priority.
3. Allow a shortcut only when the proposal leads at five or six and was within ten points at the previous depth. Both scores must be exact. Exclude a refuted, compound or near-terminal line. Give the normal budget to positions after exchanges. Missing and declined proposals keep the regular deadline.
4. Recheck the submitted action against the current model, including the full path. Only execution can advance the family. A matching recommendation that the ordinary search also selects after declining the shortcut counts against the seven-move ceiling. Report a shortcut as a book choice with zero depth credit. A normal search retains its own result.

**Why the full armies check matters.** The first [patch](../../tools/dupre_engine/repertoire/early.diff) accepted Rb8 at five in the constructed four-piece Slime ending engulf.4. The engine saw +260 instead of finding its forced win in seven. The real repertoire would never begin on that board. Once a family is already active, however, exchanges are possible. The [revised shortcut](../../tools/dupre_engine/repertoire/screen.diff) checks the original complement of standard pieces for both sides. The right king move now wins even with Rb8 supplied as advice. Retain [the failure](../../tools/dupre_engine/repertoire/early.json) as a regression.

**Verification.** All 214,747 root entries agreed with the reference under the new ordering. Across all 1,768 proposals on full starts, 1,096 passed at five, 495 at six and 177 continued normally. Both patches had exactly the same opening results and replayed 4,412 lines with 19,844 commands. The [revised player](../../tools/dupre_engine/repertoire/safety.json) also preserved 27 packed results including three unsupported cases and the 31 forced plans with the book disabled. Injecting poor recommendations on the 55 supported cases preserved the wins. Eight hostile suggestions could have led to avoidable immediate losses. All 23 invalid requests were rejected. The regular and sanitized drivers agreed on 37 interruptions and boundary completions.

**Controller ownership.** All 52 tests matched at Maximum and Balanced. Held thoughts and active searches were interrupted by changing modes, side, pace, book setting, seed, brain, ticket or board. Cancellation and retry kept the same recommendation. Eight successful submissions, no obsolete submissions. The first transport check rejected a JSON depth of 5.0, which Godot treats as a float. The fixed version accepts exact integer-valued depths, rejects 5.5 and checks the first root again before allowing a book result.

[Protocol](../../tools/dupre_engine/repertoire/screen.json) · [Controller](../../tools/dupre_engine/repertoire/opening.gd) · [Ownership record](../../tools/dupre_engine/repertoire/ownership.json)

## 3d.3i.2c · First decisions under the real clock

A staged controller started fresh on each of the 197 positions at each pace with seed 90210. Another 12 positions at each pace received the same search with the book disabled. Measurement ends at submission to the board. No animation, loading or presentation delay. [Plan](../../tools/dupre_engine/repertoire/first.json) · [Recorded decisions](../../tools/dupre_engine/repertoire/first-results.json)

| Per pace | Maximum | Balanced |
|---|---:|---:|
| Approved moves at five and six | 112 + 59 | 112 + 59 |
| Wraith pressure took priority | 24 | 24 |
| Search chose a different move | 2 | 2 |
| Median time on approved moves | 67 ms | 61 ms |
| Longest of 197 moves | 5.62 s | 672 ms |
| Eight Classic decisions, off → on | 3.834 → 1.435 s | 4.007 → 1.422 s |
| Four Wraith decisions, off → on | 10.651 → 10.941 s | 1.257 → 1.469 s |

The book suggested ...Nf6 in both the Réti response to c4 and the Bird response to f4. Both paces went with ...a6 and ...e6 respectively. The original controller and staged player agreed on all families, proposals and overrides. Wraith chose the same actions with and without the book on all paired checks. Proposal work on those 24 positions took a median of 91 and 90 ms on the main thread and up to 178 ms. Profile the expensive override before desktop use.

All 418 submissions were on time without an emergency substitute. The independent rerun matched all 410 distinct searches. The pure game replayed 1,120 distinct forecasts and 3,800 commands. On 203 distinct board and decision pairs, 5,712 replies yielded 5,715 outcomes including prompt answers. No immediate defeat or loss of king health. These starts give no evidence of sustained improvement in play. Test whole sequences and return to recorded cases separately.

## 3d.3i.3a · Two players at the board

Each game ran for 16 primary actions. Both controllers received the same starting seed and their own search clock. This is a test of how they open a game, with no scoring of wins for completing a line. [Protocol](../../tools/dupre_engine/repertoire/mirrors.json) · [Move-by-move results](../../tools/dupre_engine/repertoire/mirrors-results.json)

| Pairs with the same seed | Starts per condition | Book | Total wait | Median | Rook moves | Repeated rook moves | Minors developed |
|---|---:|---|---:|---:|---:|---:|---:|
| Balanced, all eight mirrors | 8 | Off | 102.29 s | 617 ms | 11 | 4 | 20 |
| Balanced, all eight mirrors | 8 | On | 73.27 s | 432 ms | 2 | 1 | 19 |
| Maximum, Classic and Quarterly | 2 | Off | 113.95 s | 1.60 s | 0 | 0 | 9 |
| Maximum, Classic and Quarterly | 2 | On | 103.47 s | 2.16 s | 3 | 1 | 5 |

Each side played eight moves. Count every primary rook move, including a capture. Repeated use means the same rook moved earlier. Count distinct starting knights and bishops that landed away from home. Neither attack nor defense makes a repeated move inherently bad. Few examples and different positions after the first divergence limit this comparison. The Balanced player spent 28% less time, but development showed no improvement. In the two Maximum mirrors total time was lower while the median rose. Classic took 15.14 s without advice and 20.59 s with advice.

**Variety.** With seed 90210 the eight Balanced mirrors produced only three distinct sequences at four plies with the book and five without it. The family draw is intentionally reproducible. With seven seeds each, the Classic and Quarterly players showed seven distinct lines apiece at four and eight plies. White's distribution in both samples was four e4 and three d4. The two kings sometimes followed identical openings. A human who wants variety should allow a fresh seed each game.

**What kept the player in the family?** The 28 book-enabled games include 10 paired starts, 12 additional seeds on repeated matchups and six mixed games. Across their 448 moves there were 252 actual recommendations. The search approved 136 early at a median of 111 ms and picked 24 more after continuing normally. It chose another move 92 times. Of the 160 matches, 98 were recovery moves from the same family after the direct sequence ran out. Of 56 players, two reached the ceiling of seven, 12 left recovery when a pawn attacked a minor, ten lacked a legal continuation and 32 still had an active session. All retained one family.

**Remaining reversal.** In the paired sample one Slime knight and one Necromancer bishop retraced their paths on the next turn, each under direct attack. In the extra Classic game at seed 19, Black played ...Ra7, ...Rg8, ...Rh8 on successive turns, then ...Nc6. The h-rook returned without a direct attacker. Both horizontal moves rejected other opening advice after a full seven plies. Test the entire set of exact leaders here. The remaining problem reaches ordinary search.

**Tactical and time limits.** The independent game model verified 558 distinct board and move pairs, 20,314 replies, 1,276 prompts and 24,135 resulting leaves. No immediate forced loss. King damage remained possible on four moves in Quarterly mirrors, none of them shortcuts. Three of those moves occurred in the same game. Keep those exchanges for follow-up. Neither self-play nor a short tactical check determines the value of giving up a hit point.

All 608 moves used the worker. All 40 actual prompt answers met the clock. One move missed the seven-second commitment target. At ply 13 of the Maximum Quarterly game with the book enabled, the six-ply decision was ready after 6.997 s and the board committed at 7.135 s. The proposal matched the search. This was a normal search timeout, separate from the 136 shortcuts. Using the recorded work limits the standalone checker reproduced all 584 distinct searches. The pure game replayed 3,293 forecasts covering 12,454 commands and 258 grant choices.

## 3d.3i.3b · The time between clicks

**Preparing a recommendation.** The worker runs in the background. Preparing its question still takes time on the game thread. We replayed 197 starts and 448 book-enabled turns, including positions where there was no longer a book move. Three passes on each of the 24 Wraith starts gave 693 comparisons. Preserved every proposed move, decision to bypass the book, family and random state. [Paired timings](../../tools/dupre_engine/repertoire/preparation.json) · [Plan](../../tools/dupre_engine/repertoire/latency.json)

| Main-thread work | Samples | Previous median | Revised median | Revised maximum |
|---|---:|---:|---:|---:|
| Wraith starts | 72 | 88.23 ms | 7.11 ms | 10.26 ms |
| Wraith in play | 22 | 59.86 ms | 8.51 ms | 42.78 ms |
| Free Quarterly grants | 27 | 133.21 ms | 8.22 ms | 11.05 ms |
| Other starts | 173 | 11.19 ms | 10.97 ms | 50.34 ms |
| Other play | 323 | 13.02 ms | 12.82 ms | 67.08 ms |
| Inactive | 76 | 0.004 ms | 0.006 ms | 0.030 ms |

The Wraith availability answer is constant on one unchanged board during one proposal. Reusing it reduced the median scan count at the start from 91 to three. The result expires before the next decision. On a free Quarterly turn one acceptable grant with the existing policy score of at least eight is enough to bypass opening advice. Stop as soon as one qualifies. The worker still chooses the action. All 27 such cases now name the free grant as the first reason. Previously 23 reported a tactical override and four reported a high-impact ability. The order of pieces can change which reason is found first on reload. Five preparations still took over 50 ms. Retain these for frame-time work.

**Handing over the move.** The four slow Quarterly positions each had three [paired replays](../../tools/dupre_engine/repertoire/latency-results.json) in different orders. With either setting all 12 turns reached six plies, stayed under seven seconds and used the worker. Each pair agreed on the move. At two of the four positions both versions changed the original choice with extra work on the incomplete seventh ply. All shared completed iterations agreed. The independent game model checked 248 reply outcomes on the four resulting decisions.

| Time held for delivery | Median to board | Longest wait |
|---|---:|---:|
| 125 ms | 6.891 s | 6.897 s |
| 300 ms | 6.714 s | 6.719 s |

Adopt the 300 ms allowance for the desktop trial. It costs up to 175 ms of search on long decisions and cannot guarantee a deadline on a suspended game. When a frame arrives late, check whether the current worker has already finished before cancelling it. In a separate induced deadline test that kept d4 instead of the emergency a3. Both versions rejected obsolete jobs after a seed change or cancellation. Test on a rendered board before release.

## 3d.3i.3c.1 · On the first seven games

The [original playtest](first-preview-review.md) included seven games with a human playing White. We restored the observed earlier commands before each of Black's first eight decisions where available, plus five later moves. We checked the reconstruction against 70 turns from games with a known opening history. The player received neither comments nor future moves. The [protocol](../../tools/dupre_engine/repertoire/recordings.json) and [results](../../tools/dupre_engine/repertoire/recording-results.json) identify the exact inputs. No new exports entered this study.

| Balanced | Positions | Chose a different move from the recording | Book shortcuts | Median | Total |
|---|---:|---:|---:|---:|---:|
| Off | 55 | 23 | 0 | 834 ms | 47.24 s |
| On | 55 | 29 | 16 | 455 ms | 33.76 s |

With the same seed the two settings differed on 18 boards. With advice every game diverged at Black's first move. Without advice two games reached Black's second decision on their actual earlier line. Later results answer what the player would do *if handed that board and history*. There is no claim about how a full game would have gone.

- **Repetition.** The original preview began all seven games with …Nc6. Across seven seeds per game the book now chose nine different first moves over 49 trials. …e5 was most common at 22, …d6 followed at ten. None chose …Nc6. With the original …Nc6 supplied, none of the 28 book responses on the four …Rb8 boards repeated that rook move. Neither did any of the four controls. Some games have the same start, so these are correlated observations.
- **Tactics.** Both settings kept the first game's …Nxc2, retained …Rg8 on frame 20, chose …Ng4 instead of the corner ability at 22, and retained game two's …Rc8 at 58. Both played …Rc8 then …Rb8 on game four's frames 22 and 24, replacing the recorded …Nxd4 with a reversal. Opening recovery had ended. These are still search and judgment questions.
- **A reason to challenge the result.** On Cannon 6.4 the control reached seven and chose …e6. Advice proposed …e5. The worker rejected it, reached six and played …a6. An unsuccessful proposal can still change work at a fixed budget. Test all 66 played options on the 18 contested boards under [renewed defense](../../tools/dupre_engine/repertoire/recording-defense.json).
- **Safety.** All 194 submissions met the clock with no emergency. Replayed 108 distinct searches, 437 lines and 1,904 commands. Of 99 distinct board and move pairs the game checked 3,970 replies, 170 prompts and 4,484 outcomes. No immediate defeat or king damage. The worst one-reply material change differed on six paired decisions, three up and three down. This test cannot settle the longer-term value of a sacrifice.

## 3d.3i.3c.2 · Vary the defender

We tested all 66 observed choices at the 18 boards where the decisions differed. From the position after Black's move, White received five, six and seven plies with no book advice. This produced 105 different first responses. After each actual response, Black received six and seven fresh plies. Every six-ply control reproduced the seven-ply defense at the same horizon. For the last comparison take Black's worst score among the replies at the longer horizon. The pure game replayed 1,127 lines and 4,898 commands, including 212 grants. [Protocol](../../tools/dupre_engine/repertoire/recording-defense.json) · [Full results](../../tools/dupre_engine/repertoire/recording-resistance.json)

| Black's renewed score relative to the no-book move | Higher | Equal | Lower |
|---|---:|---:|---:|
| 18 disagreements at seed 90210 | 1 | 14 | 3 |
| First replies, all seven seeds | 1 | 48 | 0 |
| Second replies given the recorded …Nc6, all seven seeds | 0 | 32 | 17 |

The rows overlap. The second-turn results all depend on supplying an earlier move the book player would have declined. None of the first replies lost ground in the last comparison. These scores use one shared evaluation and a small set of responses. They are weak evidence about who would win.

- At Cannon 6.4, …a6 and …e6 were level at the last two horizons despite the initial depth loss. White had an active ability available against either. The deeper comparison did not demonstrate a missed win.
- At Necromancer 1.4, …e5 trailed …d5 by ten points at all four horizons. White replied dxe5. The alternative …d6 trailed by 20 at the last one. At Arakne 4.4, …b6 trailed …e6 by ten at all four. Ten points is the material value of a pawn. This scale includes other effects. The same weakness arose under more than one opening family.
- At 7.4, …d5 led by ten, led by ten, fell behind by 20, then trailed by ten. At 7.12 it ended ten ahead of …Rh8. These are reasons to investigate the search conditions instead of rewarding or punishing a move by name.

All 17 lower scores involved a recommendation after a deviation. In one case the search actually refused the advice. Compare the 74 recovery shortcuts and 62 direct shortcuts in the [real opening sequences](../../tools/dupre_engine/repertoire/recovery.json) before tightening the rule.

## 3d.3i.3c.3 · Does recovery work on positions this player actually reaches?

[All 136 early approvals](../../tools/dupre_engine/repertoire/recovery-results.json) in the 38 opening sequences were replayed with and without the proposal, and with a complete seven-ply reference. Both players get the same public state. Compare the chosen move against the full root by settling it and giving the next player five and six complete plies. The reference itself remains fallible. Ten points equal the evaluator's material value of a pawn.

| Shortcut type | Direct | Recovery after a deviation |
|---|---:|---:|
| Decisions / distinct worker requests | 62 / 46 | 74 / 72 |
| Different choice from ordinary search at the same pace | 59 | 70 |
| At the seven-ply reference score | 59 | 44 |
| Behind by 10 / 30 points | 3 / 0 | 28 / 2 |
| Work in millions of commands with the shortcut | 4.96 | 11.97 |
| Work at the original pace without the proposal | 45.63 | 58.07 |
| Would also lead at both five and six plies | 21 | 25 |
| Of those, behind at seven plies | 0 | 4 |

Do not treat the repetitions as independent votes. The two 30-point gaps come from **one** Quarterly Initiative mirror on both paces. On Black’s second turn the Trompowsky recovery …c5 trailed …Nxe4. It was level after five, ten behind after six and thirty behind after seven. Across distinct position and move combinations, three of 42 direct moves and 26 of 68 recovery moves fell short at seven. Both sides kept immediate king safety in the 111 distinct comparisons with different moves. Godot checked 1,560 forecasts, 6,179 commands and 6,176 immediate replies.

A stricter requirement to tie at both five and six would have declined 49 recoveries, including 23 that matched the seven-ply score. It would have prevented this one large disagreement, and removed many direct choices if applied to them too. Require a repeatable advantage against fresh replies before changing the rule. A rejection still costs time. Waiting for a sixth ply can also change the move or consume the remaining margin on Balanced.

### Fresh defense after the shortcut

The [resistance test](../../tools/dupre_engine/repertoire/recovery-resistance.json) gave all 198 distinct successors from disagreements to the original engine with no book or soft target. As in the [quiet opening test](development.md), try the responses from five, six and seven plies. Settle each response and search again at six to check consistency, then seven. Keep the worst renewal for the player whose move we are reviewing. This compares advice with the ordinary move at the same pace. The earlier seven-ply comparison asked whether a shortcut shared the best score at that depth.

| Distinct choices on the original board | Count | Worse / level / better after renewal | Worse throughout |
|---|---:|---:|---:|
| Direct | 42 | 11 / 30 / 1 | 0 |
| Recovery | 68 | 14 / 47 / 7 | 2 |
| Of those, ties at five and six | 25 | 0 / 22 / 3 | 0 |
| Remaining recoveries | 43 | 14 / 25 / 4 | 2 |

The table counts each pair of submitted moves on a given board once. Agreements with ordinary search count as level. Across 111 distinct disagreements at the request level, 73 tied, 30 fell behind and eight improved. Three deficits lasted through all four horizons. The pure game checked 3,360 lines and 13,897 commands from 1,158 searches and 283 defenses. No king kill appeared.

- The Quarterly mirror at both paces is the same …c5 decision. The losses were 10, 30, 10 and 10.
- On the fourteenth primary in Slime versus Quarterly, the Philidor recovery moved f8 to e7. Ordinary search chose a7 to f2. The losses were 20, 10, 10 and 20.

**3d.3i.3c.4 · Proposed comparison.** Keep direct access unchanged for the next trial. For recovery, require a tie at both five and six before ending search early. Compare against simply declining advice after a deviation. Holding a recommendation until six can cost time or still favor a poor move in a tie. Check actual choices, coverage, opening diversity, cumulative waits and the two failures before adopting either policy.

## 3d.3i.3d.1 · Why did the rook come back?

We reopened every move at each depth in the [seed 19 Classic game](../../tools/dupre_engine/repertoire/rook-results.json). The opening suggestion scored +10 at seven plies each time. Every chosen move scored +20. Removing the book made the same four choices. Repeating the search with every move scored exactly also gave the same choices. The rook did not have to return.

| Black's turn | Played | Rejected advice | Unresolved ties at seven | Actual leaders at seven | Still best after one more ply |
|---|---|---|---:|---:|---:|
| 4 | …a6 | …b5 | 18 | 7 | 3 |
| 5 | …Ra7 | …e5 | 17 | 12 | 8 |
| 6 | …Rg8 | …e5 | 17 | 12 | 9 |
| 7 | …Rh8 | …d6 | 17 | 7 | 4 |

“Unresolved” counts the other moves whose upper bound equalled the winner. Exact leaders include the chosen move. We gave White a fresh six-ply search after each of the 38 leaders. Every result agreed with the original seven-ply score. Then White had seven plies. Each played move and …e6 scored zero, the best response-adjusted score at all four positions. At …Rh8, …b6, …e6 and …g6 shared first. All 38 lines left both kings undamaged. Each line was replayed through the actual rules.

At each of these positions …Nc6 scored −10 at six plies. In the last three positions it shared first at seven and trailed again by ten after White's renewed search. Moving a knight every time a rook appears idle would be a risky rule. Test whether earlier consideration of useful quiet moves can resolve true ties, especially when opening a bishop's path, with all previous wins and defenses intact. No hand-authored continuation for this position.

## 3d.3i.4a · The desktop player under test

The separate [desktop candidate](../../tools/dupre_engine/opening-lab/protocol.json) uses the combined planner, screened opening suggestions, faster preparation and the 300 ms delivery allowance. Each side has its own pace and book setting. The player can still give a prompt to a human. A switch from Manual to Off and back preserves the current family and the random state. Opening shortcuts show their family name and are excluded from reported completed search depth. The ordinary game is unchanged.

The first fault sequence left an injected work limit of zero on the persistent controller. The test now undoes the limits it changes. In the complete [headless run](../../tools/dupre_engine/opening-lab/headless.json), 112 actions replayed in the game, including two Wraith rescues, a searched rook grant, an escape for the Slime King and a win verified against 23 replies. Replayed 337 search lines and 1,294 commands. The 64 ordinary experimental turns all used the worker and reached the board within 2.052 seconds on this short panel. Twenty shortcuts took a median 80 ms. The two unsupported examples used regular Dupré and took about 7.01 seconds each. These results exclude presentation time and do not estimate the wait in a full game.

The startup checks rejected [11 damaged builds](../../tools/dupre_engine/opening-lab/invalid.json) before loading the worker, including stale or missing book data. Each disabled the four experimental menu entries and retained regular play. Reconstructing the native player and desktop package from archived revisions reproduced the tested package digest. The [rendered trial and installation](openings.md) passed on the same build.

## Reproduce

From the project root, use an external scratch directory for outputs. Point `GODOT` to Godot 4.5.2, `CSET` at the [combined build](combined-search.md#reproduce) and `FENG` at the original [Lab build](lab.md). Preserve the installed package. Use the [restored finish source](engine.md) for its checks by setting `DUPRE_ENGINE_SOURCE` to that folder. The [book build](../../tools/build_dupre_book.py) takes the combined revision directly. The commands below use shell variables for fresh output paths. Reserve the machine for one set of timed trials at a time. For the optional recording checks, use the original seven exports and the local `$PUBLIC` file described in the [planning setup](transfer.md#reproduce). Reruns compare action and replay evidence independently of the observed timings.

```sh
python3 -B tools/dupre_repertoire.py --godot "$GODOT" --folder "$CSET" --out "$BMARK"
python3 -B tools/dupre_book_defenses.py --godot "$GODOT" --folder "$CSET" --direct "$BMARK" --out "$BSTUDY"
python3 -B tools/build_dupre_book.py --godot "$GODOT" --out "$BSCREEN"
python3 -B tools/check_dupre_book.py --godot "$GODOT" --book "$BSCREEN" --combined "$CSET" --direct "$BMARK" --out "$BSUM"
python3 -B tools/check_dupre_book_safety.py --godot "$GODOT" --combined "$CSET" --book "$BSCREEN" --direct "$BMARK" --out "$BGUARD"
python3 -B tools/dupre_book_play.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --out "$BOWN"
python3 -B tools/time_dupre_book.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --out "$BFIRSTPLAY"
python3 -B tools/check_dupre_book_play.py --godot "$GODOT" --book "$BSCREEN" --direct "$BMARK" --source "$BFIRSTPLAY" --out "$BFIRSTCHECK"
python3 -B tools/time_dupre_book_games.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --out "$BMIRR"
python3 -B tools/check_dupre_book_games.py --godot "$GODOT" --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --out "$BMGR"
python3 -B -u tools/check_dupre_book_preparation.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --first "$BFIRSTPLAY" --source "$BMIRR" --out "$BPROFILE"
python3 -B -u tools/check_dupre_book_handoff.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --out "$BLATE"
python3 -B -u tools/check_dupre_book_handoff.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --out "$BLATE" --verify "$BLATEGRADE"
python3 -B -u tools/review_dupre_book_rook.py --godot "$GODOT" --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --out "$BROOK"
# Optional. Use the public roots reconstructed locally from the original seven exports.
python3 -B -u tools/check_dupre_book_history.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --public "$PUBLIC" --out "$BHIST"
python3 -B -u tools/check_dupre_book_history.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --public "$PUBLIC" --out "$BHIST" --verify "$BHISTGRADE"
python3 -B -u tools/review_dupre_recording_defense.py --godot "$GODOT" --base "$FENG" --book "$BSCREEN" --direct "$BMARK" --source "$BMIRR" --public "$PUBLIC" --history "$BHIST" --out "$BHR"
python3 -B -u tools/check_dupre_recovery.py --godot "$GODOT" --book "$BSCREEN" --source "$BMIRR" --direct "$BMARK" --out "$REVAL"
python3 -B -u tools/check_dupre_recovery.py --godot "$GODOT" --book "$BSCREEN" --source "$REVAL" --renew --out "$RDUELS"

python3 -B -m unittest discover -s tools -p test_dupre_repertoire.py
```
