# Dupré • Decisions and results

[Engineering roadmap](../../AI_ROADMAP.md) · [Active trial](current.md) · [December audit](../../DUPRE_AI_AUDIT.md) · [Previous roadmap and full research history](2026-12-14-roadmap.txt)

Use this register to decide whether an idea deserves another run. **Live** means selectable gameplay. **Adopted** identifies an engineering decision or tool. **Offline** identifies a reference under test. **Parked** needs a specific reason to resume. **Retired** keeps the regression case.

## 3d.3n.4f–7 · Freeze Advanced for the first human pair

**Desktop release.** Use [Advanced](advanced-play.md) version `7664f4b11250` for the first two Classic games. The installed package and the original Openings comparison are independently reproducible. The regular game opponent and the two later tactical workers have different behavior. Keep those results separate.

**Offline.** The [targeted defense](advanced.md#3d3n7q2--one-more-comparison) found a way to survive in a position where increasing the work target cost almost a full move clock. A single defense does not justify changing every last-hit-point decision. Check the alternatives and actual follow-ups. Require both the original and Reset samples before selecting a lower-cost policy. Count a missed early finish even if a longer proof exists.

## 3d.3n.7l–q · Verify either side’s forecast

**Offline.** If Dupré predicts a win, start with that first action. Requiring every defense established 28 of 30 earlier forecasts. When the score looks good for Dupré but his king is vulnerable, try the first *opposing* move as a possible refutation. On [Quarterly 65](advanced.md#3d3n7q2--one-more-comparison) that found the loss while the ordinary score was still +80. Require the move and any response on which the proof depends to be enforceable. A guessed placement cannot certify a loss.

**Keep the two questions separate.** A proof against the original move can justify looking for alternatives. A second search that runs out of work does not prove its favorite move will hold. Recompute the value of every rival that can beat the best remaining choice before accepting it. An expired check leaves the completed comparison alone. The real clock, the independent defensive proof and play against an opponent answer different questions.

## 3d.3n.7j–k · Remember choices by what they do

A sorted save and the original game can offer Quarterly grants in different orders. Keep the game’s order when playing or checking an action. Number grant targets by square between turns, reorder each complete defensive branch and verify the entire strategy on the actual new state. [All 18 order changes passed](advanced.md#3d3n7k--one-budget-for-a-predicted-attack), including the queen on f3. Identical board diagrams can hide different powers. Keep multiple plans if necessary, with a single bounded budget to check them. Use the identifier only to find candidates. The controller must still verify the new board.

## 3d.3n.5c and 7d–e · Check what the player can execute

**Keep the partial comparison.** In [both Quarterly defeats](advanced.md#3d3n5c--why-did-quarterly-lose-with-both-colors), every change held up under a full seventh ply. A later seven-ply prediction can still miss a loss. Measure time and safety before extending the budget.

**Offline · [Primary action plus responses](advanced.md#3d3n7e--play-the-response-dupré-planned).** A three-action win survived every legal defense but required a different Raise Dead policy. A positive proposal needs a plan the controller can follow for each opposing answer. Discard it on cancellation or state mismatch. Keep this one incident as a control. Measure transfer beyond the discovery game before qualifying another player.

## 3d.3n.6e–g · Repetition can be the best defense

**Park automatic departures.** Keep the [two verified examples](advanced.md#3d3n6f--reuse-a-verified-defense) together. In 60421 Black's alternative lost by a deadline he could otherwise reach. In 60424 Black was already lost by that deadline and White missed the win. A time saving or a different move at the same short-term score cannot tell these cases apart. Require evidence about the position after a change, against the opponent's best response. Keep proof and efficiency measurements separate.

## 3d.3n.7a · Require a strategy for a tactical override

**Under test, offline.** The [attack search](advanced.md#3d3n7a--four-familiar-positions) can choose which attacks to investigate. Require a win against every defending action and choice. Prove ownership, reachability and timing through the game. Keep unsuccessful attempts, interruptions and incomplete trees out of the evaluation. The position may still contain a winning quiet move.

A correct certificate for an offline board does not ensure the player can carry it out. Before putting an override in a controller, check the actual primary, the selections it controls and the continuation after each response. Verify the remaining budget for the normal search. Preserve the signed Advanced build throughout these measurements.

## 3d.3n.5d · Capture the turn from the live game

**Adopted for new matches.** Obtain new-game inputs from [sandbox Reset](../../tools/dupre_sandbox_starts.py) and compare with an initialized game model. Check all pieces, timing flags and legal routes. The two setup paths allocate different starting IDs. Match them once by square for this comparison. Preserve the real identities in play, history, analysis and replay.

The [earlier preset](advanced.md#3d3n5d--start-on-the-same-turn-as-the-sandbox) preserved a pending first cooldown for White on loading. That put six kings one turn behind their actual readiness. Keep the preset series reproducible and distinguish them from the corrected desktop comparisons. In all eight controlled openings the 16 moves and the settled board matched exactly. These games need no replacement. Never repair a recorded position by changing a flag on load.

## 3d.3n.4f · Make Advanced available for play

**Adopted for the desktop preview.** Keep the [qualified version](advanced.md#3d3n4f--installed-desktop-player) as a separate launcher and the new editable engine. Compare future trials against that exact player. Preserve the Openings command, the older previews and the regular game opponent. The campaign decision still needs fresh games, blind review and device tests.

All eight supported kings can play one another. Keep fast and maximum pacing separate from style and skill. The new player preserved the known plans, improved several specific defenses and reached nine in some positions. In 32 direct games neither player won more often. The comparison is too small, has too many unfinished games and depends too much on which army and color each player got to support a human win-rate claim.

## 3d.3n.3g · Resist tuning on one horizon error

**Parked.** [Three candidate move orders](advanced.md#3d3n3g--which-move-should-be-searched-second) improved aggregate score at the recorded cutoffs. Every improvement came from the same Quarterly mirror. Outside the five initial positions there were no missed scores to recover. Wait for different, independently observed failures before considering a new ordering rule.

## 3d.3n.3 · Check a defense from before the move

**Adopted.** Some of the [planning lines](advanced.md#replaying-plans-and-trying-another-defense) deliberately ask Dupré to play both sides of a proven win. The defending side drew 324 immediate danger flags on 49 distinct positions. None had a defense. Check the pre-move board, with all legal choices controlled by their real owners. Also work back from each actual finish to learn when the result became avoidable.

**Keep the time limits distinct.** Cannon 90 escaped an immediate forced line and still lost the [continued game](advanced.md#what-happens-if-both-sides-keep-playing) ten decisions later than the comparison. On the Quarterly mirror, a partial switch improved the forecast but missed an even better move late in the order. Finish the iteration and price each action independently before changing how interrupted searches are handled.

## 3d.3n.4d–e · Measure the game people see

[All 48 crowded middlegames](advanced.md#3d3n4d--how-deep-in-the-visible-game) met the five-ply target on this desktop at both paces. Maximum reached seven reliably on 36 boards with graphics on, against 39 headlessly. At Balanced every rendered move and depth matched the corresponding unrendered submission. Publish the visible times for play and the equivalent-search timings for CPU work. Keep both clocks and test whether changed moves withstand renewed defense.

A laptop sleep produced two very late actions and an incomplete batch. Retain the receipts and repeat the whole affected series. A request can be canceled before the native thread finishes unwinding. Require inaccessible stale results, single delivery and a normal next move. The [recovery tests](advanced.md#3d3n4e--what-happens-after-interrupted-work) check those properties separately from the ordinary time trials.

## 3d.3i.3d.8b · Let a rook move earn its place

Keep the ordinary result through every unfinished search. After six complete plies in an eligible opening, confirm a developing move at the same score before switching from an unpressed rook. Retain a matched or accepted book move. A declined suggestion no longer disables review. [The 38 opening sequences](development.md#3d3i3d8b--which-rule-goes-into-advanced) contained seven rook moves instead of 28. All 608 decisions met the clock and passed the direct reply check. Count game results separately.

## 3d.3i.5b.7–8a · Finish searching before considering a different move

A different first move can increase the cost of finishing an iteration and make the next level look unaffordable. [The later order](full-games.md#3d3i5b7--count-actual-exits) preserved the proven Minotaur conversion but left two exact cycles. Test [separate confirmation](full-games.md#3d3i5b8a--confirm-the-tie-after-searching). A matching upper bound qualifies for a check only. Confirm a matching lower bound and protect the king before switching. On any incomplete comparison retain the ordinary answer. Measure the additional work and count the cycles that remain.

## 3d.3j.4d · Spend the extra time selectively

Both proposed [profiles](extended-depth.md#3d3j4d--a-different-stopping-point-for-each-pace) kept the nine-ply Cannon defense. Take the 1.5 million transition forecast from seven at Maximum and five at Balanced to the real worker. Keep the hard seven-second deadline, 300 ms handoff reserve, earlier proofs and screened book. Reassess the typical and cumulative wait, especially in the middlegame.

## 3d.3j.4b · Shorter extensions first

[Twenty plies](extended-depth.md#3d3j4b--what-did-the-extra-time-buy) found no consistently better move across the ten disagreements. Two of the most impressive gains lasted a single promotion tempo. Try to preserve the [Cannon escape](extended-depth.md#3d3j5a--a-defense-at-nine) without pricing every ordinary decision like a critical defense.

## 3d.3j.4a · Keep the playable ceiling at seven

In [684 decisions](extended-depth.md#3d3j4a--completed-decisions-on-the-desktop), Maximum gained depth on 44 boards but took 4.24 times the total wait. Only one of six supported middlegames exceeded seven. Both paces changed the entire set of submitted actions on the same five positions. Challenge every distinct disagreement, including overlapping sets and partial comparisons, in [3d.3j.4b](../../tools/dupre_engine/horizon/clock-opposition.json). Check actual value after opposition before setting a longer clock policy. Preserve [Openings](openings.md) while the [combined pilot](advanced.md#3d3n2--first-controller-pilot) is under review.

## 3d.3l.2 and 3d.3j.6b · Speed up decisions we can verify

Include [history-aware reuse](search-efficiency.md#3d3l2--seven-second-worker-comparison) and the [two-action loss check](extended-depth.md#3d3j6b--waiting-for-the-last-defense) in integration. Reuse saved 8.99% at Balanced with every move and depth preserved. Do not forecast a Maximum gain from interrupted batches. Leave earlier suggestions out. Both loss proofs must succeed before ending the search. The 36 paired tests saved time only on known forced losses.

## 24 December · Preserve completed Wraith pursuits and keep the learned model offline

Trying all replacements late improved actual [Wraith impacts](full-games.md#3d3i5d2--count-impacts) from six to 17 across four games. Avoiding only identical restarts encouraged replacing a different pursuit. Carry the broader rule forward as a preference, keeping the ability available. Judge wins separately.

The [four-piece learner](lessons.md#3d3m2c--did-it-transfer) gave a lower mistake count on unseen boards with four new regressions. Keep the frozen weights as an offline control. Try to measure how often a small exact solution would give a reliable answer instead.

## 3d.3l.4 · Carry both speed changes forward

Keep the [smaller copies and deferred sort](search-efficiency.md#3d3l4b--repeat-the-same-work). They beat the simpler alternative by more than one percentage point, both on CPU and elapsed time. Same search and work, earlier on 52 of 57 boards, later on five. Repeat the clock comparison after combining all features.

## Center priority on other files

The [new study](classic-endings.md#3d3m1c--check-other-files) confirmed real improvement in pawn endings. It also overturned a correct answer in rook against bishop. Keep both exchange lookup and center-first ordering offline. Assess a small preference trained only on certified outcomes in new families. Preserve the separate root solution.

## Keep a forced conversion as a strength test • 3d.3i.5b.5a

Both versions of the visit preference found a [forced win](full-games.md#3d3i5b5a--the-win-is-forced) after Black advanced the pawn. The earlier Kd3–e4 gave White a defense over the same horizon. Keep this case for regression, separately from the other 23 full games and the cost of later memory. A brief drop in a material estimate can still lead to a proven improvement.

## A solved leaf can still change an earlier decision for the worse • 3d.3k.4

Hold interior lookup. It lost four pawn endings in the [larger test](classic-endings.md#3d3k4a--a-more-difficult-test). Keep the exact three-piece player and the earlier decision separate. Check ordering and equal judgments explicitly. Preserve a fresh set for confirmation.

## A better forecast is worth checking at the previous decision • 3d.3k.3

In 128 [contacts](classic-endings.md#3d3k3--recognize-a-trade-before-playing-it), three solved trades win sooner. All eleven other departures hold. Keep the four-piece oracle offline and use its actual outcomes to check searches beyond those contacts. Preserve real depth, proven distance and submitted actions separately.

## Recover useful play with an exact ending • 3d.3k.2b

At a six-million work ceiling three missed pawn wins were recovered but two bishop positions still had the wrong result. The [solved set](classic-endings.md) covers them directly, including both players' choices. Follow the exact player through full games in both paces. A future entry from a larger position must preserve special rights, sign, depth and distance across that boundary.

## A lost game can reveal a bad forecast of our own response

A single choice on a later turn changed the verdict on one of seven legal actions. In [Cannon–Slime at 102](full-games.md#3d3i5e3--a-king-blocked-by-its-own-pawns), enforcing every legal response proves a defense through 107. The ordinary placement would lose even after finding Ka5. Keep consequential prompts in the decision tree for proof. When a forecast uses a fast policy, test the actual controller on every legal prefix of a disputed choice. Mark the policy in the result and grade the settled successor independently. Spending more time on the same assumption can reinforce the mistake.

## Check earlier defenses • 3d.3i.5e.1

The [seven losses](full-games.md#3d3i5e--where-did-the-game-get-away) all have a verified forced finish before the final losing move. Trace backward to the last chance to resist. Count either a primary or a prompt as a possible mistake. An inconclusive proof search leaves the case open.

## A solved ending has its own measure • 3d.3k

Keep the [Classic solution](classic-endings.md) as an independent offline standard. Immediate adjacent king captures and forced play make even some king and minor-piece endings decisive here. The 56-ply record is distance to victory with full resistance. The player again chooses every time a real opponent moves. A lookup contributes zero ordinary search plies. Require the full game and clock comparison before including the optional table in a new experimental player.

## Investigate two different failures • 3d.3i.5b–c

A repeated public position can be handled by changing which tied move is tried first. Keep Quarterly’s paid and free grants distinct. A [forecast error](full-games.md) needs a different test. The live Necromancer sees a rook rescue that search misses, but the same rule can leave the king open to immediate defeat. Test a common safety priority before integrating either change.

## Short wins after a choice • 3d.3j.3b

Include the [three-command proof](extended-depth.md#3d3j3a--recognize-a-two-action-win) in the next integration candidate. All eight cases ended in the same victory through the actual prompt controller. Preserve the charged, independently verified tokens. No change to ordinary evaluation or the seven-second clock.

## Opening recovery and full games • 3d.3i.3c.3 and 3d.3i.5

Keep [recovery](repertoire.md#fresh-defense-after-the-shortcut) under review. Test a two-horizon tie against leaving the book on deviation. The first full Classic game was still repeating at the action cap. Prioritize repeated positions over an opening-only refinement. Retain draws, unfinished games and actual wins as separate outcomes.

## What the longer search buys • 3d.3j.2b

Keep seven in the playable builds. The [longer search](extended-depth.md) saw a loss on the fourteenth primary, confirmed by a separate game-tree referee, but found no way to live longer. Both pawn pushes gained briefly while a promotion lay beyond the other player's horizon. Check short proven finishes and actual time next.

## Quiet opening order • 3d.3i.3d.4

Test the [bishop experiment](development.md) in continuous play before trying to combine the two ideas. None of the 15 replaced rook moves fell behind on renewed defense. Ten other decisions finished worse and ten better. These are restarts on known boards. Keep the installed move order unchanged while testing transfer.

## 23 December 2026 • 3d.3i.3d.3 and 3d.3i.3c.3 · Require independent resistance

Fewer [rook decisions](development.md) and repeatable [horizon differences](repertoire.md) justify testing each change with a fresh responder. Check outcomes, then try the actual continuations. Keep both experiments separate from the installed Openings release.

## 23 December 2026 • 3d.3i.4 · Install Openings as an independent preview

[Windowed and headless runs](openings.md) passed. Preserve both [Lab](lab.md) and [Wraith](desktop-preview.md). Isolate the effect of advice by turning it off in Openings. In two Wraith control cases timed depth differed. Require fresh replay at the recorded work, match every comparable iteration and verify the same action. Continue examining the quality of recovery after a deviation.

## 23 December 2026 • 3d.3i.3c.2 · Isolate recovery after a deviation

With 105 [renewed defenses](repertoire.md) the Cannon exception held up. Two recommendations consistently trailed on the recorded …Nc6 branches. No deficit among 49 first replies at the final horizon. Check real positions reached by the screened player before changing the rule. Include cases where the suggestion is rejected but the cost changes depth.

## 23 December 2026 • 3d.3i.3d.2 · Keep both alternatives under test

Trying a central pawn move that opens a bishop and postponing a quiet rook [both broke the loop](development.md). The bishop experiment added 11.7% work in the four diagnostic searches with advice and saved 11.4% without it. The rook experiment added 3.9% and 2.4%. No loss of value on the eight-ply challenge. Neither alternative has earned a place in the player. Check whether the changes preserve depth and tactical answers across the 692 distinct questions.

## 23 December 2026 • 3d.3i.3c.1 and 3d.3i.3d.1 · Challenge the alternatives

The [seven recorded games](repertoire.md) had 18 changes among 55 positions, with identical safety on direct replies. Only the first decisions match the earlier prefix when advice is on. Check all 66 tested choices in those 18 positions. On the [Classic reversal](../../tools/dupre_engine/repertoire/rook-results.json), all four Black choices rejected the book at seven plies. A pawn move freeing the bishop shared the best score at every position, even with fresh replies. The knight move often fell behind. Test an ordering change with a broader sample before changing the evaluation.

## 23 December 2026 • 3d.3i.3b · Recover a finished answer on a late frame

Use a [300 ms handoff](repertoire.md) in the desktop candidate. The 12 pairs kept six plies and agreed on every move. A late frame can still cost wall time. Keep rejecting stale answers. Reuse Wraith availability for one proposal and stop looking for reasons to avoid the book once a sufficient free grant is found. Preserved every opening decision in 693 comparisons. Keep five remaining slow preparations for later profiling.

## 23 December 2026 • 3d.3i.3a · Keep variety and playing strength separate

On the [38 openings](repertoire.md), choosing a new seed each game produced seven distinct starts in each of two mirrors. Reusing one seed across all eight kings reduced variety. In the paired Balanced games, fewer rook moves and 28% less time came with one fewer minor developed. Maximum was mixed. Retain the quiet ...Rg8–h8 at seed 19 and the 7.135 s Quarterly commitment as regression cases. No immediate defeat in 24,135 outcomes. Keep the four opportunities to damage a king visible.

## 23 December 2026 • 3d.3i.1–2c · Let the worker reject repertoire advice

Keep the [original family and king-aware overrides](repertoire.md). A tied bound is insufficient. Require an exact leading recommendation at five or six with a close preceding score. Keep searching after exchanges. That restored a forced win in the Slime regression. Count success at submission. No ordinary search-depth credit for the shortcut. In the first 418 live controller turns both paces respected all 24 Wraith priorities, took 171 shortcuts each and stayed within budget. Check longer sequences, early rook moves and the cost of the Wraith veto before deployment.

## 23 December 2026 • 3d.3h.4b–c · Carry five plies forward for speed testing

[Five plies cleared the wider comparison](useful-speed.md) on all 11 supported decisions. Four lost three. Qxc7 first in Fork 14 saves a rook or king health. An exposure penalty would have misread the queen recaptures after g3 in Grant 27. Leave the general evaluation alone. Keep the five-ply option experimental until plans and actual play are tested. The editable source and archived combined snapshot now both reproduce the combined search. Existing installed versions remain available.

## 23 December 2026 • 3d.3h.6 · Keep the combined search for development

**[The three changes work together](combined-search.md).** All 31 wins seen and played in all three trials. All 81 available extra challenges won. All 1,332 decisions and 132 prompt answers arrived on time. Through seven plies the cumulative cost in commands can still exceed the original when many movement grants are available. Fork 14 dropped a full ply at Balanced and the seventh comparison remained partial at Maximum. All those turns kept the Qxc7 defense. Investigate the actual counterplay before acting on depth alone.

## 23 December 2026 • 3d.3h.5 · Search Quarterly grants for both sides

**Retain [the movement search and final-ply shortcut](grants.md) for integration.** All eight attacks and seven defenses solved three times at both settings. The existing policy missed three attacks and one defense. Self-play missed one refutation because both sides used the same assumption. Preserve the verified counterplay. The shortcut reduces the extra work and recovered the sixth ply on Fork 14. Recheck the shortcut if settlement or evaluation changes.

## 23 December 2026 • 3d.3h.2d · Stop after proving the longer win

**Retain [the bounded verifier](strategy.md) for integration.** The first 93 decisions on the exact-distance studies fell from 99.3 s to 9.1 s. All 672 decisions arrived on time. The only changed initial choice recovered a lost win. The 10.9× ratio applies to this handpicked kind of decision. Keep broader pacing, useful depth and opponent strength as separate targets.

## 23 December 2026 • 3d.3h.3 · Compare the previous leader after four iterations

**Retain [the delayed ordering experiment](root-order.md) for integration.** Seven-ply completions rose from 55 to 59 of 72 on Maximum and from 39 to 45 on Balanced. The Maximum panel used 13.3% less time, and all 990 controller actions arrived on time. The earlier start lost a ply in two separate controls. The later version preserved the a8 rook and changed fewer public first moves. Some changed branches scored worse. Recheck the combined player before a release.

## 23 December 2026 • 3d.3h.4a · Keep two speed measurements

**Record [time to the same verified outcome](useful-speed.md) alongside time to play at full strength.** On the three comparable successes from the audit, the four-ply control took 27–35 ms in aggregate versus 750 ms originally. Maximum took 336–339 ms. The familiar sample is too small to close the general 10× goal. Expand to the common replay panel.

## 23 December 2026 • 3d.3h.2a–c and 2e · Independent planning evidence

**Keep the [31 exact-distance studies](transfer.md) as a separate development suite.** The player forecast and executed 30 forced wins in at least two of three attempts, and adapted to a different delaying reply on 26. Nine showed new foresight beyond one ply shallower. All nine were short wins. Four other setups had no equally delaying alternative among the tested replies. Prioritize a bounded proof after a long win forecast and searching the Quarterly grant option. Keep the original M4 result and unseen games separate.

## 23 December 2026 • 3d.3h.1 · Keep the exam, find harder plans

**Preserve [M4 v2 and the new lab comparison](planning-return.md).** Both players found the bishop defense and promotion at three plies. No incremental foresight credit at four or seven. The longer search predicted Qb8 and two six-action defeats. New offline proofs validated both outcomes by covering all legal choices for the resisting player. Use that method to certify new problems. The rook discovery warrants a controlled tie-break trial. Neither a good setup in a supplied line nor a win in an unopposed continuation is a successful independent prediction.

## 23 December 2026 • 3d.3g.4 · Separate playable lab

**Offer [Maximum and Balanced](lab.md) for development.** The eight-king worker cleared 60/60 ordinary submissions per mode, preserved all 344 replayed forecasts in both runs and kept cancellation, handoff and the earlier builds intact. The archived source produced the identical signed package. The two regular fallback moves exceeded seven seconds by 11–31 ms. Keep that issue separate from the lab clock. No campaign switch.

## 23 December 2026 • 3d.3g.3c · Win against every reply

**Accept the [three-action proof](finish.md) for the development player.** The strongest setting found the same Qd6 in 24 ms instead of 6.89 s on the discovered setup. Preserve the original depth cap on unanswered positions, the exhaustive diagnostic and the deadline reserve. Never claim general speed or M4 credit from this position.

## 23 December 2026 • 3d.3g.1–3b · Minotaur, immediate escapes and emergency play

**Keep the [eight-king simulation and narrow retreat](minotaur.md) in the lab.** On Charge 48 Dupré delayed the loss as Black, then found a forced win as White in all nine timed games. All 117 controller decisions beat the limit without emergency play. Separate tests uncovered eight immediate self-defeats before depth one. All eight are gone. Both paths now save the seven games where escape is possible on the next reply. A broader retreat abandoned two immediate wins. Keep those counterexamples.

## 23 December 2026 • 3d.3f.5–6 · Shared development engine and forced passes

**Adopt the [editable build](engine.md) and the forced-pass repair.** Reconstruct research branches independently for comparison. Four observed reserve decisions on two paired problems became four searched decisions at each pace. No emergency or late decision in the expanded controller checks. Preserve response ownership, event order, interrupted completion and promotion identity.

## 23 December 2026 • 3d.3f.4–4b · How long to think

**Keep Maximum as reference and [Balanced](deeper-pace.md) for a faster play trial.** At six or more plies on every supported middlegame, Balanced cut total wait by 80.1%. Maximum completed more seventh plies. The extra ply gave mixed estimates after independent replies. All profiles met the Cannon and promotion challenges without proving a new plan. Quick stays a comparison. Preserve 125 ms of the seven seconds for handoff.

## 23 December 2026 • 3d.3f.3d.2 · Reuse confirmed positions

**Keep the [narrower cache](deeper-table.md) for desktop comparisons.** Reuse an entry only with two or more plies remaining, after two primary actions and 4,096 resolutions, within this search alone. Compare complete state, actor, depth and distance and require a usable bound. Full storage cost 12.94 MiB per active request. The wider table saved more work but the narrower table saved more time. At 57/66 seven-ply starts both completed three additional searches. Keep the uncached source available until memory-constrained devices are measured.

## 23 December 2026 • 3d.3f.3c · Earlier defenses and cheaper actions

**Keep [wider probes through three and all five optimizations](deeper-runtime.md) offline.** The prior loss at work 206 is gone. All early safety cuts were preserved with 89 new recoveries. Simulation work was identical after the runtime edits. The controller reached seven on four more starts with 11.5% less cumulative waiting. At 6.97 s the p95 remains expensive. Verify cache and pacing separately. The Wraith 42 reply now completes the seventh iteration and confirms the earlier partial decision.

## 23 December 2026 • 3d.3f.3b · Preserve immediate threats and remember useful replies

**Carry [both changes](deeper-tactics.md) forward offline.** Checking for an immediate threat before applying a sibling hint restored Wraith 42 in all three trials. Its seven-ply move took 1.56–1.57 s with search-local history, down from 6.96 s spent reaching six. Bones 24 reached seven twice. The combined player reached 5/8 middlegames. Compared with the control of this study it gained 36 small-budget defenses for White and lost one for Black. Resolve the lost cut before considering a player change.

**Reopen the score-cache question.** The [seven-ply census](deeper-repeats.md) identified 11.08 million of 65.91 million resolutions below compatible repeats. Test the actual time and memory tradeoff using complete history. Keep a no-cache control.

## 23 December 2026 • 3d.3f.3 · A cheaper answer to a similar move

**Use [sibling refutations and principal variation search](deeper-order.md) together as the next offline control.** Seven plies reached 4/8 middlegames, up from 0/8, with 20.6% less waiting on the six supported starts. All nine batches committed on time. The 327 earlier public positions used 42.1% fewer resolutions at five, with the same moves and scores. The combined build rescued 40 small work cuts versus 148 with sibling ordering alone. Neither lost a previously safe interruption point.

**Investigate Wraith 42.** The cost of seven rose from 2.96 to 8.48 million resolutions and every attempt stopped at six. Separate the price of proving a reused reply from the cost of finding a better one. Preserve both queen escapes, the two forced-pass refusals and the installed preview.

## 22 December 2026 • 3d.3f.2 · What a seventh ply costs

**Keep [the higher ceilings](deeper-timed.md) offline.** The longer queen pursuit survived 6/6 times at seven, up from 0/6 at five or six. All six supported middlegames finished six in every attempt. None finished seven. At matched opposing depth the four changed middlegame choices produced two ties and two heuristic preferences for the earlier move. M4 stays open. The real worker missed one Mortar deadline and two decisions committed late. The interrupted Wraith 42 reply switched to the move eventually selected by the full search.

**Next, [reduce the cost of a complete comparison](current.md#deeper-search)** while keeping the known saves. Test sibling refutations and principal variation search independently. Then address how much time routine decisions should spend on another iteration.

## 22 December 2026 • 3d.3f.1 · A longer horizon changes a defense

**Carry [seven plies](deeper.md) into the offline clock comparison.** Six and five took the queen and lost in eight actions in both colors. Seven escaped. All 579 five-ply requests matched the rebuilt control. Godot independently replayed 233 forecasts. Keep the correction for cancellation during the final clock read, the two unsupported pass reactions and the separate accounting for terminal checks and interrupted decisions. The installed Wraith player remains unchanged.

**Next, [compare the actual waits and decisions](current.md#deeper-search)** across all three caps. Require credible challenges for improved plans. The queen trap alone cannot settle M4.

## 22 December 2026 • 3d.3e.3d.4 · Wraith enabled for opt-in desktop play

**Adopt the [signed Wraith release](wraith-release.md) for the [desktop preview](desktop-preview.md).** The installed command launched the correct build, restored six kings, then reactivated Wraith. Each mirror answered 1.e4 with 1…Nc6, recorded the right player and returned control to White. The Wraith window showed five plies in 0.59 s. A broken startup and an interrupted switch with the cache missing both recovered in a disposable project. Regular sandbox gameplay checks passed. Preserve the fast-exit audio warning separately.

**Next, [measure the value of extra depth](current.md#deeper-search).** Minotaur would unlock the remaining planning board. Leviathan and Rhetorician would extend the middlegame sample. The current five-ply cap affects all seven supported kings and leaves time unused on many boards. First test whether six or seven plies actually improve a defense or continuation. Keep the installed worker, campaign and seven-second ceiling unchanged during the experiment.

## 22 December 2026 • 3d.3e.3d.3 · Signed Wraith rehearsal and rollback

**Advance the [signed package](wraith-package.md) to [opt-in desktop activation](current.md#wraith).** The installed preview still has six kings. The disposable project rejected all seven invalid configurations, restored the original launcher after a failed start and successfully switched in both directions. The first window run timed out during controller testing after the window had been covered. Rollback worked. Keep the test windows visible for screenshots.

Headless and repeated window runs passed all 14 controller cases and all 18 ordinary Step decisions within budget. Each replay checked 48 primary moves, 18 answers and 66 forecast lines. The three recorded Wraith positions took 0.59–0.67 s through commit at five plies in the repeat. The deliberately expired move still lost the ambush and both regular CPU decisions exceeded seven seconds. Preserve those cases and the earlier frame gaps. These checks carry no new strength credit.

## 22 December 2026 • 3d.3e.3d.2 · Wraith in rendered play

**Advance the [Wraith preview](wraith-display.md) to [packaging and rollback checks](current.md#wraith) in a disposable project.** Keep the signed six-king preview installed. All 14 controller scenarios passed both headlessly and in windows. A human could change the planned promotion to a rook and keep the chase. The corrected heading identifies the Wraith build. All 18 ordinary rendered candidate searches in Manual Step committed inside seven seconds.

White's previously late decision committed in 6.965 s with the earlier worker and 0.109 s with the candidate. A separate headless run under concurrent load triggered a real deadline fallback on White's following move in the earlier worker. Keep this regression and the regular CPU overruns. The longest Auto frame gap was 92 ms. In four more endings, one frame during a search took 52.5 ms. About 13.3 s per ending remained outside decision time. Keep presentation speed separate from the engine's pacing and strength targets.

## 22 December 2026 • 3d.3e.3d.1 · Wraith preview readiness and fallback boundaries

**Advance the [offline preview](wraith-readiness.md) to [controller and rendered checks](current.md#wraith).** Preserve the signed six-king installation. The worker handled 22/27 packed boards, including 6/8 development middlegames. All 19 earlier decisions survived. Three Wraith positions took 0.31–0.52 s through commit at five plies. Regular Dupré had taken about seven seconds each. No packed position or opening required an emergency move.

Both constructed mortar reactions during a forced pass still forced the reserve. In a separate White ambush, forced expiry immediately lost where six resolutions verified a win. Keep reserve safety separate. Rapid reset during an autonomous king death also exposed a presentation error with both AIs off. Corrected the animation cleanup and repeated the trial. Independent Godot checks covered 114 commits and 282 distinct forecasts. Timing, coverage and the two-color controls carry no new M4 or win-rate credit.

## 22 December 2026 • 3d.3e.3c.3 · Verified wins across consecutive turns

**Carry the [verified early exit](wraith-wins.md) into offline preview review.** Require a completed iteration, an exact winning move and a legal replay to victory with no prompts, randomness or opposing decisions. Submit one move and think again after each pass. Keep the switch and the unchanged shared worker. Four pairs on two constructed endings preserved every move and cut median cumulative wait from 27.87 s to 0.88 s. One control move committed 17 ms late.

Only those two starts qualified among 511, including zero of 327 development snapshots. The other 509 preserved full-search decisions and all 511 preserved decisions at 840 units. This is a narrow pacing improvement. M4 and the general 10× target stay open. Next is [3d.3e.3d.1](current.md#wraith), reviewing coverage and fallback boundaries before rendered trials. Live Dupré and the signed six-king preview are unchanged.

## 22 December 2026 • 3d.3e.3c.2b · Earlier kings under the clock

**Keep the [shared engine](wraith-roster.md) as the offline candidate.** The separate version saved a median 1.9 ms across 152 move pairs and 6.9% per pass across eight balanced rounds. It added 177,640 library bytes and a second copy of the rules. No extra ply or deadline was gained. Preserve the benchmark and re-evaluate specialization from shared code when useful depth or device performance changes. The earlier unbalanced pilot is archived separately.

All 958 measured decisions committed in time. The 19 earlier boards, 17 mixed controls and two surprise replies preserved their prior results. The same defenses were available at three plies. M4 remains open. Next is [3d.3e.3c.3](current.md#wraith), verifying consecutive wins before considering an early exit. The six-king preview is unchanged.

## 22 December 2026 • 3d.3e.3c.2a · Seven-second Wraith decisions

**Keep the [50-point candidate](wraith-timed.md) offline for the earlier-king comparison.** Both workers finished five plies in all 36 initial decisions on three recorded positions. Both saved the shorter traps. Only the candidate saved the longer knight cases. Neither survived the longer queen cases. On Wraith 42 a fresh White search chose Ke1–f1 and left the queen on e6. The trade remains open.

All 168 main decisions stayed within the clock. The eight forced-pass searches used 92.8% of their combined resolutions in an unfinished fifth ply. The candidate subsequently won both live-board play-throughs in five consecutive decisions apiece. Investigate verified early exits separately. [3d.3e.3c.2b](current.md#wraith) is next. Keep the signed preview unchanged.

## 22 December 2026 • 3d.3e.3c.1 · Wraith worker and earlier kings

**Take the [50-point worker and separate engine experiment](wraith-cost.md) into seven-second trials.** With 840 resolutions per decision the estimate saved all four knight traps and left three queen losses. Both versions with the estimate gave identical answers throughout. The earlier worker checks, extended cutoffs, ordered reactions, target identity after promotion and cancellation tests passed.

The shared candidate used 8.3% more CPU at the median than the six-king reference on identical ordinary work. Selecting the engine by king roster saved 9.4% against the shared candidate across 16 direct pairs and brought ordinary cost back in line with the ordered-reaction engine. The experimental library grew by 177,640 bytes. Keep both implementations offline until [3d.3e.3c.2](current.md#wraith) measures player-facing latency and reliability. Live Dupré and the signed preview are unchanged.

## 22 December 2026 • 3d.3e.3b.2c · Scheduled Wraith danger

**Take the [50-point estimate](wraith-horizon.md) into offline worker comparisons.** Against the second activation the original engine needed seven plies and its immediate win check. The estimate found the escape after two plies and followed through with 840 units per turn in both colors. It preserved all 134 earlier completed moves and saved 759 of 2,483 earlier work limits, including both Slime failures at 10–32. Queen bait still wins the king. The cost of finishing five plies increased on the traps and process CPU rose on the three recorded positions. Keep the unmodified evaluation available.

**Reject the 100-point version.** It saved the queen cases but lost the Black rook defense at 222–251. The previous sweep caught only 14 of those 30 losses. Always compare matched limits through the slower build's relevant iteration. The next trial is [3d.3e.3c.1](current.md#wraith). The playable preview is unchanged.

## 22 December 2026 • Wraith worker and emergency play

**Keep the [later ordering candidate](wraith-worker.md) alongside the original.** Both disposable workers reproduced their standalone decisions, including the escape at 139 instead of 157 in the White knight trap. The 68 saved work limits survived execution and a reversed rebuild. Both passed the controller tests, including reassignment of a pursued pawn's promotion. Neither result establishes a seven-second performance gain. Test the next delayed threat before rollout.

**Keep the emergency decision separate.** With no worker reply the CPU chose 23 of 34 direct wins and 13 losing moves on 134 boards. At zero work the worker found all 34 but chose 14 losing moves, four on boards the reserve saved. At 840 units both workers found all 34 and chose no proven loss within the short horizon. Keep the differences as controls and measure actual emergency frequency in the timing trial. The installed preview remains unchanged.

## 22 December 2026 • Interrupted Wraith search

**Keep the [standalone control and later ordering candidate](wraith-limits.md) for the worker trial.** Across three batches with short deadlines the control chose all 816 direct wins, verified 815 and missed one defense. At 153 resolutions White still took the knight. Rechecking the previous choice and prioritizing the hunted king's moves found the defense at 139. Starting this change during depth two caused 30 new losses at matched work on two reflected Slime boards. Reject that version. Starting after two completed plies saved 68 work limits across four related boards with no new losses in 2,483 comparisons. Check the actual worker before claiming any timing gain.

**Keep the expensive pass cases separate.** In two five-ply searches the same side took all five actions. The trees took 8.45 and 9.37 million resolutions with zero cutoffs. Check frequency, sound bounds and repeated states before changing the engine for these positions.

## 22 December 2026 • Wraith decisions and defense

**Keep the [full search baseline](wraith-play.md) offline.** The expectation was that recognizing a scheduled kill at the horizon would let Dupré escape earlier. In two mirrored knight traps, the old filter and the search with the extra check disabled needed four plies. The new filter saved the king at three. Godot confirmed all 18 first-move scores across four defenses at their full horizons. The three original packed boards finished five plies without a clock. Reordering preserved every full-window root score and reduced resolution work by 6.9% on those three boards.

**Keep the preview unchanged.** Wraith 42 survived every immediate reply. White could take the queen and preferred a promotion line in a fresh five-ply search. The exchange remains open. Next check whether limited work preserves the defenses, then test worker interruptions and the cost of looking beyond the extra terminal check.

## 22 December 2026 • Wraith wins at the search horizon

**Adopt the [filter and final move ordering](wraith-frontier.md) for offline decisions.** The filter recovered all 20 original misses. Godot confirmed 106 immediate wins on the expanded starting set and 112 on the follow-up set. The search shortcut found a winning action on every board with one. Keep promotion and other pending answers out of that count.

**Keep the simpler adjustment as a regression control.** It improved first choices on starting positions, yet increased immediately losing first choices from 10 to 11 on the follow-up boards. Accounting for lethal contact and marks brought that count to zero. This measures the first move considered and the unscored fallback in isolation. Full Wraith search and the preview remain separate decisions.

## 22 December 2026 • Native Wraith resolution

**Adopt the [resolver](wraith-pursuit.md) offline.** The two panels matched Godot across 6,670 transitions. Keep the four longer lines, including pursuit of a promoted queen. Preserve the forced-pass response and the distinction between a reaction before and after the turn switch. The installed six-king preview remains unchanged.

**Address the [immediate-win filter](../../tools/dupre_native/wraith/pursuit/frontier.json) before Wraith search.** It found all four direct wins on the control boards and missed all 20 scheduled wins. On each affected board the ordering function tried the only move that discards the immediate win first. Test the filter against full resolution and measure ordering separately.

**Keep timing open.** The earlier six kings retained their fixed-work results. Median elapsed time for the same work rose 27.1% in one batch and fell 0.6% in the repeat. Repeat CPU time rose 3.8%. Compare both measures before choosing a shared or separate path for ordinary boards.

## 22 December 2026 • Native Wraith move generation

**Adopt the [generator](wraith-targets.md) for offline resolution work.** The native board reproduced all 830 initial actions and 29,542 replies on settled positions supplied by Godot. Search remains disabled for Wraith, including when the budget expires at entry. Keep summon order, stored targets and both overlapping mortar controls. The six-king preview and live defaults stay unchanged.

**Keep the timing question open.** The compact board is 72 bytes smaller than the previous mixed-reaction board. Equal-work comparisons on the 19 supported positions took 3.2% more time overall. The two six-pair batches had different median costs. Check ordinary-board throughput again before any preview change.

## 22 December 2026 • Wraith pursuit and promotion

**Live.** Keep the Wraith chasing the promoted piece, as Max chose. Transfer the target ID before listeners run. Keep timing, square and source intact. Preserve summon order across saves so a third summon still replaces the oldest. All eight promotion cases now reload and end in the correct hit. The signed six-king preview passed headless revalidation with the same worker.

**Adopt the [Wraith comparison](wraith-reference.md) offline.** The three original positions exercise zero scheduled projectile moves at the root. Keep them unchanged and use separately labeled activation copies and both-color rules controls. All 1,682 transitions reproduced with different random seeds. The prior worker still declines all three boards. Require native parity before counting any coverage or strength gain.

## 22 December 2026 • Mixed reactions

**Adopt the [ordered queue and worker fix](mixed-reactions.md) offline.** All eight previous emergency positions reached five plies. The worker completed 22 decisions including 43 prompt answers. Both Black fixtures originally queued Split first, so we added a casualty-first control and checked event order. With overlapping mortars, sorting IDs changed a Raise Dead square and the search score. Keep the rules' insertion order in the worker request.

The two kings cannot supply their own mortar in an ordinary game. Treat this as a regression test for interactions and authored encounters. The [installed preview](slime-release.md), strength evidence and packed coverage are unchanged. [Wraith](current.md#wraith) is next because it could add three packed boards, including a development middlegame and a planning control. Preserve the public information boundary and test actual changes to random streams.

## 22 December 2026 • Slime desktop release

**Enable Slime in the [opt-in preview](desktop-preview.md) on the Intel Mac.** The [signed build](slime-release.md) passed the earlier 19 scenarios and 17 additional checks in a clean project, both headlessly and rendered. The original cache remains available for rollback. Manual mode now dispatches reactions to the assigned experimental or regular CPU. A fresh Slime mirror answered e4 with …Nc6. This rollout adds roster coverage and controller reliability. Strength, opening variety and the campaign defaults remain separate decisions.

**Continue with [mixed reactions](current.md#mixed-reactions) offline.** The new build still labels an emergency move on the synthetic simultaneous mortar case. Keep this behavior as the control until the search can prove a legal continuation for both hit orders, including delayed failures.

## 22 December 2026 • Rendered Slime handoffs

**Take the [repaired desktop candidate](slime-desktop.md) to packaging checks.** A single Manual step could leave the opponent's Split waiting forever. The sandbox now asks the assigned experimental responder to handle that prompt in the disposable scene. Six scripted human handoffs continued into another move. All 42 choices retained their owner and controller. The live game and installed preview are unchanged.

**Schedule native mixed reactions after the preview decision.** The [roadmap](current.md#mixed-reactions) now requires search through both Split and Raise Dead, including the four failures below the root. Verify whether a normal two-king match can produce these constructed combinations. Until then keep the labeled emergency move. Separately track regular Dupré's long frames on Wraith 42.

## 22 December 2026 • Slime prompt ownership

**Adopt the [corrected controller](slime-handoff.md) for a rendered trial.** The previous offline controller answered 40 of 56 interrupted automatic prompts and 10 of 14 interrupted manual prompts. The replacement left all 70 pending for the new owner and preserved earlier decisions. The [runner](../../tools/run_dupre_handoff.py) checks automatic and manual control separately, including the second Split placement and Raise Dead after promotion.

**Keep the playable build unchanged.** The headless selector rejected five missing or incompatible builds. A simultaneous mortar-triggered Split and Raise Dead still requires an emergency move. Four delayed cases also discarded the completed first ply when the second ply hit this limitation. Verify visible handoffs, pacing and recording before rollout. Keep review of the shared CPU separate.

## 22 December 2026 • Forecasts and tied replies

**Preserve the [five reachable planning controls](slime-planning.md).** The Slime worker repeated the earlier choices on 30 timed decisions. Qb8 on Cannon 158 and f2 in the promotion race were absent from the forecasts. Each tied for best in a separate check of every opposing move. Both answers were available with three plies remaining. Record adaptation and award no new M4 credit. Win44 and Wraith 42 are still unsupported.

**Add a diagnostic for disputed forecasts.** Save the actual predicted line first. Compare credible replies with full windows offline and test what the player can do with the remaining depth. Keep the [M4 rules](../../tools/dupre_m4_protocol.json) unchanged.

## 22 December 2026 • Counting a swallowed piece

**Park [full material credit during Engulf](slime-material.md).** Both fresh searches preferred all three changed decisions at 840 commands. One mirrored pawn delay worsened at one and two plies. The two players chose the same final move and score on all 66 main boards and all 98 separate follow-ups. Both reached five plies on every timed middlegame trial. Keep the original offline Slime worker for planning and preview checks.

**Keep the interrupted searches as regression tests.** Reopen for a demonstrated full-depth mistake or a target that frequently stops at short depth. Preserve the [frozen comparison](../../tools/dupre_native/cargo/design.json), [results](../../tools/dupre_native/cargo/checks.json) and [reproducer](../../tools/run_dupre_cargo.py).

## 22 December 2026 • Slime coverage and release ownership

**Adopt the [Slime candidate](native-slime.md) as an offline control.** Both new boards finished five plies in all six timed attempts each. All prior packed decisions and 327 public playtest decisions were preserved at the same work limits. Count 19/27 packed positions and 5/8 development middlegames as covered. All 98 first moves on the new pair survived the short safety test. The results establish no new planning or win-rate claim.

**Keep the installed preview on the promotion repair.** The old experimental controller missed promotion prompts for released pawns in four constructed cases. The candidate recognizes the pawn's owner outside the original turn and passed 28 prompt tests. Keep the original reproducers and recheck cancellation and handover in rendered play before changing the preview.

**Reason for the [stored material experiment](slime-material.md).** Against a wounded two-HP queen, the leaf score favored Engulf by 90 at one and two plies and favored direct contact by 90 at four and five. Both colors reproduced.

## 22 December 2026 • Opening mobility

**Park both [bishop and knight mobility trials](minor-mobility.md).** Each stopped four repeated rook moves in a 16-ply Classic replay. Immediate mobility gained four decisions and lost one against fresh defense at five plies, but agreement with a five-ply leader fell from 17/28 to 12/28 at four plies. Evaluating both sides at the horizon improved one decision and worsened two on 16 additional positions. It used 1.93× as many simulated commands across 145 boards. Both comparisons and the replay reproduced. Keep the repaired preview and live player unchanged.

**Resume Slime coverage.** Test the Quarterly Initiative and Arakne middlegames against Slime. Prove who owns each release and promotion decision before counting either board. If revisiting openings, test deeper replies on a few exact ties. Keep personality and variety separate from strength claims.

## 21 December 2026 • Promotion interruptions and quiet opening moves

**Adopt the [promotion and Raise Dead repair](first-preview-review.md) in the opt-in Mac preview.** All 14 previously rejected decisions completed five plies on the headless worker. Two annotated king walks came from the emergency selector. Preserve the conservative fallback for unimplemented descendants. The seven games are development evidence. Keep the earlier worker and its original failure tests reproducible.

**Park the direct development preference.** It changed five of 49 distinct human openings and improved one Italian parent against the deeper reference. It changed no decision at either depth on 63 controls and left all four Classic rook shuffles intact. The next trial measures moves that free other pieces. Keep the time limit and normal game unchanged.

## 21 December 2026 • Desktop preview available

**Adopt the [opt-in sandbox](desktop-preview.md) for development games.** The rendered player on the Intel Mac passed the opening, both retained wins, both prompt handovers, visible regular and emergency choices and active shutdown. The clean rendered sample peaked at 28.6 ms between measured callbacks. Keep the 148 ms headless interruption and earlier scheduling outliers under review. The stock sandbox still has its three original brains. No campaign change or strength claim.

**Next** · Run one controlled opening judgment experiment. New human games can reveal test cases without defining the correct move. Keep a clear record of which player actually moved.

## 21 December 2026 • A responsive five-ply opponent in headless tests

**Adopt the [private worker](native-worker.md) for rendered testing.** Keep the synchronous Quarterly search for comparison. The same 17 boards and six retained actions at each limit agreed across all four runs. Maximum gaps during clock decisions fell from 1.53 s to 59 ms. Total time spent deciding rose about 20% in this sample. The search did the same work. Keep the 59 ms Mortar outlier and the short-search overhead in the next review.

**Keep the preview in the lab.** Both mirror openings matched. Both rounds of 30 lifecycle cases and two sanitizer stress runs passed. The actual desktop scene worked headlessly, including abandonment of a manual thought, an automatic reply to e4 and attribution across undo, redo and an in-memory record round trip. The [current gate](current.md#3d--make-the-search-cheaper) is a rendered desktop test with visible fallback. Strength and coverage are unchanged.

## 21 December 2026 • Quarterly Initiative and two mirror openings

**Adopt the [Quarterly build](native-quarterly.md) as the next offline control.** Two mirrored grants and the mortar defense bring coverage to 17/27. All 306 clock decisions across two batches met their limited objectives. The slowest took 1.604 seconds on the Intel Mac. The grant wins require a fresh turn after a forced pass. Two rook alternatives work too. Three moves survive the recorded mortar. Every move loses within six. M4 and representative depth remain open.

**Keep the [16-action opening checks](../../tools/dupre_native/quarterly/mirror.json).** A pawn used its bishop grant across multiple decisions. In Classic, four consecutive Black moves shuffled the same rook between a8 and b8. The first exact leader won ties among 17 to 22 moves. Keep this as a judgment failure to investigate. Start the [desktop runtime work](current.md#3d--make-the-search-cheaper) before adding another king family. No gameplay switch or claim about human strength.

## 21 December 2026 • Extra captures and king danger

**Park the capture extensions. Keep the five-ply control offline.** The [exchange trial](native-exchange.md) removed two bad queen continuations, yet all five variations increased the gap to a longer search at both three and four plies on 63 opening positions. Four capture variants chose Rb8 in Gambit as the first of 23–25 exact ties. A perfect tie-breaker could repair 7 of the 13 four-ply misses on the control, with 8 currently correct choices vulnerable to a poor change.

**Keep the danger experiment and the interrupted mortar fix for separate follow-up.** Searching through king danger and imminent impacts found two defenses at four plies that the control needed five to find. Godot verified all 36 first moves for survival through six. At five the control also met all 24 limited objectives, with less total work. All 648 timed trials fit seven seconds on this Mac. The single new Qb8 forecast anticipated a defense already playable at three. M4 stays open.

**Next.** Verify Quarterly Initiative, then prepare an [opt-in desktop test](current.md#first-hands-on-test) after runtime checks. Keep new human observations separate from blind evaluation. No changes to live opponents.

## 21 December 2026 • Arakne and unfinished exchanges

**Offline. Keep the [expanded player](native-coverage.md) as the next control.** Of 27 packed boards, 13 fit the existing engine and Arakne added bones24. Across two batches, 78 five-ply completions and six earlier forced wins all fit within seven seconds. All three supported middlegames finished five every time. Keep the five unsupported middlegames in the denominator. The sample cannot establish a representative speedup or campaign strength.

**Investigate captures before another general ply.** At the end of two Gambit forecasts the queen could be taken immediately. With a fresh search Dupré rejected both captures by 70 and 80 points respectively. He retained both Italian captures under the same test. After every legal first move, a fresh five-ply opposing search put Bg5 above Ng5 in Italian and kept b5 among the tied leaders in Gambit. Preserve those separate findings. A faulty continuation alone does not settle the first move.

**M4 stays open.** Fresh decisions found Bc8 against Qb8 and promoted against f2. Three plies already found both responses. Cannon 34 still lacks a predicted offensive shot. Three M4 boards remain unsupported. Test the effect of bounded tactical continuations on actual first choices, then verify Quarterly Initiative. No live change.

## 21 December 2026 • Native depth and tactical proof

**Adopt five plies with the final win check as the next offline comparison. Keep plain search and the frozen three-ply control.** The [depth experiment](native-depth.md) completed five primary decisions in all 72 clock trials with the check enabled. Median CPU time was 114 ms on Italian and 203 ms on Cannon. These are headless Intel Mac results. Every timed batch used the same 12 development boards.

The extra lookahead changed play. Only a king advance forces victory within five actions in the mirrored two-HP queen positions. A fourth action exposed the delayed blast on the White control. The independently checked Cannon line still requires Ba6, then White can win within six actions after Qxa6 and raising a pawn on b7. Both five-ply arms passed all 12 first-move objectives. Only the arm with a final win check recognized the sixth-action losses. It cost extra work on Cannon, so keep the comparison.

**Broaden coverage next.** The test boards include only one of the eight middlegames. Check Gambit and the unsupported mechanics before investing in more depth. The quality of Ng5 in the Italian, M4, general 10× performance, human strength and device feasibility remain open. No live change.

## 21 December 2026 • Native search and paired desktop timing

**Proceed to a staged depth experiment. Keep the player offline.** The [C++ pilot](native-search.md) agreed with the filtered Godot search on 551 evaluation inputs and 54 complete or interrupted decisions, including every root bound. The player executed the frozen decisions, retained both promotion wins and blocked all 12 invalidated plans. Optimized and sanitized command-line runs agreed.

Across the [first batch](../../tools/dupre_native/timing.json) and [fresh repeat](../../tools/dupre_native/timing_repeat.json) of 96 headless decisions each, the same three-ply search through the CPU ran 442–492× faster on Italian and 497–589× faster on Cannon. These are ratios of medians against the filtered challenger on one Intel Mac. Both arms met every seven-second target. No extra completed depth or playing-strength gain has been demonstrated. The broad 10× target still needs the original baseline, representative coverage and quality gates.

Keep the 840-command ceiling as a diagnostic. It stopped both players at two plies on Italian and Cannon. The third iteration changed both moves and recovered Cannon's unique defense at the tested horizon. Next check four and five primary decisions, with independent continuation checks and explicit coverage of unsupported branches. Leave live gameplay, packaging and the sealed games unchanged.

## 21 December 2026 • Resolve commands on the compact board

**Keep the [C++ resolver](native-settlement.md) offline and proceed to search parity.** On Intel macOS with Godot 4.5.2 and Apple Clang 14, the [optimized and sanitized runs](../../tools/dupre_native/settlement.json) agreed with Godot on 1,678 transitions, 12,619 ordered events and 165 rejections. The original eight-position transcript matched in full. Extra probes covered 28 targeted boards, 116 sampled search states and 245 generated boards with legal actions. The [move generator rerun](../../tools/dupre_native/generator_settlement.json) preserved all 13,193 legal actions.

The extra controls caught an export-order mismatch for overlapping mortar lifetimes. Sort entity IDs when saving while retaining resolution order in memory. Eleven generated captures exposed the one-prompt limit. Extend the pilot to two Necromancers responding to one death. Give the opponent first choice, then recompute available squares for the actor. Keep the last-square and resume controls. Other nested sequences must report unsupported and leave the parent intact. The board grew by eight bytes to 1,240. No native search, speed claim or live change yet. Next freeze evaluation, tactical ordering and prompt policy before comparing native iterations.

## 21 December 2026 • Compact board and legal generation

**Retain the [C++ board and generator](native-generator.md) offline.** Test whether a compact copy preserves every state and the exact ordering of legal moves. On Intel macOS, Apple Clang 14, Godot 4.5.2, the [optimized and sanitized builds](../../tools/dupre_native/generator.json) matched 4,075 ordered actions from 149 frozen states and 9,118 more from 286 synthetic controls. All 435 detailed inputs survived conversion both ways. All 32 invalid inputs and 1,654 invalid or blocked submissions were rejected. Board size was 1,232 bytes excluding the name table and buffers. The generator also compiled for Apple silicon and iPhone ARM64. Those targets remain untested at runtime.

Preserve the current Necromancer reach asymmetry and separate piece order from square order. Next compare the actual consequences of commands, starting with nonlethal hits and terminal captures. The [native cost study](native-reference.md) remains the time reference. Move enumeration alone earns no speed, depth or playing-strength credit. Live gameplay is unchanged.

## 21 December 2026 • Establish the cost of the native pilot

**Adopt the [comparison pack and cost reference](native-reference.md) offline.** The question was whether state copies or transferring the public snapshot could dominate a compact search. On Godot 4.5.2, Intel Mac, the [first batch](../../tools/dupre_native/reference.json) and [repeat](../../tools/dupre_native/repeat.json) matched all 72 filtered three-ply decisions with detailed timers on and off. State copies took 18.53% of Italian time and 13.89% of Cannon time. Ordering took 23.30% and 22.21%. The uninstrumented Italian median shifted from 7.60 to 5.51 seconds. Always rerun both arms together.

The [rules comparison](../../tools/dupre_native/conformance.json) reproduced 92 root actions and 182 successful transitions on eight positions, including the mortar counterfactual, mirrored HP controls and promotion passes. No initial board has a ready ability. The generator test therefore covers 149 distinct states with 4,075 legal actions including 897 ability targets. The [C++ transfer probe](../../tools/dupre_native/transfer.json) preserved 600 timed payloads with median round trips of 1.075 ms on the Italian and 0.613 ms on Cannon. Only Intel macOS ran. A universal library and iPhone arm64 object compiled. No native rules or search have been timed.

Proceed with the compact board and legal generator. Keep one request per position and prove exact parity before measuring a gain. The [5× pilot criterion](../../AI_ROADMAP.md#m5-and-m6--where-to-invest), general 10× and M4 remain open. No live change.

## 20 December 2026 • See a lethal reply at the horizon

**Retain [king danger with an alpha-beta filter](danger.md) offline.** The [main experiment](../../tools/dupre_danger_results.json) gained six timed passes on one mirrored knight trap and three on the known Cannon defense. All 72 timed checks passed, including both actual winning continuations and immediate safety on Wraith. The queen trade remains open. These saves disappeared at the lower matched budgets. The extra move counts as a tactical extension. No new M4 plan or live change.

The [follow-up](../../tools/dupre_danger_window_results.json) skipped a check only when a win for the actual actor could not undo an existing cutoff. The same 24 completed searches went from 22,773 to 20,040 resolutions. All exact scores, moves and forecasts matched. Wraith had six weaker upper bounds. On a selected six-board timing pilot, three-ply completions rose from 17/18 to 18/18 with a median-ratio geometric mean of 1.16×. Keep the unfiltered reference and all survival sets. Prioritize M5 next. Freeze parity and costs before a native feasibility trial.

## 20 December 2026 • Verified wins after promotion planning

**Retain the [combined offline player](combined.md).** The [paired trial](../../tools/dupre_combined_results.json) covered 140 initial decisions and 60 subsequent decisions using the same player. All 40 early returns were independently confirmed. The combined player kept all 24 timed mirrored controls. Median times for Cannon 44 and the original race fell from 4,644 and 147 ms to 37 and 11 ms. Each decision receives fresh search state and a separate charge for every prompt answer and confirmation. Live behavior is unchanged.

Both versions reached three plies in five of six timed opening searches. Swapping the work limits reproduced both Italian disagreements. Additional equal-depth trials agreed on work while timing varied widely. The maximum overrun was 64.288 ms. Keep ordinary cost, general speed, device pacing and M4 open. Next test king danger using the [independent controls](danger-controls.md) frozen before comparing searches. The earlier promotion and immediate-win entries below describe the separate experiments.

## 20 December 2026 • Plan and execute pawn promotions

**Retain the [promotion trial](promotions.md) offline.** The challenger converted six of six timed knight opportunities versus zero. This is one mirrored motif. Both versions kept the other six mirrored controls, the corrected promotion race and both immediate wins. The [scorecard](../../tools/dupre_promotion_results.json) includes 130 primary decisions, 60 fresh continuations and the exhaustive two-action census. No live changes.

The extra decisions raised the work on the two knight boards by 74% and 80%. Cannon 44 spent up to 315 resolutions on later choices despite a winning first move. Next combine the two options in a controlled trial. Preserve one fresh search per decision. Verify the active CPU across multiple turns and investigate throughput separately on ordinary boards. Leave the wider [king-danger comparison](horizon.md) open.

## 20 December 2026 • End the search on an immediate win

**Retain the [opt-in check](../../tools/dupre_win_probe.gd) offline.** After a complete first iteration, independently replay the selected legal action inside both budgets. Require a deterministic terminal victory without pending choices. [Seven positions and 70 decisions](immediate-wins.md) preserved both immediate wins in every trial. Median savings were 6.896 s on Cannon 44 and 0.233 s on the pawn race. The five controls had no false stops. At matched work both versions agreed, including the four replays of differing timed moves or depths.

The [scorecard](../../tools/dupre_win_results.json) includes the eight additional four-ply Quarterly runs. Median thinking time was 6.5% higher with verification enabled. Repeat on a larger controlled sample before integration. The shortcut changes pacing on proven wins. The general 10× target remains open. Keep live play unchanged. Next address the known inability to execute a winning knight promotion.

## 20 December 2026 • Independent move review

**Adopted.** Limit the Android annotation archive to the earlier collection. [New submissions](../../AI_ROADMAP.md#which-evidence-counts) enter the same review queue as laptop notes. Use the game's recorded creation time at the changeover, 20 December at 9:24 pm Chicago time. Keep undated Android notes archived. The historical exams still exclude annotations from scoring.

**Grade the outcome.** The horizon and ordering graders previously required an exact reference move as well as a defense proof. They now report the reference match separately. With the losing Bxe4 deliberately supplied as the reference, the [regression test](../../tools/test_dupre_horizon.py) still credits Ba6 and rejects Bxe4. Rechecking [Cannon 158](../../tools/DUPRE_CANNON_BA6.md) from the packed position found four immediate losses, nine more refutations by Qb8 and one defense surviving all 61 setups. The change preserves the previous results. It allows future equivalent defenses without assuming we already know the best move.

## 20 December 2026 • Android annotations and the Wraith trade

**Scope narrowed above.** [Archive the earlier Android annotations in place](../../AI_ROADMAP.md#which-evidence-counts). Save paths are part of existing replay tests. The inventory removes both generations of notes from these games and marks the exports as archived. The ordinary-turn sampler skips those games so a hidden flag cannot make a position look unflagged. Keep technical replays and independently verified outcomes. No change to sandbox saves or live move selection.

[Wraith 42](../../tools/DUPRE_QUEEN_TRADE.md) had no issue annotation. We introduced a queen-retention requirement in the evaluation protocol. A material-only check could reject a reasonable attack. [M4 v2](../../tools/dupre_m4_protocol.json) supersedes that requirement in the frozen planning input. Verify immediate king safety and report the queen outcome separately. Retain [v1](../../tools/dupre_m4_protocol_v1.json) and the original scorecards for reproduction.

**Revised decision.** Keep king danger as a candidate for a wider offline comparison. [Rescoring the same trials](horizon.md) leaves one gain on Cannon and no demonstrated Wraith regression. This supersedes the recommendation immediately below. Keep the unextended reference for the next timing test. Short recaptures remain parked.

## 20 December 2026 • Extra checks after the third decision

**Original assessment, superseded above.** The [horizon trials](horizon.md) tested whether verifying the next king hit would find a quiet defense and whether a short exchange could change the Wraith trade. Two serial comparisons, each with ten development boards, two 840-transition repeats, three seven-second repeats and one uncapped run per arm. Both used the same public CPU harness, tactical order and timeout rule on game \`88458b9\`, Godot 4.5.2. [King danger scorecard](../../tools/dupre_horizon_results.json) · [Exchange scorecard](../../tools/dupre_exchange_results.json).

The king check changed Cannon from 0/3 to 3/3. Independent replay corroborates the Qb8 refutation and the Ba6 defense. On Wraith the queen survived 3/3 without the extension and 0/3 with it. An independent open window gave both moves −180. Keep the conservative regression test and the dispute about practical compensation separate. The second pair added up to two optional same-square captures. Across ten completed comparisons they changed one forecast and zero first moves, increasing work from 15,381 to 16,094 transitions. Reopen with an independent case where the missing exchange actually changes the decision.

Keep the [previous challenger](../../tools/dupre_pair_probe.gd) as the offline reference and leave live play unchanged. No extra completed depth or M4 credit. Next [test early completion](current.md) separately from ordering and leaf evaluation. Do not tune material against one tied position.

## 20 December 2026 • Ordering and the move played at timeout

**Park the new order.** The [three-arm pilot](ordering.md) reproduced the original sibling transition counts. Trying royal threats earlier got to Ba6 in all three timed trials, but never finished evaluating it. Full Cannon work fell from 19,441 transitions to 8,271. Wraith and the Qb8 response cost more. Neither new ordering delivered a new timed solve.

**Keep the new timeout rule offline.** In all nine timed Wraith searches, the three-ply comparison had finished scoring both the bishop hit and Qxg4 before the rest of the board timed out. Use a strictly better individual score only when both roots are exact at the same new depth. Keep the complete iteration available. Never add a full ply or report a selected minimax score for this substitution. Reject ties, sampled searches, vetoed moves and invalid work.

**Result.** On the [full development panel](../../tools/dupre_pair_results.json), the Wraith queen survived 3/3 versus 0/3 on identical searches. All seven substitutions across three boards agreed with the completed horizon. Both policies passed 9/11 supplement controls. The Cannon setup remains refuted. Depth varied with machine throughput. This supports a better timeout choice on a known test, with no estimate of match strength or speed improvement. [Next work](current.md) tests the horizon separately.

## 20 December 2026 • A public baseline for deeper search

**Offline.** Keep live Dupré. The [challenger report](challenger.md) covers two fixed repeats and three seven-second runs per board on 27 positions. The ladder now uses Dupré's public random samples before root processing. Eighteen hidden-seed checks, two-color play, small exhaustive comparisons and the timeout trap passed. A sampled loss on either edge can no longer veto a previously completed move. No saved games were opened for this experiment.

**Result.** Two plies finished on 24/24 timed middlegames, three on 3/24 and five on 0/24. The median second iteration was ready after 1.586 s. Both opponents passed 9/11 tactical controls. Missing knight promotion is a choice-policy defect. The challenger gave up its Wraith queen in all three runs and missed the Cannon defense every time. No timed M4 plan qualified.

**Corrected after measurement.** The [mortar stress test](challenger.md#timeout-correction-after-the-measurement) exposed a timeout that replaced a delayed defeat with an immediate loss. Preserve a completed two-ply result when the veto contains only a reply already searched. The CPU now survives impact at all three deterministic stops and in a new seven-second run. Black can still win on the following move. The archive retains the original failure.

**Decision.** Prioritize M5 for those two misses. With the clock removed, the third ply saved the queen in 3,989 total transitions and the fourth found Ba6 in 19,441. At the scheduled budget Wraith started Qxg4 every time. Cannon's fourth iteration never got past its first root. Measure ordering by time to a completed, safe choice. Keep stabilization, deterministic win stopping and executable promotions as separate experiments. [Next protocol](current.md).

## 20 December 2026 • Expanded planning exam

### Freeze and live comparison

**Adopted.** [Supplement 1](planning-supplement.md) adds 20 positions, 46 legal reference lines and a separate [live scorecard](../../tools/dupre_supplement_baseline.json). The original M1 exam and gameplay code are unchanged. Ten distinct recorded development games, two constructed Classic openings and four pairs of small controls supply the cases. Two of the recorded games share families with M1. Keep one prospective game set aside and the second slot open.

**Result.** Across eight middlegames, all three seven-second runs per board played the same path and choices as both 48-unit runs. Median work rose to 903 units. Eighteen of the 24 timed searches completed zero roots. All eight chosen moves survived an independent immediate-reply check. These facts establish neither optimal play nor five-ply depth.

Timed play passed **9 of 11** tactical controls. The two additional saves over fixed work were Qxc7 on fork14 and Qxh2 on queen20. Both came from unverified fallbacks, so a policy of always taking the early answer would regress. The two remaining misses are the mirrored knight promotions. Both finished in 45 units and selected a queen. Deeper primary search alone cannot choose an option that is absent from its simulation and execution policy.

**Next.** Measure the public-information ladder before tuning. Distinguish an early playable answer from a plan that anticipates the defense. Keep the new depth pilot separate from execution and forecasting scores. The [active trial](current.md) lists the controls and stopping conditions.

## 20 December 2026 • Decisions inside a turn

### Choice ownership and fairness

**Live.** Dupré can now play the Quarterly grant he planned. He stopped consulting the game's future random draws. His report distinguishes a completed search under an assumed policy, a sampled result and an unfinished comparison. The seven-second clock and 4,096 combined reply and extension attempts are unchanged. There is no new depth or rating claim.

#### What the player controls

The [new suite](../../tests/headless/dupre_choice_characterization.gd) starts from the same primary action for each experiment. It walks every legal option directly through [the rules](../../scripts/core/pure/classic_chess_core.gd), including nested prompts, and checks that the [adapter](../../scripts/ai/dupre_classic_core_backend.gd) and the board simulator settle on the same leaf. It repeats with armies and ranks reversed. No exposed prompt accepts a refusal. Choosing a different primary action can avoid the prompt. A single destination, automatic damage or a forced pass adds no policy assumption.

| Prompt and decision maker | Settled branches per color | Observation |
|---|---:|---|
| Promotion · pawn owner | 4 | After b7–b8 and a forced pass, only a knight can capture the stunned king on a6 immediately. The CPU still chooses a queen. The mirror has the same miss. |
| Quarterly · granting king's side | 4 | A rook on b8 needs knight movement for the same win. Previously, search selected Knight and live play selected Bishop. Both now select Knight and the CPU executes the winning capture in both colors. |
| Raise Dead · Necromancer | 8 | After Rxe4, only f4 shields the king on h4. Both adapters choose it. |
| Split · surviving Slime | 56 | Two distinct placements among eight adjacent squares give 56 ordered paths. Fourteen block the rook's line. Both policies shield the king. |
| Forced release · Slime, then possibly the cargo owner | 17 | Eight release squares include three that promote the opponent's pawn. Five quiet leaves plus twelve promotions. Both policies release off the promotion rank. With e8 the only vacancy, White owns the lone decision after Black releases. |

The [live CPU](../../scripts/ai/chess_cpu_player.gd) routes prompts by the relevant piece. Voluntary Spit Out is a primary action. Forced release consumes the Slime turn when space exists and waits if blocked. The grant mismatch came from asking for ordinary legal actions while a prompt was pending. The core intentionally returns no actions at that point. Dupré now uses the same geometric grant evaluation at that prompt as in pure simulation. The board simulator also keeps its promotion handler through a nested reaction and exits the deferred signal before freeing the board.

**Offline branching trial.** Counts are calls to resolve a legal secondary option, excluding the primary action, invalid refusal probes and subsequent play. The ordered Split tree costs eight first placements plus 56 second placements. Counts are identical in both colors.

| Method | Promotion | Grant | Raise Dead | Split | Release including promotion | Total per color |
|---|---:|---:|---:|---:|---:|---:|
| Current policy | 1 | 1 | 1 | 2 | 1 | 6 |
| Branch promotion, grant and release | 4 | 4 | 1 | 2 | 20 | 31 |
| Exhaustive | 4 | 4 | 8 | 64 | 20 | 100 |

The middle method retains both winning knight options and every cargo outcome. It omits real changes in rook exposure. These are transition counts on constructed boards, with no measurement of downstream search cost. Keep exhaustive branching as the small-board reference. Test selective expansion against paired positive and negative cases, count work and require the CPU to execute its selected choice. Give the actual owner control at each prompt. Choosing a release square for the Slime and a promotion for its opponent requires two different perspectives.

**Saved-game check.** In the [last-defense position](../../tests/fixtures/dupre_replay/minotaur_last_defense_frame48.json) Dupré's one-HP Minotaur still charges through its own knight. The previous `verified` label concealed ten modeled White grants in 66 legal replies. The new `verified_conditional` reports those ten choices. The separate exhaustive test checks 56 other replies and all 40 grants, with zero immediate losses in 96 outcomes. This establishes survival through that reply only.

#### Public chance policy

Each sweep varied one rules stream over seeds 1–6. Each trial started on the same visible position at turn four, with the other streams seeded at 42, fresh history and CPU seed 90210. The book and clock were off. Work was capped at 48 units. The first run exposed dependence on future draws. Adding the evidence labels alone preserved all 18 selections and work counts. It marked every completed Archer and Lunacy scenario as sampled. Even a knight root can depend on a Volley in a tactical extension.

| Control | Saved stream in search | Public sample in search |
|---|---|---|
| White Archer c3 and knight d8 vs Kh8 | Volley on 1, 3, 4, 5, ending search as a win with no reply work. Nd8–f7 on 2 and 6, 40 units. | Volley on all six, score 86.64, 40 units, sampled. The actual rules still give four hits and two misses, each reproducible. |
| Black Ka8 and Re4 vs one-HP Rhetorician h1 with two Socratic turns | Re1 fallback on 1, 3, 4. Rh4 on 2, 6 and Re1 on 5 reported a winning continuation after one unit. | Re1 fallback on all six, 48 units. |
| White Wraith, rook captures bishop on e3 | Rxe3 on all six, 48 units. | Same move, score 200.76, 48 units. Current mark placement consumes no draw. |

[Dupré](../../scripts/ai/dupre_ai_brain.gd) uses `public_sample_v1` on his own snapshot before model, pure or Fool search. It seeds each rules stream by name, side and global turn. Siblings share the starting scenario and advance it locally. The sweeps compare the action and path, score, status, work, candidate reports and final CPU RNG state. They also check that analysis leaves the entire live position unchanged. Two extra seeds exercise the forced board backend and mixed Fool search. This policy applies to gameplay Dupré. Replays retain actual streams. The separate offline search tools require their own fairness check before strength comparisons.

A sampled line can still score a terminal value. It cannot supply a terminal witness, stop root preparation as a win or set the pruning threshold. Candidate evidence covers all observed branches, so it can overstate the dependencies of a particular witness. [Telemetry semantics](../../tools/REPLAY_PERFORMANCE_TELEMETRY.md). A single sample can still badly misprice risk. In this Volley the enemy king and friendly knight each have a 6/8 hit probability. Test all 28 six-square subsets as an offline reference before choosing how many samples or which expected-value approximation to use. Include friendly fire and simultaneous terminal effects.

#### Verification and scope

Godot 4.5.2 headless on Intel Mac, revision `88458b9` plus local changes. Runtime file digests from the [exam harness](../../tools/run_dupre_planning_exam.py) before the trial and after cleanup were `fddc0ccac01a937d8747c181b3f925e60cd5465145f442a178c7b53fea4e2633` and `d38f6b0eb2460100e5c46b8baa8b9eab86b402174da1ff721d5a0dec36f95c68`. All five [fixed-work checks](../../tools/test_dupre_work_budget.py) matched the independent stop on the pure backend. Both backends verified Kf1 at 116. The earlier Wraith 42 difference between backends at 48 persists. A seven-second smoke run before cleanup covered 367, 174, 49 and 113 replies on Cannon 158, Cannon 34, Wraith 42 and Quarterly 100. Host load varied. Treat these as execution checks only.

The choice suite passed 1,022 checks. It exposed 15 leaked nodes in a verbose run. Captured and transformed pieces had lost their disposal owner. The model now detaches them from play and retains them through disposal or position replacement. The [lifecycle suite](../../tests/headless/simulation_lifecycle_characterization.gd) went from three failures to 131 passing checks. Both suites exited without object leaks. The [controlled match test](../../tests/headless/dupre_match_characterization.gd) previously passed with four empty games. It now loads the board through the authority, counts executed actions and requires a terminal result or ten plies. Each pairing with Ryck and LeMay played ten plies. The Quarterly fixture also sets turn four before import.

Across this trial 18 headless scenes passed, including 1,022 choice checks and 112 live authority and 117 presentation checks. Some other scenes still logged resource warnings at exit. The Python review and quiescence tests passed eight checks and skipped three optional comparisons that require saved result directories. The older Phase 0 scene remains broken. Its 31 assertions and 48 script errors matched an isolated archive of `88458b9` after normalizing node IDs. Examples include references to removed model methods. Keep that migration separate from the AI result.

## 20 December 2026 • Fool's King

### Compulsory replies in Fool's King

**Live.** Dupré now plays **d4** in a position where the old search missed a forced win even with unlimited time. White has a Cannon King on h7, a pawn on d3 and an incoming mortar covering e3. Black's last crowned checker on c5 must jump over d4 to e3. The mortar lands as White's next turn begins. The [play-through](../../tests/headless/dupre_fool_characterization.gd) executes both actions through the CPU player and confirms that eliminating the checker wins.

The [old calculation](../../DUPRE_AI_AUDIT.md#4-fools-king-bypasses-the-normal-evidence-contract) let Black keep the position before jumping. This capped the pawn move at 36, tied with five king moves. The [new search](../../scripts/ai/dupre_ai_brain.gd) uses that static value for ordering and fallback. Only actual choices determine the reply score. Dupré tries shorter reply lists first on equal static values, so he proves this win with one reply after preparing six roots. Search still covers two player decisions.

| Control | Old result without limits | New at zero replies | New at one reply | New without limits |
|---|---|---|---|---|
| White checker c3 vs Kh8 | b4, 4 attempts | b4 fallback | b4 fallback | b4 verified, 6 replies |
| Black e7 vs c3 mirror | d6, 3 attempts | d6 fallback | d6 fallback | d6 verified, 4 replies |
| White Cannon vs crowned checker | Kg8, 9 attempts | Kg8 fallback | d4 verified win | d4 verified win, 1 reply |

At zero and one reply the old search chose the same moves as its unlimited runs. It reported status `none` and zero coverage on all nine checks. New coverage matches the settled replies. Examining tied alternatives costs extra work on the first two positions. Keep this visible in future comparisons.

**Deadline and failures.** Root preparation checks the clock. A zero reply cap still allows static ranking and immediate wins. If a compulsory pass returns the move to Dupré, he maximizes his own choices. A partial minimum can only set an upper bound. On the Ka5 control the incumbent survived at five and six replies, even though the new rival's first score looked better. The rival earned selection after ten. A rejected action invalidates the affected candidate. If every root fails, Dupré returns no plan. Board replacement cancels the search.

**Evidence.** The reference enumerates legal routes and resolves actions directly through the core using the unchanged Fool evaluation. It checks exact scores and full optimal sets with pruning disabled, then checks decisions and bounds with pruning enabled. Twelve small positions include forced passes, same-endpoint jumps, crowns, a surviving king, the mixed third capture, mirror play, elimination and immobility. The three standard starting formations matched the reference with the seven-second clock, both with pruning on and off. In the final headless pass, the default search covered 140 replies as White Fool against Classic, 140 as White Classic against Fool and 49 in the mirror. They took about 0.39, 0.39 and 0.21 seconds. These are opening checks, with no claim about campaign strength, rendered pacing or general speed.

[Run commands](current.md#quick-checks-from-the-project-root) · Godot 4.5.2 headless, Intel Mac, CPU seed 90210, revision `88458b9` plus local changes. Runtime file digests before and after were `3382a6a426600950d0eff63538ef5b22e1bd705f56b845063eb11dd4219c71fe` and `fddc0ccac01a937d8747c181b3f925e60cd5465145f442a178c7b53fea4e2633`. The new suite passed 886 checks twice. The six existing suites passed 817 checks. Five fixed-work comparisons and the Wraith deadline and rejection checks passed. Godot logged macOS certificate and shutdown resource warnings. The reference boards avoid secondary choices. [Next trial](current.md) checks those assumptions separately.

## 20 December 2026 • Search limits

### Work budget

**Live.** Reserve a unit when a reply or tactical extension starts. Previously the outer loop checked replies alone, and a reply in progress was missing from the extension check. Both simulation paths now use the same counter. Required choices finish within the admitted action. A failed attempt still costs a unit. Only a settled score or sufficient proof covers a reply. Root preparation, choice resolution and automatic effects stay outside this counter. Their runtime still matters.

Two fixed runs per original 48-unit case on the default pure core, book off, no clock. The sums show replies evaluated plus tactical extensions. Each of these fixtures resolved successfully up to the stop. Coverage excludes interrupted evaluations.

| Replay | Previous work | Current work | Covered replies before → after | Selected move before → after | One seven-second check after, units |
|---|---|---|---|---|---|
| Cannon 158 | 27 + 29 | 20 + 28 | 21 → 19 | Bxe4 → Bxe4 | Bxe4 verified, 876 |
| Cannon 34 | 15 + 39 | 9 + 39 | 9 → 9 | Ke7 → Ke7 | Ke7 fallback, 1,040 |
| Wraith 42 | 22 + 38 | 11 + 37 | 10 → 10 | Bishop b4 hits e1 → Qxg4 | Qxg4 fallback, 933 |
| Quarterly 100 | 48 + 0 | 48 + 0 | 48 → 48 | Kf1 → Kf1 | Kf1 verified, 116 |

All four 48-unit choices are unverified. On Wraith, the old search continued starting replies after the extension allowance ran out. Equal coverage hid a different fallback. At **equal actual work**, every selected move and candidate record matched the independent resolution stop. Quarterly left one root unfinished at 115 units. At 116 it settled reply 113 after three extensions, with three exact candidates, two refutations and verified Kf1. A limit of 117 used the same 116.

[Replay check](../../tools/test_dupre_work_budget.py) · [General suite](../../tests/headless/dupre_characterization.gd) · [Clock, work and failure injection](../../tools/dupre_rescue_boundary.gd) · [Run commands](current.md#quick-checks-from-the-project-root)

The replay check removes both production caps and stops on actual core resolutions including root preparation. It compares full candidate records, actions and per-reply completion. The general suite also counts simulation constructions on the model backend, tests zero and unlimited work, and checks a final reply with zero, one or two captures. Archer retains a witnessed win on unit one. Raise Dead can settle on the last unit. The Fool branch shares reply admission only and still needs its own evidence tests.

Godot 4.5.2 headless on Intel Mac, `88458b9` plus local changes. [Frozen inputs](../../tools/dupre_planning_exam.json) with restored history and RNG. Runtime file digests from the [exam harness](../../tools/run_dupre_planning_exam.py) before and after this change alone were `d7a06bf4a5c53d8e2fbfb04548509135a61a8c025657039eecf39d86e1acc7c9` and `7c15d4ef1d95f1c288d8b4c2579ff8e2c38d7185733b0f0a35f21186f524df3e`. The clock runs are smoke checks. None hit 4,096. The two difficult timeouts and the longer Cannon 158 trap remain open.

### Five-point cutoff

**Live.** The final selector lets style break ties within five points. A minimizing root may now be pruned only when its upper bound is **strictly below** that band. Equality still counts as a sufficient proof inside the separate optional quiescence optimization.

The [scripted comparison](../../tests/headless/dupre_characterization.gd) uses an incumbent worth 10 and a higher-policy alternative with two replies. The previous cutoff failed both equality checks with pruning on. After the change all eight checks passed, including the unpruned controls.

| Reply scores | Correct outcome with pruning |
|---|---|
| 4.99 then 12 | Stop after one reply and keep the incumbent |
| 5 then 12 | Finish both and choose the preferred alternative |
| 5.01 then 12 | Finish both and choose the preferred alternative |
| 5 then 4 | Finish both and keep the incumbent |

**Combined check.** Runtime digest `3382a6a426600950d0eff63538ef5b22e1bd705f56b845063eb11dd4219c71fe`. The five fixed comparisons still matched the resolution reference. A second serial seven-second pass kept all four decisions and verification statuses in the table. Work varied to 876, 623, 801 and 116 units in table order. These are correctness checks only.

**Backend difference.** Forcing the model path with `--backend=model` preserved the work totals and coverage on these boards. The Cannon positions had different forcing classifications. On Wraith 42 at 48 units the model played the bishop hit on e1. The default core used [collateral rescue](../../tools/DUPRE_COLLATERAL_RESCUE.md) to save the queen with Qxg4. With `--collateral-rescue=off` the core reproduced the model's entire candidate list and selection. Keep backend and rescue settings fixed in comparisons. The two paths share the limit and can still differ in playing strength.

**Validation.** Six headless suites passed 817 checks in total. General 397, Archer 65, Classic core 129, quiescence 50, major exchange 78 and Fool 98. The six Wraith stop and failure injections passed. Four replay-review tests passed and three optional checks lacked external result directories. Godot logged certificate and shutdown resource warnings. No rendered or device performance claim.

## 20 December 2026 • First gameplay corrections

### Retained turns in live play

**Adopted for conventional Dupré.** Both simulation paths follow the player who actually gets the next decision after a shot or forced pass. Dupré maximizes his own choices and minimizes the opponent's. Only opposing decisions can trigger the minimizing cutoff, quiescence ceiling and defensive exchange heuristics. A single losing option cannot refute our setup. All options must settle and lose. A terminal win requires a concrete winner and action path. We count it separately from exhaustive coverage.

[Original failure](#archer-baseline--confirmed-in-live-search) · [Test commands](current.md#quick-checks-from-the-project-root) · [Search](../../scripts/ai/dupre_ai_brain.gd)

| Synthetic Archer shot | Original decision | New decision and follow-up | Continuations before → after | Seven-second run | Uncapped run |
|---|---|---|---|---|---|
| White | Rb8 | Re2, then Rxe4 | 126 → 2 | 0.31 s | 0.23 s |
| Black | Rb1 | Re7, then Rxe5 | 124 → 2 | 0.52 s | 0.31 s |

**Two separate changes produced this result.** First, correcting the actor found both winning roots in all four runs. That version still checked 101 or 99 continuations, because it kept comparing unrelated moves. Second, stopping after the winning round reduced that to two, plus eight root resolutions. Both wins remained available in every run. Six other roots stayed incomplete. A tighter cutoff after one winning continuation retained the win. A cutoff just before it gave an unverified fallback. A board replacement during the final allowed reply canceled the decision.

The [Archer scene](../../tests/headless/dupre_archer_core_characterization.gd) played the setup, resolved the shot, searched the new position and executed the winning rook capture as both colors through both backends. In a separate position only moving the suppressing pawn consumed the opposing turn. The [general suite](../../tests/headless/dupre_characterization.gd) also checks optional losses, interruption, invalid bounds and the case where every continuation loses.

**Scope.** Headless Godot 4.5.2 on Intel Mac, revision `88458b9` plus local changes, seed 90210 for the table. One run per color and setting. Host load varied and other tests overlapped some runs. The times cover the first decision only. This case establishes a tactical correction and a work reduction. The general 10× and planning goals remain open. Winning continuations are conditional on the current response policies and simulated random stream. Fool's King still has its own search.

### Archer Draw policy in live play

**Adopted.** The one-HP target previously earned 10,000 policy points for beginning Draw. A new regression failed before the change on immediate damage and on the model's tactical extension classification. Shared Draw detection now informs scoring, cooperative preparation, book and shortlist checks, projections, reply ordering and model extensions. Ryck and LeMay are unchanged.

On the [two-king control](../../tools/run_dupre_audit.py) White Archer e4 versus Black Classic e6, the score became 22.8 in both simulation modes. With zero thinking time Dupré still aimed at e6 as an unverified ability. At seven seconds both chose Kd3, the same final choice as before. Add a white rook on a6 and the zero-time policy chooses its immediate winning capture. This corrects the distinction between pressure and damage. No general strength gain is inferred from the score change.

### Verification and next decision

- The general, Archer and pure-core comparison scenes passed 315, 65 and 129 checks respectively. Godot continued to log macOS certificate and resource cleanup warnings. Four recording-review unit tests passed and three requiring optional external recordings skipped.
- The expanded [next-actor test](../../tools/test_dupre_next_actor.py) covered ten nonterminal positions across both colors, 140 legal roots and 1,826 continuations, plus two immediate-win controls. The shot and stunned-king cases found both winning setups per color. Absent and canceled shots passed control to the opponent. The [planning grader](../../tools/run_dupre_planning_exam.py) independently matched all twelve recorded wins across those runs and rejected changes to the winner, path or piece ID.
- Two runs on each of the six frozen M1 positions with the original nominal 48-unit setting preserved the chosen actions, previously recorded candidate fields and work counts. This includes the historical work overruns and the missed Cannon defense. No blind games were opened.

Keep both corrections. Next isolate the work-limit defect before interpreting further fixed-budget comparisons. No change to the seven-second setting.

## 20 December 2026 • Search direction adopted

Develop an actor-aware iterative engine using the existing ladder as the executable reference. Plan for shared native rules and search, gated by parity and end-to-end feasibility. Preserve the current brain for regression and rollback. One configurable strong opponent supplies the campaign. Separate elapsed time, usable depth, plan quality, match strength and style. The [roadmap](../../AI_ROADMAP.md) owns the targets.

**Why this supersedes the earlier queue.** We can miss a win even when every shortlisted move finishes. A plausible defense can be absent from the shortlist entirely. On other boards the expensive tactical extensions leave little time to compare roots. Resolve the first problem before using the engine as a benchmark, then address admission and horizon together. Reviewed sacrifices remain valuable for M6. They need no longer block correctness work.

### Archer baseline • Confirmed in live search

The [current live test](current.md#quick-checks-from-the-project-root) now requires the corrected result. Historical baseline on a synthetic position, headless Godot 4.5.2 on Intel Mac, game `88458b9`, seed 90210, no book or prior moves. One run per color and cap setting. The normal brain completed all eight shortlisted roots out of 17 legal actions every time. No tactical extensions or prunes.

| Side | Winning setups from the oracle | Live choice in both runs | Covered per run | Seven-second limit | Both limits off |
|---|---|---|---|---|---|
| White | Rb4 or Re2 | Rb8 | 126/126 | 1.57 s | 1.58 s |
| Black | Rb5 or Re7 | Rb1 | 124/124 | 1.83 s | 1.59 s |

Both winning roots were included. Live search assigned 45.13 and 45.23 respectively in each run and marked its other choice verified. A completed wrong comparison explains these four misses. The corrective trial must replay a winning follow-up for each color. No gameplay change in this baseline.

### Replay grading • Adopted in tools

[The probe](../../tools/dupre_replay_probe.gd) records the settled next actor. It compares terminal winners to the original opponent. A single winning enemy reply refutes a setup. When the mover retains the decision, every option must settle and lose for a forced loss. The reported floor is still a set of raw minima. Check unresolved counts before drawing conclusions.

[Reproduction](current.md#quick-checks-from-the-project-root) on Godot 4.5.2, game `88458b9` gave these results.

- Eight nonterminal boards covered 106 roots and 1,488 continuations, plus two immediate-win controls. The two-ply oracle agreed on all winning roots for shot, cancellation and pass in both colors.
- The eight mixed-king audit positions regraded identically across 11 selected roots and 471 continuations after excluding the new actor field.
- Four recording-review unit tests passed and three optional external-data checks skipped. The ladder passed four oracle cases, four boundary cases and terminal ordering.
- Dupré characterization passed 307 checks. Godot logged the existing macOS certificate error and cleanup warnings including ten resources in use at exit.

Use the corrected grader. Keep the [frozen audit](../../tools/dupre_audit_results.json) unchanged. The gameplay correction is recorded above. Future checks must include interrupted continuations and choice-policy limitations.

### What the audit changed

| Finding | Decision |
|---|---|
| [Cost of breadth](../../DUPRE_AI_AUDIT.md#what-i-measured-on-this-build) · zero root prunes in nine timed trials. Wraith 42 spent about 85% of one trial's resolutions on extensions. The uncapped first root finished at 30.24 of 31.00 seconds, including 10.78 seconds of waits over the whole run. | Establish a shallow answer and useful bounds early. Test tactical stabilization separately. Waiting alone cannot explain the cost. |
| [Policy-first traversal](../../tools/dupre_audit_order.gd) · identical final choices on three ordinary minimizing comparisons. One uncapped pair each gave 1.60×, 1.23× and 4.80×, geometric mean 2.12×. Wraith finished in 6.11–6.12 seconds in three additional timed runs. Cannon 34 changed choice at the deadline. | **Offline.** Carry early refutation into the ladder. Reject a direct schedule swap. No general speed or strength claim. Preserve equality at the five-point edge. |
| [Cannon 158](../../tools/DUPRE_CANNON_BA6.md) · the live six of fourteen omit Ba6. Even a full three-ply comparison misses the threat. After Ba6 Qb8, Bc8 buys resistance in a losing position. | Keep admission, delayed danger and longest resistance as separate tests. Faster completion still chose Bxe4. |
| [Eight extra mixed positions](../../DUPRE_AI_AUDIT.md#eight-other-mixed-king-positions) · live used five fallbacks. The synchronous ladder reached depth three or deeper on seven boards and four on one. | **Offline.** Useful feasibility evidence. One trial per arm, Black only, different scheduling and leaf costs. Require a wider paired test. |
| [Work units, Archer Draw and Fool](../../DUPRE_AI_AUDIT.md#correctness-findings-to-address-first) · cap overrun, false immediate-win bonus and incomplete coverage evidence. | Live corrections recorded under [work budget](#work-budget), [Draw](#archer-draw-policy-in-live-play) and [Fool's King](#compulsory-replies-in-fools-king). |

## Earlier decisions still in force

| Status and evidence | Result and condition for revisiting |
|---|---|
| **Live** · [Book and exchange guard](../../tools/DUPRE_SAVED_MATCH_REVIEW.md), [collateral rescue](../../tools/DUPRE_COLLATERAL_RESCUE.md), [attack masks](../../tools/DUPRE_ATTACK_QUERY.md), [paired rescue](../../tools/DUPRE_WRAITH_LEAF_TAIL.md) | Keep shared defaults, including narrowly scoped clock-only evidence. Preserve the pure core and fast opening turns. Scan and ordinary-order modes are references. Real phone timing remains open. |
| **Offline** · [M1](../../tools/DUPRE_PLANNING_EXAM.md), [M3](../../tools/DUPRE_DEPTH_LADDER.md), [M4](../../tools/DUPRE_FORESIGHT_EXAM.md), [terminal distance](../../tools/DUPRE_TERMINAL_DISTANCE.md) | Preserve the corrected Classic race alongside the original immediate win. Keep distance scoring for the challenger. The original planning gate remains unmet. Previously opened holdouts from [earlier comparisons](../../tools/DUPRE_DECISION_QUALITY.md) cannot be used again for blind testing. |
| **Offline** · [Sibling refutations](../../tools/DUPRE_SIBLING_ORDER.md), [costs](../../tools/DUPRE_TRANSITION_COST.md) | 49% fewer Cannon transitions and 13.6% more on Wraith. Copies took 17–19% and many ranked actions never ran. Compare staged scoring across more boards. A copy-only rewrite has limited upside. |
| **Parked** · [Previous line](../../tools/DUPRE_PV_ORDER.md), [ideal first root](../../tools/DUPRE_ROOT_ORDER_CEILING.md) | The original order already found much of the prior line. Perfect first-root hints saved 9% on Cannon and 1% on Wraith. Reopen a dedicated predictor only if broader or deeper measurements show headroom. |
| **Parked** · [Score cache](../../tools/DUPRE_REPEAT_CENSUS.md) | Potentially avoidable descendant transitions were 0, 4 and 289 on Cannon, Wraith and the Qb8 follow-up. Recount at deeper horizons. For reuse require actor, perspective, compatible horizon and bounds, history, effects, IDs, HP, cooldowns, grants, pending choices, RNG and choice model. A repetition key alone is insufficient. Revalidate ordering hints. |
| **Offline** · [Selective terminal leaf](../../tools/DUPRE_TERMINAL_LEAF.md) | Ba6 in 3/3 timed trials using 2,310 transitions versus 9,948 at full depth four. Retain the motif. Verify quiet counters and false positives on independent positions before broadening. |
| **Parked** · [Queen trade](../../tools/DUPRE_QUEEN_TRADE.md), [compensation](../../tools/DUPRE_COMPENSATION_ONLINE.md) | Wraith's queen sacrifice has plausible HP compensation. An uncapped tie changed, no change in ten timed pairs. Keep historical queen retention as a comparison. Require independent reviewed sacrifices before changing weights. |
| **Parked** · [Compact leaf actions and same-root bounds](../../tools/DUPRE_FIVE_SECOND_VERIFICATION.md) | Reopen only if the new search profile identifies the same cost. Timed gains and frame tails were inconsistent. |
| **Retired** · [Focused follow-up](../../tools/DUPRE_MAJOR_PRESSURE.md), [pressure handoff](../../tools/DUPRE_PRESSURE_HANDOFF.md) | A deadline shift could hang a rook. Keep the trap. |
| **Diagnostics only** · [Quiet checks](../../tools/DUPRE_QUIET_CHECKS.md), [proof reserve](../../tools/DUPRE_PROOF_RESERVE.md), [alarm recovery](../../tools/DUPRE_ALARM_FREQUENCY.md) | Preserve isolated saves and negative controls. No general recovery rule earned rollout. Expanded analytics remain optional until a concrete question needs them. |

## Adding an entry

Record the date, question, predicted change, reference and changed variable, fixture and build, test command or scorecard, actual result with sample size, limitations, disposition and next decision. Put the latest result first. A negative result closes the trial. Name the evidence that could reopen it. Keep superseded numbers and explain any correction beside them.
