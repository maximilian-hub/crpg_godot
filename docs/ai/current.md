# Current work • Challenge the live opponent

[Roadmap](../../AI_ROADMAP.md) · [Results](decisions.md) · [Live behavior](../../AI_OPPONENTS_CURRENT_IMPLEMENTATION.txt) · 22 December 2026

**Active question** · When five plies finish early, can Dupré use the remaining time to find a better plan or defense?

**Continue with [3d.3f.1](#deeper-search).** The [seven-king preview](desktop-preview.md) is installed and verified. Keep it available at five plies while testing deeper limits in a separate build. No new recordings are needed. The [opening experiments](minor-mobility.md) remain offline.

**[Evidence policy](../../AI_ROADMAP.md#which-evidence-counts)** · New Android and laptop annotations are leads for independent review. The earlier Android collection stays archived. Use packed fixtures for development. Keep prospective games sealed. Wraith 42 measures immediate king safety only. The practical value of the trade remains open.

## 1 · Regression tests to keep

The [Archer play-through](../../tests/headless/dupre_archer_core_characterization.gd) and [two-color controls](../../tools/test_dupre_next_actor.py) protect the [retained-turn fix](decisions.md#retained-turns-in-live-play). Preserve the winning sets, played follow-up, canceled shot, no Draw, forced pass, mixed suppression, immediate terminals and normal opposing replies. Never treat a losing option as compulsory when the player can choose a different one. A partial maximum is a lower bound. A partial minimum is an upper bound.

Keep the [original audit](../../tools/dupre_audit_results.json) intact. Its Archer helper flags document the original grading defect. When comparing builds use the same corrected grader on both.

Run the [work checks](../../tools/test_dupre_work_budget.py) when changing the scheduler or evaluation. Match actual work, preserve the last settled result, and keep failed or interrupted attempts separate from covered replies. Use a separate count of resolutions when possible. Preserve both choices at exactly five points until all required replies settle. Pin the backend and rescue settings. [Wraith 42](decisions.md#five-point-cutoff) shows how equal work and coverage can still yield different fallbacks.

Keep [Fool's King](../../tests/headless/dupre_fool_characterization.gd) separate in strength reports. Preserve the d4 mortar win, forced passes, complete jump paths and the distinction between mixed and mirror objectives. A forced reply can improve the mover's position. Require agreement with the exhaustive small-board references and recheck the live win after changing search or the rules.

Run the [choice controls](../../tests/headless/dupre_choice_characterization.gd) after changing settlement, randomness or a choice policy. Keep the two-color Quarterly play-through, the Minotaur defense, nested release, forced singleton and hidden-seed sweeps. Require the same planning information for both engines in strength comparisons. A tool that reads replay RNG belongs in the rules lab until it also passes the public-information controls.

## 2 · Correctness controls

Take each row as a separate experiment. Reproduce first, change one behavior, compare to the reference, record a disposition. A confirmed rules or safety regression takes priority.

| Order | Scope | Exit test |
|---|---|---|
| 2a · Done | [Draw scoring](../../scripts/ai/dupre_move_policy.gd) | Targeting e6 from e4 fell from 10,000 to 22.8 policy points in the two-king control. A real immediate kill still gets 10,000. |
| 2b · Done | [Work and boundaries](decisions.md#work-budget) | Four 48-unit checks match the independent stop. Quarterly verifies Kf1 at 116. Pruning and exhaustive evaluation agree just inside, on and outside the five-point boundary. |
| 2c · Done | [Fool's King](decisions.md#compulsory-replies-in-fools-king) | The mortar setup wins on one reply unit. Verified against 12 small positions and three opening formations. Clock, invalid simulation, work and board replacement tested separately. |
| 2d · Done | [Choices and fairness](decisions.md#choice-ownership-and-fairness) | Both colors and five choice kinds enumerated. The live grant now wins, hidden-seed sweeps agree, and sampled terminals cannot certify a win. Single-scenario estimates and policy choices remain approximations. |

## 3 · Challenge the incumbent

### 3a · Complete

Keep the [original six](../../tools/dupre_planning_exam.json), corrected race, historical audit and [supplement](../../tools/dupre_supplement_v1.json) separate. Preserve the [version lock](../../tools/dupre_supplement_v1.lock.json). There are ten recorded development groups, two constructed Classic openings and eight small controls. Only the eight named middlegames count toward pilot depth. One later export is set aside pending M7 eligibility checks. Keep it sealed and reserve another future game. The current sample cannot establish the general 90% target or support compensation tuning.

### 3b · Public baseline and challenges

Use the [27-position run](challenger.md) and [archived decisions](../../tools/dupre_challenger_results.json) as the offline reference. Both engines kept the two timed tactical saves. The challenger uses the production public snapshot and executes through the CPU. Preserve the seed, actor, path, score, prompt and [timeout](../../tools/DUPRE_PRESSURE_HANDOFF.md) tests. No timed M4 credit. A knight underpromotion cannot be planned or executed under the current promotion policy.

Keep the [mortar intervention](challenger.md#timeout-correction-after-the-measurement) as a regression. The archive preserves the original failed fallback. Use the corrected handoff on both arms in new trials. After the shot and Kb2, determine whether White could have avoided the loss by replacing f4 a turn earlier. Check a proposed alternative against Black's best resistance before crediting it.

### 3c.1 · Complete

The [ordering pilot](../../tools/dupre_ordering_results.json) reproduced the sibling control. Prioritizing threats to the king reduced Cannon 158 to 8,271 transitions but made the other two positions more expensive. Park it. The [same-search experiment](../../tools/dupre_pair_results.json) changed 7/81 timed selections. Each agreed with the subsequent complete three-ply search. Record a partial comparison separately, retain the last complete depth and require both individual values at the same horizon. A cutoff bound cannot replace an exact value. Keep the 705/706-transition Wraith test.

### 3c.2 · Complete

The [king-danger comparison](../../tools/dupre_horizon_results.json) went from 0/3 to 3/3 on Ba6 and from 3/3 to 0/3 on Qxg4. The [recapture comparison](../../tools/dupre_exchange_results.json) changed none of the ten decisions at the completed horizon. Keep the exact Wraith comparison and the Bxe4 Qb8 refutation. Before adopting king danger, freeze a wider panel of independently verified threats, defensible sacrifices and ordinary turns. Check tactical gains, lost depth and cost at equal budgets. Retain the poisoned recapture, discovered defender, retained turn, interruption and small-board exhaustive tests. An extension never adds a completed primary ply.

### 3c.3 · Complete

The [first-iteration trial](immediate-wins.md) kept both immediate wins, reduced the two median waits to 106 and 11 ms and passed [310 native checks](../../tools/test_dupre_win_probe.gd). Keep the verification inside both budgets. Report one completed ply. Investigate ordinary-turn costs further before integrating this option.

### 3c.4 · Complete

The [promotion trial](promotions.md) solved the knight win on both colors and executed the follow-up. The promotion code is confined to the offline challenger. The live [search backend](../../scripts/ai/dupre_classic_core_backend.gd) and [CPU](../../scripts/ai/chess_cpu_player.gd) still default to queen. Keep the exhaustive comparisons, bound and interruption tests, stale plan checks and all alternative wins.

### 3c.5 · Complete

The [combined trial](combined.md) preserved all eight mirrored controls, both immediate wins, c7 and survival through Quarterly’s impact. Cannon 44 fell from 4.64 seconds to 37 ms. The median wait across 18 winning follow-ups fell from 196 to 10 ms. Keep one CPU across retained turns and start a fresh search on every decision. Charge each policy answer, promotion option and verification separately. Preserve the consecutive promotion, cancellation, replacement, choice and deadline tests. Equal-depth work matched. Ordinary timing varied too much to settle overhead.

### 3c.6 · Complete

The [24-board comparison](danger.md) improved timed checks from 63/72 to 72/72. The new gain was avoiding the knight trap in both colors. The candidate also recovered the earlier Cannon defense. At the shorter matched budgets all three saves vanished. Preserve the [frozen sets](danger-controls.md), explicit refutations, actual retained turns, two-HP controls and partial comparisons. Keep Wraith’s trade unscored. The follow-up reduced total work by 12% across complete searches with the same choices, forecasts and exact scores. Keep the [unfiltered reference](../../tools/dupre_danger_results.json) and [window results](../../tools/dupre_danger_window_results.json) separate.

### 3d · Make the search cheaper

**3d.1 · Complete.** Two batches of 36 decisions reproduced the same three-ply search. The [rules pack and cost study](native-reference.md) cover an ordinary opening, Cannon with a delayed impact and Raise Dead, the mirrored knight traps at both HP values and two retained promotion wins. The [transfer test](../../tools/dupre_native/transfer.json) supports one native call per position. The current pure core remains authoritative. Keep the GDScript challenger, its unfiltered version and the combined player for comparisons.

**3d.2 · Prototype only the [verified slice](../../tools/dupre_native/scope.json).** Follow the [native pilot decision](../../AI_ROADMAP.md#m5-and-m6--where-to-invest). Separate each milestone so a bad transition can be isolated before it distorts the search.

1. **3d.2a · Compact board and legal actions, complete.** Keep the [generator comparison](native-generator.md) and both public and detailed import paths. Preserve the 92 root actions, 4,075 ordered actions across 149 frozen states, 286 additional positions, rejection tests and separate piece and square orders. Always reject unsupported mechanics. Keep the search loop independent of Godot.
2. **3d.2b · Resolve commands, complete.** Preserve the [verified transitions](native-settlement.md), quiet and eventful paths, exact identities, choice ownership, promotion passes, HP controls and delayed effects. The pilot now handles both Necromancers reacting to one death, including loss of the last available square. Other interrupted and nested sequences remain outside scope. An unsupported result must abort the affected comparison. Never score it, silently skip the move or count the depth.
3. **3d.2c · Reproduce the search, complete.** Preserve the [native search checks](native-search.md#evidence-before-timing). Both builds matched Godot on 551 evaluation inputs and all 770 starting-move rows across 54 searches. The CPU executed the six frozen decisions and both knight-promotion wins. Keep cancellation, stale revisions, legal revalidation, expired clocks, interrupted choices, confirmation charges and unsupported-branch checks. One public input per decision. Keep observations, labels and expected answers out of the player.
4. **3d.2d · Matched timing, complete.** The [first run](../../tools/dupre_native/timing.json) and [repeat](../../tools/dupre_native/timing_repeat.json) cleared the desktop pilot threshold at equal work. Each contained 48 adjacent pairs. Both players solved all 18 timed decisions in each run. Keep the original filters, three-ply cap, binary provenance, source hashes and reference results available for comparison. The 840-command diagnostic truncated both major positions at two plies.

**3d.3 · Staged review and opt-in desktop trials.** Keep the live opponent and campaign unchanged. The prototype covers a restricted set of deterministic interactions.

1. **3d.3a · Four and five primary decisions, complete.** Preserve the [two batches and proofs](native-depth.md). With the final win check, the engine met 9/12 first-move objectives at three plies and 12/12 at four and five. Keep both search policies. A targeted sixth action gives no extra ply of depth credit. Protect the mirrored five-action king wins, impact escapes, retained promotions, one- and two-HP traps, and Cannon's unique defense through four followed by a forced loss by six. Keep the 840-command limit for diagnosis. Run the stronger arm on the clock without that low cap.
2. **3d.3b · Coverage and judgment.** [Evidence and reproduction](native-coverage.md)
   - **3d.3b.1 · Coverage, complete for this batch.** The [inventory](../../tools/dupre_native/coverage/checks.json) covers 27 packed positions. Preserve all 14 supported decisions, 12 authored boards, 1,712 actual Arakne replies, rejected descendants and both clock batches. Keep supported inputs, full depth and objective passes separate. Keep the 13 original rejections in this historical comparison. The [eight middlegames](planning-supplement.md) still have five misses. Preserve the original player for unsupported inputs. No shipping switch.
   - **3d.3b.2 · Unfinished exchanges, complete.** Preserve the [four fresh decisions](../../tools/dupre_native/coverage/frontier.json), [old recapture control](../../tools/dupre_exchange_results.json) and [six-policy comparison](native-exchange.md). Extra captures avoided the queen losses but hurt opening choices. Reuse the two verified six-action defenses and the cases where a change of tie-break could help or hurt. No search policy change. Preserve the [interrupted impact tests](../../tools/dupre_native/exchange/impact.patch) separately from extra search.
   - **3d.3b.3 · Quarterly Initiative, complete for this batch.** Keep the [three new packed cases](native-quarterly.md), 34 authored controls and 26 earlier searches. Verify the actual choice, retained win and impact survival in both batches. Preserve duplicate moves in search and require identical commands for the final lookup. Keep grant options explicit in proofs. Search still assumes a policy answer. Ten packed boards were unsupported in that build. The Slime trial below covers two more. Keep Wraith and Lunacy sampling separate.
3. **3d.3c · Runtime feasibility and first games.** Preserve the [hands-on preview](#first-hands-on-test) and test one change at a time. No automatic promotion to live Dupré.
   - **3d.3c.1 · Private worker, complete for one board.** Preserve the [paired results](native-worker.md), two mirror openings, 30 lifecycle cases run twice and both sanitizer runs. One private native search owns copied public data. Budget setup, queue and handoff together. Cancel on changes to controller, board or session. Revalidate the full route, execution and prompt on the main thread. Distinguish the last completed result, emergency move and cancellation. Protect the 180 ms prefix, unsupported descendant, abandoned plan and both in-progress choices. The emergency move is legal and can be strategically poor.
   - **3d.3c.2a · Scene rehearsal, headless checks complete.** Keep the [development host](../../tools/dupre_native/desktop/host.gd) isolated. Preserve Think, Execute, Step, both colors, undo, redo, reset, a simulated human e4 and automatic ...Nc6, knight underpromotion, Slime fallback, compact attribution and two annotated frames. An abandoned AI thought must never get credit for a human move. The temporary Intel Mac worker now links cJSON privately. The frozen control still needs the dynamic library.
   - **3d.3c.2b · Rendered integration, complete on the development Mac.** Keep the [rendered exercises and reset checks](desktop-preview.md#desktop-checks--21-december-2026), including controller handover during promotion and grant, stock export, absent library and active exit. Monitor long frames and the 148 ms Off outlier over longer games. Cross-device distribution and thermal testing remain open.
   - **3d.3c.2c · Hands-on preview, available.** Preserve the separate launch, Classic defaults, both controls, identification of regular and emergency moves and the original sandbox. Collect natural development games. Prioritize legal, stability, recording or timing defects over tuning.
   - **3d.3c.2d · First playtest repair, complete.** Keep the [promotion repair](first-preview-review.md#what-changed-in-the-preview) and the original emergency controls. Verify all four promotions, both callers, recomputed targets, interrupted searches and the 14 recovered positions. Retain the 313 original searches as regression comparisons. Recheck rendered pacing when changing the preview again.
   - **3d.3c.3a · Direct development, parked.** The [quiet move trial](first-preview-review.md#one-controlled-opening-test) changed five choices on 49 human opening positions. It left the 63 child controls and the four Classic rook shuffles unchanged. Keep the original search order. Preserve the first game's knight offer, the Cannon opening exception, the blocked bishop and the [at-risk ties](native-exchange.md#why-the-rook-wandered).
   - **3d.3c.3b · Immediate mobility, parked.** [Preferring more bishop and knight destinations](minor-mobility.md#trial-1--prefer-the-most-mobility-now) changed 13 of 28 new decisions at five plies. Four improved and one worsened against fresh defense. At four plies agreement with a deeper leader fell from 17 to 12. Preserve the four-knight gain, Quarterly loss and the separate comparison on 49 human openings.
   - **3d.3c.3c · Mobility at the horizon, parked.** [Evaluating both armies](minor-mobility.md#trial-2--evaluate-the-position-at-the-end-of-each-line) cost 1.93× as many simulated commands. On 16 additional positions one improved and two worsened against fresh defense. Both experiments stopped the Classic rook shuffle. Neither qualified for timed or M4 testing. Keep the [regression checks](../../tools/test_dupre_mobility.py) and the b4 pawn loss.
   - **When reopening this question** compare a small number of confirmed ties one ply deeper. An upper bound cannot displace a proven leader. Keep exhaustive root searches offline. A separate repertoire of openings screened against strong replies could provide variety. Require fresh gains, verified tactical and M4 objectives, both colors, actual continuations, correct execution and the seven-second worker checks before adopting a strength change.
4. **3d.3d · Slime coverage.** Keep the [native worker results](native-slime.md), [fast checks](../../tools/test_dupre_native_slime.py) and [reproducer](../../tools/run_dupre_native_slime.py). Keep the earlier worker as a control. Slime covered 19 packed positions, including five of eight development middlegames. Wraith has since added one more middlegame.
   - **3d.3d.1 · Rules and legal actions, complete for this panel.** Keep all 47 Quarterly Initiative moves on `grant27`, including granted bishop movement on g2. Preserve the 51 Black moves on `slime27`, including Engulf on its own f7 pawn. Verify snapshots, IDs, HP, movement, cooldown, grants, timer, stuns and route order against Godot. Keep the 48 authored controls and 18,461 ordered legal actions.
   - **3d.3d.2 · Transitions and decisions, complete for this panel.** Keep both colors, 56 ordered Split paths, immediate terminal-rank destruction and 17 release outcomes per open fixture. The released pawn's owner picks its promotion. Preserve the [earlier choice suite](../../tests/headless/dupre_choice_characterization.gd), [28 handover cases](../../tools/dupre_native/slime/handover.gd), both CPU Split placements and the original stalled-promotion controls. An unsupported descendant invalidates the whole result.
   - **3d.3d.3a · Headless coverage, complete.** Preserve the exact action tables, 68 matched searches, 12 five-ply clock decisions and 327 matched prior playtest decisions. All 98 first moves survive the immediate opposing action. Keep that safety test separate from move quality and M4 credit.
   - **3d.3d.3b · Material during Engulf, complete.** [Park full material credit](slime-material.md). Both builds made identical final decisions on 66 main positions and 98 follow-ups. Keep the [short tests](../../tools/test_dupre_cargo.py) for interrupted searches, including the armored rook improvement and the harmful pawn delay. Revisit if release timing or lost activity demonstrably changes a full-depth choice.
   - **3d.3d.3c.1 · Planning, complete for the reachable panel.** Keep the [five reachable positions](slime-planning.md) and [checks](../../tools/test_dupre_slime_planning.py). Both challenges tied for the opponent's top score in separate four-ply searches. The fresh answers were already available at three plies. No new [M4 v2](../../tools/dupre_m4_protocol.json) credit. The Slime build excluded Win44 and Wraith 42. Keep the two Slime middlegames outside this panel.
   - **3d.3d.3c.2 · Controller checks, complete headlessly.** Keep the [handoff results](slime-handoff.md), [candidate CPU](../../tools/dupre_native/handoff/cpu.gd) and [regression suite](../../tools/test_dupre_handoff.py). Preserve zero stale answers in 70 interrupted cases, the 28 release tests, all 34 prior decisions and 12 retained-turn follow-ups. Keep the mixed-reaction fallback until 3d.3d.4 passes. Preserve the Wraith, counter overflow, loader and sanitizer checks.
   - **3d.3d.3c.3 · Rendered desktop trial, complete.** Preserve the [reproduction and repair](slime-desktop.md) for Manual mode stalling on the other player's Split. Repeat the [desktop tests](../../tools/test_dupre_slime_desktop.py) for the six handoffs, 42 recorded choices, 14 completed five-ply searches, active search interruptions and both fallback paths. The slowest measured Think took 1.56 s. Track regular Dupré's Wraith timing separately.
   - **3d.3d.3c.4 · Six-king preview, retained for rollback.** Keep the [release results](slime-release.md), [rules refresh](../../tools/refresh_dupre_wraith.py) and [regression checks](../../tools/test_dupre_slime_release.py). Preserve the earlier five-king rollback, missing and stale build tests, both mixed-controller directions, human takeover followed by Manual, promotion, grant, restart, and the Slime mirror from the reset menus. See the [subsequent live rules repairs](wraith-reference.md).
   - <a id="mixed-reactions"></a>**3d.3d.4 · Ordered reactions, complete offline.** Keep the [results and limits](mixed-reactions.md), [patches and evidence](../../tools/dupre_native/mixed/) and [regression tests](../../tools/test_dupre_mixed.py). Preserve all eight former emergencies as five-ply decisions. Require actual Split and Raise Dead execution on the constrained and delayed controls. Check both hit orders from events in both colors. Keep insertion order on private worker requests, verify both overlapping mortar outcomes, and preserve all 785 partial-state tests. A ninth queued reaction must reject the result. The seven-king release includes this change.
   - **Separate follow-up for the shared CPU.** The canceled-reaction behavior originates in inherited scheduling. Reproduce it independently with the regular brains before changing shared code. Protect Ryck, LeMay and regular Dupré against behavior changes during uninterrupted play.
   - **Separate follow-up for regular Dupré.** Keep the [Wraith timing probe](slime-desktop.md#regular-dupré-on-wraith-42). Measure candidate ranking, selection and individual frame gaps under short and normal budgets with the regular brain selected directly and via roster fallback. Preserve a legal choice, tactical coverage and honest incomplete-search reporting if adding earlier budget checks.

5. <a id="wraith"></a>**3d.3e · Wraith coverage, complete for opt-in desktop play.** Wraith added three [packed positions](native-coverage.md) in the headless preview, bringing coverage to 22/27 and development middlegames to 6/8. It exercises autonomous effects and one of the remaining [planning controls](../../tools/dupre_m4_protocol.json). Keep planning credit separate from coverage.
   - **3d.3e.1 · Reference complete.** Keep the [rules and live repairs](wraith-reference.md), [per-board evidence](../../tools/dupre_native/wraith/checks.json) and [fast checks](../../tools/test_dupre_wraith.py). Preserve all six refusals from the prior build. None of the 168 original actions moved an existing projectile. Test the three shifted timers separately. Paired seeds agreed across all 1,682 transitions. Keep tracking a promoted pawn under its new ID and preserve summon order on reload.
   - **3d.3e.2a · Import and legal actions, complete offline.** Keep [exact move lists, timing controls](wraith-targets.md) and [tests](../../tools/test_dupre_wraith_targets.py). All 830 starting actions and 29,542 replies on Godot-supplied boards matched. Preserve both overlapping mortar orders. Confirm all 264 refusals on this build, including clock and work exhaustion at entry. Keep submitted moves out of Wraith play until the rules are complete.
   - **3d.3e.2b.1 · Summons, marks and scheduled movement, complete offline.** Keep the [resolver](wraith-pursuit.md) and [tests](../../tools/test_dupre_wraith_pursuit.py). All 168 original and 168 timer-shifted actions matched, including 118 nonlethal impacts on the latter. Keep the two 19-action chases through three activations and the separate promotion lines.
   - **3d.3e.2b.2 · Contact and continuation, complete offline.** The [native transcripts](../../tools/dupre_native/wraith/pursuit/checks.json) match all 1,682 reference and 4,988 additional transitions. Preserve the 762 choices with their real owners, both sides of the turn switch and the forced-pass cases. The earlier refusal for reactions to a mortar during a forced pass still applies. Preserve all 384 direct search refusals on this build.
   - **3d.3e.3a · Immediate wins and move order, complete offline.** Keep the [comparison](wraith-frontier.md), [evidence](../../tools/dupre_native/wraith/frontier/checks.json) and [tests](../../tools/test_dupre_wraith_frontier.py). Recover all 20 original misses and four direct victories. The expanded filter covered 106/106 immediate winning actions on 118 starting boards and 112/112 on 5,692 public successors. Preserve the cases where replacing the oldest shot either throws away the win or uniquely secures it. No pending prompt earns an immediate win. Keep this worker's refusal behavior intact.
   - **3d.3e.3b.1 · Full offline decisions, complete.** Preserve the [results](wraith-play.md), [evidence](../../tools/dupre_native/wraith/play/checks.json) and [tests](../../tools/test_dupre_wraith_play.py). The standalone driver chose all 34 direct wins. At three plies it saw the fourth-action kill early enough to escape in both colors. Keep all four search variants, the exhaustive defenses, both mortar orders, the full promotion tree and the distinction between predicted and searched answers. Retain Wraith 42's fresh reply separately from the original forecast.
   - **3d.3e.3b.2a · Interrupted search, complete offline.** Preserve the [checks](../../tools/test_dupre_wraith_limits.py) and [results](wraith-limits.md). One 1 ms run lost at 153 resolutions. Reject the [early order](../../tools/dupre_native/wraith/limits/escape.patch) because it introduces 30 losses on reflected Slime positions. The [later order](../../tools/dupre_native/wraith/limits/pair.patch) saved 68 previously unsafe work limits with no new losses, including a save at 153. Zero-work bait losses and the Slime failures at 10–32 units remain. The failed mortar reaction after a pass must still discard all prior results.
   - **3d.3e.3b.2b · Worker behavior, complete offline.** Both [Wraith workers](wraith-worker.md) matched their standalone searches in 2,771 comparisons apiece. Keep the [tests](../../tools/test_dupre_wraith_worker.py) and [evidence](../../tools/dupre_native/wraith/worker/checks.json) for the 68 saved limits, Slime failures at 10–32, mirrors, unsupported responses, retained turns, pursuit through promotion, prompt owners, controller changes and both mortar orders.
   - **3d.3e.3b.2c · Beyond the immediate win check, complete offline.** Keep the [report](wraith-horizon.md), [evidence](../../tools/dupre_native/wraith/horizon/checks.json) and [tests](../../tools/test_dupre_wraith_horizon.py). The 50-point estimate found the six- and eight-action defenses after one and two plies and saved 759 earlier limits. It still loses to queen bait. Keep the diagnostic eight-ply build separate. Reject 100 points for 30 new losses on the Black rook board at 222–251. Extend future sweeps through the slowest relevant iteration.
   - **3d.3e.3c · Timed play.** Preserve both ordering baselines and keep the new estimate independently switchable in disposable builds.
     - **3d.3e.3c.1 · Worker checks and cost on earlier kings, complete offline.** Keep the [results](wraith-cost.md), [evidence](../../tools/dupre_native/wraith/cost/checks.json) and [tests](../../tools/test_dupre_wraith_cost.py). The [50-point estimate](../../tools/dupre_native/wraith/horizon/urgency.patch) saved all four knight traps and 759 earlier limits. Queen bait still won three times. The two candidate workers agreed throughout. Separate engines restored ordinary search cost to the earlier range at the price of 177,640 extra library bytes. Retain the shared build as a control.
     - **3d.3e.3c.2 · Seven-second trials, complete offline.** Keep the five-ply cap, public positions, seeds, swapped timing batches and no fixed work limit as controls. Preserve timing through primary commit, interrupted work, depth, safety and emergency use separately.
       - **3d.3e.3c.2a · Wraith decisions, complete offline.** Preserve the [timings and controls](wraith-timed.md), [evidence](../../tools/dupre_native/wraith/timed/trials.json) and [tests](../../tools/test_dupre_wraith_timed.py). Both builds reached five plies on all 36 initial recorded decisions. Only the estimate saved both colors against eight-action knight bait. Both lost to the longer queen bait. Keep Wraith 42 graded on immediate safety only. All 168 paired decisions committed within budget with no emergency moves.
       - **3d.3e.3c.2b · Earlier kings, complete offline.** Keep the [decision](wraith-roster.md), [trials](../../tools/dupre_native/wraith/roster/trials.json) and [tests](../../tools/test_dupre_wraith_roster.py). All four workers agreed on the 19 earlier boards and two fresh challenges. The three capable builds agreed on 17 mixed boards. Separate engines saved 6.9% on a full pass at the median and 1.9 ms per move, with no new depth or planning credit. Keep the shared worker. Retain separate engines for comparison when measuring deeper search or device cost.
     - **3d.3e.3c.3 · Verified wins across consecutive turns, complete offline.** Keep the [report](wraith-wins.md), [trials](../../tools/dupre_native/wraith/wins/trials.json) and [tests](../../tools/test_dupre_wraith_wins.py). Two of 511 starts qualified. All four paired endings preserved the win with fresh decisions. The median five-move wait fell from 27.87 s to 0.88 s. Preserve the unchanged control, negative cases, fixed-work comparisons and clock interrupts. Keep the early exit switchable and the depth credit separate.
   - **3d.3e.3d · Wraith preview review, complete.** The seventh king is enabled. Preserve the signed six-king release for recovery.
     - **3d.3e.3d.1 · Readiness and fallback boundaries, complete offline.** Keep the [report](wraith-readiness.md), [evidence](../../tools/dupre_native/wraith/readiness/checks.json) and [tests](../../tools/test_dupre_wraith_readiness.py). The candidate preserved all 19 earlier decisions, added three at five plies and handled all 26 first moves and replies across 13 Wraith pairings. Five other boards still use regular Dupré. Keep both forced-pass refusals, the losing White emergency move, the queen bait losses and Wraith 42's ungraded trade visible. Preserve the ordinary sandbox reset test during a Wraith kill.
     - **3d.3e.3d.2 · Controller and rendered checks, complete offline.** Keep the [report](wraith-display.md), [measurements](../../tools/dupre_native/wraith/display/checks.json) and [tests](../../tools/test_dupre_wraith_display.py). All 14 controller cases and 18 ordinary rendered Step searches passed. Preserve the corrected title, the older worker's deadline fallback under concurrent load, the regular CPU overruns and three gaps over 50 ms in automatic play. In four further endings one decision frame reached 52.5 ms. About 13.3 s of each five-action ending went to play outside search.
     - **3d.3e.3d.3 · Package and verify rollback, complete in isolation.** Preserve the [report](wraith-package.md), [evidence](../../tools/dupre_native/wraith/package/checks.json) and [tests](../../tools/test_dupre_wraith_package.py). Both modes passed all 14 controller cases and the 18 ordinary Step searches within budget. Keep the seven rejected changes, failed launch, interrupted window run and recovery to the original launcher. Keep the windows visible for capture.
     - **3d.3e.3d.4 · Opt-in Wraith activation and play guide, complete.** Preserve the [release report](wraith-release.md), [evidence](../../tools/dupre_preview/wraith/checks.json), [tests](../../tools/test_dupre_wraith_release.py) and [recovery commands](desktop-preview.md#return-to-six-kings). The real launcher passed activation, rollback and reactivation. Preserve the two flagged moves, release ID, ownership and unlocked input. Track the ordinary sandbox's fast-exit audio warning separately.
     - **Emergency decisions.** Track how often a worker reply is missing, late or unsupported. Keep the [CPU reserve](wraith-worker.md#which-player-actually-chose-the-move) separate from native zero work and regular Dupré. Preserve the 11 missed immediate wins, the 13 losing choices and the four positions where the reserve outperforms native zero work. Test a bounded safety check separately before changing the reserve. Verify its setup and frame cost on crowded boards.
6. <a id="deeper-search"></a>**3d.3f · Does extra depth change the outcome?** Test this first across the seven supported kings. Many five-ply searches finish well under seven seconds. The [longer queen bait](wraith-horizon.md) still defeats the worker. [Earlier plans](slime-planning.md) often survived a challenge at the shallower depth already. Preserve both kinds of case.
   - **3d.3f.1 · Higher depth limits and five-ply equivalence, active offline.** Start with the exact [shared worker](wraith-wins.md) and its public inputs. Check the request limit, native line storage, extra terminal witness, IDs reserved for future pieces, score distances, recursion and cancellation before raising the experimental ceiling to seven. Preserve the installed five-ply build.
     1. Reproduce the existing five-ply decisions on the 22 reachable boards. Keep the five refusals, forced-pass exceptions, both bait colors and retained wins as controls. Freeze results before inspecting deeper choices.
     2. At a requested five plies require the enlarged build to match completed iterations, root scores and bounds, moves, choices, work and stop reasons under deterministic limits. Check invalid depth, interrupt before and during the next iteration, and verify that the last completed result survives.
     3. Prove six- and seven-ply lines on bounded controls with independent Godot replay and memory checks. Keep verified early wins and terminal witnesses separate from completed depth. Stop on divergence before timing.
   - **3d.3f.2 · Seven-second comparison, pending equivalence.** Compare caps of five, six and seven on the same positions with play order rotated. Record completed depth, partial work, time to commit, cumulative waits, emergency moves and changed decisions. Test credible replies and fresh follow-ups. A slower decision needs a demonstrated benefit. Preserve the original [M4 protocol](../../tools/dupre_m4_protocol.json) and grade any deeper extension separately.
   - **Decision after the comparison.** If an extra ply fixes a real failure but arrives too late, prioritize search efficiency. If the deeper completed search still fails, isolate evaluation or horizon errors. Minotaur remains the next coverage candidate for win44 and charge48. Leviathan and Rhetorician cover the missing middlegames. Keep regular CPU timing separate and give reproduced gameplay regressions priority.

### First hands-on test

The [first seven games](first-preview-review.md) used variant pairings with the human as White. The next useful sample is a pair of natural Classic mirrors with colors swapped. Follow the [play guide](desktop-preview.md), no book, seven seconds maximum. Save one record with multiple flags. Separate human interruptions, regular moves and emergency actions from the test player's decisions. These sessions are development evidence. Keep them separate from the sealed tests and balanced 75% win-rate trial.

### Later experiments

If extra depth fails even uncapped, use the following paired controls to select a single M6 change.

- Test Leviathan's non-anchor cells, simultaneous lethal threats with actor reversed, and delay until a hazard lands.
- For a disputed forecast, [check tied replies](slime-planning.md) offline and try each credible challenge with the remaining depth. Keep the original forecast intact. For a new planning test seek a case where the shallower search misses a necessary response.
- Leave general recapture extensions parked. Separately test danger at four plies against the ordinary fifth ply on fresh cases. Preserve the two sparse saves, earlier blast escape and mirrored king wins. Include traps where extra search can worsen the choice.
- Check conversion on clean late positions with the repair active. Preserve both successful king pursuit and squandered advantages. Revisit Arakne exchanges and corner summons independently. Keep these questions separate from opening work. Test variety and personality only after establishing a defensible pool of strong moves.
- Measure duplicate granted moves and mobility bias. Merge only search-internal actions with identical proven outcomes including IDs, paths, state and RNG. Preserve Skitter and checker routes and the live sampling distribution.

## Reviewing a disputed move

1. Describe the consequence to test. For a knight offer, can the opponent take it and meet the follow-up? What if they decline or counterattack? Include delayed effects, retained turns and choices by their actual owners.
2. Save the engine's independent choice before revealing any proposed solution. In the offline audit, widen beyond both players' suggestions. Start with all legal moves. Record any uncovered branches and compare leading moves with more time and different evaluations. Two searches sharing an evaluator can share a mistake.
3. Separate a demonstrated refutation, a better result within a stated horizon and an unresolved preference. Accept equivalent outcomes. [Cannon 158](../../tools/DUPRE_CANNON_BA6.md) has one holding defense at the tested horizon. The [two-HP queen sacrifice](../../tools/DUPRE_QUEEN_TRADE.md#a-queen-worth-giving-up) has two equally fast wins. A test demanding a single move would miss one.
4. Add ordinary positions sampled independently of comments and cases where longer search changes the decision. Track regressions on a separate set of games. For longer plans, compare continuations against varied opponents with both colors and report uncertainty.

## How to compare builds

1. Pin revision, dirty-file hashes, fixture hashes, seed, known history, device, build, scheduling and instrumentation. Reference game revision `88458b9587bde5a8768b6627e010017e6ea68bb8`, Godot 4.5.2 on Intel Mac. Keep the original as the speed anchor and the corrected incumbent as the safety control. Re-run both arms on the same hardware. Mark unavailable measurements explicitly.
2. Repeat deterministic matched work twice. Run three serial seven-second trials per board with alternating A/B order, then remove both caps to a declared finite horizon. Keep rendered, synchronous and cooperative results separate. Log book hits separately. Measure elapsed, active and wait time, first usable answer, work per depth, nodes by kind, cutoffs, coverage, invalids and fallback rate.
3. Freeze the required decision and evidence per board. Measure time until a qualifying result is available to play. Report both solve counts over the entire panel, timeouts, never-solved cases and regressions. Compute per-board baseline/candidate ratios using median times and the geometric mean over common solves. Publish coverage beside that ratio. For a 10× claim require representative coverage, preserved solves and the safety gates. Verify the combined build directly.
4. For release compare idle and thinking in the same rendered scene, cold and sustained. A repeated increase over 10% in median run-level p99 frame interval or longest slice triggers investigation. Freeze memory limits before the release run. Split frames by overlap with AI work. Measure phones on actual hardware. Keep an unsupported mechanic on the same explicit fallback everywhere.
5. For matches publish starting games, seeds, colors, king assignments, W/D/L, adjudications, latency and uncertainty grouped by starting game. Swap the brains on the same side as well as reversing colors. Keep personal win rate, bot matches and reviewer impressions separate.

## Quick checks from the project root

Set `GODOT` to the Godot 4.5.2 executable. Use fresh output directories for the ladder and [full audit](../../DUPRE_AI_AUDIT.md#reproduction-and-limits).

```sh
python3 -B tools/test_dupre_next_actor.py --godot "$GODOT" --live-out "$(mktemp -d)/archer"
python3 -B tools/test_dupre_work_budget.py --godot "$GODOT" --timed --model
python3 -B tools/test_review_dupre_matches.py
GODOT="$GODOT" python3 -B tools/test_dupre_supplement.py
python3 -B tools/dupre_supplement.py --godot "$GODOT" --stage verify --packed
python3 -B tools/test_dupre_ordering.py
python3 -B tools/test_dupre_horizon.py
python3 -B tools/test_dupre_win_probe.py
python3 -B tools/test_dupre_promotions.py
python3 -B tools/test_dupre_combined.py
python3 -B tools/test_dupre_danger.py
python3 -B tools/test_dupre_native_reference.py
python3 -B tools/test_dupre_native_generator.py
python3 -B tools/test_dupre_native_settlement.py
python3 -B tools/test_dupre_native_search.py
python3 -B tools/test_dupre_native_depth.py
python3 -B tools/test_dupre_native_coverage.py
python3 -B tools/test_dupre_native_exchange.py
python3 -B tools/test_dupre_native_quarterly.py
python3 -B tools/test_dupre_native_worker.py
python3 -B tools/test_dupre_preview.py
python3 -B tools/test_dupre_handoff.py
python3 -B tools/test_dupre_slime_desktop.py
python3 -B tools/test_dupre_slime_release.py
python3 -B tools/test_dupre_wraith_cost.py
python3 -B tools/test_dupre_wraith_timed.py
python3 -B tools/test_dupre_wraith_roster.py
python3 -B tools/test_dupre_wraith_wins.py
python3 -B tools/test_dupre_wraith_readiness.py
python3 -B tools/test_dupre_wraith_display.py
python3 -B tools/test_dupre_wraith_package.py
python3 -B tools/test_dupre_wraith_release.py
python3 -B tools/check_dupre_native.py --out "$(mktemp -d)/native"
"$GODOT" --headless --path . --log-file /tmp/dupre-danger.log --script res://tools/test_dupre_danger_probe.gd
GODOT="$GODOT" python3 -B tools/test_dupre_danger_controls.py
"$GODOT" --headless --path . --log-file /tmp/dupre-win.log --script res://tools/test_dupre_win_probe.gd
"$GODOT" --headless --path . --log-file /tmp/dupre-horizon.log --script res://tools/test_dupre_horizon.gd
"$GODOT" --headless --path . --log-file /tmp/dupre-leaf.log --script res://tools/test_dupre_terminal_leaf.gd
GODOT="$GODOT" python3 -B tools/test_dupre_pair_probe.py
"$GODOT" --headless --path . --log-file /tmp/dupre-pair.log --script res://tools/test_dupre_pair_probe.gd
GODOT="$GODOT" python3 -B tools/test_dupre_challenger.py
"$GODOT" --headless --path . --log-file /tmp/dupre-challenger.log --script res://tools/test_dupre_challenger.gd
"$GODOT" --headless --path . --log-file /tmp/dupre-stop.log --script res://tools/dupre_rescue_boundary.gd
"$GODOT" --headless --path . --log-file /tmp/dupre-lifecycle.log tests/headless/simulation_lifecycle_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-match.log tests/headless/dupre_match_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-choices.log tests/headless/dupre_choice_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-fool.log tests/headless/fool_core_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-fool-ai.log tests/headless/dupre_fool_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-archer.log tests/headless/dupre_archer_core_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-core.log tests/headless/dupre_classic_core_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-quiescence.log tests/headless/dupre_quiescence_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-exchange.log tests/headless/dupre_major_exchange_characterization.tscn
"$GODOT" --headless --path . --log-file /tmp/dupre-characterization.log tests/headless/dupre_characterization.tscn
python3 -B tools/run_dupre_depth_exam.py --godot "$GODOT" --out "$(mktemp -d)/oracle" --stage checks --distance --sibling-first
```

The first command checks the grader and oracle. With `--live-out` it requires the live choices and their recorded winning continuations to agree with the oracle. The Archer scene also executes both moves through the normal CPU player.

For the next handoff, write the measured result and limits in [decisions.md](decisions.md), change the active question here, then refresh the [roadmap](../../AI_ROADMAP.md). Retain the detailed trial as a linked scorecard when this page moves to a new phase.
