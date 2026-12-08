# Replay performance telemetry

Schema-v2 `.crpggame` files retain compact per-AI-turn performance counters and
a derived match summary. Full search profiles and candidate diagnostics are kept
only around an explicitly flagged issue frame; clean exports omit them.

New turns count `refuted_root_candidates` separately from exact or alpha-beta
pruned roots; `refuted_outstanding_replies` counts their unexamined legal
reply slots, **not** simulations saved relative to a timed baseline. A detailed
candidate's `refutation` identifies a terminal root or the exact winning
opponent action (kind, piece ID, origin, target and path). As with other
simulation evidence, this assumes the restored RNG and modeled secondary choices.
Older recordings do not contain these counters.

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

Two fixed-cap trials use 48 leaves, six ordinary candidates (mandatory roots
can add more), and no time deadline. Three recorded-settings trials use the
production brain, without detailed profiling. Unlimited recorded time stays
unlimited; the external five-minute watchdog fails the trial rather than
returning a move. Extended mode removes the time limit but retains the
recorded reply cap. Compare actual work counts, not just configured caps.

The separate diagnostic trial logs all policy ranks, retained roots and tried
reply paths, including whether each evaluation finished. It also audits each
legal root and its immediate legal replies through the pure backend. Its
`floor` entries are independent minima for friendly king HP, friendly queens
remaining, and net material balance; different replies can realize each minimum.
Promotion/reaction choices use Dupre's existing policies and RNG, not all
possible choices. No-legal-reply positions without a terminal outcome and
unsettled branches are not proofs of safety. The audit is outside the decision
timer. Timing in this headless harness is not rendered FPS or device latency.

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
