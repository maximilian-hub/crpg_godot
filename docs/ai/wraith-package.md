# Dupré • Rehearsing the seven-king desktop release

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#wraith) · [Trial data](../../tools/dupre_native/wraith/package/checks.json) · [Fast checks](../../tools/test_dupre_wraith_package.py) · 22 December 2026

**Complete in isolation · 3d.3e.3d.3 · Package and verify rollback**  
**Next · 3d.3e.3d.4 · Opt-in Wraith activation and play guide**

**Proceed to opt-in activation.** The signed seven-king preview passed in a fresh project, including the return to the previous signed release both headlessly and in a window. Max's [six-king preview](desktop-preview.md), launch command, ordinary sandbox and campaign defaults remain unchanged.

## What changed

The [packager](../../tools/dupre_wraith_package.py) reconstructs the [tested candidate](wraith-display.md) and checks both the staged build ID and the worker bytes before signing. It keeps the ordered reaction controller, pursuit after promotion, verified wins and the Wraith heading together. The scene resolves its scripts from the package directory. The Intel Mac library links only to system libraries and ships with the cJSON license. The signature is local and ad hoc. This rehearsal covers the Godot 4.5.2 editor on this Mac. Distribution, campaign integration and mobile builds remain separate.

Two preparations produced the same release ID, `36fed8f51589…`. The ID is the digest of a manifest covering 11 packaged files, 118 game inputs, the Godot version, the rules, the tested worker and its dependencies. The installer checks the signature and manifest. The [Godot loader](../../tools/dupre_native/wraith/package/runtime.gd) checks the engine and file digests again before loading the worker. These checks catch accidental mismatches. They assume a trusted local project.

## Could a broken preview strand the player?

The [rehearsal](../../tools/run_dupre_wraith_package.py) independently imported a temporary project and copied in the existing signed six-king release. It changed only the scene path in that project's experimental launcher, replacing the file atomically. The six-king release and its active pointer stayed intact.

- A missing library, the signed six-king library substituted for Wraith, a changed extension configuration, a missing license, a changed manifest, a changed controller and a changed chess rule all failed validation. Godot independently refused all seven cases before loading native code. Regular Dupré remained available. The intact package loaded.
- Removing the extension configuration **after** validation made the actual launcher start with the preview disabled. The switch detected the failed startup, restored the previous launcher byte for byte and started release `13b7a3dfae19…`. A later attempt with the intact package worked. The ordinary sandbox characterization passed with both releases on disk.
- Recovery runs while the switch process is alive. A power loss after replacing the launcher could still leave the new scene selected. Keep an independently usable return path to the original launcher during activation.

## What counted as a play test?

The launcher check started Godot and required the exact ready marker. Separate scripted sessions used the packaged scene, sandbox controls, board input handlers and record codec. The [independent check](../../tools/dupre_wraith_package_checks.py) compared the decisions with the previous desktop trial and used Godot to replay the moves, prompt answers and forecast lines. No human games or sealed tests entered this rehearsal.

The first window run finished the 23 Manual Step decisions and reached the Raise Dead handoff. It hit the controller test's four-minute timeout after other windows had been in front. The capture helper waits for Godot to draw a frame. One gap between saved screenshots was 166 seconds. This is consistent with a covered window, but the log cannot establish the cause. The launcher reverted successfully. We kept the interrupted run separate and repeated the window pass from the beginning.

The headless run and full window repeat each passed **14 controller scenarios**. Both matched the earlier trial on all 25 moves in those scenarios, including who chose each answer. The Wraith followed the promoted rook in both colors after the human changed Dupré's planned knight. Human takeover worked at the second Split and the first Raise Dead. Reset cleared the old result during both blink and fade. Interrupted searches reached idle in 12.6 ms and 7.9 ms in the window. Canceling just before a reply arrived or with a completed thought on display left no executable stale move.

Together the two groups of tests supplied 48 primary moves and 18 prompt answers per mode. Independent Godot replay checked those plus 66 distinct forecast lines covering 176 actions in each mode. The moves and forecast transcripts matched across modes. The [archive](../../tools/dupre_native/wraith/package/checks.json) contains the two complete runs.

## How long did moves take?

Time runs from Manual Step through primary commit. Prompts and animation after commit are separate. The settings were five plies, seven seconds, book off and no fixed work cap on ordinary searches. The window ran at 2560 × 1600 with a 60 fps cap. These are single observations on the same Mac.

| Position | Headless | First window run, interrupted later | Window repeat |
|---|---:|---:|---:|
| Wraith 43, five plies | 378 ms | 1,088 ms | 670 ms |
| Fork 14, five plies | 390 ms | 332 ms | 638 ms |
| Wraith 42, five plies | 269 ms | 259 ms | 588 ms |
| Mortar 119, five plies | 1,438 ms | 1,246 ms | 2,472 ms |
| White wins through consecutive passes, five decisions combined | 718 ms | 839 ms | 999 ms |
| Black wins through consecutive passes, five decisions combined | 460 ms | 641 ms | 896 ms |

All 18 ordinary worker decisions committed within seven seconds in each mode. The other five checks kept their distinct outcomes. An unsupported reaction during a forced pass and an artificially expired request prompted emergency moves. The deadline move still lost the [White ambush](wraith-readiness.md). A zero-work worker reply won it with the unverified fallback label. Giant 22 and Queen 20 used regular Dupré and took 7.016 s and 7.032 s on the window repeat.

## Automatic play and frame pacing

Both automatic wins required five fresh searches, at depths 4, 3, 3, 2 and 1. The two Manual Step controls that let the defender recover returned to five plies and dropped the win claim. In the window the [Auto clock](../../tools/dupre_native/wraith/package/takeover.gd) measured 0.682 s for White and 0.529 s for Black across the five intervals from thinking to commit. Through final settlement, the endings lasted 13.93 s and 13.83 s. Roughly 13.3 s each went to play outside the decisions.

The longest frame intervals in the completed window run were 36.2 ms during ordinary Manual Step searches, 34.3 ms during later settlement, 26.2 ms during Auto decisions and 32.7 ms elsewhere in the two Auto endings. Sampling excludes setup and screenshots. Headless settlement still saw four gaps over 50 ms, peaking at 96.7 ms. Preserve the [earlier desktop spikes](wraith-display.md) for longer testing.

This measures release behavior on known positions. The two constructed victories do not establish a broader speedup, representative depth, M4 progress or human win rate. Wraith 42 still grades immediate safety only.

## Reproduce

Use the original [six-king installation](desktop-preview.md) and the worker and verified-win directories from the [readiness instructions](wraith-readiness.md#reproduce). Set `GODOT` to the tested editor executable. Run from the project root. The second command requires a desktop session and continues in the first command's temporary project. Leave the test windows visible until they close. To repeat an interrupted window run, preserve the incomplete `rendered` directory under another name before running the second command again.

```sh
work="$(mktemp -d)"
python3 -B tools/run_dupre_wraith_package.py --godot "$GODOT" --worker "$WORKER_RUN" --wins "$WINS_RUN" --out "$work/trial"
python3 -B tools/run_dupre_wraith_package.py --godot "$GODOT" --worker "$WORKER_RUN" --wins "$WINS_RUN" --out "$work/trial" --render
python3 -B tools/test_dupre_wraith_package.py
```

The last command checks the archived evidence without a local package or a Godot process. The full run writes new evidence under `$work/trial` and leaves the project's preview selection alone.
