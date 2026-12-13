# How often does alarm recovery matter on ordinary one-HP turns?

Follow-up to the [Cannon rescue experiment](DUPRE_ALARM_RECOVERY.md).
The reference is the existing offline **single-proof reserve**; the challenger
is that same reserve with recovery. Neither is the production brain. No search
code, weights, triggers, limits, or king mechanics were changed for this test.

**Decision: keep recovery offline.** One genuine save, two already-surviving
moves rechecked, no switches elsewhere. The save was a different defense in
the same recorded Cannon endgame as the development example. That supports
the mechanism, not yet a general gameplay rollout. [Per-decision results](dupre_alarm_frequency_results.csv)
and [frozen cohort](dupre_alarm_frequency_cases.json).

| Seven-second decisions | Eventual winning side | Eventual losing side | Total |
|---|---:|---:|---:|
| Sampled turns | 4 | 12 | 16 |
| Reserve examined a suspected forced loss | 0 | 5 | 5 |
| Proved loss on the nominated root; recovery activated | 0 | 3 | 3 |
| Ordinary choice already answered that threat | 0 | 2 | 2 |
| Ordinary choice also refuted; validated replacement | 0 | 1 | 1 |
| Incomplete reserve proof or unfinished recovery | 0 | 0 | 0 |

Two of the five initial probes found escapes, so recovery never ran on those.
“Inactive” doesn't imply a safe board. Ordinary search still used its
non-recovery fallback on five of the 16 decisions.

| Activation | Incremental recovery work | Independent outcome through two opposing turns |
|---|---:|---|
| Slime 194, 200-turn game | 64 resolutions | Kept d8–d7; survived all 54 setups. |
| Cannon 156, laptop Necromancer opponent | 152 | Switched Bf1 → Kf8; only the new move survived all setups. |
| Slime 130, Brent's first win | 39 | Kept d7–f7; survived all 43 setups. |

Twenty paired comparisons ran (16 timed, four fixed-work), **40 decisions**.
The reserve itself spent 361 proof resolutions in the timed challenger runs;
recovery added 255, all on the three activated turns. Of those, 152 went to
the switch and 103 confirmed unchanged choices. In the four mirrored
fixed-work pairs the ordinary reply visits matched exactly; the increment
was again exactly 255 resolutions. None of the three activations ran out of
room at either tested limit. This does not replace the earlier timeout tests.

Across the 16 headless turns the arms took 70.70 s and 72.28 s in total
(4.07 s and 4.68 s median). These are independent once-per-arm wall clocks,
not isolated recovery costs: variable headless throughput affects even the
unchanged decisions. In the three timed activation pairs, the total elapsed
difference was only +181 ms, despite the 255 extra resolutions. No per-step
speed, frame-pacing, device, or win-rate claim follows.

## What was sampled

The 25 exports contained 18 completed gameplay segments. Assign the result
from the terminal frame of the same uninterrupted segment, not the filename or
the last frame after a sandbox edit. We found 201 recorded non-book Dupre
decisions with the acting king at one HP and a recorded random-generator state:
165 by the eventual losing side, 36 by the eventual winning side.

Exclude the last five half-moves of each segment, the explicitly flagged
frame, the named review/fallback/quality/alarm cases, and duplicate serialized
pre-move boards. That left **134 losing-side and 31 winning-side turns**.
Hash the *pre-move board*, not the recorded choice or any search measurement.
Take one turn per recording/outcome; allow a second winning-side turn only
if at least six half-moves apart. Freeze the list before running either arm.
This gives **16 positions, 12 recordings, nine king types**: 12 losing-side
turns and four winning-side turns. It is a game-balanced convenience sample,
not an estimate of how often this happens in all sandbox games.

Two winning-side turns are Necromancer's from a game Dupre finished; the
other two are Quarterly's from a game where the human resumed control and
won. They really were Dupre decisions, but not four independent CPU wins.
Some boards are near earlier studies in the same game. They are unused
positions for this experiment, not a holdout of entirely unseen games.

### A changed move that the independent audit confirmed

At frame 156 of the laptop Necromancer–Cannon game, the reserve proposed Bf1.
After **Bf1 Qb8**, every one of Black's 12 answers loses. Recovery found
**Kf8** instead: if White plays Qb8, the bishop can block with **Be8**.
The independent check went beyond that particular threat: Kf8 had an answer
to all **27** legal White setups at the tested horizon. Both the seven-second
and the fixed-work comparisons found the same switch, for **152** extra
authoritative resolutions (462 → 614). The timed pair happened to finish
at 2.61 s versus 2.56 s; the method did more work, not faster simulation.

This is a new move on a preselected position, but it is only **two half-moves
before the original Ba6 example**, with the same queen threat in the same
game. It shows the rule can recognize that motif on a different board, not
that it has transferred to a different match or type of danger.

## How the comparison works

Each arm replays the same pre-move position, captured RNG and reconstructed
own history, with the book off, seven seconds and the ordinary 4,096 work cap.
Neither gets a recorded move, setup, source name, or outcome. Arm order
alternates; processes run serially. The first case is also a fixed-work
control. Any proved loss in either arm or cross-arm move difference triggers
another pair with the clock disabled and the same 1,100-resolution ceiling.
Fixed work means the same *ceiling*, not extra work after reaching it.

The causal question is whether recovery changed **its own incumbent**. Two
independent seven-second runs can choose differently just by finishing a
different number of ordinary replies. The independent untimed audit checks
actual recovery certificates, and challenges both moves from any disagreeing
pair (or real switch) through the next two opposing turns. It stops on a
refutation or complete coverage; neither survival at this horizon nor the
recorded game's result proves the new decision would win the game.

**Next:** use new, unflagged complete games as a prospective holdout rather
than searching these endings for more favorable frames. Keep normal settings
and save wins as well as losses when Dupre's king spends a few turns at one HP;
ideally Dupre controls that side through the finish. No need for a visible
blunder. Run the frozen comparison before tuning. A confirmed save in a
different game/threat family, with no audited regressions and affordable
rechecks, would justify discussing a sandbox-only opt-in. Until then, this
need not hold up unrelated AI work.

## Reproduce

From the project root, use a fresh output directory and a Godot 4.5.2 executable:

```sh
python3 -B tools/study_dupre_alarm_frequency.py --godot "$GODOT" --out "$RESULTS" \
  --manifest tools/dupre_alarm_frequency_cases.json
```

Omit `--manifest` to draw a new cohort from the then-current saved matches.
The archived manifest pins board hashes. Raw output includes each blinded
fixture, trial telemetry, action/path details, triggered audits and a CSV.
