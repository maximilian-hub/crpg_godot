# Dupré • From tactical checks to a campaign opponent

**Engineering direction adopted 20 December 2026** · [Current work](docs/ai/current.md) · [Decisions and results](docs/ai/decisions.md) · [Technical audit](DUPRE_AI_AUDIT.md)

[Session two • Dupré Advanced](docs/ai/session-2026-12-24.md) · [Session one • From Wraith to Openings](docs/ai/session-2026-12-22.md)

The strongest opponent should beat Max most of the time with identical armies. A player should be able to recognize a setup, try to spoil it and see Dupré adapt. The campaign should offer that same sense of purpose at every difficulty.

| Where we are | Status |
|---|---|
| In the game | Dupré uses a 48-family book, king-aware policy and selective tactical verification. Keep this playable baseline and the separate Ryck and LeMay brains. |
| In the lab | [Play Dupré Advanced](docs/ai/advanced-play.md) on the development Mac. Eight kings, Maximum or Balanced, up to nine plies and optional opening advice. [Openings](docs/ai/openings.md), [Lab](docs/ai/lab.md), [Wraith](docs/ai/desktop-preview.md) and Slime remain separate. |
| Latest result | **3d.3n.4f–7** · [Advanced is playable](docs/ai/advanced-play.md). The [session report](docs/ai/session-2026-12-24.md#session-report--26-december-725-pm-central) covers 96 original games. Advanced won 13 of 16 from developed positions against regular Dupré with no losses. Against Openings the main series finished 5–5 with 22 unfinished. [Explore the games](docs/ai/advanced-matches.html). |
| Next decision | **3d.3n.5d and 7** · Finish the [Reset repeat](docs/ai/advanced.md#3d3n5d--start-on-the-same-turn-as-the-sandbox). Verify the [attack trial](docs/ai/advanced.md#3d3n7n--play-the-same-attack-against-a-defender) and [targeted defenses](docs/ai/advanced.md#3d3n7q2--one-more-comparison) before considering any further player changes. [Human play](docs/ai/current.md#first-hands-on-test) can begin on the installed build. |

## Which evidence counts

**New Android and laptop notes enter the same review process.** Max will independently review new Android comments. The [review tools](tools/review_dupre_matches.py) archive annotations from earlier Android games in place, using game creation before 21 December 2026 at 03:24 UTC or a missing or invalid date. Re-exporting an old game preserves its creation time. Keep these recordings for replay, rules checks and timing. Exclude the archived notes and judgments implied by filenames from development decisions.

**Players identify questions.** Establish the outcome independently. Run the challenger without the notes, then compare its discoveries with the played and suggested moves. Where possible search every legal first action and test the best defense. Score any move that achieves the declared objective. Preserve exact moves for reproducing particular sequences. State the horizon, assumptions and unresolved alternatives. [Wraith 42](tools/DUPRE_QUEEN_TRADE.md) still tests immediate king safety. Preserving its queen carries no quality score under [M4 v2](tools/dupre_m4_protocol.json).

**Check for shared blind spots.** Include ordinary unflagged turns and disagreements between engines or search depths. Keep examples where Dupré outplayed the reviewer. Evaluate long-term plans through equal-budget games with colors and opponents swapped, independent review and unseen positions. Keep these results separate from agreement with human suggestions. [Review method](docs/ai/current.md#reviewing-a-disputed-move)

## What success means

These goals are independent. The numerical pass criteria below are engineering targets. Freeze the test set and protocol before measuring a candidate.

| Goal | Test |
|---|---|
| **10× useful performance** | Reach the same audited decision quality in one tenth the wall time against [the pinned baseline](tools/dupre_audit_results.json). [Five plies](docs/ai/useful-speed.md) passed on 3/8 original hard boards and 6/8 later depth positions, the full supported subset. The small samples, gaps in coverage, human play and device pacing keep the general claim open. Count new solves and regressions separately. |
| **Reliable five-ply search** | Complete five primary decisions within seven seconds on at least 90% of a frozen, representative non-book middlegame panel, in at least two of three runs per board. Publish the misses, full-width and selective depths separately, by platform and king family. |
| **Visible foresight** | Pass M4 below, then repeat on unfamiliar games. A deeper answer must survive a credible defense. |
| **Strongest difficulty** | Target at least 75% outright wins against Max in balanced same-king games. Count draws in the denominator. Report uncertainty, both colors and individual matchups. No conversion from orthodox Elo. |
| **Campaign pace** | Keep seven seconds as the thinking ceiling. Make book, forced and routine decisions much faster. Track median, p95, p99, overruns and cumulative wait per encounter. Thirty full waits cost 3½ minutes. |

One **ply** is a primary decision by whoever actually acts. A multi-jump is one decision. Settlement, forced passes and animation add zero. Consecutive decisions can belong to one player. Record consequential subchoices, random outcomes and tactical extensions separately. Two full rounds of alternating play take four plies.

| Horizon | What we expect |
|---|---|
| 3–4 plies | First practical goal. Set up a threat, anticipate resistance, follow through, then see the counterstroke. |
| 5 plies | Three of our decisions in alternating play. Demonstrated on the [restricted desktop pilot](docs/ai/native-depth.md). Show the same depth on representative middlegames with verified rules, decision quality and device pacing. |
| 6–10+ plies | Pursue deeper selective lines with measured tactical reliability. At ten plies expect forcing play, constrained endings or prepared analysis. |
| 15–20+ plies | Explore forced sequences, sparse endings and solved subgames. Use strategic evaluation for longer plans. General middlegame coverage at this depth is outside the seven-second plan. |

At 40 legal actions a uniform, perfectly ordered alpha-beta tree still has about 65,600 leaves at depth five. [The cost model](DUPRE_AI_AUDIT.md#how-much-faster-does-it-actually-need-to-be) explains why even 10× speed cannot guarantee two extra plies. A completed depth requires finishing the comparison under a declared search policy. Full-width allows mathematically sound cutoffs. Selective search omits or shortens some lines by judgment. Publish both rates, reductions, longest line and proven outcomes. Keep book positions out of depth statistics.

## Decisions that should survive individual experiments

1. **Build one strongest engine first.** Develop the [offline ladder](tools/dupre_depth_ladder.gd) into Dupré's successor. Keep the book, tactical knowledge, pure rules and replay lab. Use policy to order moves. Give quiet legal defenses a chance at shallow depth. A bigger shortlist alone cannot repair a horizon error.
2. **Keep one rules authority.** Aim for a compact native rules and search core shared by play and simulation. The current [pure core](PURE_DATA_AUTHORITATIVE_CORE_INTENT.txt) remains authoritative during development and supplies the parity oracle. Prove a representative slice before funding migration. Never maintain two independent rosters or a weaker mobile rules model.
3. **Search from a stable perspective.** Use iterative deepening, actor-aware alpha-beta, terminal distance and a cheap incremental evaluation. Finish a shallow comparison early. Carry forward the last completed result and explicit refutations. Keep estimates, bounds, incomplete work and exact results distinct. A timeout cannot certify safety.
4. **Model decisions honestly.** Branch important choices for the player who owns them. Resolve automatic consequences in the core. For chance, compare public outcome distributions or reproducible samples and downside risk. Reserve exact hidden streams for replay. Test indistinguishable public states. A result under one response policy or seed stays conditional.
5. **Earn complexity.** Prefer a measured search or evaluation improvement to a new special case. Use generic consequences plus small king-specific intent modules. Every new mechanic needs conformance, a useful tactic and counterplay. Require evidence before training a network or adding parallel search.

## Sequence and decision points

The M numbers preserve the earlier experiments. M4 is the recurring playing test. M5 and M6 are ways to pass it. Work on one diagnosed failure at a time.

| Stage | Deliverable and exit |
|---|---|
| M1 · Baseline, established | Preserve [the original exam](tools/DUPRE_PLANNING_EXAM.md) and December audit. Extend with reviewed, independent positions before claiming general gains. |
| M2 · Shared opponent, partially verified | [Both layouts share defaults](tools/DUPRE_SHARED_DEFAULTS.md). Repeat fixed-work parity after changes. Rendered pacing and sustained real-device testing remain open. |
| M3 · Search foundation, offline | Keep [oracle parity](tools/DUPRE_DEPTH_LADDER.md) and the [public baseline](docs/ai/challenger.md). Preserve the actor, budget, choice and fairness controls. |
| M4 · Planning shown on the [supplement](docs/ai/transfer.md), fresh games open | Predict a setup, credible answer and follow-up on two distinct motifs including one mixed-king case, each in at least 2 of 3 seven-second runs. Replay, try a spoiler and compare one ply shallower. Preserve immediate wins and avoid new immediate losses. [Original result](tools/DUPRE_FORESIGHT_EXAM.md). |
| M5 · Buy useful depth | If correct uncapped but late, measure work, cost per transition and time lost waiting. Follow the dominant cost below. Repeat M4 and measure 3×, 10× and depth separately. |
| M6 · Improve judgment | If still wrong with full time, isolate a missing move, mistaken choice, horizon or evaluation defect. Require paired positive and negative examples. Repeat M4 across king families. |
| M7 · Earn promotion | Freeze one challenger. Test fresh games, paired matches, blind review and device pacing. Promote a real playing improvement even if the 10× target is still open. Keep a rollback for the release. |
| Campaign · Calibrate and extend | Measure the strongest opponent against Max, then tune profiles with players of different abilities. Repeat the ladder as kings, equipment and encounter rules change. |

### M5 and M6 • Where to invest

- **Too many actions searched.** Try staged generation and scoring, inexpensive refutations and bounded tactical continuations. Then test principal variation search, aspiration windows and distance bounds individually. Measure re-searches. Consider late quiet reductions only with full-depth verification on improvement and protections for quiet defenses, grants, promotions, timing and royal danger. Avoid orthodox check and null-move assumptions. The [deeper census](docs/ai/deeper-repeats.md) now supports testing exact state and compatible bounds inside a single search. Require a net clock benefit before retaining a cache. For [long runs by one player](docs/ai/wraith-wins.md), allow an early exit after a complete iteration and deterministic replay prove the win without any intervening decision by the opponent or any prompt. Reconsider the position after each pass. Count verified outcomes separately from completed depth.
- **Each transition costs too much.** The [one-call C++ pilot](docs/ai/native-search.md) passed the desktop comparison and [reached five plies](docs/ai/native-depth.md) on its test boards. Keep compact board copies, exact route identity and the existing rules authority. Expand by mechanics only after comparing legal actions, state, events, history, RNG, prompts and complete decisions. Test the packaged build and the full CPU path on desktop and mobile before considering a live switch. Stop on divergence. Measure copying again before trying undo or incremental updates.
- **Rendered play loses compute time.** Test one worker with a private settled snapshot, RNG and caches. Return data only. Cancel on changes and recheck revision and legality. Measure long frames, memory, heat and battery. A worker alone cannot reduce the number of decisions to examine.
- **Good tactics, poor plans.** Test one feature at a time, including hazard timing, improving placement, promotion races, exchanges and compensation. Try offline encounter preparation and small endgame solvers. If judgment plateaus, fit a move ranker or simple value model to reviewed and deeper-search examples split by game and king family. Distill a small incremental network only if held-out play warrants it. Keep sampling or hybrid tree search for demonstrated chance-heavy failures. Reconsider mass self-play only with fast simulation and a costed comparison.

### M7 and campaign • Prove the difference

**Early playtest.** Max has [played the experimental opponent](docs/ai/first-preview-review.md). Next, gather natural Classic mirrors with Dupré playing both colors. Watch for aimless play, failed adaptations and waits. Keep feedback and annotated playtest games in development. A game with fallback turns cannot measure the experimental player's strength.

Reserve two **future, distinct, complete** games with non-book decisions. Deduplicate histories, open once after the freeze and retire them to diagnostics. Play equal-budget candidate versus incumbent matches from varied openings and quiet middlegames, reversing colors and brain assignments. Include mixed and mirror games. Two blind reviewers assess plans, gifts and adaptation. Report disagreements. Block release on critical regressions, invalid actions or unresolved pacing failures. [Measurement protocol](docs/ai/current.md#how-to-compare-builds).

**When rules change**, keep the build and rules digest with the recording. At the blind gate, check each game against the frozen build before scoring. Verify the actor, complete legal route, required selections and owners, settled successor including timers and random streams, and result. Exclude a game with missing or incompatible evidence, record the reason and replace it with a fresh independent game. Keep the old result attached to its historical build. Development uses the packed fixtures while prospective games stay sealed.

Run human calibration separately. Predeclare a balanced set of openings, seeds and identical armies with sides swapped. Use equal representation by king, fixed sample size, neutral campaign bonuses and the same time controls across comparisons. Report wins, draws, losses and 95% intervals grouped by independent opening pair. A small winning streak is preliminary. Human sessions can accumulate through normal play.

Initial tuning hypotheses for Dupré's win rate against Max are 10–20% at Apprentice, 30–40% at Intermediate, 45–55% at Experienced, 65–80% at Expert and 85% or more at Master. First clear the 75% strength target with the strongest available build. The stretch bands can change with player testing. Calibrate the campaign separately with players across skill levels.

Build NPCs from four independent controls. **Strength** limits deterministic work, foresight and tolerated loss among comparably evaluated moves. **Style** weights compatible opening families and near-equal plans. A queen raider attacks early when safe and develops with tempo if chased. A besieger restricts exits. **Knowledge** tracks Unknown, Observed and Familiar per NPC independently of the player's KingDex. **Presentation** owns hesitation and dialogue. Preserve visible immediate wins and tactical vetoes. Test recognizable styles blind and calibrate difficulty by actual player results. See the [North Star](AI_DESIGN_NORTH_STAR.txt) and [profile design](DUPRE_AI_AUDIT.md#one-engine-many-opponents).

## Maintaining the plan

Start each development session with [current work](docs/ai/current.md). Close a trial with evidence and a decision in [the register](docs/ai/decisions.md), update the status above and name the next question. Expand only the next stage into detailed tasks. Change a long-term decision when evidence warrants it and record why. Keep [the implementation reference](AI_OPPONENTS_CURRENT_IMPLEMENTATION.txt) accurate when behavior ships. Give Max a brief result, its gameplay significance and the next step. Flag product tradeoffs or blockers when they arise.
