# Dupré • Wraith in the desktop sandbox

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#wraith) · [Trial data](../../tools/dupre_native/wraith/display/checks.json) · [Fast checks](../../tools/test_dupre_wraith_display.py) · 22 December 2026

**Complete offline · 3d.3e.3d.2 · Controller and rendered checks**  
**Next · 3d.3e.3d.3 · Package and verify rollback in a disposable project**

**Proceed to packaging checks.** The Wraith worker passed controller changes, restarts and the rendered move tests. Keep the [installed six-king release](desktop-preview.md) active until the separate signed package passes those checks. No live brain, search limit, game rule, launcher or installed library changed.

## How long did the player wait?

The [clock](../../tools/dupre_native/wraith/display/clock.gd) runs from Manual Step to the board accepting the primary action. The player can still see animations or have choices to make afterward. Each row is a single rendered pass on the Intel Mac running Godot 4.5.2 at 2560 × 1600 with a 60 fps cap. The native limit is five plies and seven seconds, with the opening book off and no fixed work limit unless specified.

| Rendered decision | Worker result | Time to commit |
|---|---|---:|
| Wraith 43 | Queen a7 takes f7, five plies | 845 ms |
| Fork 14 | Queen d8 takes c7, five plies | 571 ms |
| Wraith 42 | Bishop b4 hits e1, five plies | 410 ms |
| Mortar 119 | Five plies | 1,514 ms |
| White's third decision after repeated passes | Earlier Wraith worker, four plies | 6,965 ms |
| Same decision with win verification | Three plies and verified victory | 109 ms |

The same White decision [previously ran 17 ms late](wraith-wins.md). It finished within budget on this pass. Across each full five-action victory, cumulative waits fell from 27.925 s to 1.059 s for White and from 27.882 s to 0.598 s for Black. Both workers played the same moves, and the candidate used a fresh search at each step. When the defender's stun wore off early, both recovery controls reached five plies with no win claim.

These two constructed endings remain the only qualifying starts in the [earlier 511-position survey](wraith-wins.md). Keep depth, pacing and strength separate. [Wraith 42](wraith-readiness.md) still measures immediate safety. Its queen trade remains open, along with the longer queen bait losses.

## Who actually moved?

The [controller exercise](../../tools/dupre_native/wraith/display/controls.gd) passed the same 14 scenarios headlessly and in a window. It drove the real sandbox controls and board input handlers. No human test games or sealed strength positions were used.

- **Search interrupted.** Dropping White during Wraith 43 and stopping Black before a reset on Fork 14 left no thought, action or pending AI attribution. The rendered worker was idle after 7.4 ms and 11.2 ms. Separate cases removed control just before a ready reply was collected and after Manual Think displayed a reply. Neither old reply could execute. Restoring control required a fresh Think and Execute.
- **Playing either color.** Two Wraith mirrors used human input as White and as Black. Dupré returned control to the correct side. The 25 moves across all 14 tests and the controller attribution for each choice matched between modes. In each completed scenario the first and last decisions were flagged on the same game record and checked through the save codec.
- **Taking over a promotion.** In both colors the human chose a rook after Dupré planned a knight. The Wraith followed the new rook's ID. Manual Step then used the resulting position. The saved primary belonged to the worker and the promotion to the human.
- **Multiple reactions.** Off transferred control on the second White Split or on the first Black Raise Dead. All remaining placements went to the human. Each of the two White and two Black answers kept its own owner. The resulting boards matched the independently checked [impact order](wraith-readiness.md).
- **Restart and repeated passes.** Reset during the blink and during the fade cleared the previous result and animation. Automatic play required five distinct search requests and five commits in each ending. No stale move, result or answer survived.

## Where the deadline matters

During headless testing, another Godot test was running alongside the earlier Wraith worker. A 136.6 ms frame gap near the end of White's fourth search coincided with an actual deadline fallback at 7.068 s. The emergency rook move happened to preserve the win. Keep this as a stress observation. The isolated rendered run finished all ten earlier-worker decisions inside the limit. These runs differ in both rendering and load and cannot establish the cause of the delay.

The candidate had no unexpected emergency moves. The constructed forced-pass mortar still produced **Emergency move · Unsupported**. Expiring a ticket before submission showed **Emergency move · Deadline**. A zero-work reply showed **Test · 0 ply · Unverified Fallback**. The expired move lost the White ambush and the zero-work reply won it. Retain [the broader reserve tests](wraith-worker.md#which-player-actually-chose-the-move) before changing the policy.

The signed six-king preview still handed Wraith 42 to regular Dupré, taking 7.029 s. The seven-king candidate handed Giant 22 and Queen 20 to regular Dupré, taking 7.016 s and 7.040 s respectively. Those two decisions included three gaps above 50 ms with a maximum of 82.9 ms. Track regular CPU preparation and the shared handoff margin separately.

## What the screen showed

The 18 normal candidate searches in Manual Step included all three recorded Wraith boards, Mortar 119, ten consecutive decisions, two recovery positions and both impact orders. All committed within budget. During these searches the 321 sampled frame intervals had a median of 16.7 ms and maximum of 33.0 ms. Counting the return frame includes the first display update after submission. Separate intervals later in the Step sequence peaked at 34.2 ms across the panel. Screen captures, setup and the transitions between scenarios are outside these samples.

The two rendered Auto endings contained three gaps over 50 ms in 1,673 intervals. The longest reached 92.0 ms. Those measurements combine decisions, handoff, effects and settlement. A [follow-up trace](../../tools/dupre_native/wraith/display/automatic.gd) repeated the endings in both orders and marked thinking, return, primary commit and settlement on every move.

| Four automatic endings | Sampled frame intervals | Over 50 ms | Largest gap |
|---|---:|---:|---:|
| Any overlap with thinking through commit | 234 | 1 | 52.5 ms |
| Outside those decisions | 3,176 | 0 | 18.2 ms |

The one longer frame began about 0.31 s into the first search. The 92 ms pause did not recur. The trace cannot identify what caused the earlier pauses. Retain this check for the signed package. Investigate recurring spikes before attributing them to search.

**The largest remaining wait in these endings was outside the thinking budget.** The five moves took 13.82–14.95 s from the start of observation to final settlement. Their combined decision times ranged from 0.54 to 1.66 s. About 13.3 s per ending went to the rest of play including attacks, passes and presentation. Faster engine search alone has limited leverage there. Keep normal animation speed in comparisons. Any change to presentation is a separate design decision.

The first temporary scene inherited the Slime release title. A [separately identified revision](../../tools/dupre_wraith_display.py) changed the heading and startup log text to Wraith, preserving the worker and rules. We checked the board and status captures for a normal move, the refused continuation, zero work and a regular fallback. The panel showed the correct player and reason. On the Wraith 43 capture, the existing Match Insights panel partly covers the lower-left side-to-move control at this resolution. Keep that sandbox layout issue separate from move attribution.

## Reproduce

Use the same installed preview and external inputs as the [readiness trial](wraith-readiness.md#reproduce). Run each command from the project root. The two short follow-up runs use the existing screen directory and create fresh subfolders. The [grader](../../tools/run_dupre_wraith_display.py) independently replayed 144 primary actions and 36 prompt answers, then checked 66 distinct forecasts covering 176 actions. Each run retains timing samples and screen captures outside the repository. The archive keeps decision summaries, frame statistics and hashes. The initial headless tests included concurrent work. Repetitions compare controlled outcomes and allow timing variation.

```sh
work="$(mktemp -d)"
run_wraith_desktop() {
    python3 -B tools/dupre_wraith_display.py --godot "$GODOT" --worker "$WORKER_RUN" --wins "$WINS_RUN" "$@"
}
run_wraith_desktop --out "$work/trial"
run_wraith_desktop --out "$work/screen" --render
run_wraith_desktop --out "$work/screen" --render --labels
run_wraith_desktop --out "$work/screen" --render --frames
python3 -B tools/run_dupre_wraith_display.py --godot "$GODOT" --worker "$WORKER_RUN" --wins "$WINS_RUN" --headless "$work/trial" --screen "$work/screen" --out "$work/review"
python3 -B tools/test_dupre_wraith_display.py
```
