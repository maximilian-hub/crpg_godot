# Dupre: decisive replies, desktop sandbox

Question: when a timed choice is poorer, was the better move absent, was its punishment examined too late, or did the fallback fail to use available evidence? This study measured the original desktop rollout. Since M2, compact masks and paired rescue are brain defaults on all hosts. Use the offline comparison arms, not sandbox inspector switches.

## Diagnostic panel

For each settled board, restore the recorded RNG and reconstructable history (book off). Compare seven seconds with the same normal search allowed to terminate with **neither** clock nor reply cap. Preserve policy reactions, shortlist, and pruning. Separately replay all immediate replies to every shortlisted root; join only completed search slots to the audit by piece ID, kind, origin, target and full path, including multiplicity. An audit is not extra evidence for the running AI; an uncapped choice is a reference, not ground truth.

| Position | Seven seconds / completed search (before scheduling change) | Where the difference comes from |
|---|---|---|
| Wraith 42 | Qxg4 (fallback, 23 replies) / Qe5 (665 replies, 75 s) | Both queen moves and the tempting bishop hit made the shortlist. On the hit, the dangerous g4xe6 reply was **first overall**, committed at 2.53 s. In the audit it loses the queen; both queen moves preserve her. At 26 completed replies the old fallback nevertheless chose the bishop hit. |
| Necromancer 42 | Kg7 (fallback, 35 replies) / Be6 (523 replies, 101 s) | Both were shortlisted. The c1xh6 capture giving the worst immediate material balance was seen by 1.76 s for Kg7 and 2.37 s for Be6. Both had cleared their four forcing replies without a severe warning. The fallback prefers a material obligation over an ordinary policy move; Be6's worst immediate balance is one pawn better, with the same king HP, queen and rooks. Not an overlooked winning reply. No general fallback reweighting on this one example. |
| One-HP Minotaur 44 | Ka1 verified / Ka1 verified, 42 replies in either run | Natural completion before the clock. All 29 immediate replies after Ka1 preserve the king. The board is the pre-move frame from the player's Wraith vs. Minotaur win **for Dupre**. |

## The one change

The Wraith case alternated with how far through a breadth round the deadline fell. In the recorded 26-reply reference the hit had **three** forcing replies and the rescue only **two**; the existing fallback correctly refuses to substitute a less-examined rescue. A few slots earlier (23) it played Qxg4. Merely prioritizing the enemy queen capture would not help: it was already first.

Keep the first round unchanged. After that round, only if Dupre already witnessed a qualifying material loss from a low-value king hit, and has a ready non-losing rescue capturing that same attacker, exchange those two roots' *visiting slots* for subsequent forcing rounds. At most one pair, no extra turns in the queue, no reordering within either reply list, no change to exhaustion/pruning, root identities, or scoring. The same fallback evidence thresholds apply. No witness, no change. Neither a fully verified move nor an immediate lethal win can be replaced by this timeout rule. Enable this narrow scheduling trial only for desktop sandbox Dupre.

In the same 26-reply regression, the modified order chooses Qxg4 and explicitly reports an unverified decision. The full runs retained the exact same chosen moves, root scores/statuses, and per-root reply sequences. Wraith used 4,394 resolutions and 8,776 legal generation passes in both completed runs; Necromancer used 4,737/9,464 and Minotaur 116/218. Neither control changed even the interleaving of replies. This addresses a timeout boundary, not a claim to have found a better move than a completed search.

## Desktop decision gate

Follow-up: [Wraith evaluation isolation and repeat frame gate](DUPRE_WRAITH_LEAF_TAIL.md). The measurements below are the **initial**, smaller comparison.

The initial gate kept paired rescue off; the follow-up first enabled it on desktop (now shared since M2). Across the initial two rendered Wraith launches (off/on/on/off in each), the reference saved its queen 2/4 times; the paired screen saved it 4/4, including a direct 25-reply comparison. The ordinary reference picked the bishop hit at 25 and 122 covered replies — more work alone doesn't fix this. All eight selections were still explicitly unverified.

Frame parity was not established: median of per-run p95/p99 frame intervals was 27.18/37.08 ms reference vs. 27.40/41.22 ms paired. Median longest uninterrupted AI interval was 45.89 vs. 55.01 ms; the worst paired run had a 112.02 ms slice with 109.54 ms in extension static evaluation, not in the slot swap. Four trials per arm cannot establish causation or equivalence. Before enabling the fix by default, isolate those long evaluations and repeat the window gate with controlled device load. The sandbox reported its usual resource-in-use warning at exit after all traces were written; no Android test was run.

## Reproduce

```sh
python3 -B tools/trace_dupre_decisive.py --godot /path/to/Godot --out /tmp/decisive-before --pair-screen off
python3 -B tools/trace_dupre_decisive.py --godot /path/to/Godot --out /tmp/decisive-after --pair-screen on
python3 -B tools/trace_dupre_decisive.py --out /tmp/decisive-after --compare-to /tmp/decisive-before
godot --headless --path . tests/headless/dupre_major_exchange_characterization.tscn
godot --headless --path . --script res://tests/sandbox/dupre_desktop_rollout.gd
godot --path . --log-file /tmp/decisive-window.log tests/sandbox/dupre_frame_trace.tscn -- wraith42 3000 4 timed breadth bounds-off pair-cycle
python3 -B tools/summarize_dupre_trace.py /tmp/decisive-window.log
```

Run clocks serially; don't interpret differences in raw reply counts across sessions as a speed gain. The render comparison uses masks on both arms and compares only scheduling (off/on/on/off), fresh brains, fixed seed. For existing trace output use `--out DIRECTORY` without `--godot`. Original Wraith and Minotaur recordings required.
