# Replay performance telemetry

Schema-v2 `.crpggame` files retain compact per-AI-turn performance counters and
a derived match summary. Full search profiles and candidate diagnostics are kept
only around an explicitly flagged issue frame; clean exports omit them.

New turns count `refuted_root_candidates` separately from exact or alpha-beta
pruned roots; `refuted_outstanding_replies` counts their unexamined legal
reply slots, **not** simulations saved relative to a timed baseline. A detailed
candidate's `refutation` identifies a terminal root or the exact winning
opponent action (kind, piece ID, origin, target and path). Older recordings
may use the restored RNG for planning or lack these counters.

New Dupré searches set `chance_policy` to `public_sample_v1`. See the
[choice tests](../docs/ai/decisions.md#choice-ownership-and-fairness).
`selected_assumptions` summarizes observed dependencies across the selected
candidate's root, replies and extensions. Detailed candidates use `assumptions`.
`choices` counts prompts with multiple options by owner and kind, such as
`white/movement_type_grant`. `samples` counts completed transitions that
advanced each stream. One transition can include several draws.

`conditional_verification` marks a completed selection with assumptions.
`verified_conditional` and the older `verified_policy_reactions` describe
coverage under the modeled policy. `sampled` describes a completed scenario.
A deterministic winning continuation keeps its witness status even if
another reply sampled a stream. A fallback keeps its original status and can
still have assumptions. Report all of these separately. An exact root count
measures completion under the search model. It cannot certify every secondary
option or chance outcome. Missing fields in older data mean unknown.

Dupré's `work_units_started` counts each reply or tactical extension when
simulation begins, including any failed or interrupted attempt. The legacy
`max_reply_leaves` setting limits that combined count. Root preparation and
required choices carry no separate charge. `covered_reply_count` counts only
settled reply slots, including sufficient bounds. Older recordings lack
the work counter. Adding evaluated replies
and completed extensions is an estimate for those runs and can exceed their
configured cap. [Reproduction and results](../docs/ai/decisions.md#work-budget).

For new Fool matches, `selected_reason` is `fool`. The same exact, refuted,
invalid, retained-turn and incomplete counters apply. `fool_fallback` is
unverified. The detailed profile separates `fool_reply_count` from ordinary
forcing and quiet replies. Older Fool turns with status `none` and zero
coverage can still contain evaluated replies. Exclude those turns from
verification rates. [Fool results](../docs/ai/decisions.md#compulsory-replies-in-fools-king).

Analyze the saved-match corpus:

```sh
godot --headless --path . --script res://tools/analyze_saved_matches.gd
```

Write a machine-readable report:

```sh
godot --headless --path . --script res://tools/analyze_saved_matches.gd -- --json=/tmp/corpus.json
```

Write compact schema-v2 copies of an older corpus (never point this at the
source directory):

```sh
godot --headless --path . --script res://tools/analyze_saved_matches.gd -- --compact-dir=/tmp/compact_matches
```

Extract the position before frame 50 as a fixed-work fixture, then benchmark it:

```sh
godot --headless --path . --script res://tools/analyze_saved_matches.gd -- --extract=res://saved_matches/example.crpggame:49 --output=/tmp/fixture.json --candidates=10 --replies=100
godot --headless --path . --script res://tools/benchmark_dupre_fixture.gd -- --fixture=/tmp/fixture.json
```

Fixed-time telemetry answers how much Dupre completed inside its normal budget.
The extracted fixed-work benchmark answers whether the same bounded workload
became cheaper after an optimization.

## Ten-decision gameplay review

From the game root, use a fresh output directory, keeping the original records
in `saved_matches/`. Run on one machine, serially, with the same Godot binary.

```sh
python3 tools/review_dupre_matches.py --godot /path/to/Godot --out /tmp/dupre-review
python3 tools/summarize_dupre_review.py /tmp/dupre-review
python3 tools/review_dupre_matches.py --godot /path/to/Godot --out /tmp/dupre-extended --cases charge queen --modes extended
python3 -B tools/test_review_dupre_matches.py
DUPRE_REVIEW_RESULTS=/tmp/dupre-review python3 -B tools/test_review_dupre_matches.py
```

The case manifest contains the recorded action's **zero-based** frame and
a gameplay expectation, not an exact move assertion. The runner takes the
position immediately before it, checks actor and path, and uses that side's
time/reply settings. It restores the pre-decision RNG and king-safety counter
when present, plus up to 12 own settled outcomes and previous own moves since
the last edit. This is partial session reconstruction: the private opening
session is not restored. All ten cases originally took the search path; the
fixture explicitly disables the book. Missing or reset history is not evidence
that a repetition decision reproduced exactly.

The manifest references local, git-ignored recordings; a fresh checkout
needs those same exports to recreate the fixtures. The extracted fixture
itself is portable: run `benchmark_dupre_fixture.gd` with its path and
`--mode=fixed` or `--mode=recorded` without loading the source recording.

Two fixed-cap trials use 48 work units, six ordinary candidates (mandatory roots
can add more), and no time deadline. Three recorded-settings trials use the
production brain, without detailed profiling. Unlimited recorded time stays
unlimited; the external five-minute watchdog fails the trial rather than
returning a move. Extended mode removes the time limit but retains the
recorded reply cap. Compare actual work counts, not just configured caps.

The separate diagnostic trial logs all policy ranks, retained roots and tried
reply paths, including whether each evaluation finished. It also audits each
legal root and its immediate legal replies through the pure backend. Its
`floor` entries are independent minima for friendly king HP, friendly queens
remaining, net material balance, and friendly rooks remaining; different
replies can realize each minimum. Older reports omit the fourth entry.
Promotion/reaction choices use Dupre's existing policies and RNG, not all
possible choices. No-legal-reply positions without a terminal outcome and
unsettled branches are not proofs of safety. The audit is outside the decision
timer. Timing in this headless harness is not rendered FPS or device latency.

### Comparing clock budgets with a genuinely finished decision

The completed [gameplay scorecard](DUPRE_DECISION_QUALITY.md) includes the
six-position batch commands, frozen expectations, all results, and next decision.

For the decision-quality milestone in [the AI roadmap](../AI_ROADMAP.md),
use **one production search per condition**, not the scheduling probes. Start
with a settled, non-book fixture with review context; keep the original export
and fixture untouched. On a disposable JSON copy, set both
`review_context.settings.unlimited_time` and `.unlimited_replies` to `true`
(leave the seed, RNG, history and position unchanged). Use a fresh process per
decision, serially on the same machine:

```sh
godot --headless --path . --script res://tools/benchmark_dupre_fixture.gd -- --fixture=/tmp/quality-fixture.json --mode=recorded --budget-ms=5000
godot --headless --path . --script res://tools/benchmark_dupre_fixture.gd -- --fixture=/tmp/quality-fixture.json --mode=recorded
```

Repeat the first command with 500, 2000 and 20000 ms. The explicit positive
budget reinstates only the clock. The second command has **no** budget
argument; confirm the first two output `limits` are `[-1, -1]` (clock, work).
Run it directly: the historical batch runners' five-minute watchdog, extended
mode's inherited reply cap, and fixed-work experiments are not this condition.
Normal shortlist limits and valid pruning stay on. Record the move **and** its
status, wall time, coverage and any invalid or incomplete roots. A killed run
has no completion result. A finished decision is a comparison with the timed
choice, not a label of good play. The fixture runner disables the book and
labels reconstructed history; it is not a reproduction of a private opening
session. Write acceptable gameplay outcomes before looking at these results.

Worked example (one headless run per condition, Wraith frame 14, a known
regression/control, not a held-back game): at 5.00 s Dupre played Qd8xc7,
taking the checking knight and saving the a8 rook, with 125 replies covered
and all 12 candidates incomplete. With both limits off he made the same
move in 22.64 s: 671 replies covered, one exact candidate, eleven pruned,
none incomplete or invalid. More time changed the evidence, not the move.
These are single-machine observations, not a typical turn time or a strength
estimate.

### Fixed-work defense scheduling experiment (offline only)

```sh
python3 tools/compare_dupre_schedules.py --godot /path/to/Godot --out /tmp/dupre-schedules
python3 tools/compare_dupre_schedules.py --godot /path/to/Godot --out /tmp/dupre-resolution-edge --cases summon --resolution-budgets 1137 1139
```

Use a new output directory. Each pair restores the same recorded position,
history and RNG, turns off the wall clock and uses the same simulated-reply
cap (override with `--reply-budgets`). The second command counts authoritative
core resolutions instead: root actions, replies **and** quiescence extensions.
This can stop inside a reply's tactical extension; the reply attempt counter
increments but its forcing-coverage counter must not. Summon traces preserve
the full path, score and completion flag; compare these before interpreting a
one-reply difference. Trial code is installed only by `--mode=schedule`, never
by a sandbox setting. See [results](DUPRE_SAVED_MATCH_REVIEW.md#one-reply-defense-scheduling-experiment).

### Cost of one settled reply

```sh
python3 tools/compare_dupre_reply_cost.py --godot /path/to/Godot \
  --before /path/to/baseline-project --after . --fixtures /tmp/dupre-review \
  --out /tmp/dupre-reply-cost
```

Use two imported projects with the same fixture harness and timer fixes.
To reconstruct this milestone's baseline, in a *separate copy* change the
forced-pass probe's `_collect_actions(state, state.current_turn, true)` to
`legal_actions(state, state.current_turn)`. No runtime toggle is needed.
Use the ten-case fixture extraction above; a fixture must include its review
context. Use a fresh output directory. The runner uses separate, sequential
Godot processes, alternating baseline/patched order between repeats.

The detailed fixed-work trial records every reply, including its full root,
path, score and completion status. Ordinary fixed-work and five-second
trials have detailed timers and per-reply tracing off. Wall time includes
Godot frame waits. Active time here is the search wall clock minus observed
cooperative waits, **not** OS-measured CPU time. Static evaluation includes
analysis-action generation; authoritative resolution includes the forced-pass
probe. These nested timers must not be added together. Peak uninterrupted
intervals from headless runs are not rendered frame times.

### Can Dupre verify a useful move in five seconds?

From the game root, using an imported project and an empty output directory:

```sh
python3 tools/compare_dupre_completion.py --godot /path/to/Godot --out /tmp/completion
python3 tools/compare_dupre_completion.py --summarize /tmp/completion
```

Six portable fixtures include the position, captured RNG and reconstructed
own-action/settlement history. No personal recordings are required for the
headless trials. If the original recordings are available, regenerate the
compressed inputs with `--refresh-fixtures`. The four targets get one 7 s
context replay and a traced, unlimited-time 32-reply run per schedule.
All six get three untraced, alternating 5 s pairs and a separate authoritative
one-reply audit. The incumbent arm is Dupre's existing completion schedule;
it is **not** the old finish-defense probe. The runner never changes the live
default. Summary root coverage is limited to the existing 12 diagnostic slots;
prepared-root and search totals cover the full shortlist.

To reproduce the separate action-generation experiment, apply
`tools/experiments/dupre_direct_destinations.patch` to an *isolated copy*
of the same project, using the same fixture harness in both projects:

```sh
python3 tools/compare_dupre_reply_cost.py --godot /path/to/Godot \
  --before . --after /path/to/isolated-project --fixtures /tmp/completion \
  --out /tmp/completion-cost --cases necro20 necro42 slime43 slime166 --completion incumbent
```

Both cost arms use incumbent scheduling so a scheduling change cannot masquerade
as a faster evaluation. Compare legal actions, selected move, candidate
diagnostics and traced reply paths/scores before interpreting throughput.
For the rendered sanity check use `tests/sandbox/dupre_frame_trace.tscn --
necro 3000 3 timed breadth` (then `incumbent`) with the original frame-trace
Necromancer recording installed. [Results and ship decision](DUPRE_FIVE_SECOND_VERIFICATION.md).

### Profile unfinished verification

```sh
python3 tools/profile_dupre_verification_tail.py --godot /path/to/Godot --out /tmp/dupre-tail
```

Use a fresh directory. Each of three fixtures gets three serial pairs: a normal
five-second incumbent decision and a development-only trace with the wall clock
limit disabled. The latter stops **after** the first exact candidate and retains
the recorded leaf cap. Initial run order alternates across repeats, and fixture
order rotates. A third, path-traced fixed-work reference on the first repeat
checks that the detailed instrumentation didn't change the search.

Each reply carries its full root and path, start/end wall and active clocks,
settled tactical extensions by reason, core resolutions, static and resolution
time. Active time excludes cooperative waits, not OS preemption. Extension
time measures from entry to the extension loop through return of that reply,
including small bookkeeping overhead. It overlaps static and resolution time;
don't add them. The fixtures must settle, preserve paths/scores and finish
one root exactly. These checks intentionally fail if the assumed two-phase
traversal changes.

`summary.json` separates the initial screen, the full quiet replies on the
incumbent, and the suffix after the ordinary timed run's last **completed**
reply. The suffix charges the whole interrupted reply; it is not a precise
count of microseconds needed beyond five seconds. Headless, not frame timing.
[Findings](DUPRE_FIVE_SECOND_VERIFICATION.md#where-the-five-seconds-go).

### Test a quiescence cutoff without changing the game

Use a single imported project and a fresh output directory. The harness
explicitly sets the per-brain development flag off and on in the same build.
The archived prototype patch is **not** needed. Neither the sandbox nor a
recorded game enables the flag.

```sh
python3 tools/compare_dupre_quiescence_bounds.py --godot /path/to/Godot \
  --out /tmp/dupre-bounds-test
```

The runner first compares matching reply budgets, including one reply short
of the first exact incumbent. On the three target fixtures it also completes
the whole shortlist with ordinary root alpha-beta disabled in both arms.
Immediate terminal refutations remain enabled. For every saved extension,
the validator checks an earlier exact worst score for **this root**, the
reply's bound against its independently exhaustive score, ordered actions
with their paths, and the number of skipped nodes. Terminal winners, immediate
policy reactions and exchange evidence must match. Confirmed minima and the
chosen action must match at fixed coverage; timing can change which actions
finish. Untraced five-second target trials alternate flag settings with each schedule.
The separate source/snapshot audit checks every timed choice for immediate
loss and records its king HP, major-piece and material floors. Controls include
stopping inside an unresolved reply, Quarterly's terminal witnesses, and the
Minotaur checking-queen fixture with normal and one HP. Four mixed-king
positions have a 60-reply fixed-work comparison and 0.5- and 5-second
production-schedule trials. To run only these use
`--cases wraith rhetorician cannon leviathan`. For rendered desktop traces
append `bounds-off` or `bounds-on` after the schedule in the frame-trace
command above. Compare with the *same* schedule and display settings.
Use `cannon 3000 3 timed breadth bounds-on` (and `bounds-off`) for a
position that exercised the cutoff under rendering. Check the emitted
`bounded_replies` before attributing a frame difference to skipped work.
`--cases` selects a subset and `--repeats` sets timed repeats.

In new Dupre turn telemetry, `covered_reply_count` is the sum of
`exact_reply_score_count` and `bounded_reply_count`. A bounded slot has no
exact reply score and cannot establish a worse outcome. Count saved follow-ups
with `omitted_quiescence_extensions`; `evaluated_reply_count` counts attempts
and can include an interrupted evaluation. Older recordings lack the partition.

### Diagnose long rendered frames and five-second breadth fallbacks

Run the following **serially**, not on a machine already running another
benchmark. No phone, emulator or gameplay setting changes are required.

```sh
godot --path . --log-file /tmp/cannon-cycle.log tests/sandbox/dupre_frame_trace.tscn -- cannon 3000 9 timed breadth cycle
python3 tools/summarize_dupre_trace.py /tmp/cannon-cycle.log
python3 tools/profile_dupre_breadth_gap.py --godot /path/to/Godot --out /tmp/dupre-breadth-gap
```

The cycle rotates idle, cutoff-off and cutoff-on in a single **rendered**
Cannon sandbox. Each arm occupies each order slot once. Look at the
within-decision p95/p99 frame intervals and actual overlap with traced AI
phases, not just the worst frame. A cooperative wait is not AI compute; the
unattributed remainder is not a measurement of GPU time. AI phase intervals
are wall-clock measurements and can themselves include OS preemption.

The headless runner restores three recorded positions, seeds, history and
reply limits for alternating five-second trials. It separately runs each arm
to the first exact root in the **same breadth order**, without the clock or
leaf cap. The validator reconciles per-root forcing, exact and bounded slots
against each timed prefix, not against attempts. It verifies both arms reach
the same first root, score and ordered reply identities. The uncapped run is
a diagnostic, not a proposed game setting. Run `--out DIR --summarize` to
recheck saved evidence. [Results](DUPRE_FIVE_SECOND_VERIFICATION.md#why-frames-run-long-and-breadth-doesnt-finish).

### Compare reply batching, then compare completion schedules

```sh
godot --path . --log-file /tmp/cannon-batch.log tests/sandbox/dupre_frame_trace.tscn -- cannon 3000 9 timed breadth bounds-off batch-cycle
python3 tools/summarize_dupre_trace.py /tmp/cannon-batch.log
python3 tools/compare_dupre_reply_batches.py --godot /path/to/Godot --out /tmp/dupre-batch
godot --headless --path . --script res://tools/benchmark_dupre_fixture.gd -- --fixture=/tmp/dupre-batch/cannon.fixture.json --mode=reply-cost
```

Use a fresh output directory. The rendered cycle rotates idle, synchronous
and four-descriptor batches with identical scheduling and the experimental
cutoff **off**. Compare the maximum classification segment, in-turn p95/p99,
and replies attempted; a frame is not a classification segment. The optional
cost probe uses every legal root in the supplied position, times descriptor
construction in isolation and checks the sorted result against the reference.

The headless comparison first checks identical paths, reply slots, scores,
terminal/exchange witnesses and candidates at fixed work with batches of 0
(synchronous) and 4, separately with and without the cutoff. The timed
schedule experiment holds batching **and cutoff on** in all arms and rotates
breadth, full incumbent, and half of remaining wall time for an incumbent.
The half window begins after the forcing screen, stops only between replies
and is disabled for unlimited time. Results include whether the chosen
move matches the exhaustive shortlist and the independently audited immediate
king-HP, queen, material and rook floors. It is not a strength rating.

### Compare Bone Pawn summon classification

```sh
python3 tools/compare_dupre_summon_facts.py --godot /path/to/Godot --out /tmp/dupre-summon-new
godot --path . --log-file /tmp/summon-render.log tests/sandbox/dupre_frame_trace.tscn -- cannon 3000 9 timed breadth bounds-off summon-cycle
python3 tools/summarize_dupre_trace.py /tmp/summon-render.log
```

Use an empty output directory. The first command compares per-descriptor
cost across every legal root, then matches 60 reply attempts (including
paths, scores, witnesses and final choice), then compares legal coverage
at five seconds. Both arms use the live schedule, batch size and cutoff
setting. Timed moves are checked against an independent immediate-reply
audit. Cannon faces a ready Necromancer; Charge is a no-summon control.
The rendered cycle rotates idle, reference and reuse in the same window.
See [measurements](DUPRE_FIVE_SECOND_VERIFICATION.md#bone-pawn-opponent-replies).

### Does finishing one candidate produce a better move?

```sh
python3 tools/compare_dupre_live_schedules.py --godot /path/to/Godot --out /tmp/dupre-live-schedules
python3 tools/compare_dupre_live_schedules.py --summarize --out /tmp/dupre-live-schedules
```

Start with an empty directory. Seven distinct recordings, three five-second
trials per schedule per position, serial and alternating. Timed trials use the
real brain: normal root pruning, four-descriptor batches and summon reuse,
experimental quiescence cutoff off. Both see the same reconstructed history,
recorded seed/RNG and reply cap; the book is disabled. The two additional
midgame fixtures can be regenerated with `--refresh-midgames` from the local
recordings. Existing compressed inputs suffice to rerun the experiment.

The separate untimed comparison evaluates the full retained shortlist without
root pruning. Every verified timed choice must reproduce its score. Another
pass audits every legal move for actual terminal results and own king HP,
queens, net material and rooks after immediate replies. Floors can come from
different replies; do not turn them into a made-up board or win probability.
An incomplete reply is not a verification, and a different move in a trial
where focus never started is not evidence of a scheduling effect.

Selected-action audits additionally replay the exact path, retain a witness
for the net material floor and report enemy king HP. `summary.json` records
these outcomes for each pair. `edges.json` replays the first disagreement
on each position where focus actually started, at both of that pair's
reply-attempt counts. Identical reply caps control the boundary, not
the amount of CPU work. Resume an interrupted same-build run with `--resume`;
for a new build, start with a fresh directory.

### Time to the first useful opponent reply

```sh
python3 tools/profile_dupre_first_reply.py --godot /path/to/Godot --out /tmp/dupre-first-new
python3 tools/profile_dupre_first_reply.py --summarize --out /tmp/dupre-first-new
```

Four portable positions, desktop headless. Start in the game root with a
fresh output directory; nothing is written to the recordings. The probe
timestamps phase changes and actual cooperative suspend/resume events from
the start of `think()`. Wall minus waits is **active elapsed time**, not a
process CPU counter. First forcing reply means a valid, completed evaluation
of an opponent reply classified forcing; not a score for an entire root, an
attempt, or necessarily the move a human would care about. Missing evidence
is null, never zero milliseconds. Wraith and Minotaur have separate exact
root/reply witnesses selected by an independent all-immediate-replies audit.

Fixed-work detailed profiles (24 attempts) must reproduce the independently
traced reference, including scores, legal paths and candidate diagnostics.
Five-second profiles use the ordinary breadth scheduler with detailed timers
off. Look at three alternating plain/traced trials per case; do not compare a
fixed-work run's wall time to the deadline as if they were identical searches.
The summary retains phase clocks, per-reply timings, first-evidence timestamps,
incomplete attempts, screen state and audit floors. No phone measurements.

An additional offline `threat-scan` comparison runs every supplied position's
legal projections through the same inherited king-threat loop, original /
reuse / reuse / original. Reuse means one short-lived attack-position view
per read-only scan, never across moves. The driver checks every threat count,
enemy-piece call count and wrapper count before reporting the isolated timings;
these aren't a five-second search with reuse enabled.

### Dupre-only threat view: whole-turn A/B

```sh
python3 tools/compare_dupre_threat_views.py --godot /path/to/Godot --out /tmp/dupre-view-new
python3 tools/compare_dupre_threat_views.py --summarize --out /tmp/dupre-view-new
godot --path . --log-file /tmp/dupre-view-render.log tests/sandbox/dupre_frame_trace.tscn -- quarterly50 3000 9 timed breadth bounds-off view-cycle
python3 tools/summarize_dupre_trace.py /tmp/dupre-view-render.log
```

The headless comparison toggles only `--threat-view=off|on`, in the same
build. It writes to a fresh directory. Fixed-work pairs check every retained
root and each traced reply at 24 attempts, including exact path, score and
tactical witnesses. Three alternating five-second pairs per position time
the first completed forcing reply (missing replies are null); one additional
pair per position runs without tracing. The separate audit checks immediate
outcomes of every selected move and the Wraith/Charge witness lines. An
isolated pass compares every legal projection's threat count, enemy checks
and actual attack-view constructions on both paths.
The desktop cycle uses the Quarterly board with a fresh brain and fixed
seed, not a reconstruction of the recorded private history. Compare both
search coverage and frame times; neither is evidence of playing strength.

### Score-only quiescence leaves (Necromancer 42)

```sh
python3 tools/compare_dupre_leaf_actions.py --godot /path/to/Godot --out /tmp/dupre-leaves-new
python3 tools/compare_dupre_leaf_actions.py --summarize --out /tmp/dupre-leaves-new
godot --path . --log-file /tmp/dupre-leaves-render.log tests/sandbox/dupre_frame_trace.tscn -- necro42 3000 9 timed breadth bounds-off leaf-cycle
python3 tools/summarize_dupre_trace.py /tmp/dupre-leaves-render.log
```

Run from the game root with an empty headless output directory, then run
the rendered test separately. The full and compact arms both enumerate all
accepted paths/targets for each color. Only the final follow-up evaluator
can use compact batches; reply selection and tactical continuation
generation still require executable actions. Terminal leaves do neither.
The optional `--leaf-profile=1` timers are exclusive stage elapsed times:
compact mobility includes testing lethality while consuming the batches,
so compare mobility **plus** lethal across arms. Counts of `objects` are
materialized action-list entries, not a process-wide allocation counter.
Setup, quiescence resolution and frame waits are outside these timers.

### Compact attacker-query experiment

For the flat array vs. bitboard comparison, fixed-work parity gate, seven-second saved decisions, and rendered desktop command, see [Dupre: compact direct-attack queries](DUPRE_ATTACK_QUERY.md).
