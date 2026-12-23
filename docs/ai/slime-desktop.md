# Dupré • Slime in the desktop sandbox

[Current work](current.md) · [Controller tests](slime-handoff.md) · [Rendered results](../../tools/dupre_native/slime_desktop/checks.json) · [Fast checks](../../tools/test_dupre_slime_desktop.py) · 22 December 2026

**Proceed to the opt-in packaging checks.** The rendered trial exposed one way to get stuck in Manual mode. The repaired candidate passed 19 scenarios, including six handoffs followed by another human move. At the time of this trial the installed preview still routed Slime to regular Dupré. Its local files had identical hashes before and after this trial. The [subsequent release](slime-release.md) enabled Slime in the opt-in preview. The native search, its scoring and the normal game are unchanged.

## Why the board stopped

On the mirrored release board, White's rook hit the loaded Black Slime King on e7. Black owed two Split placements and a release. White then owned the promotion of the released pawn. Manual Step ran White's CPU. Its reaction loop correctly declined to play for Black. Only automatic mode scheduled a response from Black. The board waited with no human highlights, Step disabled, Off disabled and no recorded move. The [earlier tests](slime-handoff.md) could request a response from the second CPU directly.

The [desktop candidate](../../tools/dupre_native/slime_desktop/preview.gd) asks an assigned experimental player in Manual mode to answer its own pending reaction if it has no primary action executing. It checks the live board, revision, controller generation and exact prompt again before answering. Each deferred response covers one choice. The CPU executing its own primary keeps its existing manual loop. This leaves the normal CPU scripts untouched.

The status panel now names the human side and pending choice. Each selection keeps the side from the request and the controller at commitment. A primary action credited to Dupré can contain both human and CPU choices. On the second-placement test the first Split belonged to experimental White, the next Split and release to human White, and the rook promotion to human Black. All four stayed in the same recorded frame.

## What the player could do

The [script](../../tools/dupre_native/slime_desktop/check.gd) used the actual sandbox scene, enabled button signals, board selections and controller clicks. It checked visible prompts, highlighted squares, the pending owner, committed options and an annotated JSON record round trip. We inspected rendered examples of Split, forced release, promotion, Raise Dead and both fallback labels. These were scripted interactions on one Mac. Mouse hit testing, long sessions and human judgment remain separate checks.

| Starting situation | Observed result |
|---|---|
| Black automatic rook against human White | White placed both Split pawns and released the captured pawn. Black promoted to a queen. |
| Off between Split placements | The test stopped Auto on a frame after placement one. Human choices completed placement two, release and rook promotion. |
| Off at the released pawn's promotion | White's human rook choice survived the scheduled answer. |
| Human rook against manual White | The experimental Slime answered all three reactions. Human Black chose a rook. |
| Off at the first Raise Dead after promotion | Black and then White chose legal squares. |
| Off at the mortar reaction on entry to Black's turn | White still owned both Split placements. |

All six games accepted another human move. Three stops were deliberately triggered at the exact prompt signal to exercise cancellation races. The between-placements stop used the normal animation interval. Auto locks the Manual button until stopped. Off transfers outstanding choices to the human.

Across 17 recorded primaries, **42 choices** survived the record checks. These were 20 Split placements, six releases, nine promotions and seven Raise Dead placements. Twelve were human and 30 came from the experimental controllers. Six mirrored Manual steps preserved the earlier move and choice sequences. The other two scenarios canceled active searches before any primary committed. Removing the CPU side on Slime 27 reached idle in 10.55 ms. Off on Mortar 119 reached idle in 10.33 ms, followed by Edit and Reset. Neither left a stale thought or move.

## Decision time and frame gaps

The Intel Mac ran Godot 4.5.2 with Intel Iris Graphics 6100 at 2560 × 1600, capped at 60 fps. All 14 supported experimental decisions finished five plies under seven seconds. The three public positions below used separate Think and Execute buttons. Outer Think includes the frame when the harness observed the prepared thought. Execution, presentation and time spent waiting for human choices are separate.

| Board | Outer Think | Simulated commands | Largest sampled gap during Think |
|---|---:|---:|---:|
| Black Slime 27 | 589 ms | 145,161 | 20.0 ms |
| White Quarterly against Slime 27 | 458 ms | 210,464 | 25.0 ms |
| White Mortar 119 | 1,555 ms | 758,160 | 22.3 ms |

Across 4,127 sampled frame intervals outside the regular Wraith control, the largest gap was 45.1 ms during the handoffs. None exceeded 50 ms. Samples exclude screenshot writes, setup and unsampled transitions. These timings give no estimate of win rate or sustained performance.

A [headless repeat](../../tools/dupre_native/slime_desktop/headless.json) matched all 17 primaries, 42 choices, six continuations and the worker's node and command counts. The longest separate Think took 1.01 s. Four of 9,834 headless intervals exceeded 50 ms, peaking at 177.3 ms during Slime 27 execution. Keep watching for intermittent stalls on longer runs.

The [constructed mixed case](slime-handoff.md#boundaries-and-fallback) showed **Emergency move** and **Unsupported**. The worker received zero depth credit. Godot completed two Split placements then Raise Dead. The [scheduled search work](current.md#mixed-reactions) covers all eight immediate and delayed controls. The example starts with a mortar already in flight alongside Slime and Necromancer. Its frequency in ordinary two-king play is unknown.

## Regular Dupré on Wraith 42

The sandbox correctly showed **Unsupported king** and **Using regular Dupré**. Of 145 sampled intervals, two lasted over 50 ms, peaking at 183.5 ms. The regular player reported 1.78 s of thinking despite a shortened 300 ms setting for the routing test.

The [separate probe](../../tools/probe_dupre_wraith_desktop.py) stopped after Think, before animation. In [two headless batches](../../tools/dupre_native/slime_desktop/regular.json), six direct selections of regular Dupré took 309–652 ms and six routed through the unsupported roster took 308–1,223 ms. In nine of the twelve, ranking alone exceeded 300 ms. The longest frame gap varied from 163.5 ms in the exploratory batch to 25.7 ms in the repeat. Both paths used the same regular CPU. The evidence identifies a budget overrun during move preparation. It does not establish why any individual rendered frame stalled.

The [regular brain](../../scripts/ai/dupre_ai_brain.gd) ranks actions and selects candidates before checking its main search budget at root preparation. Preserve a legal fallback and coverage of tactical obligations in a separate budget experiment. Compare both routes at normal settings before drawing conclusions about seven-second play.

## Reproduce

Use the Intel Mac and the [verified handoff output](slime-handoff.md#reproduce). From the project root, choose fresh temporary output directories. The [runner](../../tools/run_dupre_slime_desktop.py) stages both scenes and their caches there. It checks the original stall separately and leaves screenshots in the temporary directory. Omit the render flag to run headlessly.

```sh
python3 -B tools/run_dupre_slime_desktop.py --godot "$GODOT" --coverage "$work/coverage" --handoff "$work/handoff" --out "$work/desktop-slime" --render
python3 -B tools/run_dupre_slime_desktop.py --godot "$GODOT" --coverage "$work/coverage" --handoff "$work/handoff" --out "$work/desktop-headless"
python3 -B tools/test_dupre_slime_desktop.py --headless "$work/desktop-headless"
python3 -B tools/probe_dupre_wraith_desktop.py --godot "$GODOT" --handoff "$work/handoff" --desktop "$work/desktop-slime" --out "$work/desktop-wraith"
python3 -B tools/test_dupre_slime_desktop.py
```
