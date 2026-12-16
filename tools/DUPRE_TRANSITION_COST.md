# M5: where the time to Ba6 and Qxg4 goes

This is a cost profile of the **offline depth challenger**, not the production sandbox brain. We kept the full move set, tactical order, distance scorer, rules and choice policies fixed. Both arms finish the required depth, with no clock, reply cap or previous-line hint. Search time excludes import, startup, replay, grading and writing the report.

## What is timed

The headless exam installs a non-serialized collector on its private root only when asked. Ordinary games do not enable these timers. Each simulation still calls the same backend and rule functions. The report separates:

- Generating the list for search; classifying the actions (including describing each one and scoring its tactical priority); sorting it.
- Leaf evaluation and the conversion of the chosen descriptor back to a native action.
- Validating the submitted move's path or active target, cloning the state, and applying the command. The copy timer includes a nested measurement of cloning and indexing pieces.
- Choosing promotion/reaction options versus applying the chosen option. The inclusive primary and choice-core times are also retained.
- Finishing the action, including a separate first-legal-action probe that decides whether the next player must pass. This is not the caller's search-list generation.
- Resolver overhead and the remaining search/traversal time. Residuals include object release, bookkeeping and timer overhead; none is identified as GC or copying by subtraction.

The ledger subtracts nested spans before adding percentages. Its checks are specific to these fixtures: one primary core call per transition, one state copy per core command/choice, no nested Socratic action, no extra root pass. Do not sum raw inclusive timers, or use this decomposition unchanged for an arbitrary king/evaluator. The probe snapshots and detaches before it replays each completed line.

## Results — three pairs per frozen board

| Exclusive share of measured search | Cannon 158, depth 4 | Wraith 42, depth 3 |
|---|---:|---:|
| Generate search lists | 6.1% | 4.4% |
| Classify/describe/prioritize all listed moves | 16.5% | 15.8% |
| Sort lists | 2.5% | 1.6% |
| Score leaves | 16.6% | 21.7% |
| Convert selected descriptor | 1.4% | 1.1% |
| Validate submitted primary command | 6.6% | 4.4% |
| Copy state (including piece cloning/indexing) | 17.3% | 19.4% |
| Choose a secondary option | 0.8% | <0.1% |
| Probe for a legal move at turn entry | 8.5% | 9.9% |
| Other turn finishing | 6.9% | 7.8% |
| Remaining core application/settling | 7.7% | 5.4% |
| Resolver glue and search remainder | 9.3% | 8.6% |

Shares pool elapsed microseconds across the three profiled runs, then round. Piece cloning/indexing alone took **14.0% / 15.6% of whole search time** (included in copying above). Cannon made 19,441 primary transitions and settled 257 Raise Dead choices; Wraith made 3,989 and settled 12 promotions. That is 19,698 / 4,001 copies respectively. Choosing an option isn't the same as applying it; the latter's copy, turn finishing, and core costs are already in the other rows.

All twelve searches agreed on the native predictions and work. Median time with the extra counters **off** was **22.17 s for Ba6** (1.14 ms per primary transition including search and evaluation), **6.55 s for Qxg4** (1.64 ms). With counters **on**, 24.49 / 6.46 s. Paired elapsed changes: Cannon +7.5%, +10.5%, +1.0%; Wraith −14.3%, +39.3%, −1.4%. Wall-clock noise on this Mac is large compared with the instrumentation on Wraith: the negative median is not a speedup, and the phase shares are estimates, not CPU cycles or release/device guarantees.

At unchanged work Cannon needs ~3.17× throughput. Even making every state copy free would buy only ~1.21× on Cannon (~1.24× on Wraith), assuming the other costs stay fixed. Don't fund a copy-system rewrite, remove authoritative validation, or port only descriptor conversion on this evidence.

## Next experiment: try a known refutation before paying to rank the whole list

A separate, untimed census reproduced the identical search signature. Across all iterations, Cannon expanded 2,399 move lists, fully ranked **115,177** legal action occurrences and simulated **19,441** of them: **83.1%** were not visited. Wraith expanded 313 lists, ranked **18,615**, simulated **3,989**: **78.6%** not visited. An unvisited move is not necessarily irrelevant; ranking all moves helps alpha-beta find cutoffs. These are *not* estimates of recoverable runtime.

Test one offline change: at sibling nodes, try a previously cutoff-producing reply for that actor/ply **only if its entire path/identity matches the current authoritative legal list**. Generate the native list normally. Defer classifying/sorting the rest until needed. If the hint doesn't cut off under the current window, search the remainder in the normal order, skipping only the already tried exact action. No stored scores, no unsound pruning, no free proof at the root. Unlike previous-line-first, this targets many sibling nodes, not a single principal line. Count legal hint matches, actual early cutoffs, classifications avoided, total transitions and wall time; require exhaustive value/optimal-root parity, honest timeouts and better time to the graded move. Discard if the cost of lousy hints outweighs savings. Skipping all classification and sorting alone still wouldn't reach Cannon depth four in seven seconds: only a material reduction in simulated work as well could move it that far.

Full [paired scorecard](dupre_transition_cost_results.json). Classic (51), Necromancer (144), Dupre Cannon (6) and Dupre Wraith (7) characterization checks passed with the probes disabled. The Classic and Necromancer scenes reported object/resource cleanup warnings on exit. No AI policy, rules, shipping search defaults, presentation or platform split changed; this is diagnostic evidence, not a newly achieved speedup.

## Reproduce

Follow-up: [sibling-reply ordering results](DUPRE_SIBLING_ORDER.md). The matched Cannon search nearly halved its simulation count, but the paired seven-second decisions did not improve.

```sh
python3 -B tools/profile_dupre_transitions.py --godot "/path/to/Godot" --out /tmp/dupre-transitions-new
```

Use a fresh directory and run serially. Three adjacent on/off pairs per position alternate order. The harness compares frozen board digests and prior reference decisions, checks a signature of **every iteration's native line, value, nodes, leaves, transitions and cutoffs**, all final root values/bounds and witnessed lethal replies. The exam verifies legal line replay and that the original position and RNG are unchanged. The full raw outputs remain in the chosen directory.
