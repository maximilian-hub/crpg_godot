# Dupré • When can he stop after finding a win?

[Roadmap](../../AI_ROADMAP.md) · [Planning sample](transfer.md) · [Shorter wins](finish.md) · 23 December 2026

## 3d.3h.2d · Why look twice?

On dev.297, Dupré could see a winning line in five primary actions well before seven seconds. It ended in an extra terminal check after a complete four-ply search. The old shortcut covered all the opponent’s primary actions in a three-action win when no further choices were needed. A defender with several possible summons or promotions could still keep him thinking until the deadline. On one trial the worker missed handoff and the controller's substitute gave up the forced win.

The [new verification pass](../../tools/dupre_engine/strategy/prover.patch) tries to settle that question immediately after a completed search predicts a win on the selected first action. For every legal reply and every opposing choice it must find at least one legal continuation ending in a real win by that distance. It can reuse moves as suggestions. A score, ordering heuristic or default response cannot discharge a branch. This first version declines a path if victory depends on Dupré answering his own additional prompt. Each subsequent player turn still searches the new board from scratch.

The [budget](../../tools/dupre_engine/strategy/protocol.json) covers all attempts for the same decision. Allow up to one quarter of ordinary effort so far, clamped between 64 and 65,536 extra resolutions. The original hard work limit, cancellation and clock still apply. If a proof expires, retain the last completed search. If cancelled, discard the whole decision. Only the standalone diagnostic emits the full branching evidence. The player receives the work and size of the proof and the normal move.

A proof in five credits a **win within five actions**. A four-ply search that includes a terminal check stays at four completed plies. The earlier [independent survival proof](transfer.md) establishes the minimum distance for the selected studies.

### Initial verification

The [comparison](../../tools/dupre_engine/strategy/validation.json) used the lab engine, the isolated change, the sanitizer build and Godot's pure referee.

- 237 supported positions. All corresponding completed search lines, bounds and scores matched before the new stop. Of the original 190 supported five-ply cases, only the two forced-pass split cases changed data. Each spent one additional unsuccessful resolution.
- 23 accepted strategies, including 17 of the 31 planning starts. The longest public example covered 12,231 terminal leaves and 2,455 opposing resurrection prompts. Both colors of the knight defense defeated the tempting short line but allowed a real win in five.
- The referee rejected all 92 damaged trees, including a missing defense, a bad choice, a truncated line or an extra continuation on each. Cutting the work allowance one command short withheld every new proof in both builds.
- A [sanitized clock test](../../tools/dupre_engine/strategy/interrupt.json) swept eight boards through 1,340 deadline expirations, 1,348 cancellations and 654 work cutoffs. Every clock and work interruption retained the last completed decision without a proof. Cancellation cleared the decision, work and evidence. The 90 direct verifier checks include both false three-action knight lines.

### Seven-second test

The [sealed replay](../../tools/dupre_engine/strategy/timed.json) used the same 31 solved setups in three orders at Maximum. Only the search library changed in the temporary lab controller. We compared with the previously recorded run on the same Mac. Time runs through the actual primary commitment. The two runs happened separately and laptop conditions can vary.

| First decisions | Reference | With verifier |
|---|---:|---:|
| Total for 93 decisions | 99.345 s | **9.107 s** |
| Median | 167 ms | 21 ms |
| 95th percentile | 6.888 s | 384 ms |
| Slowest | 7.087 s | 1.641 s |
| Seven-second overruns | 1 | 0 |
| Work, millions | 108.30 | 10.12 |
| Sum for the 15 public attempts | 82.988 s | 4.777 s |
| Sum for the 78 composed attempts | 16.357 s | 4.330 s |

**Retain this change for integration.** The 10.9× gain applies to this selected first decision on a board with a short forced win. Most of the old wait came from the five public positions. For example, the three new decisions on dev.297 took 66, 91 and 58 ms. The seven-action win on dev.296 took 1.29, 1.64 and 1.28 seconds. Across all 93 submissions the new shortcut applied 51 times. Another 27 used the existing three-action proof.

**One first action changed.** Dupré now played the winning move from d2 to e3 on the attempt that previously fell back to Ra7. All other first commands, prompt choices and settled states matched. The original 30 forecast and executed wins and the 26 successes under a different delaying defense held in every rotation. Four cases have no equally delaying alternative in the [resistance review](transfer.md#3d3h2e--account-for-every-miss). The remaining failure, [grant.0](grants.md), still required a different search decision.

With fresh turns and the extra defenses, the previous 669 commitments took 262.1 s and the new 672 took 64.4 s. Completing the formerly missed line produced three additional decisions. The new verifier was successful on 117 calls and spent 14,391 commands on 36 calls without a new proof. The longest actual submission in this broader trial took 4.10 s. One clean run cannot exclude OS stalls or other deadline failures.

The independent recheck reproduced 333 searches including 144 shorter caps. Godot confirmed 32 distinct new proof trees, 28 older certificates with 285 replies, 569 forecasts covering 1,482 actions and 110 separate setup, resistance and counterfactual strategies. Stopping at the first proof moves the comparison with one ply shallower to a different place. Do not compare the resulting larger count of newly visible ideas to the earlier nine as a gain in intelligence. The player already found them.

### Reproduce

Use the [archived lab engine](engine.md), the [strategy finder](../../tools/dupre_proofs.py) and the [frozen planning sample](transfer.md). Use external output paths. Keep the installed lab unchanged.

1. Build [the isolated verifier](../../tools/dupre_strategy.py) from the finish source. Run the [comparison](../../tools/check_dupre_strategy.py) and [sanitizer test](../../tools/check_dupre_strategy_interrupt.py).
2. Time [the real player](../../tools/time_dupre_strategy.py) with no competing test jobs. The first decisions are sealed before the fresh replies. The ordinary continuations are sealed before the independent referee looks for another defense.
3. Reconstruct the inputs, rebuild the referee questions and grade with [check_dupre_strategy_clock.py](../../tools/check_dupre_strategy_clock.py). Check the retained files with [test_dupre_strategy.py](../../tools/test_dupre_strategy.py).
