# Dupré Advanced • Desktop results

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Session measurements](session-2026-12-24.md) · [How to play](advanced-play.md) · [Explore the games](advanced-matches.html) · [Reproduce the results](advanced-validation.md) · [Openings](openings.md)

## 3d.3n · What earns a place?

**[Play Dupré Advanced](advanced-play.md)** on the Intel development Mac. Start the [launcher](../../Play%20Dupre%20Advanced.command), then press **P** for a Classic mirror against Maximum. Try the [seven-action finish](#3d3n3e1--play-the-last-seven-moves) to see how the player adapts to a different reply. The campaign uses regular Dupré. [Openings](openings.md) remains installed.

- **How far ahead?** Up to nine primary decisions. On [48 crowded middlegames](#3d3n4d--how-deep-in-the-visible-game), both paces reached five on every board. Maximum reached seven on 36 and Balanced on 18. Neither reached nine there. Each gets seven seconds. Median waits were 3.22 and 1.02 seconds.
- **What's different?** Short win proofs can include a promotion or movement grant. Some small Classic endings are solved exactly. Dupré remembers what he played, checks moves of equal value and considers keeping a Wraith on its current pursuit. In the [six old cycles](#what-happens-if-both-sides-keep-playing), only one remained at Balanced and none at Maximum.
- **Is he stronger?** He found new wins and defenses in specific tests. The [main matches](#the-first-32-direct-games) ended 5–5 with 22 unfinished. In the [separate Classic series](#3d3n3e--do-classic-results-depend-on-the-opening) Advanced won four, Openings won two and ten remained unfinished. Many reactions still use a predicted placement. Human strength is unmeasured.

**Starting position correction.** The original opening and direct-match trials loaded a preset that delayed White's first cooldown on six kings. The actual preview starts correctly. See the [repeat from sandbox positions](#3d3n5d--start-on-the-same-turn-as-the-sandbox).

The [integration plan](../../tools/dupre_engine/advanced/plan.json) gives each improvement a test in isolation and another in the assembled player. The results below include the development builds leading up to the [qualified version](#3d3n4f--installed-desktop-player).

| Part | Test together |
|---|---|
| [Search efficiency](search-efficiency.md) | Repeat the same decisions. Check if fewer transitions and less CPU time still help with the actual controller. Measure waits on the same machine. |
| [Short wins and longer searches](extended-depth.md) | Prove wins involving grants or promotions, including the actual answer sent. Measure which decisions benefit from extra time and when the answer arrived early enough to use. |
| [Solved endings](classic-endings.md) | Use exact answers on eligible Classic boards with two or three pieces. Count them separately from ordinary depth. Keep the exchange and [four-piece experiments](lessons.md) offline. |
| [Responding to danger](full-games.md) | Preserve the Slime escape and the Necromancer shield. Test the two policies in one game. Inspect later choices after the first move changes. |
| [Breaking repetition](full-games.md#3d3i5b--what-a-player-remembers) | Check memory, Wraith progress and early piece development separately. Preserve every critical move and avoid sacrificing completed depth for variety. |
| [The opening book](repertoire.md) | Keep the same permission to decline or leave the book. Check both colors, repeated visits, forced turns, resets and the ordinary search after a veto. |

## 3d.3n.1 · Evidence that carries forward

The [input builder](../../tools/dupre_advanced_cases.py) keeps the 587 earlier regression requests and the 57 more expensive searches available for future checks. These have already influenced development. They do not count as new tests of strength. They include related variations, both colors and more than one work limit on the same board.

The [source check](../../tools/dupre_advanced.py) starts each candidate from the same approved Openings code. It checks its full source against that trial's own measurement. It combines changes on the original lines and stops on an unexplained overlap. Both verification labels must match their names on the worker connection. Repeated-move preferences exclude positions with active pursuits. Test these exclusions again in the actual controller.

Keep an editable native source for ordinary builds. Historical reconstruction belongs to the audit. Keep game recordings, benchmark results and the two future blind games distinct. The first comparison for a new version should be against the exact build it would replace.

### First integration trial

A provisional build included all three optional move preferences and a ceiling of twenty. On the 644 fixed requests it produced 1,229 distinct forecast lines for the game to replay. All 5,302 primary and prompt commands replayed, including 326 Split, 261 Raise Dead, 44 promotion, 36 release and five grant prompts. A separate [controller comparison](../../tools/check_dupre_advanced_responses.py) exercised both placement policies in a single sequence. Game, controller and both normal and instrumented simulators agreed on 32 Split and 16 Raise Dead placements in 16 two-action cases.

This build tests whether the parts can coexist. The selected combination needs another pass, including all changed decisions, the real controller, interruptions, and both clocks. The ceiling here describes capacity. The 644 requests use their original limits.

## 3d.3n.2 · First controller pilot

**Keep Openings installed.** The [headless pilot](../../tools/dupre_engine/advanced/pilot-headless.json) covered two selected groups from the [scene check](../../tools/check_dupre_advanced_scene.py), `proofs` and `tactics`. The temporary package `ff9e21d7a6ee` used the screened book, the faster simulator with history-aware reuse, short win proofs, exact small Classic endings, Raise Dead and Split policies and a check for forced losses. Both ceiling settings were twenty. It excluded the optional bishop, pursuit and repetition preferences. This is a different combination from the first integration trial.

Godot verified all 14 submissions and replayed 41 forecast lines with 194 commands. Eight wins required a particular promotion or movement grant, including two promotions during a pursuit. Two rook positions used exact endgame answers. Cannon 104 selected the longest resistance to a proved loss. It was the only move that left an immediate defeat available. None of these eleven results earns ordinary depth credit.

The remaining three submissions included Ka5 at nine plies on the Slime defense, the capture and Split at eight, and the Necromancer decision with Raise Dead at six. The controller actually sent the prompt answers. This exercises the connection between search and play on known examples. A full game, a rendered run and a timed release check are separate tests. Rebuild and repeat the full set after choosing the components and time controls.

### 3d.3n.2a · Decisions the assembled player must retain

Check the two clocks against the [same saved positions](../../tools/dupre_engine/advanced/returns.json). Test the pawn breakthrough in the Quarterly–Minotaur game with and without a prior visit. Black can force a win through e2, even if the search has yet to see it. Compare seven, both proposed paces and nine with the same work allowance. [Check](../../tools/check_dupre_advanced_targets.py) the Cannon escape and forced loss, the Slime escape, the Necromancer capture and the first replacement opportunity in each Wraith mirror as separate cases.

A [second set](../../tools/dupre_engine/advanced/visits.json) retains all 310 opportunities to vary from the original games and 32 from games with the early preference. These amount to 334 different requests, or 38 positions when matching them as the player does. They include two interrupted searches. Preserve the limits and compare the same player with an empty history, including his score at every shared completed depth. Keep moves that vary without escaping a cycle separate from verified wins.

### 3d.3n.2b · What did the search optimizations save?

[Compare](../../tools/dupre_engine/advanced/speed.json) Openings, the same search with the speed changes, and Advanced. First run an independent [selection pass](../../tools/time_dupre_advanced_search.py) on the 57 positions, with opening advice and both clocks off. Keep every exclusion in the results. For a direct time comparison all three must complete the requested depth and agree on each successive score and line as well as the settled first move. Use all six player orders in each group. Report the wall interval and CPU cost separately. Keep this result separate from how long a person actually waits when a different choice is available.

The [matched results](../../tools/dupre_engine/advanced/speed-checked.json) cover 45 of 57 positions at five plies and 21 of 57 at seven. Ten positions at each horizon involved a proof or solved answer. Two more at five and six at seven disagreed on a forecast. Another 20 lacked a complete seven-ply result within the comparison's fixed work limit. Each number below is the median **total** in seconds for the matched set across the six rotations.

| Horizon | Player | Transitions | CPU s | Wall s |
|---|---|---:|---:|---:|
| 5 | Openings | 2,284,570 | 1.735 | 1.908 |
| 5 | Speed changes alone | 2,166,253 | 1.465 | 1.679 |
| 5 | Advanced | 2,166,305 | 1.519 | 1.679 |
| 7 | Openings | 2,977,321 | 2.093 | 2.274 |
| 7 | Speed changes alone | 2,614,888 | 1.644 | 1.781 |
| 7 | Advanced | 2,614,888 | 1.688 | 1.852 |

Advanced used **12.4% less CPU at five** and **19.3% less at seven** than Openings. Its elapsed time fell 12.0% and 18.6%. Both measures improved at both depths in all six run orders. Some of the isolated speed gain went toward the other features. None of the six original crowded middlegames qualified for the seven-ply speed comparison. Use the controller and the separate middlegame test below when discussing real waits.

### 3d.3n.2c · Exercise both answers to a lost position

A previous [test](../../tools/dupre_engine/horizon/delay-cuts.cpp) uses Ka8 against Kc6 and Qb6. An engine without solved endings must prove the loss in two. Advanced already knows that result from the Classic table. The [combined test](../../tools/guard_dupre_advanced.py) checks that lookup first and then adds an enemy knight on h1. All three defenses still lose. With four pieces the engine must supply the actual proof. Test both colors and interrupt both kinds of answer. The deadline that interrupts the last proof check must leave no claim behind.

### 3d.3n.2d · Recheck the selected build

The [fixed comparison](../../tools/dupre_engine/advanced/search.json) uses the Openings search with the isolated speed changes for the control. Hold each historical work limit constant. All 587 regression requests kept their first move or the same unsupported status. The 190 zero-work controls still returned an unverified choice, and the three unsupported positions at each of three budgets still declined the request. These forced conditions stay separate from actual phone or desktop timeouts.

On 57 larger searches, four moves changed. Two Classic rook positions used their exact solution. Two Wraith positions played a pawn instead of summoning a new pursuit. On the two panels together, Advanced returned 22 proofs that include the decisions in a winning strategy. The regression panel completed 230 requests against 220 in the control. The larger panel completed 53 in each. The checks found no unexpected lost depth, new immediate loss or dropped direct win.

Godot replayed 1,229 distinct lines containing 5,302 primary and prompt commands. The new answers required 225 distinct safety checks covering 3,269 replies. The [response test](../../tools/dupre_engine/advanced/responses.json) kept all 32 Split and 16 Raise Dead placements. The [instrumented checks](../../tools/dupre_engine/advanced/interruptions.json) included the ordinary and declined-book development rules, three interruption points per example and 296 solved positions. This evidence applies to this combination, independently of the original pilot.

## 3d.3n.3 · Comparing players on the board

The [trial plan](../../tools/dupre_engine/advanced/trials.json) records the schedule before play. Keep opening advice off in the main timing study. For first decisions and fresh games, give both release builds the same seed. For the paired games only, compile a copy of the Openings worker with a distinct Godot class name and change its controller lookup to match. This lets the two versions share one game. Verify the recorded choices against the original standalone engines.

| Study | Planned comparison |
|---|---|
| Clock | 57 positions and four defenses. Three repetitions per player and pace. Keep first decisions and all waits. |
| Opening | Eight mirrors, four mixed matches and their reversals. Both colors, both paces, book on and off, both players. |
| Planning | Repeat each familiar plan, grant and alternative with the new controller. Separately rerun the original M4 exam. |
| Returns | Play up to 20 primary actions from 14 saved starts, with the same player on both sides. Include the six prior repetitions and two Wraith stalls. |
| Games | From fresh setups, 12 color pairs at Balanced and four at Maximum. No adjudication by score at the 120-action cap. |

Controllers play through the last prompt in each turn. Godot replays the submissions. Compare with the forecast, including whose decision it was. Keep a different answer from the opponent separate from the searcher's failure to play his own chosen move. Count elapsed time, ordinary depth, exact results, early exits, partial comparisons and emergency moves separately. These tests reuse public positions. Human strength and new transfer positions remain separate questions.

Each reported ply covers the legal primary actions in the supported position, including alpha-beta cutoffs and reuse of compatible results. The [search](../../tools/dupre_engine/src/search.cpp) does not reduce late moves to fewer plies. It compares the primary actor's promotions and movement grants. It predicts other subchoices by policy, including placements during a reaction. An unforeseen placement can change a line. The extra immediate-win test at the horizon earns no ordinary depth credit. A replayable prediction by itself never proves that the opponent must cooperate.

### What did the extra time buy?

The [desktop controller test](../../tools/dupre_engine/advanced/clock-checked.json) exercised the actual player in Godot with graphics off. All **732 decisions** met the seven-second ceiling with no emergency, missed immediate win or exposed royal. The game replayed 777 lines and 3,376 commands. The 57 earlier positions and four saved defenses are distinct groups. A depth counts when at least two of three attempts reached it in ordinary search. The wait includes all attempts, even short proofs.

| 57 earlier positions | Ordinary boards | At least 7 | At least 8 | At least 9 | Median s | p95 s | Longest s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Openings Maximum | 55 | 50 | 0 | 0 | 0.241 | 6.715 | 6.720 |
| Advanced Maximum | 47 | 43 | 22 | 18 | 0.383 | 6.713 | 6.722 |
| Openings Balanced | 55 | 43 | 0 | 0 | 0.225 | 1.752 | 2.094 |
| Advanced Balanced | 47 | 36 | 22 | 18 | 0.232 | 1.766 | 2.760 |

Both players identified two wins early. Advanced also proved six short strategies and looked up two Classic endings. On the **same 47 ordinary boards**, seven-ply coverage rose from 42 to 43 on Maximum and 35 to 36 on Balanced. Eight of the 18 nine-ply boards were pursuit examples and six were endings. No designated crowded middlegame in this group reached eight reliably. Each build used three unfinished comparisons on Maximum, none on Balanced. The depth figures exclude the unfinished iteration.

Across all 61 boards including the defenses, the three runs took 249.11 s for Openings and 247.61 s for Advanced on Maximum. Balanced went from 80.31 to 95.33 s. At Balanced, 25 boards reached a greater median depth, with the same primary move on 20. Their extra 18.94 s plus 8.02 s on the five changes outweighed savings elsewhere. The two largest increases with the same move were Quarterly 100 and Cannon 158. On 66 matching Balanced submissions with equal depth, settled command and score, Advanced saved 8.42 s. At Maximum the 54 matching submissions saved 13.70 s.

The [opposition check](../../tools/dupre_engine/advanced/clock-opposition.json) found nine different decisions. None newly exposed the royal. Two passed-pawn moves gained 80 points each only at the last horizon. The two rook endings have exact answers. The clearest *search* result is [Cannon 90](extended-depth.md#3d3j5--can-extra-depth-save-a-game). Openings played Rd6 at seven on all six attempts and allowed a forced defeat by 99. Advanced played Kb6 at nine in **565–728 ms** on all six attempts and escaped that defeat. That still leaves the rest of the game to play.

### Opening advice on both colors

The [256 opening decisions](../../tools/dupre_engine/advanced/opening-checked.json) all met the deadline. Each release approved 28 of the 32 suggestions at each pace. The four pressure exclusions involved Wraith. Both releases gave the same opening decisions in the [opposition comparison](../../tools/dupre_engine/advanced/opening-opposition.json).

| Median time to submit | Book enabled | Approved only | Pressure exclusions | Book disabled |
|---|---:|---:|---:|---:|
| Openings Maximum | 52 ms | 51 ms | 2.96 s | 0.75 s |
| Advanced Maximum | 54 ms | 52 ms | 2.75 s | 1.16 s |
| Openings Balanced | 52 ms | 50 ms | 0.32 s | 0.59 s |
| Advanced Balanced | 53 ms | 52 ms | 0.30 s | 0.69 s |

An accepted suggestion includes a tactical check. A declined suggestion can still cost most of a search. The pressure group contains different positions from the approved group. Use the book-disabled arm to compare unaided play.

### 3d.3n.3a · Was there a defense?

For [each exposed turn](../../tools/review_dupre_advanced_defenses.py), ask whether the opponent can force a win within two primary actions, **starting before Dupré's move**. The move itself counts. Try every legal defense, including the choices assigned to that defender. An immediate loss may be inevitable. A survival strategy may instead start with a different answer to a prompt during the same primary move. Check all proofs with the game and give incomplete searches no credit.

Repeat for the last four primary actions of each decisive game, asking whether the eventual winner could force the result by the observed finish. A change from survival to a forced loss identifies a decision to study. A change in the other direction means the opponent had an opportunity to delay. Neither establishes who would win a longer game.

The [full review](../../tools/dupre_engine/advanced/defenses-checked.json) covered 354 flags. All were forced losses within that two-action window. Of these, 324 came from the deliberately adverse planning suite. The remaining 30 comprise 12 in return games, ten in the main matches, six in the Classic series and two in preliminary games. The proof checker grouped repeated questions. In total it verified 111 distinct questions with 7,733 actions and 103 prompt choices.

The winner in each of the 16 decisive games could already force the result from four actions before the end. None of the last four actions changed that verdict. Earlier choices are where to look for a defense. This result leaves open how far in advance the player might have saved the game.

### 3d.3n.3b · Do crowded middlegames reach five?

The older 57-position study has just six designated middlegames. The new [sampling plan](../../tools/dupre_engine/advanced/middles-plan.json) takes two turns from every one of the 24 earlier Openings games before comparing players. Take the first action by the originally advised side after 24 primary moves and the first action by the other side after 40. A retained move or pass can change the index. Keep every position regardless of difficulty, past outcome or tactics.

The [48 different saved boards](../../tools/dupre_engine/advanced/middles.json) include six decisions per acting king, 24 per color, and a median of 26½ pieces. Ten have active autonomous effects. Test both players and paces with advice and prior visits off. Use three rotated orders, with a fresh Godot process for each group of six. That gives 576 live decisions. The target is at least 44 of 48 boards reaching five by ordinary search in two of three attempts. Also count seven, eight and nine. A solved or proved position receives separate credit. These related self-play positions tell us more about performance with busy armies than about strength against people.

**Both players passed the five-ply test on all 48 boards** in the [controller study](../../tools/dupre_engine/advanced/middles-checked.json). Every individual search reached at least five. All 576 submissions arrived in time without an emergency, missed immediate win or exposed royal. The game replayed 656 lines containing 2,679 commands. No book, win proof or table lookup contributed to the depth counts.

| Controller, graphics off | At least 6 | At least 7 | At least 8 | At least 9 | Median s | p95 s | Longest s | Total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Openings Maximum | 48 | 38 | 0 | 0 | 2.514 | 6.716 | 6.764 | 469.7 |
| Advanced Maximum | 48 | 39 | 1 | 0 | 2.113 | 6.716 | 6.721 | 431.4 |
| Openings Balanced | 44 | 17 | 0 | 0 | 0.684 | 1.816 | 2.385 | 114.9 |
| Advanced Balanced | 44 | 18 | 1 | 0 | 0.655 | 1.638 | 1.827 | 106.3 |

Exactly three of six each in Cannon, Quarterly and Wraith missed seven on Advanced Maximum. Every other acting king reached seven on all six boards. Only Classic reached eight. This held for two of three attempts or more per board. The first decision of each process had a median of 3.10 s on Advanced Maximum, against 1.95 s on later decisions. The board groups differ. The [rendered study](#3d3n4d--how-deep-in-the-visible-game) below includes the cost of playing with the actual display.

The 105 equivalent submissions at Maximum took 244.19 s in Openings and 208.96 s in Advanced. The corresponding Balanced times over 129 submissions were 107.64 and 92.84 s. Five Maximum turns in Advanced and eight in Openings used a partially finished comparison. Three [different decisions](../../tools/dupre_engine/advanced/middles-opposition.json) all declined a new Wraith summon. Each tied at all four renewed comparisons. These are reasons to keep testing longer continuations.

### 3d.3n.3c · Does every pair play?

The smaller comparison deliberately samples representative matchups. A player can select any of **64 ordered pairs**, so include the whole grid in a [separate opening test](../../tools/dupre_engine/advanced/trials.json). In each pairing use Openings on both sides, then Advanced on both sides, alternating which starts the test. Run each in a fresh process. Use the default Maximum profile with advice enabled. Each pairing gets its own seed from 52307 through 52370 and the builds in a pair get the same seed. Allow up to 16 primary actions each.

Require a submission by each color and check the legal commands, prompts, fresh history, new family and the resulting positions. Track rook reversals and first development using the [same definitions](../../tools/check_dupre_book_games.py) as the earlier study. Count extra work and actual substitutions by reason across all tests. This measures early play and compatibility. Only the full duels count in the head-to-head score.

The [whole grid](../../tools/dupre_engine/advanced/roster-checked.json) passed. Both players completed all 16 actions for every pairing. That was 2,048 actions with 72 prompt answers, including 48 grants, 22 Raise Dead selections and two promotions. Godot replayed 13,136 lines with 51,518 commands. No emergency move, regular fallback, missed immediate win, exposed king or wait over seven seconds occurred.

| Maximum in 64 starts | Openings | Advanced |
|---|---:|---:|
| Approved suggestions / families seen | 276 / 43 | 277 / 43 |
| Six plies without a book hit | 171 | 145 |
| Seven plies without a book hit | 577 | 602 |
| Partial comparisons used | 46 | 40 |
| Median wait | 2.048 s | 1.794 s |
| p95 wait | 6.715 s | 6.715 s |
| Longest wait | 6.730 s | 6.755 s |
| Cumulative wait | 2,786.83 s | 2,587.49 s |
| First bishop or knight developments | 179 | 187 |
| Rook moves / repeats / reversals | 15 / 3 / 1 | 11 / 2 / 0 |

Advanced used less total time in 62 of 64 starts. It saved **199.34 s, or 7.2%**, overall. Eleven pairs played a different line. Eight developed more minor pieces and two developed fewer. The White Necromancer against Quarterly and the White Wraith against Necromancer each developed two fewer pieces across the armies. In the Wraith mirror Advanced used an extra rook move on a8–a7, then both armies continued developing instead of exchanging further summons.

Openings' single rook reversal was a8–b8–a8 in the Necromancer–Quarterly game. The two repeated rook moves in Advanced were in Arakne–Cannon. The rook went h8–g8–g6–g4 with the opposing queen on g7, h6, then h4. Both players did it. Simply counting a second rook move would treat a pursuit like shuffling.

The [independent score check](../../tools/dupre_engine/advanced/preferences-openings.json) covers five substitutions for rook moves and 12 variations in the return trials. The five development changes were two knights, two bishops and one d-pawn. All 11 distinct comparisons tied at the actual completed horizon after separately pricing 341 initial actions. Across 678 replies the switches exposed no new immediate loss or reduction in HP. When a separate opponent looked further, nine still tied, one gained ten points and one lost ten. No difference persisted across all four comparisons. Keep this as evidence of purposeful choices among equals.

### 3d.3n.3d · Can we still claim a speedup on comparable moves?

Reuse the timed, unaided decisions from the 57-position clock for the eight shared cases with the [historical study](useful-speed.md). Add the three supported original audit boards, rotating the lead board on each run. The remaining seven original or supplemental boards still count as unsupported. Only the hidden random streams may differ on shared boards.

The [review](../../tools/check_dupre_advanced_gain.py) replays the submitted commands, including decisions on prompts. Use the original grader on every legal reply. Run the original referee at three, four, five and six further plies with no clock and verify its forecasts. Apply the previous criterion against the pinned decision and the earlier regular Dupré control. Measure the median time to submission on each position, then compare sums and geometric means within each group. Publish misses even if the faster subset looks good. The denominator matters more than a pooled headline.

All 11 supported decisions passed the [review](../../tools/dupre_engine/advanced/gain-checked.json) in all runs, 33 submissions per player and pace. Each cell shows the speedup against the pinned regular Dupré from the sums of per-board median times, with the geometric mean of per-board ratios in parentheses.

| Player | Original audit, 3/8 | Later pilot, 6/8 | Defense, 2/2 |
|---|---:|---:|---:|
| Openings Maximum | 1.58× (1.75×) | 1.61× (1.88×) | 1.04× (1.04×) |
| Advanced Maximum | 1.77× (2.02×) | 1.73× (2.07×) | 1.04× (1.04×) |
| Openings Balanced | 7.74× (7.59×) | 6.89× (7.67×) | 10.13× (13.73×) |
| Advanced Balanced | **8.27×** (8.25×) | **8.01×** (8.73×) | **11.18×** (14.40×) |

**The general 10× goal remains open.** The earlier fixed five-ply result describes a different allocation of work. Both Advanced settings can spend the savings on a longer line. Most gains here are on Balanced. Seven of the 18 positions still fall outside the supported set. Avoid extrapolating these ratios to a whole campaign or a phone.

### The first 32 direct games

[Both players](../../tools/dupre_engine/advanced/games-checked.json) had the book and seven seconds per decision. Swap who controls White and Black, keeping each army in its assigned color. Both players used the same pace for the whole game.

| Pace | Advanced wins | Openings wins | Unfinished at 120 | Pairs finishing both games | Distinct first 16 | Games ending in cycles |
|---|---:|---:|---:|---:|---:|---:|
| Balanced | 4 | 4 | 16 | 3/12 | 16 | 2 |
| Maximum | 1 | 1 | 6 | 1/4 | 5 | 2 |

**The same color won both games in every completed pair.** Black won both Slime mirrors, both games with Quarterly against Minotaur and both Maximum Classic mirrors. White won both Cannon–Slime games. The paths differed even in the Slime games, both of which ended on action 78. Advanced also won as Black in the Balanced Cannon mirror. Openings also won as White in the Balanced Quarterly mirror. Their reversed games went the distance. Seven Balanced and three Maximum pairs never finished either game. This gives little basis for picking the stronger player.

Godot verified 3,577 primary decisions, 155 prompt answers and 23,678 forecast lines containing 96,815 commands. All submissions met the deadline. The 155 choices included 65 Raise Dead, 44 Split, 37 movement grants, eight promotions and one release.

Advanced finished at least seven plies on 774 of 1,253 ordinary searches at Balanced and 407 of 437 at Maximum. Of those, 207 and 75 respectively reached eight or nine. Across the 24 Balanced games Advanced spent 826 seconds in total before submitting moves, against 665 for Openings. Across the eight Maximum games the totals were 785 and 840 seconds. The two sets of games have different kings and starts.

### 3d.3n.3e · Do Classic results depend on the opening?

One Classic pair at Maximum in the main sample starts from just one opening seed. The separate [color swap study](../../tools/dupre_engine/advanced/trials.json) uses seeds 60417–60424. Play both sides with both releases on Maximum, both books on and the same seed across the two games. Alternate who plays White in the first game of each pair. Stop after 120 primary moves if the game has no ending.

Use the actual commands to identify the first difference within each pair. Count distinct starts through 16 decisions, active cycles at the end, completed pairs and outright wins. Include unfinished games in the denominator. Changing the seed can still reproduce the same line. Test immediate danger and the last four decisions of every decisive game under the same rules as the main comparison.

The [16 games](../../tools/dupre_engine/advanced/mirrors-checked.json) finished **4–2 to Advanced with 10 still going**. Each row names the winning controller and number of actions. The column heading gives the color played by Advanced. A dash in the last column means the entire games were identical.

| Seed | As White | As Black | First different action |
|---|---|---|---:|
| 60417 | Unfinished | Unfinished | 68 |
| 60418 | Unfinished | Unfinished | 79 |
| 60419 | Openings, 62 | Advanced, 62 | — |
| 60420 | Advanced, 119 | Unfinished | 16 |
| 60421 | Unfinished | Unfinished | 76 |
| 60422 | Unfinished | Unfinished | 96 |
| 60423 | Advanced, 115 | Openings, 115 | — |
| 60424 | Advanced, 87 | Unfinished | 61 |

The only two completed pairs repeated the entire game. Black won twice from 60419 and White twice from 60423. The extra wins were both as White. At 60420 the first difference was **Black's** choice. Both searches finished seven plies with Rb8–b5 leading. When Advanced played Black, he confirmed e7–e6 tied and opened the bishop's diagonal. In the other game Openings moved the rook on each of its next five turns. Advanced won that game 103 actions after the split. Many later choices could have affected the result.

At 60424 both searches initially proposed taking the queen on h4 with the bishop. Advanced finished an eighth ply and chose the knight instead. The same knight featured in the finish 20 actions later. The seed study produced nine distinct first-16 sequences. The game checked all 1,760 primary decisions, four promotions and 12,217 forecast lines. Neither controller missed a deadline or used an emergency move. Advanced reached eight on 220 and nine on 24 of its 800 ordinary decisions. All others finished seven.

#### 3d.3n.3e.1 · Play the last seven moves

[Open the 60424 study](../../tests/fixtures/dupre_advanced/Classic-60424.crpggame) in the sandbox. Choose **Fork Here** before reading further to try the position. White has one HP and Black has one HP. The puzzle begins after Black's rook reached g8.

<details>
<summary>Solution and independent check</summary>

1. White played **Nh4×g6** with a threat against h8. Dupré's example line showed the rook recapturing. Black chose **h7×g6**, opening the h-file instead.
2. White changed plan with **Rg3–h3**, aiming through his own bishop on h6. Moving the bishop would uncover an attack on the king. Black answered **Rg8–g7**.
3. White played **Qf7×g7**. Black took the queen with **Kh8×g7**. White won with **Bh6×g7**.

Advanced submitted the knight move after 218 ms. He completed six ordinary plies, saw a terminal move on the next ply and then checked the strategy. The game's referee replayed all 723 leaves of the winning tree. After the unexpected pawn recapture, the rook move arrived in 25 ms with another 497 winning leaves. A [separate solver](../../tools/dupre_engine/advanced/example-checked.json) established that Black can survive six actions and White can force a win within seven. A successful solution need not play the exact recorded line.

This is a chosen example from a development match. The comments are a teaching aid. The [checker](../../tools/check_dupre_advanced_example.py) ties every action to the original match and verifies the imported game, playback and fork. Keep it out of blind human evidence.
</details>

#### What did changing a tied move cost?

In the two direct series, [28 decisions](../../tools/dupre_engine/advanced/preferences-games.json) changed after the ordinary search. Fourteen came from each series. On 26, Dupré was returning to a position. On two he developed a bishop or opened its diagonal in place of a rook move. The six-ply switch from a8–b8 to Bf8–e7 in Classic–Necromancer caught an error in the supplemental reviewer. It required seven plies for both kinds of change. The actual rules allow development after six, repetition after seven. The corrected reviewer reproduced the earlier 17 decisions and their results.

At the depth of each decision, **both moves tied for first in all 28 comparisons**. This involved pricing all 843 legal first options one at a time. One comparison used six plies, 18 used seven and nine used eight. The game checked 1,761 immediate replies. None of the changes incurred new danger or a loss of king health. With fresh opposition and further search, 27 still tied. On action 89 as White in Classic seed 60417, g4–f5 scored ten less than g4–h3 in the last comparison. The four differences were 0, −10, 0, −10. Equal scores at one depth leave room for a meaningful difference later.

### 3d.3n.3f · Challenge decisions that depend on the pace

The [supplemental review](../../tools/dupre_engine/advanced/waits.json) includes every different action across the 61 unaided timed positions and 48 middlegames, retaining the separate rendered observations. Apply the same opposing five-, six- and seven-ply searches to the resulting boards, play each distinct reply and search again. Keep the whole comparison separate from the seven-second results.

[The results](../../tools/dupre_engine/advanced/waits-checked.json) compare the same Advanced worker. Every board has three decisions per pace. A difference here includes any distinct submitted action across the six observations. The two middlegame studies reuse the same 48 boards.

| Advanced | Boards with a difference | Extra seconds at Maximum, changed | Extra seconds at Maximum, same |
|---|---:|---:|---:|
| 61 clock positions | 2 | 19.41 | 132.87 |
| 48 middlegames, graphics off | 7 | 87.32 | 237.75 |
| 48 middlegames, displayed | 7 | 104.34 | 281.28 |

Balanced saved **385.62 s across 144 displayed turns**. For 41 of 48 boards the committed action was identical across all six observations, despite the difference in completed depth. Both settings found the nine-ply Cannon defense. Extra thinking can help assess a move even when the choice stays the same. Agreement alone gives no quality credit.

The [review](../../tools/review_dupre_advanced_paces.py) challenged 11 distinct pairs on 19 successor boards. This includes the comparison between the two Maximum outcomes on the one position that changed with graphics on. It examined 31 replies and replayed 348 lines with 1,459 commands. Five alternatives scored better on the final renewal, three tied and three scored worse. No gain held at all four horizons. One decline did. No change turned a safe decision into an immediate defeat.

- **Quarterly mirror, last defense.** At six Balanced chose h1–c1. At seven Maximum gave g7 rook movement. The refreshed search still forecast a loss for both, two actions later with the grant. These estimates need a proof before treating the delay as forced.
- **Quarterly mirror, crowded board.** Balanced chose f6–e4 at five. Maximum completed six with a5–c3, then preferred granting e6 rook movement in the unfinished seventh iteration. The grant let the opponent take one royal HP and scored 20, 20, 30 and 30 points below the knight on renewal. Both Openings and Advanced did this on all three headless trials. One displayed trial stopped before the comparison and kept the bishop move. It scored better than the grant at two of four horizons. Test this limit directly below.

Treat Balanced and Maximum as waiting-time choices. These known positions give no basis for ranking them as distinct difficulty levels.

#### Where the seventh ply stopped

The [cutoff review](../../tools/dupre_engine/advanced/cutoffs-checked.json) finishes every comparison that changed the first choice in the interrupted seventh iteration. Search all seven plies once in the usual order. Search again with each initial action scored independently. Check that all reported upper bounds hold. Verify the exact values of the two compared actions, including any grant. The game replayed 43 lines and examined 504 legal replies with 600 outcomes.

At 14 of 19 cutoffs the choice tied for best or won outright. Those samples cover four positions. The remaining five came from a single Quarterly mirror. **Dupré compared the right two scores and still missed the strongest move.** He compared the six-ply bishop move at −40 with the rook grant at −30, while reaching only 2–12 of 43 options. The Balanced knight move f6–e4 scored −10. Only f6–d5 scored zero. Dupré reached it 41st. Seven took 22,942,934 transitions in the ordinary search. These scores measure one search horizon. They cannot establish who wins the game.

### 3d.3n.3g · Which move should be searched second?

The [ordering experiment](../../tools/dupre_engine/advanced/ordering.json) keeps the six-ply leader first. At seven, separately try the five-ply leader next, give priority to contenders from both earlier searches, or start with moves that cost the most work at six. Keep the current order in positions with active pursuits. Use **all** 74 stops from Maximum after six plies, including 55 where no comparison displaced the leader. These come from 17 boards, including the five above.

Recreate each observation at the original amount of simulation work. Check both cutoff and complete scores against independently scored first actions. Reject any change that creates an immediate loss, loses health, sacrifices completed depth or drops a correct decision. Score the original five boards separately from the other twelve. Reserve an actual clock test for a change that also helps outside the initial five.

The [checked experiment](../../tools/dupre_engine/advanced/ordering-checked.json) reproduced all 74 submitted actions and tested every order at the same 74 amounts of work. Tracing the opening six iterations and all reported bounds found no mismatch. The game replayed 161 lines with 741 commands and 1,066 immediate replies with 1,150 outcomes. All 21 samples on the four pursuit boards, including the earlier fork, stayed unchanged.

| Order at seven | Total work at full seven | Cutoffs reaching seven | Top score at seven | Better / worse scores at cutoff | Sum of missed points |
|---|---:|---:|---:|---:|---:|
| Current | 190,186,643 | 0 | 68/74 | — | 190 |
| Try the five-ply winner next | 184,154,757 | 0 | 68/74 | 4 / 1 | 120 |
| Prioritize contenders | 185,283,211 | 1 | 69/74 | 3 / 2 | 140 |
| Decreasing effort at six | 186,833,165 | 0 | 66/74 | 4 / 3 | 140 |

The six misses in the current order came from that **one Quarterly mirror**. The five-ply winner f6–e4 recovered 20 points four times, but one earlier cutoff kept the bishop and lost ten. Contenders found f6–d5 once. They also tried f6–g8 twice for a gain of 20 points, and kept the bishop twice for a loss of ten. The extra completion came on a Cannon position that already chose c2–g2. In a different Quarterly mirror, the effort rule also missed two previously correct decisions, keeping a8–c8 instead of a8–e8. There were no new direct losses or declines in immediate HP.

**Keep the current order.** All 12 additional boards already got a top score every time. They gave no opportunity to demonstrate the required gain outside the original set. The five-ply rule saved only 39,185 transitions across those 12 boards. Revisit search order when a different group of unfinished decisions shows a recurring problem. An improvement in the sum of points on a repeated position carries little weight.

### Planning on the original exam

The [original planning criteria](../../tools/dupre_engine/advanced/exam-checked.json) still distinguish safety from foresight. Each player and pace passed all 21 safety checks and submitted all six fresh continuations in time. All four found the expected Cannon 158 move and promotion plan and handled the replies three times each. Cannon 34 still gave no predicted shot. The shallower player already solved the other two examples, so **none passed the original test of additional planning**. The [independent analysis](planning-return.md) explains why forcing the shot at 34 would be a poor tuning target. Keep these results separate from the broader planning supplement.

### Replaying plans and trying another defense

On the [extended planning set](../../tools/dupre_engine/advanced/plans-checked.json), Advanced predicted and played all 31 plans, responded to all 27 fixed alternatives and passed the 15 movement-grant tests in every run. One grant belongs to both sets. Both paces ran three orders of the same tests. These are repeatability checks on familiar tactics. The game verified 1,734 primary actions, 144 prompt answers and 5,103 forecast lines. The 324 immediate losses flagged along these sequences repeat 49 positions. In all 49 the other side could force the win regardless of the defense.

### What happens if both sides keep playing?

The [14 return positions](../../tools/dupre_engine/advanced/returns-checked.json) give each release both colors, up to 20 decisions at each pace. The 56 segments contained 984 moves, 44 prompt answers and 4,272 forecast lines. Neither player missed a deadline. A game still going at the cap is unfinished.

| Previously observed problem | Openings | Advanced |
|---|---|---|
| Six repeating positions, Maximum | 4 ended in a cycle | 0 |
| Same six, Balanced | 6 ended in a cycle | 1, Arakne–Wraith |
| Two Wraith mirrors, Maximum | Replaced a pursuit on 36/40 decisions | 0 replacements, one new summon |
| Same two, Balanced | 37/40 replacements | No replacements or summons |
| Quarterly–Minotaur, both paces | Repeated four moves five times | Black pushed e3–e2, promoted to a queen and won on action 12 |
| Slime 102, both paces | Black lost on action 6 | Both still playing at 20 after Ka5 and a different Split |
| Cannon 90, both paces | Black lost on action 10 | After Kb6, Black lost on action 20 |
| Cannon 104, both paces | Lost in two | Same forced loss |
| Classic rook endings, both colors and paces | Repeating at the cap | Exact distance fell one every turn, from 25 at the start to six before move 20 |

The Minotaur breakthrough is one of the six repeating positions. The Raise Dead position stayed undecided in all four runs. With Advanced both kings retained two HP. The longer Cannon survival illustrates why escaping a short forced loss and winning a game need separate tests. These continuations change the play of **both** sides. Use the color-swapped duels for direct competition.

### 3d.3n.4a · Saving a game for review

The [sandbox test](../../tools/dupre_engine/advanced/records.gd.in) uses the comment form on moves one and five of a Classic mirror, keeps playing, and saves the same six-move game with and without comments. Reopen both and check every move through the game's replay validator. Check the move, resulting board, all choices and the exact controller metadata. A clean game retains the identity of the player and drops the comments and detailed analysis. These temporary game files stay in the test folder.

### 3d.3n.4b · Remember only submitted moves

The [ownership test](../../tools/check_dupre_advanced_ownership.py) puts both opening advice and the history of played moves on the real controller. Repeat 13 ways of acting on or discarding an opening recommendation as each color and pace. Cover clicking twice, canceling before completion, switching the pace or controller, changing the seed and loading a new position. Verify that a submitted recommendation advances the family once. A discarded proposal must not advance it or add a memory.

Make the player choose the only move that avoids immediate defeat, then reuse his earlier submissions to fill the 12-entry history. Check the choice again, both in an exact three-piece ending and with a fourth piece that requires search. Make sure history is private to each side and clears after loading a position. Surviving one reply in these examples still leaves a bad position.

### 3d.3n.4c · Review a new recording blind

The [recording review](../../tools/review_dupre_advanced_records.py) reads only the files explicitly named. It checks the preview identity and profile, merges overlapping saves of one recording and rejects inconsistent branches. The first pass sends all unique pre-decision positions to a question file. It strips the private generator states and fixes public placeholders. The positions include no choices from the pending move, search hints, flags or comments. Use the approved engine on each question before revealing the index.

The second pass verifies the same question file and creates a separate record of played moves, depth, advice, solutions and timings. Flag numbers can locate decisions after the independent review. Comments stay in the game files. The earlier Android cutoff still applies. An export with a mismatched build belongs with the tools that reviewed its actual release. The record inventory alone cannot establish tactical correctness or human strength.

The [offline review](../../tools/analyze_dupre_advanced_records.py) analyzes one position per process. This avoids applying the batch driver's three-minute timeout to an entire game. It checks the version, reuses completed questions on a repeat run and produces an index of different primary moves and different responses after the reveal. The [export reader](../../tools/review_dupre_advanced_records.py) also checks that the actual files have not changed between passes. This catches an edited final move even when all the pre-move positions stayed the same.

Both [headless](../../tools/dupre_engine/advanced/headless.json) and [rendered](../../tools/dupre_engine/advanced/window.json) sandbox checks covered 128 actions, including 83 native checks. Each replayed 425 lines and 1,863 commands. The only native action exposed to immediate defeat outside fault injection was Cannon 104, a proven loss. The three deliberately disrupted requests distinguished deadline expiry, zero search work and late collection of a finished result. Human control, both colors, prompt ownership and regular-player fallback were exercised separately.

The two exports of the six-turn game replayed all 12 turns, preserved annotations at one and five only on the report and carried the correct version in both files. Together with the separate development move, they produced the same seven blind questions in both sandbox runs. The [ownership checks](../../tools/dupre_engine/advanced/ownership-checked.json) covered 52 opening cases and eight history cases. Eight discarded actions never entered the live history, while 96 submitted actions were recalled. The pinned package rejected 20 damaged copies.

The optional replay pass checks the exact submitted commands on **both** sides, independent of the seven-ply guesses. It verifies the acting piece, route, choice and owner, forced passes and settled board under the game rules. Then it checks every immediate reply. Keep edits, interrupted turns and controller changes visible. A flag can mark a human defense that changed the evaluation. A losing move can also be the last legal defense.

The two exported games yielded seven actions and 50 forecast lines. Reordering the files gave the same result after correcting an ordering dependency in the evidence report. A separate synthetic game containing recorded commands exercised 12 prompts and one standalone forced pass. Changing a prompt owner caused rejection, even though the blind searches were unchanged. The test of seven tactical questions also included two strategies, two solved endings and a proved longest defense. No human game was used.

### 3d.3n.4d · How deep in the visible game?

In the mixed desktop test, 80 ordinary worker submissions together took 19.76 s with graphics off and 38.32 s in a real Godot window. Those boards include many quick moves. We also saw a frame interval of 229 ms. The [display plan](../../tools/dupre_engine/advanced/display.json) repeats all 48 crowded positions as **288 decisions in the actual Advanced sandbox**. Use the same public seed and position order as the controller study. Keep all frame intervals through primary submission. Let the game complete each reaction and animation before loading the next position.

One 60 fps window per round and pace, with six frames to settle after each setup. Report time to primary commitment separately from animations and idle time. Compare the actual action including prompt answers with the corresponding headless submission in the same round. The [verifier](../../tools/dupre_advanced_display.py) repeats each live search at the observed cutoff and replays the game. The process schedule, UI, drawing and machine load all differ. This is a measure of the experience on this Mac.

[All 288 submitted moves](../../tools/dupre_engine/advanced/display-checked.json) passed at 2560 × 1600 on the Intel development Mac. All reached five, every Maximum turn reached six, and there were no emergency moves, overruns, royal gifts or missed immediate wins. The game replayed 325 distinct lines with 1,315 commands. The 288 actual decisions included two movement grants and three promotions.

| Rendered Advanced | Boards ≥5 | ≥6 | ≥7 | ≥8 | ≥9 | Median s | p95 s | p99 s | Longest s | Total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Maximum | 48 | 48 | 36 | 1 | 0 | 3.217 | 6.732 | 6.740 | 6.748 | 553.46 |
| Balanced | 48 | 44 | 18 | 1 | 0 | 1.022 | 2.456 | 2.995 | 3.641 | 167.83 |

| Acting king | Maximum ≥7 of six | Median wait s | Balanced ≥7 of six | Median wait s |
|---|---:|---:|---:|---:|
| Classic | 6 | 1.81 | 5 | 1.67 |
| Quarterly Initiative | 1 | 6.73 | 0 | 0.56 |
| Cannon | 3 | 6.61 | 1 | 1.09 |
| Arakne | 6 | 1.99 | 4 | 1.43 |
| Necromancer | 5 | 4.00 | 1 | 0.66 |
| Minotaur | 6 | 2.61 | 3 | 0.75 |
| Slime | 6 | 2.33 | 4 | 1.53 |
| Wraith | 3 | 6.57 | 0 | 0.85 |

At Maximum, 37 of 144 decisions reached the clock stop. Eleven used a partially completed comparison. At Balanced, all 144 used the forecast stopping rule. Of the 43,341 frame intervals sampled while waiting, ten exceeded 50 ms and two exceeded 100 ms. The longest was 125 ms. Animation and setup time are separate.

Compared with the corresponding unrendered decisions, Maximum lost one ply in 11 turns. On one Quarterly mirror the bishop moved a5–c3 instead of granting rook movement at e6. Both decisions completed six plies. The grant came from comparing two options during an unfinished seventh. At Balanced, every depth and move matched. Use this panel as evidence for this laptop and set of armies. Human openings, active effects and a slower device can change the distribution.

### 3d.3n.4e · What happens after interrupted work?

The [first planning and return runs](../../tools/dupre_engine/advanced/suspended.json) crossed a laptop lid closure and periods of maintenance sleep. Four planning batches and three return batches had unexplained wall gaps above 15 seconds. Openings took 18.44 s on a Classic decision and Advanced 10.18 s on a Minotaur decision. During the next Minotaur test the observer found a worker still busy after delivery. No complete trace of that last request survived. Keep both series out of timing and game results. Repeat both in full.

The [recovery probe](../../tools/check_dupre_advanced_resume.py) forces the first poll past its deadline while the worker is searching or when it has a solved result ready. A third test cancels a search. Use the affected Minotaur setup, a grant position and two Classic endings at both paces. These [12 probes](../../tools/dupre_engine/advanced/resume-checked.json) produced four labeled reserve moves, four discarded searches and four preserved solutions. Each stale ticket was inaccessible, and all 12 next requests returned a normal worker decision. In the four deliberate cancellations the worker still reported busy immediately after invalidation. This demonstrates a safe way that signal can occur. It cannot reconstruct the lost observation. Keep the normal test strict about delivery and collect a trace before failing if it recurs while awake.

### 3d.3n.4f · Installed desktop player

**Released for desktop testing on 25 December 2026.** The [release record](../../tools/dupre_engine/advanced/release.json) identifies the package `7664f4b11250`, its game rules, worker, Godot and 126 evidence files. [Qualification](../../tools/qualify_dupre_advanced.py) ties the measured results to that package. The [source](../../tools/dupre_engine/src/) matches the [archived version](../../tools/dupre_engine/advanced/composition.json) at `d3f344d311fa`. Subsequent experiments stay separate.

The installer launched the qualified game headlessly and the [original Openings](openings.md) launcher still reported `a6c96608e78f`. Building from clean sources reproduced both packages. A second rebuild from the Advanced source archive and a launch in a Godot window passed. The [replay study](../../tools/dupre_engine/advanced/example-checked.json) passed through the installed preview too, including playing out the ending and taking over the game. See [reproduction steps](advanced-validation.md) and [how to play](advanced-play.md).

Keep Advanced opt-in. The game remains on its ordinary AI. A new rule, opponent, device or tournament needs its own test. Extra time on a crowded board can be substantial, and human results are still open.

Across the ten qualification series, Godot checked 11,735 decisions by the two players and 521 responses, including 213 movement grants, 123 Raise Dead placements, 104 Splits, 80 promotions and a release. It replayed 60,584 lines containing 240,262 commands. There were four differences between the submitting engine's prediction of a prompt and the actual answer. All four were Openings predictions. Advanced answered two differently in the mixed smoke test. In both return trials Openings chose its own [previously observed Raise Dead placement](full-games.md#3d3i5a--two-real-players). No Advanced decision disagreed with its own controller. Repeated cases are included. The separate displayed-turn checks have their own totals.

**Compatibility checks.** All 669 Python tests and 12 Godot scenes passed after installation, including the ordinary CPU, both sandbox layouts and recording controls. The short [endgame test](../../tests/headless/dupre_endgame_soak.gd) for the regular opponent failed in its time-limited comparison under concurrent load. It passed alone. The test now compares policy at fixed work by default, leaving both of the timed profiles available. Three fixed-work runs agreed across all 16 games including two simultaneous runs. The timed check passed again separately. This changes no game setting.

### 3d.3n.4g · Play both colors

The [pair review](../../tools/review_dupre_advanced_pair.py) checks the two games together, after blind analysis and complete replay. Accept a pair for development if both games started normally in Classic, swapped the controlled side, kept the same seed, Auto, Maximum, advice and the seven-second limit, reached actual results and included search beyond the book. Keep mixed settings, edits, forks, late moves, emergency actions and incomplete games visible. Duplicate reports count once. A successful check establishes the recorded conditions. Only the player can confirm who was using the controls.

The [scripted test](../../tools/check_dupre_advanced_pair.py) uses the installed sandbox, switching sides and starting the second game with Reset. The [results](../../tools/dupre_engine/advanced/pair-checked.json) cover four games. The first two passed the settings checks but ended after just four moves each, all four AI decisions from the book. They stayed out of the completed sample. In the other two, the script walked the human-controlled king into the attack. Dupré finished in eight and nine actions. Both exposures and all four notes came through in the replay. Blind review checked 79 lines from 13 AI positions across the two tests. All 25 played actions replayed, with no emergency or late submissions. These scripted examples contribute zero games to the human strength results.

See [how to play a pair](advanced-play.md#how-to-test-strength) and [how to review it](advanced-validation.md#check-both-colors).

### 3d.3n.4h · Resume a study and play

Test [Fork Here](advanced-validation.md#try-the-installed-player-after-fork-here) on the installed scene. Include every illustrated start, both sides of the Quarterly story on turn 44 and the en passant opportunity on turn 43. The sandbox opens the recording and starts a new one from the selected position. On each turn the [test](../../tools/check_dupre_study_play.py) enables Auto for the side to move and gives the player fresh memory. Simulate human reactions through the usual board control. Reopen each child game and replay the new move before proceeding.

The first pilot exposed a shutdown warning. The final Raise Dead response could leave a [skull effect](../../effects/skull_burst.gd) dismissing when the test quit. The test now waits for the last effect to leave the scene tree after the final replay. The preview and its seven-second allowance are unchanged.

**[All 20 turns passed](../../tools/dupre_engine/forcing/study-play.json).** The installed worker handled every first action, both paces and all four AI choices, with no fallback. Two human choices used the first legal square for testing. Every child game retained the right parent and position. Dupré's longest wait was 6.74 seconds at Maximum on the Quarterly attack. His deeper search ran out of time there. He still played h6–h2.

| Fork | Illustration | Maximum | Balanced |
|---|---|---|---|
| Classic, seven-action win | Nh4×g6 | Same, proved | Same, proved |
| Classic, eleven-action win | Qe4–e6 | Qe4×g6 | Qe4×g6 |
| Cannon pursuit | Kc3–d4 | Same | a3–a2 |
| Necromancer 49 | a6–a7 | b6×c7 | b6×c7 |
| Necromancer 113 | Qh8×g7 | Summon on h6 | Summon on h6 |
| Quarterly attack | h6–h2 | Same | Same |
| Black on turn 44 | Give f2 knight movement | Same, proved | Same, proved |
| Quarterly defense | Be2–h5 | g5–h6 | g5–h6 |
| After the bishop falls | g5×h6 en passant | Same | Same |
| White on turn 44 | c3×c6 | Same | Same |

“Same” includes the resulting position. “Proved” means the installed player itself verified a winning strategy. The separate analysis that supplied the illustration does not contribute to either player's search. This is a control and replay test on selected positions. A different first move needs independent grading.

### 3d.3n.5 · Compare with the regular game opponent

The [supplemental match](../../tools/dupre_engine/advanced/regular.json) asks a different question from the Openings duels. Use the regular Dupré defaults against Advanced Maximum. Give both seven seconds per decision. Preserve the regular player's 4,096-unit work limit and the native player's own forecast stop. Swap the player colors in all eight mirror matchups from two starts each. Run the normal game with advice on. Separately develop both armies through a fixed quiet line and let the players take over with fresh histories and advice off. Check legality and quietness before starting any games. Keep these 16 pairs separate from the comparison with Openings, any human games and campaign promotion.

**[Original comparison](../../tools/dupre_engine/advanced/regular-checked.json) · Advanced won 25 games and lost none.** Seven games reached 120 actions. Each king had an Advanced win in each starting group. In Classic, Quarterly and Necromancer it won all four games. The 16 developed games remain valid for the current sandbox. The opening preset needs the separate [first-turn correction](#3d3n5d--start-on-the-same-turn-as-the-sandbox).

| Start | Advanced wins | Regular wins | Unfinished | Median Advanced wait | Median regular wait |
|---|---:|---:|---:|---:|---:|
| Original preset with book | 12 | 0 | 4 | 2.72 s | 7.005 s |
| Developed without book | 13 | 0 | 3 | 4.02 s | 7.006 s |

Across the 32 games, Advanced used 4,804 seconds for 1,357 primary decisions. Regular Dupré used 7,480 for 1,342. These are elapsed waits through submission. Regular Dupré exceeded seven seconds on 774 occasions, by at most 62 ms. He made 764 fallback decisions, including 722 at the breadth limit. Both players submitted legal commands throughout. Advanced used 27 book moves, made 58 verified decisions and finished six or more plies on the other 1,272. He completed seven or more on 991. The longest wait was 6.731 seconds. No emergency was used.

The referee checked 2,699 actions and 151 choices. One opponent response differed from the forecast. After action 107 of Slime with Advanced as White from the preset, regular Dupré chose c3 during Split. Advanced expected e4. White won on action 111. Of [25 immediate danger warnings](../../tools/dupre_engine/advanced/regular-defenses.json) on regular Dupré, 24 were already forced. In the remaining case White's Minotaur army could have held past the next action with f4–e5 instead of h1–g1. The clock flags are separate.

### 3d.3n.5a · Do the previews differ without advice?

The [second comparison](../../tools/dupre_engine/advanced/quiet.json) uses the same developed starting positions as the regular-player series. Keep the controlled opening, seed, color assignments and fresh memory identical. Replace the regular opponent with Openings on Maximum. Give both sides seven seconds per action with opening advice off.

Compare both games in each pair. Count the first divergence including prompt answers, identical games, cycles, wins, draws, unfinished games and waits. The armies have already developed when the game begins. Count the 120-decision cap and the first 16 played actions from there. Keep this comparison separate from the book games.

**One win, two losses, 13 unfinished.** In the [16 developed games](../../tools/dupre_engine/advanced/quiet-checked.json) Advanced won as Black with Minotaur in 102 actions. Openings won as Black in 74 and as White in 85 with Quarterly. The matchups account for all three finishes. Only Cannon played the same whole game after the swap. All [three warnings](../../tools/dupre_engine/advanced/quiet-defenses.json) occurred in verified losses. No player needed an emergency move or exceeded seven seconds. Godot reproduced 1,821 decisions, 78 choices and 12,786 forecast lines with no differences.

| Player | Decisions | Median | 95th percentile | Longest | Finished 7+ plies | Finished 8+ |
|---|---:|---:|---:|---:|---:|---:|
| Advanced | 909 | 1.45 s | 6.71 s | 6.725 s | 836 | 176 |
| Openings | 912 | 1.45 s | 6.71 s | 6.725 s | 831 | 0 |

The depth counts exclude special returns such as a verified win or longest defense. Advanced made 21 attempts to vary an earlier move and changed all 21. A controller's history sees repeated positions during play even when the game ends outside a cycle.

### 3d.3n.5b · When was it still possible to hold?

A defeat may be inevitable on the last turn. The [defense study](../../tools/dupre_engine/advanced/saves.json) asks when the losing player last had a way to keep playing past the observed finish, or win or draw by then. Starting with the earlier four-action checks, extend backward to at most eight actions. Stop at the first defense or incomplete proof. Preserve responses that occur during the winner's move separately. Include every decisive game, keeping the series separate. The 16 earlier decisive preview games and the provisional scores against regular Dupré were known when this was designed.

Give both desktop previews the same fresh positions where a primary move by the losing side could have delayed defeat. Clear histories, skip opening advice and use both paces under the ordinary ceiling. Try three times per position, changing the order. A saved position requires two timely successes and a proof of survival from the resulting board against all subsequent replies. Count cases where the opponent had a choice during that move separately. The deadline for a defense is the actual finish of that game. It need not be a good position in the long run.

The [44 decisive games](../../tools/dupre_engine/advanced/saves-found.json) yielded **20 positions where the losing side could have played a different primary move and held past the observed finish**. All 20 were regular Dupré decisions against Advanced. There was one with two actions left, eight with four, ten with six and one with eight. This measures survival through a deadline. It says nothing about who would win a longer game.

In another game White's move gave Black two Split choices on Slime action 107. Here the defender needed a different response during the other side's turn. In 13 games the win was already forced with eight actions left. Ten more reached the study's search limit before the last defense could be settled. The investigation added 103 exact questions or attempts. The game checked 6,177,553 actions and 689,644 choices beyond the earlier review.

### 3d.3n.5c · Why did Quarterly lose with both colors?

The [two losses](../../tools/dupre_engine/advanced/quarterly.json) raise two different questions. The first divergence was Black's grant on action eight. Openings kept the bishop grant to h6. With five options compared at the unfinished seventh ply, Advanced switched to a rook grant to a7. Test every partial comparison in the two games against the completed seventh ply. Count any miss. The other seven partial selections happened after the players were already on different paths.

Much later, Advanced moved on action 65 as White and 76 as Black. He finished seven plies within half a second and predicted that searching deeper would exceed the ordinary work target. His next search in each game reported a loss in eight actions. Reopen the two earlier decisions up to ten plies and 56 million transitions. Separately check whether either loss was already inevitable by the original finish. Preserve the official outcomes and the eight-action limit for the broader study.

**All eight changes matched the completed seventh ply.** After [rechecking every legal root](../../tools/dupre_engine/advanced/quarterly-earlier.json), including the grants, no competing option scored higher. The opening switch to the rook on a7 scored +20 against +10 for the earlier bishop on h6. Keep the partial comparison rule. This result says which move won the seven-ply comparison. It does not explain the two defeats.

| Later Advanced decision | Played after seven plies | After eight | After nine | Ten |
|---|---|---|---|---|
| White 65 | g5–h6, +80 | h2–g2, −10 | h2–g2, +70 | Incomplete |
| Black 76 | f7–g6, −10 | f7–g8, −70 | f7–g8, forced loss forecast | Same forecast |

Both [played moves](../../tools/dupre_engine/advanced/quarterly-later.json) left Openings a verified win within nine more actions. In one case the first reply is h7–h6. In the other it is d3–e4. The first pass did not settle the two original ten-action questions or the two substitute moves. Both seven-ply searches had stopped because of predicted work. The next iteration actually needed 9.30 million transitions as White and 2.43 million as Black. Preserve those cases as separate tests for spending spare time and for verifying a loss.

[A later search settled both questions](#3d3n7f1--fit-longer-proofs-in-memory). White could have held with h2–g2. As Black, Dupré could have delayed the loss with f7–g8. No move could prevent defeat through the tenth action in that game.

### 3d.3n.5d · Start on the same turn as the sandbox

**The player and the test fixture entered White's first turn differently.** The [game model](../../scripts/core/chess_model.gd) marks the current side's king as having entered turn one. [Reset](../../scripts/sandbox/board_sandbox.gd) does the same. Loading a saved position preserves its flags. The [older opening fixtures](../../tools/dupre_engine/repertoire/probe.gd) loaded a preset in which both first entries were still pending. On White's next turn, one update went toward clearing that flag. Black's timing was correct. Both participants in each earlier comparison received the same starting position when playing the same color.

The [new start checks](../../tools/dupre_engine/advanced/reset-starts.json) captured **64 real sandbox resets** and 64 fresh games. Both agree on every public field after matching the initial piece IDs one-to-one. New boards allocate IDs by square, resets by placement order. Tests keep the actual IDs. For the initial board and after d4 and e4, each of the 192 reset positions differs from its earlier fixture in just the one White flag, after matching unused random streams.

| White army | First action with earlier readiness, on the quiet line | Extra legal routes on that action |
|---|---:|---:|
| Classic, Wraith | No change | 0 |
| Arakne | 3 | 0 |
| Quarterly Initiative | 5 | 15 |
| Necromancer | 5 | 16 |
| Slime | 7 | 4 |
| Cannon | 9 | 35 |
| Minotaur | 9 | 1 |

Use the [reset positions](../../tools/dupre_sandbox_starts.py) for future new-game comparisons. Leave saved states intact. The differences above are for particular boards. A ready ability may have no targets. The [16-action development sequences](../../tools/dupre_engine/advanced/regular.json) chose the same legal primary commands with no prompts before and after the change. All eight final positions match exactly. Keep the earlier developed games as the only observations for those positions. This includes the two Quarterly losses.

The [repeat plan](../../tools/dupre_engine/advanced/reset.json) preserves both controllers, time limits, arms, ordering and seeds. Recheck the opening test, the complete pairing grid, the 16 turn-one games with ordinary Dupré, the 32 direct games with Openings and the 16 separate Classic games. A clock can change a decision even with the same board and opening seed. Keep the earlier preset results available for diagnosing the difference. Do not pool the samples.

#### 3d.3n.5d.1 · Which change affected the first decision?

Compare the [first different action](../../tools/dupre_engine/advanced/reset-changes.json) in each matching pair. A decision might change because the ability is available one turn sooner, or because the clock ran out at a different point. For primary moves by a preview, compare the public board, opening suggestion, remembered routes and work limit. Where only the board and work differ, try each board at **both** recorded limits. A completed search keeps its ordinary pacing rule. An interrupted search gets the work completed before the interruption. Confirm the resulting lines in Godot.

Keep changes of advice, secondary choices, game mechanics and decisions by regular Dupré separate. This test can associate the first divergence with a particular input. The rest of the game can develop many different ways.

### 3d.3n.5e · Did either player miss a short win?

The preview's first search iteration can signal an immediate win. Regular Dupré doesn't supply that field. Give [the same test](../../tools/dupre_engine/advanced/chances.json) to both sides of every actual game. Start from the public position, independent of search results, time, advice or material. Ask if the player to act can force victory in a single primary action. Separately ask about victory within three. The second count includes immediate wins. Promotions and reactions belong to their actual owners and take no extra ply.

A positive answer needs a complete strategy against every defense. Test the actual settled position to see if it preserves the opportunity. Test the board before the opposing turn to determine whether the other player could have prevented it by the same deadline. Keep cases involving an opposing response separate when assigning responsibility. An alternative that holds for three actions might lose on the fourth.

Count every occurrence in play. Check identical questions once per series. Distinguish the number of different positions, actions and games. An attack can appear at multiple consecutive decisions of the same player. A win still on the board at the cap counts as unfinished.

All immediate wins in the two original preview series were taken. The three-action checks verified **all** positions including those where no win existed. In the [Classic series](../../tools/dupre_engine/advanced/chances-mirrors.json), Advanced converted 8/8 and Openings 4/4, spread across six games. In the [original main series](../../tools/dupre_engine/advanced/chances-games.json) Advanced converted 10/11 and Openings 9/9.

The one exception is informative for both players. On action 112 Black could have held past that deadline with a7–a6. Instead h7–g7 offered White a queen capture that wins in three. Advanced let Black survive by summoning instead. [The placement study](#3d3n7d--a-three-action-win-missed-at-depth-seven) checks every response to the capture.

Against [regular Dupré](../../tools/dupre_engine/advanced/chances-regular.json) in the original games, **Advanced had 49 chances to win within three actions. Regular had none.** The referee settled all 2,655 different positions at each horizon, including those where neither side found a quick win. The 49 opportunities appeared in 25 games and included the 25 immediate wins. Advanced won by every deadline in play. He offered regular no forced win in three on any of regular’s 1,342 turns.

The [placement checks](../../tools/dupre_engine/forcing/tactical-regular.json) distinguish 48 forced conversions from one escape that went unplayed. In the game from the initial position, Black’s c4–f1 on action 40 wins against all four opposing placements. In the developed game, White’s b6–c7 on action 49 [needed Black's help](#3d3n7i1--a-win-with-two-escapes). There was a different winning move in that position.

In the [developed games against Openings](../../tools/dupre_engine/advanced/chances-quiet.json), each side took all its short wins. Advanced had two in one game and Openings four in two games. All six were already forced after the preceding moves. Searching only for errors on the last few turns would miss the earlier Quarterly defense.

**Across the original 96 games**, the one- and three-action checks cover all 9,857 turns. Within each series, repeated questions shared their verification. Across the four series the game checked 8,146 positions at each horizon, including negative answers. It resolved 15,513,641 primary actions and 1,189,113 choices. These counts include follow-up checks on how the attacks were played.

| Player | Turns | Immediate wins taken | Three-action chances followed by a win in time |
|---|---:|---:|---:|
| Advanced | 4,935 | 35/35 | 69/70 |
| Openings | 3,580 | 8/8 | 17/17 |
| Regular | 1,342 | 0 available | 0 available |

These are observations on different schedules, with several opportunities often belonging to the same game. A player can win the actual game despite missing a stronger defense. There were 44 completed games and 43 immediate wins. In the other game, Balanced Cannon against Advanced Slime, a mortar aimed at g8 took the last hit point from Black’s king on h8 as Black finished action 85. White needed no further move.

### 3d.3n.6 · How often did play match the forecast?

Use [the three-action review](../../tools/dupre_engine/advanced/forecasts.json) on all direct matches. Take the line available when a controller submitted its first action. Replay it with that player's own model of the other side's choices. Does the actual opponent make the predicted reply? If so, does a fresh search by the original player commit to the same follow-up?

Keep exact paths, promotions, grants and responses by either side. A different Split during the first action breaks the forecast immediately. Check the final board for every match. Include only timely ordinary forecasts at three plies or more, with multiple legal starting options, three predicted alternating decisions and three actual decisions available. Exclude repeated positions in a game and changes from interrupted comparisons. Retain the reasons for every exclusion. Use the repeated-position trial as a dry run only.

Treat agreement as a description of the play. Both controllers may share a blind spot. A reply can be compulsory. A stronger follow-up can differ from an earlier guess. Keep these overlapping observations separate from M4. For campaign pacing, add the measured time through primary submission **per side per encounter** over all moves, including advice, solved positions and unfinished games. Animation and later reactions take additional time.

#### Matched forecasts and encounter times

The first fraction counts correct replies among eligible forecasts. The second counts matching follow-ups among those correct replies. Time is the sum of waits for that side in a game, in seconds. It includes every move, including decisions excluded from the forecast comparison.

| Games | Player | Reply | Follow-up | Median s | p95 s | Max s | Decisions ≥6.7 s |
|---|---|---:|---:|---:|---:|---:|---:|
| [24 Balanced](../../tools/dupre_engine/advanced/forecasts-games.json) | Advanced | 561/1,199 | 318/561 | 34.66 | 50.03 | 57.93 | 0 |
| 24 Balanced | Openings | 567/1,213 | 302/567 | 26.95 | 40.51 | 41.20 | 0 |
| 8 Maximum | Advanced | 175/354 | 91/175 | 89.73 | 157.69 | 157.69 | 30 |
| 8 Maximum | Openings | 162/354 | 96/162 | 93.23 | 234.20 | 234.20 | 43 |
| [16 Maximum Classic](../../tools/dupre_engine/advanced/forecasts-mirrors.json) | Advanced | 353/746 | 201/353 | 53.66 | 72.54 | 72.54 | 0 |
| 16 Maximum Classic | Openings | 354/761 | 204/354 | 47.85 | 91.01 | 91.01 | 0 |
| [16 developed](../../tools/dupre_engine/advanced/forecasts-quiet.json) | Advanced | 378/843 | 198/378 | 123.64 | 212.18 | 212.18 | 67 |
| 16 developed | Openings | 375/859 | 205/375 | 138.93 | 218.91 | 218.91 | 75 |
| [16 preset games](../../tools/dupre_engine/advanced/forecasts-regular.json) | Advanced | 135/606 | 72/135 | 151.19 | 283.82 | 283.82 | 143 |
| 16 preset games | Regular | — | — | 226.89 | 387.27 | 387.27 | 390 |
| 16 developed games | Advanced | 141/556 | 75/141 | 155.38 | 360.95 | 360.95 | 140 |
| 16 developed games | Regular | — | — | 238.58 | 418.40 | 418.40 | 415 |

On the 24 Balanced games Advanced foresaw the reply on 46.8% of eligible moves and played out both subsequent decisions on 26.5%. For Openings these were 46.7% and 24.9%. The two players share much of their search code, yet even at Maximum more than half of the opposing replies differed from what Advanced anticipated. Requiring an opponent to follow the most likely line would miss the important question of how well the player reacts when surprised. The [alternate replies](#replaying-plans-and-trying-another-defense) exercise that directly on familiar positions.

In the slowest of these eight Maximum matches, Advanced spent 2 minutes 38 seconds thinking across the game. Keep Maximum as a separate choice in the sandbox. Test player tolerance for the **whole encounter** before choosing campaign defaults.

Against the regular brain the reply match fell to **22.3%** from the initial preset and **25.4%** from developed positions. Advanced still won 25 of these 32 encounters. A strong player might expect a better defense than the one he actually faces. The regular brain lacks a comparable forecast in these recordings. Count its wait across all its moves.

### 3d.3n.6a · What was happening at the cap?

The first 24 Balanced games produced 16 games still running after 120 decisions. The [follow-up](../../tools/dupre_engine/advanced/unfinished.json) keeps every original result. Test how often one player already had a win within the next four actions. Verify every claimed outcome against the game and give either side its real responses. Check any eligible exact Classic ending separately.

The original indicator reports whether the longest repeated sequence is still running. Also look for a **shorter** cycle continuing at the cap after an earlier longer one. Check which of the Advanced decisions after the first pass through that cycle brought back history and which actually tried a different move. Measure how long each game has gone without a change of piece identity, type, color, health or movement grants and without any pawn moving. A long interval can contain serious threats.

As a [rehearsal on the return segments](../../tools/dupre_engine/advanced/unfinished-returns.json), the referee replayed 221,165 actions and 372,011 choices. Neither player could force a win within four moves at any of the 44 caps. The independent Classic solution still found wins in eight. In the Advanced Arakne–Wraith repetition at Balanced, the right histories arrived on all 16 repeated moves. Eight decisions finished at six plies. The other eight all reached the extra work limit before finding a substitute.

In the [ten capped Classic games](../../tools/dupre_engine/advanced/unfinished-mirrors.json), 60421 with Advanced as White was three decisions from a forced win. Qb5–b6 wins against every reply. This game keeps its original unfinished result. Neither side could force a win within four actions on the other nine boards. Five games ended with at least 16 actions without the changes measured above. Three ended in a cycle.

Neither side could force a win in four actions from any of the [22 unfinished main games](../../tools/dupre_engine/advanced/unfinished-games.json). Four ended in cycles. Eight went at least 16 actions without a pawn move or a change in the listed piece properties. The two Balanced cycles involved Classic and Quarterly mirrors. Both Maximum cycles came from the same Slime start with the controllers reversed. All 83 attempts across the four cycles to find a less-used tied option produced just two changes. Both remained inside a Slime cycle.

Neither side could force a win within four actions in any of the [13 unfinished developed games](../../tools/dupre_engine/advanced/unfinished-quiet.json). None ended in a cycle. Just one spent at least 16 actions without a pawn move or a change in the measured properties. The referee played 39,420 primary actions and 28,151 choices. No cycle qualified for a departure experiment in this series.

At the [seven caps against regular Dupré](../../tools/dupre_engine/advanced/unfinished-regular.json), neither side had a win in four. Two games finished in cycles. The history was present on 26 repeated Advanced moves with Minotaur from the start and 24 with Slime from a developed board. All 50 attempts to vary exhausted the extra work allowance.

### 3d.3n.6b · Could Dupré leave the cycle?

The [exit study](../../tools/dupre_engine/advanced/exits.json) takes each different public board and completed depth encountered by Advanced after the first period of a cycle still active at the cap. Score every legal route individually. Require that moving elsewhere actually produces a position outside the entire cycle. Also check whether there is a departure with no prompt, no loss of king health under any immediate response and the same score at the completed horizon.

This distinguishes running out of time to test a real alternative from having to accept a lower score to try something new. A departure can still come back to the same position later. Keep the whole analysis offline.

The [return rehearsal](../../tools/dupre_engine/advanced/exits-returns.json) found no equal way out on **any of the four** Arakne–Wraith boards. On each, the cheapest protected departure cost ten evaluation units. This held across all 213 choices and 11,124 immediate replies. At seven plies the additional checks ran out of work. At six they never ran. More time for the same checks could not have fixed this case at the same depth.

The [three Classic cycles](../../tools/dupre_engine/advanced/exits-mirrors.json) were different. All six distinct Advanced decisions completed eight plies and had at least one equally scored, less-used move that passed the protection check and left the loop. All 26 actual repeat checks exhausted the extra allowance. In seed 60424 this happened 17 times, even though f8–g7 and g8–g7 respectively were safe exits. Each visit paid to check the same candidates again. Across all six positions the full comparison priced 124 choices and replayed 4,433 replies.

The [main games](../../tools/dupre_engine/advanced/exits-games.json) repeated both patterns. Of the six distinct Balanced decisions, both in Classic and three of the four in Quarterly had protected exits at equal value. On the other Quarterly decision, leaving safely cost 20. In the Maximum Slime games, **none** of the five decisions had an equally scored safe exit. The smallest concession was ten on four positions and 20 on the fifth. This held across 274 choices and 8,587 immediate replies. A player who can check more alternatives could still stay in those loops.

[Against regular Dupré](../../tools/dupre_engine/advanced/exits-regular.json), all four Minotaur positions needed a concession worth ten units at seven plies. The two Slime positions offered one and six equally scored departures respectively. Paying for more comparisons at the same depth can only help the latter two.

### 3d.3n.6c · Would a better order be enough?

The [diagnostic](../../tools/dupre_engine/advanced/exit-probes.json) tests only the decisions above where Advanced exhausted the extra allowance at seven or more plies. Keep the ordinary score, depth, move order and complete tables. In an isolated command-line build let the check for ties run to completion. Separately give it perfect knowledge of which candidate to check **first**. The latter is a cost test. A real opponent still needs to identify the candidate. Check each new line in the game.

The [two eligible Arakne–Wraith decisions](../../tools/dupre_engine/advanced/exit-probes-returns.json) took 937,573 and 517,061 extra resolutions to finish. Neither changed the move. In the [three Classic pairs](../../tools/dupre_engine/advanced/exit-probes-mirrors.json), the existing order could get out at all six positions with enough work. The last two columns show the cost of confirming a tied exit, measured as additional game transitions. Each originally had an allowance of 375,000.

| Seed | Action | Ordinary search | Current order | Cheapest exit tried first |
|---|---:|---:|---:|---:|
| 60417 | 110 | 1,042,407 | 472,759 | 71,023 |
| 60417 | 112 | 1,039,552 | 496,402 | 28,096 |
| 60421 | 116 | 1,146,683 | 807,261 | 807,261 |
| 60421 | 118 | 931,811 | 806,669 | 691,835 |
| 60424 | 88 | 1,515,052 | 1,878,967 | 890,675 |
| 60424 | 90 | 1,143,891 | 950,638 | 1,113,185 |

Even a perfect choice of first probe would fit the allowance on just two boards. Of 14 isolated checks, five fitted. All five preserved the original decision when cut one transition short and switched at the exact cost. Trying a move later can cost less because earlier work provides information. An ordinary search repeated from scratch cost more than the extra work missing from each of the six attempts. Test reuse before recommending extra waiting. A reused result could differ in memory state and search order, so these figures give no guaranteed saving.

In the [main games](../../tools/dupre_engine/advanced/exit-probes-games.json) the best possible order worked on both Classic visits. Each had two different protected routes that fit if tried first. On the three Quarterly visits with known protected exits, trying that route first still cost 768,790 to 992,742 resolutions, well over 375,000. Extending the check on the Slime position just picked a different move within the cycle. Count changes and real departures separately.

For [Slime on actions 74 and 76](../../tools/dupre_engine/advanced/exit-probes-regular.json), the full check could select the rook move h8–d8 at costs of 1.52 and 2.07 million. Testing an eligible departure first could reduce those figures to 245,145 and 159,610. The four Minotaur moves stayed unchanged with up to 4.50 million extra transitions. None of these six boards qualifies for the [Classic reuse test](../../tools/dupre_engine/advanced/reuse-regular.json).

### 3d.3n.6d · Reuse the earlier comparison

The [prototype](../../tools/probe_dupre_advanced_reuse.py) runs two real questions in a single command-line process. It retains the completed ordinary search before any variation. Keep the first visit's score, candidate bounds and history of completed depths. Start the second visit with a new deadline, cancellation state and empty transposition table. One version also restores the small table used to order moves. New work on that second request may use the **same total** that the release actually spent on the request. Previously completed work never counts toward fresh depth.

Limit this [feasibility test](../../tools/dupre_engine/advanced/repeat-reuse.json) to ordinary late Classic mirrors. Require the same public board, piece identities, last move, rights, actor, pace and latest submission. Only the turn number and unused random placeholders can differ. Check that it really is a later visit, within the twelve-entry memory. The [two rehearsal cases](../../tools/dupre_engine/advanced/reuse-returns.json) lie outside the scope.

| [Six Classic positions](../../tools/dupre_engine/advanced/reuse-mirrors.json) | New resolutions on return | Protected exits | Still limited | Estimated retained bytes per board |
|---|---:|---:|---:|---:|
| Advanced | 9,069,396 | 0 | 6 | 0 additional |
| Earlier comparison only | 6,125,081 | 5 | 1 | 9,140–12,960 |
| Also keep the move-ordering history | 5,812,416 | 5 | 1 | 41,908–45,728 |

This saved 32.5% or 35.9% of work on these returns. Both versions kept the same eight-ply scores. They found the same five alternatives, at least one per cycle, and both exhausted the allowance on action 88 in seed 60424. The referee rechecked 181 replies. Each alternative survived an interruption test one transition short and the exact completion boundary. Both versions refused reuse on all 12 mismatch tests. This includes a different submitted move, stale age, a new allocator, book advice and an interrupted prior search.

These positions motivated the experiment. The two visits run next to each other, so this leaves real storage across intervening turns, changes in setup and consequences after leaving a cycle for further tests. The cost of the actual order table was an extra 32 KiB for each board.

The [two qualifying visits from the main games](../../tools/dupre_engine/advanced/reuse-games.json) used Balanced, with seven completed plies. Both variants found e8–c8 on action 105 and f4–e3 on action 107, each at the unchanged score of 40. The game replayed 72 replies. New work on those two visits fell from 2,322,866 to 1,224,430 with just the earlier search, or 1,107,353 including its history. The other four positions were outside Classic.

**Clock check.** All 72 pairs of timed requests matched their own untimed answers and finished inside 6.7 seconds per search. The [six Classic positions](../../tools/dupre_engine/advanced/reuse-clock-mirrors.json) and [two from the main series](../../tools/dupre_engine/advanced/reuse-clock-games.json) each ran three times per method, rotating the order. No position qualified from [regular](../../tools/dupre_engine/advanced/reuse-clock-regular.json), [developed](../../tools/dupre_engine/advanced/reuse-clock-quiet.json) or [return](../../tools/dupre_engine/advanced/reuse-clock-returns.json) games.

| Median native time on the second visit | Search again | Earlier comparison | Also keep move order |
|---|---:|---:|---:|
| Classic seeds | 927 ms | 508 ms | 490 ms |
| Main | 794 ms | 415 ms | 374 ms |

Over both visits together the earlier comparison saved 18.6% of total native time in the Classic seeds and 23.4% in the main series. Adding the history raised those savings to 19.1% and 25.0%. Storage in a real match and controller overhead are outside these times. If we revisit this, start with the smaller record. Check why a side repeated before using that extra time to pick a different move.

### 3d.3n.6e · Does leaving a loop last?

The [continuation test](../../tools/dupre_engine/advanced/exit-consequences.json) asks whether a tied departure lasts more than one action. For each protected Classic exit found by reusing the earlier comparison alone, try the original move and the alternative. Give the current player the history of his actual moves up to that point. After the first action, let both unchanged search programs choose again. Apply the same pace and stop at 16 primary moves including the fork. Remove the wall deadline for both branches. Try to reproduce the original recorded moves on the control branch before interpreting a change.

Count contact with the original cycle, any cycle still active at the end, the first pawn move or change to pieces or health, material and any actual result. A return to an earlier board can be correct. A capture, exchange or pawn move can make the position worse. Preserve the outcomes of the real games. The same game can contribute more than one choice, so count the first such decision per game separately.

In the [main games](../../tools/dupre_engine/advanced/consequences-games.json) the two departures came from one game. On action 105 the rook moved from e8 to c8. By the fourth action the game was back in the original cycle. On action 107 the king instead moved from f4 to e3, allowing the opposing king to take the bishop on e5 immediately. The three-point material lead disappeared. With the original move, the lead lasted all 16 actions.

In the [Classic seed series](../../tools/dupre_engine/advanced/consequences-mirrors.json) the five departures came from three games. Each escaped the original loop. Black, played by Advanced, lost twice. The five unchanged continuations all remained in their original cycles.

| Seed and action | Changed move | Within the 16 actions |
|---|---|---|
| 60417 · 110 | g3–g5 | Two points behind became four. |
| 60417 · 112 | d7–d5 | Same material change, different line. |
| 60421 · 116 | d8–e8 | Repeated a different four-action cycle. |
| 60421 · 118 | d7–e8 | White won on the tenth action. |
| 60424 · 90 | g8–g7 | Black took the queen and lost on the twelfth action. |

The first tested change per game therefore produced a material decline, a new loop and a loss respectively. All 74 available actions from the two original sets of continuations (30 main and 44 on the seeds) were reproduced. The checks replayed 1,345 forecast lines and 5,900 immediate replies. Neither faster reuse nor equal evaluation alone justifies the change. A position can repeat because the losing side is holding on.

#### 3d.3n.6e.1 · Could the opponent force those finishes?

For every decisive [fork](../../tools/review_dupre_advanced_forks.py), give the actual winner the same deadline after **either** move. Give the proof search the rest of each observed branch as ordering hints and a limit of ten million transitions. Replay all claimed strategies in Godot. A single actual loss does not establish that the first choice caused it.

The [first round](../../tools/dupre_engine/advanced/forks-mirrors.json) proved the win after d7–e8 in seed 60421. White can start with f5xc8. The game checked 227 actions and 93 terminal branches. The other three questions hit the limit. No main-game continuation ended in a win.

#### 3d.3n.6e.2–3 · Verify the attack and try to hold

The [next test](../../tools/dupre_engine/advanced/counterplay.json) uses a solver focused on finding a win. It can try fewer actions on the last turn. Any strategy it finds must still win against every legal response in Godot. Failure to find one says nothing about survival.

In 60424 after g8–g7, White can force the win starting with the bishop from h4 to f6. Godot checked 1,509 actions, with White winning all 723 endings within 11 further actions. The queen sacrifice seen in the actual continuation is one way it can end. Either loss is a reason for caution about leaving a loop. To blame the loss on the change itself we need the other half of the comparison.

After the original king moves, separate the proof into one case per legal White action. Have Godot enumerate the actions and produce every successor. Give the solver the remaining deadline from each position. One winning branch for White is enough to settle the result. To give Black credit, verify Black's defense in **every** branch.

**[Full check on 60421](../../tools/dupre_engine/advanced/counterplay-checked.json).** After Kd8, all 39 White moves have a defense. Godot settled 26,491,648 subsequent actions and four promotion options over 24,615,136 leaves. Black can hold for nine more actions in total. The same procedure on 60424 after Kf8 reached the work limit on 32 of 41 branches. That question required a more compact comparison.

### 3d.3n.6f · Reuse a verified defense

The [Classic proof experiment](../../tools/dupre_engine/classic_proof/plan.json) targets the two difficult repetitions in 3d.3n.6e. It changes how the offline tools demonstrate a result. The installed opponent plays as before.

The [solver](../../tools/dupre_engine/classic_proof/propose.cpp) can reuse an answer when the same board returns with the same number of actions left. The [game referee](../../tools/dupre_engine/classic_proof/verify.gd) builds its own table. A reference must lead to a completed proof with matching state, including piece order, identity, moved flags, actor and deadline. Only moved Classic kings and ordinary single-hit pieces are eligible. Pawns may belong to at most one side. No castling, en passant, abilities, hazards or secondary objectives can affect the result. Promotion is still a real decision.

On the final attacking turn of a defense, a win in these positions requires reaching the king. The referee generates every legal route and rejects the shortcut if one reaches the opposing king. It resolves potential promotions including every choice. On the [30 comparison positions](../../tools/dupre_engine/classic_proof/controls.json) it also played out **all** 139,034 routes checked this way, resolving 48 additional prompts. All results agreed with ordinary verification, including eight wins and 22 defenses through the deadline. The instrumented and optimized proposals matched. All 12 invalid tests failed as intended. Four excluded boards and a zero-work search produced no answer.

**60421.** After the [original king move](../../tools/dupre_engine/classic_proof/60421-control.json), Black can hold for another nine actions. The game played 875,969 primary actions, reused 237,607 completed results, checked 8,056,658 final routes and resolved one additional promotion with all four choices. Every one of White's 39 initial actions was covered. After [switching to Ke8](../../tools/dupre_engine/classic_proof/60421-departure.json), White can win in nine starting with Qxc8. That proof took 180 actions and eight references. Here the equal-score change **would surrender a defense**.

**60424.** Both unassisted searches filled the table at four million entries. Splitting them into the separate White responses was enough to find a win either way. After [Kg7](../../tools/dupre_engine/classic_proof/60424-departure.json) the first suggestion Bf6 worked. After [the original Kf8](../../tools/dupre_engine/classic_proof/60424-control.json), the 28th suggestion Be7 worked. The separate searches in that second case spent 54,950,023 transitions in all. Only the winning branch needed game verification. It covered 397 actions including Be7, with 190 endings. The other 27 searches have no independent verdict. Here the departure **did not cause** a loss by the observed deadline.

### 3d.3n.6g · Try attacks first

The [ordering test](../../tools/dupre_engine/classic_proof/pressure.json) starts again from the four Classic positions. Keep immediate wins first. With at least three actions remaining, try moving a piece to attack the king before other moves. This estimate can miss discoveries and attacks back through the old square. The search still considers every legal route. Use the same controls, full game referee and sanitizer comparison. Verify a win and a defense one action earlier before claiming an exact distance.

**Exact deadlines.** All 30 controls agreed. In [the four positions](../../tools/dupre_engine/classic_proof/pressure-checked.json), Black can hold through the indicated number of *further* actions. On the next action White can force the win in three of the four cases.

| Seed and Black's choice | Holds through | Win by | First White move | Native work to find win | Godot actions to verify hold |
|---|---:|---:|---|---:|---:|
| 60421 · stay Kd8 | 9 | Open | — | — | 133,232 |
| 60421 · leave Ke8 | 8 | 9 | Qxc8 | 33,859 | 162,111 |
| 60424 · stay Kf8 | 8 | 9 | Be7 | 87,802 | 136,384 |
| 60424 · leave Kg7 | 10 | 11 | Bf6 | 644,794 | 1,068,555 |

The 60424 switch actually buys **two actions**. In 60421 it throws away a defense. An equal search score can hide either consequence. Keep the earlier controls and require a safety check before expanding the right to depart from a repetition.

At the original allowance of 11 actions on 60424 after Kf8, the new order needed 470,467 native transitions, down from 54,950,023 across the separate searches. The winning subtree still took 397 actions to verify. The roughly 117× difference is specific to finding this proof. The 60421 defense shrank by a factor of 6.6 in actions delivered to the referee.

### 3d.3n.7 · Can Advanced find the long attack cheaply?

In [this offline trial](../../tools/dupre_engine/forcing/plan.json), a second search uses the same rules engine as Advanced. The installed player is unchanged. The [search](../../tools/dupre_engine/forcing/strategy.hpp) tries hits on the enemy king, promotions, projected attacks and possible immediate wins. On defense it must handle **every** legal response. That includes every relevant grant, promotion and placement, even when a secondary choice belongs to the opponent. Decisions follow the current actor, including after a forced pass.

A piece need only *uncover* an attack. In the 60424 game after Be7 and Ke8, Bd6 opens a line for the queen. The first version missed the win by considering only the bishop. The experiment now clears the old square, sets the new blocker and checks all friendly attacks. It still has blind spots, including some abilities, compound moves and quiet setups. A predicted attack helps choose a candidate. Only actual game resolution can earn a win.

A local table saves unsuccessful attempts at a matching position and horizon. It compares the current board and relevant history and holds at most 4,096 entries. A match can save a repeated attempt. Success always needs an explicit strategy. [Godot](../../tools/dupre_engine/proofs/proof.gd) plays each strategy in full with its own legal order. A timeout, a search that finds nothing or an unsupported position supplies no result.

#### 3d.3n.7a · Four familiar positions

Give each [comparison](../../tools/dupre_engine/forcing/controls.json) 65,536 transitions per question. Verify the two 60421 positions through nine actions and the two 60424 positions through eleven. The last column instead uses one total allowance of 63,488 for fresh searches at three, five, seven, nine and eleven. Stop at the first win. The figures below count native resolutions including prompt selections. A dash means no win was certified. A limit means the attempt used up its allowance.

| Position after Black's move | Earlier general finder | Attacks, no table | Attacks with table | Include quiet moves | Staged attacks with table |
|---|---:|---:|---:|---:|---:|
| 60421 stayed | Limit | — | — | Limit | — |
| 60421 left | Limit | — | — | 52,163 | — |
| 60424 stayed | Limit | Limit | 33,612 | Limit | 9,684 |
| 60424 left | Limit | Limit | 30,661 | Limit | 45,447 |

On 60424, the staged search proves wins in nine and eleven, including **214** and **861** winning branches. It tries the shorter question first, so it can save work or spend extra on it. On 60421, the strategy starting with Qxc8 can require quiet moves. Keeping those options found the win within the budget where selective attacks fell short. The positions were used to design the search. They establish feasibility and a concrete tradeoff.

The optimized and instrumented proposals agreed. Five corrupted certificates were rejected. Cancellation, zero clock, zero work, one resolution and two invalid depth requests all returned empty strategies. In the [choice tests](../../tools/dupre_engine/forcing/choices.json), 18 of 20 positions supplied verified attacks. The two knight defenses remained open to the attack search. The game checked 471 primary actions and 130 prompts including both sides' Raise Dead choices in the same turn. Twelve omissions of defending options and twelve malformed requests were rejected.

#### 3d.3n.7b · All played decisions

Use the [same schedule](../../tools/review_dupre_forcing.py) across the graded games, including book turns, repeated positions and moves by either player. Use public positions only. Solve an identical input once per series. The latest win in the submitted tree is an upper bound on how long it takes to force a win. A shorter deadline requires a new strategy. A different move can be just as good. Compare the observed result at that deadline and flag games that stopped earlier.

Measure elapsed search time separately. On each original game take the middle of each third, selected without reference to player, score or move. Add the four control positions. Run the schedule three times under a shared 250 ms ceiling, reversing and rotating the order. Compare every completed attempt against the untimed outcome and the exact certificate. This measures the optional search alone. It excludes controller and process overhead, input decoding and the independent replay.

**Original Classic seed series.** Across [1,760 played turns](../../tools/dupre_engine/forcing/mirrors-checked.json), there were 1,171 distinct public inputs, including turn counters. The staged search supplied 30 strategies verified over 7,556 actions and 3,591 endings. They covered 41 actual decisions. It ran out of work on five boards and returned no claim on 1,136 more.

- Advanced won by the verified deadline on all 19 of its opportunities, in four games. On three of these turns, the search score did not yet predict a forced win. On four, it used a different first move.
- Openings won by the deadline on 11 of 22 opportunities. The other 11 came from **one unfinished game**. Nine deadlines passed in play. The game stopped before two others.
- The board before White's 83rd action in that unfinished game recurred ten times through action 119. The turn counter changed. The decision and tactical opportunity were the same. None of these ten is an independent test of the 60424 control.

**Original main series.** On [3,577 decisions](../../tools/dupre_engine/forcing/games-checked.json) from 32 games the search checked 2,929 distinct public boards. It produced 51 verified attacks using 49,938 game actions and 1,607 choices. They covered 24,724 winning endings. On 889 other boards it hit the work limit. On 1,989 it found no strategy with the selected moves.

| Player | Pace | Opportunities | Won on time | Deadline passed in play | Games with an opportunity |
|---|---|---:|---:|---:|---:|
| Advanced | Balanced | 16 | 13 | 3 | 5 |
| Openings | Balanced | 19 | 16 | 3 | 3 |
| Advanced | Maximum | 5 | 5 | 0 | 1 |
| Openings | Maximum | 11 | 6 | 5 | 2 |

Advanced let two nine-action deadlines pass in the same Cannon game and a three-action deadline with Necromancer. He went on to win the Cannon game on action 110. The missed deadlines identify a question about speed of conversion. Four of the eight Openings misses came in a single Maximum Cannon game. The controllers held different positions. Consecutive opportunities can be the same attack. Compare the two players by giving them the same decision when testing a remedy.

**Original regular comparison.** The [2,699 actions](../../tools/dupre_engine/forcing/regular-checked.json) gave 2,655 different boards. All 65 verified opportunities belonged to Advanced. He won by the deadline on all 65, using the suggested move on 56. Four opportunities were beyond his ordinary forecast, including an eleven-action win in Cannon. The verifier covered 11,201 actions, 285 choices and 5,449 endings. The search ran out of work on 1,192 other boards. This gives no count of wins the regular opponent could have forced with a different search.

**Developed games against Openings.** The [1,821 actions](../../tools/dupre_engine/forcing/quiet-checked.json) gave 1,391 different boards. Advanced had two verified opportunities and Openings had four. Both won on time in every case. All deadlines were five actions or shorter. The referee confirmed 160 endings. On 434 other positions the search hit its limit.

**[Timed sample](../../tools/dupre_engine/forcing/clock.json).** All 876 searches reproduced their reference result before the 250 ms limit. Over the 288 game positions in three orders, the median was 2.09 ms. One in twenty took at least 128 ms and the longest took 158 ms. The average was 36 ms. Only **one** of those positions produced a verified attack, a late move in the Balanced Slime mirror. The same 84 positions exhausted their work allowance on each pass. No conclusion follows about the other 203 positions beyond the search failing to establish a win.

The two successful 60424 controls took 13 and 61 ms at the median. Neither 60421 control returned a strategy. Both timings and results leave an important question for [7r](#3d3n7r--what-does-an-attack-check-cost-over-an-encounter). How much time on ordinary turns can we avoid without losing a real win?

#### 3d.3n.7c · Was the queen move also winning?

In [the other game on seed 60424](../../tools/dupre_engine/forcing/loop.json), Openings had White. On action 77 the proposed strategy started with Qe6. On action 83 it started with Be7. Openings played Qxg6 and Qd6 respectively. Test whether a forced win survived each of the two played moves. Use the remaining ten and eight actions respectively. Ask both previews from the same White positions with fresh memory.

At action 77 both sides still have pawns. The earlier restricted solver correctly declined this position. The [extension](../../tools/dupre_classic_pawns.py) preserves the last move in the key whenever it crossed two ranks. The referee always plays out possible en passant captures on its final turn. On [24 controls](../../tools/dupre_engine/forcing/pawn-checked.json) with both colors and live, expired or absent rights, results agreed with the ordinary solver. The control run settled all 1,196 generated final moves and 32 additional choices. Transplanting a strategy between positions with and without the extra route failed in all four directions tested.

Both queen moves [let Black survive](../../tools/dupre_engine/forcing/loop-checked.json) past a previously forced deadline. At 77, Qxg6 allowed Kf8. At 83, Qd6 allowed Kg8. These defenses required 98,598 and 16,300 actions in the game verifier. On both occasions Advanced played that king move as Black. A longer win from the new position may still exist. The counterfactual question about Advanced as White requires a separate clock test.

**[Try the eleven-action puzzle](advanced-play.md#try-the-eleven-action-puzzle).** The position before action 77 comes from the real game. The continuation shows a strategy the earlier player missed. At 20,525 native resolutions, this proposal covered every one of the 24 defenses on Black's first turn. Godot played 861 actions over 413 endings, then the sandbox replayed a longest line and opened playable forks with each color to move. The eleven is an upper bound. The real game's unfinished result stands.

#### 3d.3n.7d · A three-action win missed at depth seven

In [the original Necromancer game](../../tools/dupre_engine/forcing/necromancer.json), Advanced had White on action 113. His Balanced search completed seven plies, valued the position at +100 and summoned a pawn on h6. White could instead capture the rook with **Qxg7**. After the capture both kings can raise a pawn. Black goes first.

[All 20 placement pairs](../../tools/dupre_engine/forcing/response-checked.json) settle the question. Black can use h8, f7, h7, f6 or h6. White must answer on **f6 or h6**. If Black has occupied one of those, the other still works. When Black's king takes the queen, the newly raised pawn takes the king. A win is also available against every other defense. Godot verified 428 primary actions and 35 responses, with White winning all 221 endings by the third action.

The ordinary forecast and the actual player agree with each other. They choose f7 or h7 after **every** opposing placement, losing the immediate win in all five cases. With colors reversed, the policy succeeds against one of five answers. Black can survive past the original deadline after the played summon. This explains how looking deeper with a single assumed answer can still miss a short win. The game itself was unfinished. Both orientations describe the same incident.

**[Try the Necromancer study](advanced-play.md#try-the-necromancer-study).** This is a playable alternative to the summon. The recorded line includes four responses to two successive captures. The three actions can be played from the public board with the preview's ordinary replay controls.

#### 3d.3n.7e · Play the response Dupré planned

A [separate worker and controller](../../tools/dupre_engine/forcing/conditional.json) test one rule for a Necromancer army. Before ordinary non-book play, try forcing captures for up to three actions within the existing clock. Spend at most 4,096 transitions looking for the win and up to the same number checking it, with a shared 50 ms cutoff. Explore every opposing action and choice. After the first turn constrain friendly placement to what the player already knows how to execute. Skip an existing immediate threat to the enemy king. Give no depth credit for this test.

[The worker](../../tools/dupre_engine/forcing/conditional.hpp) replays its proposed strategy and returns an answer for each first placement. [The controller](../../tools/dupre_engine/forcing/handoff.gd.in) reconstructs the pending states from the public snapshot in Godot. It checks the caller, active ticket, board, choice order and state before playing a single answer. Hidden random streams never choose a branch. An expired or cancelled search supplies no plan.

In [the regression](../../tools/dupre_engine/forcing/conditional-checked.json) the ordinary placement restriction found no win in either orientation. Letting Dupré choose the answer took 583 search transitions as White and 531 as Black. Each strategy needed 453 additional transitions to check. The independent game referee verified all 216 endings for each orientation. These strategies make different choices during the defense from the unrestricted 3d.3n.7d search.

In 20 controller runs, Dupré chose the capture unprompted, waited for the opponent, raised a defender and won with the pawn after the king's recapture. Each opposing placement was tested in both colors with manual and automatic CPU control. Cancelling the plan in two additional trials restored the standard answer. No coordinates from this example appear in the worker or controller. These are tests on one incident. The installed release is unchanged.

**Does it transfer?** Across the [main](../../tools/dupre_engine/forcing/response-games.json), [Classic](../../tools/dupre_engine/forcing/response-mirrors.json), [developed](../../tools/dupre_engine/forcing/response-quiet.json) and [regular](../../tools/dupre_engine/forcing/response-regular.json) series there were 8,146 public positions, counted once within each series. The filter admitted 687 for analysis. Only the original White position on action 113 gained a three-action win from planning the placement. In the regular comparison Advanced already found and converted c4–f1 as Black on action 40. Both methods found that win. The [two extra controls](../../tools/dupre_engine/forcing/response-single.json) show the mechanism can also handle a placement with just one owner. Keep the game example for regression. Wait for independent gains before making this a standard expense.

#### 3d.3n.7f · How many actions did the Cannon win need?

[Play the position](advanced-play.md#try-the-cannon-pursuit) before action 94, with Black to move. The actual game lasted until action 110. A proposed strategy from 94 and another from 96 began with **Kd4**. Both gave Black a win within nine. Two questions distinguish a fast winning line from a necessary deadline. Can White hold through eight against *every* Black move? Can White still hold after the move Black actually made, now facing eight further actions?

The [general test](../../tools/dupre_engine/forcing/branches.json) includes abilities, cooldowns, active projectiles and choices for both sides. [The referee](../../tools/dupre_branch_proof.py) can reuse an already established result under the same rules, position, objective and remaining time. A reference to an unfinished proof is invalid. Across [56 short questions](../../tools/dupre_engine/forcing/branch-controls.json), both the ordinary and compact approaches found 38 defenses and 18 wins. The compact one exercised 36 references, and all 14 damaged examples failed.

**Nine was exact in both positions.** In the [six independent checks](../../tools/dupre_engine/forcing/branches-cannon.json), Kd4 won within nine and White could last through eight against all 68 Black first moves each time. The game referee resolved 4,563,221 primary moves and 282,336 decisions about promotion. It reused 85,495 completed results.

| Black action | What Dupré played | One reply that beats the nine-action deadline |
|---|---|---|
| 94 | a3–a2 | White can fire from e5 at c3. |
| 96 | Kc3–b4 | White can move the king from e5 to d6. |

These were two chances in one game. They show how much sooner Black could have **guaranteed** a finish. The match score stays the same.

##### 3d.3n.7f.1 · Fit longer proofs in memory

The two [Quarterly decisions](#3d3n5c--why-did-quarterly-lose-with-both-colors) each allow ten actions. The [second solver](../../tools/check_dupre_deep_branches.py) uses the earlier nine-ply choice to order the first moves, then computes short subtrees again when needed. Both players retain their legal choices. Check the same short controls, and establish survival through nine separately from defeat in ten.

The [first pass](../../tools/dupre_engine/forcing/branches-quarterly.json) filled all 900,000 storage slots twice. It stopped after 2.57 million transitions in the White game and 3.53 million in the Black game. Neither attempt established an outcome. That is why the second pass keeps only the larger subtrees.

[The game checked all three results](../../tools/dupre_engine/forcing/deep-checked.json). In the White game, **h2–g2** at action 65 keeps White alive through ten actions. The referee replayed 3,120,136 primary actions and 485,275 choices, including 404,984 promotions for Black. The earlier solver supplied the first move to try. Finding that move unaided is a separate problem.

In the Black game, White could win in **exactly ten actions under best play** from action 76. All 42 Black moves lose by then. Starting with **f7–g8**, Black can survive nine. Verifying the win took 975,434 commands. Verifying that earlier deadline took 1,581,242. The new solver stored at most 89,242 entries across the three individual searches. The controls covered 56 short cases. All 14 broken proofs failed.

#### 3d.3n.7g · Can the controller finish a verified attack?

The [trial controller](../../tools/build_dupre_continuation.py) uses the existing player in an isolated folder. Keep the ordinary search, book and earlier verified results. If at least 260 ms remain when the comparison ends, allow up to 250 ms for a new tactical search, verification and serialization. The [worker](../../tools/dupre_engine/forcing/continuation.hpp) gets at most 63,488 resolutions to find an attack and another 63,488 to check it. A missed deadline returns the ordinary decision. Only report a win when the player can supply every required answer. Initially exclude all secondary choices by the attacker. Keep every opposing action and response.

After a **submitted** move, remember the possible follow-ups. A simple diagram indexes them. Different states can have the same diagram. On the next turn verify the entire remaining strategy from the actual current position before using it. Check a retained turn in the same way. Reset, cancellation and a rejected move cannot activate a new plan. Thinking alone never commits a move. [The rules test](../../tools/check_dupre_continuation.py) restarts on every reachable subsequent decision, including branches never seen in play.

Across all four original series, this first version accepted **128 of 152** winning strategies on distinct boards counted within each series. They occurred on 139 turns. The remaining 24 strategies included at least one prompt for the attacker. The rules checks covered 22,886 subsequent decisions, 133,728 further primary moves and 2,316 choices. All 22 negative controls were refused, including a diagram with changed king health. The counts include alternative lines from the same game.

| Original panel | Accepted positions | Subsequent decisions |
|---|---:|---:|
| [Main](../../tools/dupre_engine/forcing/continuation-games.json) | 35/51 | 14,569 |
| [Classic](../../tools/dupre_engine/forcing/continuation-mirrors.json) | 30/30 | 3,763 |
| [Regular opponent](../../tools/dupre_engine/forcing/continuation-regular.json) | 57/65 | 4,404 |
| [Developed against Openings](../../tools/dupre_engine/forcing/continuation-quiet.json) | 6/6 | 150 |

**[Playing the moves](../../tools/dupre_engine/forcing/continuation-play.json).** Four real decisions supplied 110 different first defenses, 57 and eight from the Cannon positions and 24 and 21 from Classic. Give Balanced one line for each first defense, then give Maximum one longest line from each starting board. Alternate Manual and Auto. Dupré had no advance notice of which branch would be played.

The trial finished all **114 of 114** attacks by their deadlines. Two took eleven actions, 15 took nine, one took seven and 96 took three. Median initial time was 154 ms, with a maximum of 1.02 seconds. On 169 later turns the player rechecked and used the surviving line, with a median of 16.6 ms and a maximum of 22.4 ms. Four cancellation and reset controls passed. The selected moves in these games depended on the extra search. The ordinary search picked the illustrated first move just once. These are many branches from four familiar boards against directed defenses.

#### 3d.3n.7h · Promotions and automatic placements

The [next trial](../../tools/dupre_engine/forcing/executable.json) allows a promotion by the moving pawn and the existing Split and Raise Dead responses. Both the proposal and [the independent replay](../../tools/dupre_engine/forcing/routed.gd) must agree with the actual response policy. A pawn released by another piece is outside the promotion rule. Any incompatible choice invalidates the plan. The [live check](../../tools/time_dupre_executable.py) gives the controller its normal pending question and compares the answer only after submission. It also plays a longest defense in Manual and Auto, at both paces. The opponent alone gets directions.

The four extra promotion controls test a retained turn for both colors, twice with a knight and twice with a queen. Give the worker a proposed continuation so an ordinary two-action win cannot bypass this code. Check the selected promotion and final action in the game. A changed option, missing answer, insufficient time or cancelled ticket must never earn the win.

On the original [main](../../tools/dupre_engine/forcing/executable-games.json), [Classic](../../tools/dupre_engine/forcing/executable-mirrors.json), [regular](../../tools/dupre_engine/forcing/executable-regular.json) and [developed](../../tools/dupre_engine/forcing/executable-quiet.json) series, coverage went from **128 to 150 of 152**. Each of the 22 additional strategies needed a promotion or placement. The independent referee resolved 20,310 actions and 696 choices in the new proofs. The winner's eight promotions and 634 placements account for 642 choices. The other side kept all its options. There were 10,157 more follow-up decisions, all verified again.

[The actual controller](../../tools/dupre_engine/forcing/placements-original.json) answered all 439 distinct placement questions correctly. These comprised 430 Splits and nine Raise Dead choices. The [retained-turn controls](../../tools/dupre_engine/forcing/executable-controls.json) passed in both colors and rejected 22 invalid or interrupted attempts.

The two remaining refusals have different causes. White on Necromancer 113 needs an answer outside the current policy. Black on Slime 74 already played a winning move in the game. The problem there is the number of replies the trial can store.

**[Live test with choices](../../tools/dupre_engine/forcing/played-original.json).** The 22 added positions ran four ways each. The extension started and finished 76/88 attacks against a longest defense. On two boards the regular search already supplied a proof in all four runs, so those eight tests ended on the first decision. The last four, all at Maximum, returned unverified first moves. Three reached the clock and the fourth finished at 6.67 seconds without enough time for the extra check. They chose the same primary moves as Balanced on both boards. The test stopped there.

All 16 separate promotion exercises played through the intended choice and retained turn. Across both groups the 92 completed games included 248 follow-up decisions, 40 promotions, 92 Split choices and 24 Raise Dead choices. The longest initial wait in all 104 tests was 6.71 seconds. Subsequent verified turns took at most 25.6 ms. No emergency or late submission.

#### 3d.3n.7i · Can a forecast guide verification?

The [forecast study](../../tools/dupre_engine/forcing/guided.json) asks about the move already chosen. It gets the length and public principal variation from the forecast made at submission. The actual replies are withheld. If the forecast says the game ends in seven actions, ask for a strategy that works by the seventh. A move that can force victory in nine is evidence for a different claim.

Compare three searches at the same work allowance. Fix the first move and try attacks. Then let any later legal move matching the forecast go first, including a quiet move. Finally retain all other quiet moves too. Every defense and opposing choice must be covered in every version. A verified strategy may change the attacking move after the opponent deviates. Measure unverified forecasts separately, keep previously proved wins and loss predictions as controls, and compare the earlier search that could change the first move.

Across the original [main](../../tools/dupre_engine/forcing/guided-games.json), [regular](../../tools/dupre_engine/forcing/guided-regular.json), [developed](../../tools/dupre_engine/forcing/guided-quiet.json) and [Classic](../../tools/dupre_engine/forcing/guided-mirrors.json) panels, the previews made **30 win predictions without a full proof**. For each, give each variant 63,488 transitions to look for the win and up to that many to check it.

| Search | Confirmed forecasts / 30 | Reproduced verified controls / 120 |
|---|---:|---:|
| First move fixed, try forcing attacks | 18 | 103 |
| Also try the forecast moves first | 20 | 111 |
| Also allow every other legal quiet move | **23** | 116 |
| Earlier staged search, counting only the same first move within the deadline | 10 | 88 |

Across the three fixed-move tests, 24 predictions could be proved. The searches ran separately. Their union is an upper bound on how many **of those results** choosing among these three tests could deliver on one budget. For example, following the forecast helped with an impending Cannon hit but used up the allowance on a Slime attack the first method found in 13,980 transitions. Always keep previous verified results.

All 81 eligible negative controls stayed negative or open. Excluded five verified wins and a negative forecast requiring a grant on the first action. The game replayed 221 distinct certificates, 166,013 actions and 2,542 choices. Another 108 cancelled, expired or zero-budget requests produced no plan. A failed search among the remaining predictions does not establish that the attack was wrong.

##### 3d.3n.7i.1 · A win with two escapes

**In a game White actually won, two forecasts were wrong.** Advanced played White against regular Dupré in the original developed Necromancer game. Both forecasts predicted a finish by action 51. [The referee](../../tools/dupre_engine/forcing/spoiler-checked.json) verified the following alternatives under the [placement test](../../tools/dupre_engine/forcing/spoiler.json).

- **45** · White’s queen took the pawn on c7. Black’s rook could take the queen back, as happened in the game. Then White could choose from five Raise Dead placements. After any of those choices Black could block the predicted finish by raising on b6 or, when White took b6 first, on c8. White actually chose b7 and Black answered d6. That gave White a verified win by 51.
- **49** · White took that rook with the bone pawn on b6. Black could choose first this time. Taking b6 for the new pawn would leave White only c8 and prevent the finish by 51. Black chose c8, White took b6, and White won two actions later.

The rules produced 24 complete pairs of placements on the two turns. Eight pairs were enough to check the outcomes seen in play and refute both forecasts. That involved seven distinct resulting positions, 392,829 primary moves and 139,139 prompt choices. A defense here only establishes survival through action 51.

White still **had** a forced win at 49. Advancing the ordinary pawn from a6 to a7 makes the last attack independent of both placement policies. The verifier found a finish against all 40 replies. This is the difference between proving that a win is available and proving that the specific move Dupré submitted wins.

[Try the position](advanced-play.md#the-tempting-rook) with either color. Four king moves change which pawn delivers the final blow.

**[Play through each defense](../../tools/dupre_engine/forcing/spoiler-play.json).** Every time, the ordinary search preferred b6×c7 and the extension instead played **a6–a7**. Test all 40 replies in Manual and Auto at both paces. Dupré finished the game in three actions in all 160 runs. The first decision took a median of 734 ms and at most 1.42 seconds. The final move came in at most 21.4 ms. This asks whether the player can act on a proof in one known position. In [7n](#3d3n7n--play-the-same-attack-against-a-defender) the opponent chooses freely.

#### 3d.3n.7j · Fit every reply into the controller

Two Split placements before the next move produced 536 potential follow-up decisions on Slime 74. Only 19 different sequences were needed. The [packet trial](../../tools/dupre_engine/forcing/packets.json) groups identical sequences at equal remaining deadlines. A set of diagrams tells the controller which ones to try. Every move and response must still work on the current board, with its actual hit points, abilities and history.

The [native reader](../../tools/dupre_engine/forcing/packets.hpp) accepts up to 2,048 diagrams in 256 groups. The time limit and the total of 63,488 tokens are unchanged. The [independent test](../../tools/check_dupre_packets.py) compares the ungrouped and grouped messages and sends the entire relevant message at every later turn. If multiple strategies match the same diagram, account for the failed attempts as well as the successful verification.

On the original attack panel the controller could now carry **151 of 152** plans, up from 150. The [Slime attack](../../tools/dupre_engine/forcing/packets-games.json) needed 19,427 bytes for its first message, down from 54,973. It reached 964 later decisions during replay. All 25 deliberately invalid requests failed.

Across [main](../../tools/dupre_engine/forcing/packets-games.json), [Classic](../../tools/dupre_engine/forcing/packets-mirrors.json), [regular](../../tools/dupre_engine/forcing/packets-regular.json) and [developed](../../tools/dupre_engine/forcing/packets-quiet.json) games the 110 initial nonempty messages took 273,105 bytes instead of 395,773. All 28,760 later decisions were checked. Eight cases took one extra verification step to discard an unsuitable plan before the good one. The remaining miss required a different choice of response.

The [placement test](../../tools/dupre_engine/forcing/placements-original.json) also checks the actual game object that Engulf removes. That piece leaves play through a different code path from the rest of the test board. The corrected cleanup check preserved all 439 placement answers.

**[Slime on the clock](../../tools/dupre_engine/forcing/packets-play.json).** The game presented the 20 pairs of Split placements from this one attack. In Manual and Auto, at both paces, the grouped continuation worked **80/80** times. The longest initial decision took 489 ms. All 160 follow-up decisions arrived within 22.5 ms. The game resolved 160 White and 96 Black placements. A separate check matched the expected Black policy on 64 distinct Split questions.

#### 3d.3n.7k · One budget for a predicted attack

Allow 16,384 transitions to look for a forcing attack from the chosen first move. On failure give the **remainder** of 63,488 to the wider search, with the forecast first. A separate verification budget of the same size applies to the winning strategy. The [rules for the trial](../../tools/dupre_engine/forcing/grants.json) hold the initial promotion or movement grant fixed. Later grant choices can adapt. Both the native verifier and the [game referee](../../tools/dupre_engine/forcing/grants.gd) require a Quarterly ability on the correct friendly recipient. An unavailable grant cannot authorize a move.

Across [main](../../tools/dupre_engine/forcing/grants-games.json), [Classic](../../tools/dupre_engine/forcing/grants-mirrors.json), [regular](../../tools/dupre_engine/forcing/grants-regular.json) and [developed](../../tools/dupre_engine/forcing/grants-quiet.json) games, the search confirmed **27 of 30** previously unproved predictions. It kept 125/125 previously verified decisions, including the earlier movement grants. It claimed no wins on 82 negative controls. The two Necromancer predictions with a known escape failed. In the first Quarterly prediction, h6–h2 used all 63,488 steps without proof.

The 237 decisions contained 222 different queries within the four series. The 144 successful queries took 137,038 actions and 2,226 choices to verify. The test checked all 58,980 later decisions. In 67 cases more than one attack could work after a reply. The 65 distinct alternatives required another 2,449 actions and 1,192 follow-up checks. All 111 attempts with no work, a cancellation or an expired deadline and 22 mismatched choices were refused.

**A reload changed the recipient.** On action 53 of the regular match with White Quarterly, a later branch moves the queen from f8 to f3. A save sorts pieces by square. The king's grant targets follow insertion order. The old proof chose action 103 for the queen. Reloading that instruction pointed to a different piece. The worker rejected the proof and lost the continuation.

The [revised trial](../../tools/dupre_engine/forcing/portable.hpp) numbers grants by square for travel between turns. Both the game and the search retain their local order. The receiver translates the chosen move and any complete subtrees belonging to an opponent's grants, then verifies every choice. A successful check uses the actual recipient's identity on the new board.

All 1,383 later decisions in this attack passed. Replaying 31 of the original strategies required different local numbers. On 11 occasions the grouped message selected a different valid strategy. Each received a separate replay. A [second check](../../tools/dupre_engine/forcing/transport-checked.json) rearranged just White's pieces in 13 ways and just Black's in five ways. All 18 worked. The queen received knight movement on f3 in every target test. All 36 defending grant choices, 20 promotions and 67 friendly grant choices survived each defense test. Four invalid requests failed, including the obsolete target number.

##### 3d.3n.7k.1 · The two Quarterly pawns

[Try the actual game](advanced-play.md#two-pawns-with-extra-moves). In the developed match with Advanced playing White, Openings as Black played a pawn four squares down the h-file. The pawn had rook movement. His forecast already included the king taking that pawn, the attack by another pawn on f2, the grant on turn 44 and a knight jump by that same pawn to take the king on h3. All seven actions happened. Black’s six completed plies included a final win check. The initial forecast had no verified guarantee.

[The independent analysis](../../tools/dupre_engine/forcing/quarterly-68.json) establishes a win **within seven actions**. It used a different move order and stored completed subtrees. After h6–h2 it found a strategy in 4,446 transitions. The game verified 541 primary moves, 58 prompt answers and 299 endings under all 47 White replies. After the actual king capture, Black’s f5–f2 still won against all 44 replies.

On turn 44, Black could grant a move without spending the last hit point. Giving the pawn knight movement won against all 43 White moves. For each of the other three grants, the pawn capture c3–c6 stopped Black from finishing by the same deadline. The experiment checks those four grants on f2. There may be other winning first actions.

#### 3d.3n.7l · Which attack should Dupré try first?

Keep the same first move, movement type, deadlines and work limits as 7k. During the wider attempt, try moves in the [order used by the offline solver](../../tools/dupre_engine/forcing/ordered.hpp). This draws on the ordinary player's move priorities, direct attacks by the moving piece, earlier successful replies at the same distance and the immediate win screen. No cache of winning positions comes from the offline solver.

On the [developed games](../../tools/dupre_engine/forcing/ordered-quiet.json) the two unverified Quarterly predictions needed **12,587 search steps in total**. The [earlier search](../../tools/dupre_engine/forcing/grants-quiet.json) spent 70,207 and left the first attack open. After the change, h6–h2 took 11,945 plus 603 for verification. The next attack, f5–f2, needed 642 plus 294. The original knight grant still worked and none of the 12 negative controls produced a win. The initial game helped to design this test. Measure other cases and count reversals before keeping the change.

The rest of the original panel revealed a trade. The [new order](../../tools/dupre_engine/forcing/ordered-games.json) also lost the Cannon capture b4–c5, leaving the total at 27/30. The short search ran out at 16,384 and the wider one failed. [All 24 movement tests](../../tools/dupre_engine/forcing/movements-original.json) on six grant decisions passed in the live controller.

#### 3d.3n.7m · Use one spare-time budget

The [combined experiment](../../tools/dupre_engine/forcing/tactical.json) keeps the seven-second clock. Allow at most 250 ms for extra work when at least 260 ms remain after a completed comparison. Try to prove a forecast first, reserving up to half the search allowance for direct attacks. Give the rest to the wider search with the new ordering. If the forecast fails cheaply, the player may still try an attack from a different first move within that same allowance. A failed proof leaves the move eligible.

Use the real manual step and the original public board with no history of duels or opening advice. Record what the ordinary search chose in that same worker request. A verified continuation based on the same move is different from a verified **change** to the move. Include existing proofs, late attempts and cases where the extra search had no effect in the denominator. These are decision tests. Do not attribute new game wins to them.

**Offline test.** Giving the direct search half the original allowance recovered [Cannon](../../tools/dupre_engine/forcing/tactical-games.json) in 19,421 transitions and kept [Quarterly](../../tools/dupre_engine/forcing/tactical-quiet.json). On these 30 forecasts the total work to find proofs or exhaust the search fell from 181,122 to 78,989. The combined method verified **28/30**, including every previously proved forecast. The two exceptions were exactly the two Necromancer placements with an independent refutation. None of the 82 negative controls yielded a win. This comparison includes the [regular](../../tools/dupre_engine/forcing/tactical-regular.json) and [Classic](../../tools/dupre_engine/forcing/tactical-mirrors.json) panels.

#### 3d.3n.7n · Play the same attack against a defender

Can the [combined trial](../../tools/check_dupre_conversions.py) win a game in which the installed player misses the finish? In each [pair of games](../../tools/dupre_engine/forcing/conversion.json) Openings takes the defending side. Give the other side to Advanced, then to the trial, alternating which plays first. Use both paces, with a fresh history, no book and seven seconds per decision. Supply just the position. Play until the game ends or the original deadline passes.

The 12 positions include several forks of the same seven games. Six come from the earlier independent attack search. The other six test specific forecasts, including one with a known defense and one where a different move guarantees a win. Check whether the attack changed, whether the player completed a new proof, and whether the defender still held. A win against one defender may not survive every defense. These selected positions measure conversion on familiar tasks.

##### 3d.3n.7n.1 · A later deadline

If the experiment plays a proved attack that needs more time than the original position allowed, leave its original result unchanged. [Repeat both players](../../tools/check_dupre_later_finish.py) from the same starting point and allow both to use the earliest deadline that the experiment promised. Compare the first game's moves, choices, settled positions and proof trees in the repeat. Count a different prefix as a new game.

#### 3d.3n.7o · One hit point left

In [the Quarterly game](#3d3n5c--why-did-quarterly-lose-with-both-colors) White committed the losing move after 403 ms. Dupré had spent 478,089 transitions and estimated he would need 2.04 million to finish eight plies. That exceeded the 1.50 million soft goal. The eighth ply actually needed 9.30 million cumulative transitions. Finishing it would have found the defense.

The [last hit point trial](../../tools/dupre_engine/forcing/last-point.json) asks what would happen if Maximum allowed a forecast of three million on a turn when its king is down to one hit point. Exclude kings that started with one. Keep the same search, seven seconds, nine-ply ceiling and 300 ms for handoff. The player may still have to choose with part of the next comparison unfinished.

On the four original panels the condition applied to **239 of 3,608** Advanced Maximum decisions. Of these, 196 ended at the soft limit. A higher goal would have started another comparison on 52. In one case Dupré had already tried an earlier move. Repeat all 52 with fresh memory in both arms. Check the Quarterly examples three times each. Keep the time spent on tie checks out of the forecast that preceded them.

#### 3d.3n.7p · Look for the opponent’s win

At seven plies Advanced predicted g5–h6, h7–h6 and gave White a favorable score. After those two moves, seven plies from the new position predicted a loss. Dupré had anticipated the reply that wins against him. Could a separate tactical check have spotted the danger on his original turn?

The [refutation trial](../../tools/dupre_engine/forcing/refutation.json) takes the chosen move and the opponent’s first predicted reply. The game reconstructs the first move and any expected responses from public information. Give the attacker just that reply and its direct promotion or grant. Search for a win within nine actions counting the reply. Require every subsequent defense and choice. Check each successful attack with the independent game.

Try the same move order at 63,488 and one million steps. The larger run measures what the shorter search missed. An unproved attack offers no assurance that the original choice was safe. A win after a particular projected response can depend on who chose that response.

[All 52 original projections](../../tools/dupre_engine/forcing/refutations-original.json) handed the move to the opponent without a secondary choice. Two had already forecast a loss for Dupré. Both failed the shorter test, meaning the opponent could force a win. Only **one additional refutation** appeared at one million. In the White Quarterly position on action 65, the favorable +80 and the first reply of h7–h6 went together. That very reply starts a forced loss. Finding it took 124,438 steps and checking it another 1,884. Godot replayed 1,721 primary actions and 163 choices. The earlier search after the same first move needed about 7.97 million steps. This is a comparison of search work on that particular question. Other replies might also win on any of the remaining positions.

#### 3d.3n.7q · Find a different move after a refutation

[Grade every first action](../../tools/dupre_engine/forcing/defenders.json) at the same ten-action deadline in the White game. Compare the ordinary seven-ply values and their bounds with independent seven-ply scores. For a real decision, give the worker only the public starting position. Keep the game, the proof of h2–g2 and the exact scores out of the worker.

##### 3d.3n.7q.1 · Three ways to survive

White can hold for ten actions with **Be2–h5, Kh2–g1 or Kh2–g2**. Black can force a win against every other first command by then. The [complete comparison](../../tools/dupre_engine/forcing/defenders-checked.json) covers 55 entries in the move list. The pawn on c3 could step forward using either of two movement rules. Deduplicate that identical command and expand the four promotion choices on d8. That gives 57 distinct commands. Eight ability attempts spend White's last hit point. Forty-two other moves let Black win on the next action. Four more admit longer winning attacks. These are deadlines. A shorter win may exist.

| White move | Seven-ply score with its own window | Ten-action outcome for White |
|---|---:|---|
| g5–h6 | +80 | Loses after h7–h6 |
| Be2–h5 | +70 | Can hold against 66 replies |
| Kh2–g2 | +60 | Can hold by the [earlier proof](#3d3n7f1--fit-longer-proofs-in-memory) |
| Kh2–g1 | +60 | Can hold against 70 replies |
| g5–h4, c3–h3, Kh2–g3 | All forecast a loss | Lose |

The original search scored g5–h6 first. On each of these other six moves, alpha-beta could stop once the value was **at most +80**. All 54 upper bounds in the final iteration were valid. Treating the six +80 bounds as tied scores could have picked a losing move even after spotting the danger of g5–h6.

Godot verified another 4,186,467 primary actions and 623,450 choices across the new trees, reusing completed subtrees. The [Kh2–g2 result](../../tools/dupre_engine/forcing/deep-checked.json) came from an earlier search and is counted separately. Survival here says nothing about the eventual winner.

##### 3d.3n.7q.2 · One more comparison

[The trial worker](../../tools/dupre_engine/forcing/deflect.hpp) can spend **up to 1.25 seconds from the time left** after Maximum finishes, leaving at least another 20 ms between this check and its existing worker deadline. The [test](../../tools/dupre_engine/forcing/deflect.json) uses the same positions as the three-million test. Exclude prior visits, proposed book moves and terminal forecasts. An optional review can begin at seven or eight plies. For now require an ordinary handoff. A capture that prompts a separate choice needs its own test.

1. Follow only the predicted reply into a nine-action search for a forced defeat. Allocate 126,976 transitions plus up to 63,488 to check the answer. Continue only with a verified refutation.
2. Compare the remaining moves that could score within a pawn of the original choice. Use the completed depth and at most one million more transitions. Start with the highest upper bounds. A bound can eliminate a move once another has a sufficiently good exact value. To play a move Dupré needs its exact score.
3. Test the new forecast with the same limits. Drop the change on a second refutation, an incomplete comparison, failed verification or a late finish. A cancellation invalidates the entire request. Changing moves on an open second search is a gamble. Score the actual choice separately against independent defenses.

[On the untimed control](../../tools/dupre_engine/forcing/deflect-checked.json), ordinary Maximum took 478,089 transitions and liked g5–h6 at +80. Six alternatives had upper bounds of +80. The extra search rejected g5–h6 and chose **Be2–h5 at +70**. Scoring every root with its own window took 7,295,707 transitions and confirmed that +70 was the best remaining value. That independent comparison gave the worker no hints.

| Additional work | Transitions |
|---|---:|
| Play out the first moves of both forecasts | 2 |
| Discover Black's win after g5–h6 | 124,438 |
| Verify every defense | 1,884 |
| Compare six possible alternatives | 363,574 |
| Try to refute Be2–h5 | 126,976 |
| **Total extra work** | **616,874** |

With the initial search included, **1,094,963** transitions fit under the normal 1.50 million soft goal. Finishing eight plies would take about 8.5 times as many and choose h2–g2. These are different kinds of work. Compare time on the real controller before drawing conclusions about speed.

The game verified the same opposing attack as in 7p and played both seven-ply lines through to their scores. The optimized and instrumented workers agreed on ten decisions and two cancellations, including one issued after the first tactical proof. Expiration before the first or second check, exhaustion during comparison, no attack budget and expiration just before publishing the change all preserved the ordinary decision. Both cancellations revoked the entire submission.

##### 3d.3n.7q.3 · Can the player follow up?

[Replay the two losses](../../tools/dupre_engine/forcing/defense-games.json) from the very next turn. Try both paces. Supply each player only the new public position. Keep Advanced in charge of defense and Openings in charge of the attack. A first move can preserve a defense that the same player fails to find two actions later.

##### 3d.3n.7q.4 · A recapture that can wait

The [study](advanced-play.md#can-you-afford-to-take-the-queen) starts at White 65. After the new bishop defense, the trial forecast f5–f2, Kh3, h7×h5, g5×h6 and b6×b1 with promotion to a queen. In this line Black took the blocking bishop by moving a pawn two ranks with rook movement. [The current game](../../scripts/core/pure/classic_chess_core.gd) considers that pawn eligible for en passant. White took it from g5. This rule interaction was preserved.

The forecast ended with Ra1×b1. **That recapture loses.** Taking with the queen from d1 loses too. Turn 44 is a free grant turn. Black can give f2 knight movement and win through all 52 replies after the rook capture or all 43 after the queen capture.

When the [Advanced search](../../tools/dupre_engine/forcing/quarterly-65.json) starts afresh after promotion, it plays **c3×c6**, using rook movement to take a knight and attack the king on d6. If Black tries the same grant, White wins immediately. After the king takes back, White can take the new queen with the rook. The free grant window has closed. The new search completed seven plies at +90 in 1,734,220 transitions. The initial seven-ply line was useful for the first decision and wrong on the last.

The [game checks](../../tools/check_dupre_quarterly_hold_example.py) verified White's defenses after actions three, five, seven and nine of the line. Each retains a defense to the original deadline. Across those four positions and the four tests of the recaptures and grants, the referee resolved 275,999 primary actions and 50,925 prompts. The study ends with both kings alive. The game after that is open.

##### 3d.3n.7q.5 · Spend more time after proving a loss

During a [safety check](../../tools/dupre_engine/forcing/proof-clock.json) alongside three large game replays, Dupré found the refutation of g5–h6 but ran out of the optional 1.25 seconds while comparing the third alternative. The normal decision went through in 1.99 seconds. That protected the clock but committed the losing move with five seconds still available.

Compare the fixed allowance with extending it **only after a verified loss**. Keep the original work limits and 20 ms margin before the worker deadline. Run three pairs of decisions each for Quarterly White 65 and Black 76. Test separately during competing game analyses and in the usual serial run. The workload varies in the first exercise. Use it to test robustness.

In the [repeat under load](../../tools/dupre_engine/forcing/proof-clock-shared.json), the fixed allowance caught the loss on all three White turns and expired before the full second check could finish. Dupré kept g5–h6 in 1.81–1.84 seconds. Allowing more time after proof found Be2–h5 three times in 2.29–2.48 seconds total. Both versions stayed with f7–g6 on all three Black turns. All 12 decisions came from the worker within the seven seconds. The earlier trial before correcting the report writer gave the same moves at heavier load. Keep only the repeat in the checked sample.

##### 3d.3n.7q.6 · What happens after turn ten?

[Repeat the same 12 games](../../tools/dupre_engine/forcing/defense-distance.json) to the original 120-action limit, counting from the source game. Keep the two moves that lost as controls. The two kings have already played 65 or 76 times between them at the fork. Allow 55 or 44 further actions accordingly.

Only call the new game a continuation if the original replies, choices and settled boards all match. Preserve the earlier verdict even if the second game diverges. The short games suggested this test. A defense that delays a loss and one that goes on to win against Openings are both possible.

#### 3d.3n.7r · What does an attack check cost over an encounter?

A promising attack is unusual. The player still pays to look for it on quiet turns. [Estimate the cost](../../tools/dupre_engine/forcing/reach.json) on every original Advanced decision and repeat separately after the first-turn correction. Exclude verified answers, opening advice, interrupted searches and submissions after 6.4 seconds. Leave all of them in the count of actual decisions. A late submission may have had time for an extra check. This rule errs on the side of excluding one.

Give the [diagnostic](../../tools/review_dupre_reach.py) the actual public position. Supply the forecast commands if the worker had predicted a win. Try the two attack searches with the same shared allowance as in 7m, starting without any earlier plan. Compare the transitions spent at the end of each complete stage. Measure elapsed native time separately, starting after decoding. Let the test finish if it takes more than 250 ms and count that separately. Real decisions have to stop.

Compare always looking for a win with only checking a predicted one. As a third option keep discovery on a one-hit-point opponent but stop earlier with a healthier enemy. Prefer a shorter search only if it keeps **every** successful answer and saves at least 20% on extra work in both sets of games. This test alone cannot establish additional game wins.

#### 3d.3n.7s · Check a win before searching deeper

In six positions Balanced proved a win that Maximum could predict but did not verify. In one example, on turn 68 of the developed Quarterly game, both players had the same winning score after six plies. Balanced proved it in half a second. Maximum tried a seventh ply and stopped at the clock. Nothing in the score tells us whether the opponent can upset the plan by changing a secondary choice.

The [early check](../../tools/dupre_engine/forcing/early.json) lets Maximum try to verify its first winning prediction at depth five or six. If every defense loses, it can move. If the check fails, the ordinary search continues from where it left off. A turn gets only one attempt. Leave at least 10 ms before the worker deadline and apply the same 250 ms and work limits as in 7m. Keep the original budget and the first four plies unchanged.

[Compare both workers](../../tools/time_dupre_early_attack.py) at Maximum from all 41 positions, then repeat on the matching sample of reset games. Count the six discoveries and one doubtful forecast twice more in a separate consistency check. A shorter wait to submit a winning move, a shorter route to victory and a newly proved win answer different questions.

#### 3d.3n.7t · Can Maximum finish other attacks?

Use [one rule](../../tools/dupre_engine/forcing/finish-pairs.json) to choose positions before observing the new players. For each side in each game, find the first forced attack where the real player missed the deadline. If there was none, keep the first successful attack whose proof allowed more than three actions. These are controls. Skip positions cut short by the game limit. Take the same public board once within a sample and keep any repeats across the two samples visible.

[Play both versions](../../tools/check_dupre_finish_pairs.py) at Maximum against Openings from that board. Score a win by the original deadline and again within eleven actions. Give neither player the proof, deadline or planned move. Recheck each claimed win in Godot. This lets us measure the cost of choosing a longer attack and distinguish it from losing the opportunity. The original games informed the selection rule. The second sample starts from Reset and uses the same seeds.
