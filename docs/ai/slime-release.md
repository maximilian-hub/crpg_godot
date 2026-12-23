# Dupré • Six-king desktop preview

[Play guide](desktop-preview.md) · [Roadmap](current.md) · [Evidence](../../tools/dupre_preview/slime/checks.json) · [Fast checks](../../tools/test_dupre_slime_release.py) · 22 December 2026

**Historical six-king release.** The [Wraith release](wraith-release.md) now owns the desktop launcher. Use the [current rollback command](desktop-preview.md#return-to-six-kings) before following the older five-to-six switching instructions below.

The opt-in preview on Max's Intel Mac now accepts Slime alongside Classic, Cannon, Necromancer, Arakne and Quarterly Initiative. It uses the original Slime worker, the [guarded CPU](slime-handoff.md) and the [Manual mode repair](slime-desktop.md). The normal sandbox, campaign, native scoring and seven-second budget are unchanged. There is still no opening book in Dupré Test.

## What changed at the board

In Manual mode an action can leave the next choice with a different player. The [new scene](../../tools/dupre_preview/slime/preview.gd) dispatches a response to the CPU actually assigned to that side. A deferred answer verifies the player, brain, generation, board revision and exact pending prompt. If a human owns the prompt the status panel shows the side and choice. Each answer records the side and the controller. A saved experimental decision carries a release identifier that covers the controller files as well as the signed worker.

## What passed

An independently imported project ran the same 19 [desktop scenarios](slime-desktop.md) plus 17 additional checks headlessly and then in windows. The rendered tests used a 60 fps cap at 2560 × 1600 on the Intel Mac. Inputs were scripted through the sandbox. This exercise measures execution and short-term responsiveness. It provides no new strength or planning credit.

- The 14 supported decisions in the original panel reached five plies. The actions, search work, 42 choices and six human continuations matched the earlier trial. Wraith still routed to regular Dupré. The constructed simultaneous Split and Raise Dead case used a labeled emergency move. [Search support](current.md#mixed-reactions) is next.
- Both colors played the mixed Manual tests. Regular Dupré, LeMay and Ryck answered experimental rook attacks. Experimental Slime answered regular Dupré's attacks. Each side made its own choices even when the human chose a rook between Auto and a fresh Manual turn.
- Classic's first reply, restart, a knight underpromotion, a Quarterly movement grant, both retained-turn wins, and the human rook and bishop overrides all passed.
- In the rendered run the separate Think controls took 334 ms on Slime 27, 565 ms on Grant 27 and 1,533 ms on Mortar 119. Removing the assigned side and pressing Off reached idle in 9.1 ms and 12.7 ms respectively. One of 4,244 sampled intervals exceeded 50 ms, a 50.2 ms gap during the White turn-entry mortar case. The three Think sections peaked at 20.1 ms. These samples exclude setup, screenshot writes and the separate 17 controls. The earlier [Wraith timing issue](slime-desktop.md#regular-dupré-on-wraith-42) remains open.
- A separate [fresh-start check](../../tools/dupre_preview/slime/start.gd) selected Slime King in both reset menus and played 1.e4 as White. The installed worker replied 1...Nc6 at five plies in 70 ms and returned control to White.

## Installation and recovery

The [installer](../../tools/install_dupre_slime.py) checks the exact desktop and handoff evidence, native library, configuration, rules and Godot version. It signs a local copy, checks its dependencies and stores it with the cJSON license. The new cache lives in the ignored `.cache/dupre_slime` directory. Its active file selects a complete release by the digest of its manifest. A single file replacement switches the launcher. A failed startup restores the prior selection.

The previous five-king scene and `.cache/dupre_preview` remain available. The [original launcher](../../tools/dupre_preview/legacy/launcher.txt) and [original test](../../tools/dupre_preview/legacy/test_dupre_preview.py.txt) preserve the old fingerprints for the earlier comparisons. The new release report checks the current launcher independently.

During a clean import we exercised the previous version, forced a launcher failure, verified restoration and launched the signed version. Six negative checks covered a missing worker and changed library, configuration, manifest, controller or Slime rule. Each left the experimental option disabled with the regular CPU selected. The valid case alone loaded the extension.

After the [Wraith rules changes](wraith-reference.md#preview-compatibility), use the verified manifest refresh for both versions. To restore the previous preview, close the window and run the rollback command below from the project root. To return to Slime later, use the activation command. Both check the selected build. Both leave the other build on disk.

```sh
GODOT="$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot"
python3 -B tools/refresh_dupre_wraith.py --godot "$GODOT" --rollback
```

```sh
python3 -B tools/refresh_dupre_wraith.py --godot "$GODOT" --activate
```

## Reproduce

These commands reproduce the original release on its pre-Wraith source tree. For the current tree use the [Wraith revalidation](wraith-reference.md#reproduce).

Use the [verified handoff build](slime-handoff.md#reproduce), previous [promotion repair](first-preview-review.md#reproducing-the-checks) and fresh temporary output. The [runner](../../tools/run_dupre_slime_release.py) copies the project resources it needs, excluding saved games. The first run imports into a disposable editor profile and exercises the package headlessly. The second runs the same signed copy in two windows. Review the evidence before accepting any changed build. The installer checks against the archived release.

```sh
python3 -B tools/run_dupre_slime_release.py --godot "$GODOT" --coverage "$work/coverage" --handoff "$work/handoff" --out "$work/slime-release"
python3 -B tools/run_dupre_slime_release.py --godot "$GODOT" --out "$work/slime-release" --render
python3 -B tools/test_dupre_slime_release.py
python3 -B tools/install_dupre_slime.py --godot "$GODOT" --handoff "$work/handoff"
"$GODOT" --headless --path . --script res://tools/dupre_preview/slime/start.gd
```
