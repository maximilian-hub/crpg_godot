# Dupré • Quarterly Initiative and the first mirror openings

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Checks](../../tools/dupre_native/quarterly/checks.json) · [Timing](../../tools/dupre_native/quarterly/timing.json) · [Repeat](../../tools/dupre_native/quarterly/repeat.json) · 21 December 2026

**Keep the Quarterly build as the next offline comparison.** The five-ply player now covers 17 of 27 packed boards, up from 14. The new cases are two small grant puzzles and one delayed impact. The [eight development middlegames](planning-supplement.md) still have only three supported boards. None of the experimental policies from the [exchange study](native-exchange.md) are enabled. The game and its default Dupré have not changed.

## What the player did

**Grant, forced pass, win.** On round four White grants knight movement to the rook on b8. Black's stunned king has no action. White gets a fresh decision and plays the newly legal Rxa6. The mirror is a Black grant to b1 followed by Rxa3. The [independent proof](../../tools/dupre_native/quarterly/proof.gd) tried every legal root and all four grant answers on both boards. Only knight wins via the grant in two actions. Two ordinary rook moves also force a win in two. A test demanding the grant as the sole solution would be wrong.

The search finds this win at two plies. It evaluates the ability using the same deterministic choice policy as the live brain. It charges the prompt answer and reports the choice as an assumption. The player still considers one grant answer per ability in search. A position where the policy overlooks a useful option can expose a blind spot. The independent test branches every answer. All 72 starting decisions on the two puzzles across both batches executed the knight grant and won on a fresh turn, including the 840-command trials.

**Quarterly 100.** Black has one HP, two enemy queens on the board and an incoming mortar. No ally remains to receive a grant. Godot tried all five king moves against the opponent's replies. Ke2, Kf2 and Kf1 can survive through impact and through five actions. Kd2 and Kd1 already fail by action four. All five moves lose within six. The independent proof used 52,277 transitions for the four-, five- and six-action tests. Dupré played Ke2 at every tested depth. At five it also recognized the loss with the targeted sixth-action win check. The extra check earns no depth credit.

## The mirror rehearsal

[Opening record](../../tools/dupre_native/quarterly/mirror.json) · [Live board driver](../../tools/dupre_native/quarterly/mirror.gd) · [Exact comparisons](../../tools/probe_dupre_native_mirror.py)

One persistent headless board and two manual CPU players started from each normal army, book off, seed 90210. They played 16 consecutive primary actions in each pairing. Every decision reached five plies, executed through the game and matched a separate command-line search. These are opening checks. They do not measure completed games, win rates or frame pacing.

- In Quarterly versus Quarterly, White granted rook movement to the d2 pawn and Black granted bishop movement to the e7 pawn on round four. Black's pawn recaptured on f6 and subsequently took on c3, three squares down a diagonal. Another grant followed on round eight. This exercises persistence through actual turns and captures.
- In Classic versus Classic, Black played Rb8, Ra8, Rb8, Ra8 on successive Black turns while White moved other pieces. Reopening every root window confirmed 22/36, 17/35, 22/36 and 22/35 legal actions had the top score. The rook came first each time. The engine valued all four lines at a one-pawn advantage. The positions and opposing actions differed, so a repeated-position detector alone cannot resolve this behavior.

Use that second sequence to test a small preference for developing idle pieces or a penalty for unproductive reversals among genuine ties. Include cases where returning is the only defense. Compare the resulting choices against independent longer replies and the [earlier tie audit](native-exchange.md#why-the-rook-wandered). No preference has been adopted.

## What changed in the experiment

The [patch](../../tools/dupre_native/quarterly/quarterly.patch) applies only to a temporary copy of the [coverage player](native-coverage.md) with the separately checked [turn-entry fix](../../tools/dupre_native/exchange/impact.patch). The authoritative Godot core continues to generate the comparisons.

- Stakeholder Pandering targets another ally. It costs one HP except on every fourth round. Paying the last HP ends the battle immediately. Otherwise the caller owns the choice among pawn, knight, bishop and rook. Resolve the choice before scheduling the cooldown. Efficiency can also strike a nearby friendly piece. A nonlethal hit leaves the king in place.
- Grant order matters. A repeated grant of the same type adds no second copy. Granting native movement can still create duplicate legal routes. The tests found 106 redundant command occurrences with identical resolved states, legal lists, events and choices. Search retains them. The [offline adapter](../../tools/dupre_native/quarterly/player.gd) accepts one representative only for executing an identical piece, kind, target and path on the same board. Skitter landings and other distinct routes remain separate.
- A real pawn with new movement can change files without capturing. The previous assumption that every such move to an empty square is en passant would erase the wrong piece. Check geometry, history and victim. A bishop borrowing pawn movement can reach an en passant square while the adjacent pawn stays on the board, as in Godot. A promoted pawn is replaced with a new piece.
- The tests include both colors with a grant and a mortar landing on the recipient. The separate packed impact test has no recipient. Unsupported pairings and nested rules still invalidate the request. The ten excluded boards stay in the [inventory](../../tools/dupre_native/quarterly/checks.json).

The three new packed boards and 34 authored controls yielded 103 sampled states, 1,479 resolved transitions and 7,988 events. Judgment matched on 618 scores, 25,024 attack queries, 1,151 ordered moves and 34 grant prompts. Release, sanitizer and Godot comparisons cover 37 work-limited searches and three full five-ply searches. Interruptions before and after the grant answer preserved the budget. The original 26 supported searches were unchanged. The CPU check covered 121 starting decisions and 18 retained turns before timing.

## Seven-second budget

Two serial batches, each in a new Godot 4.5.2 process on Intel macOS 12.6.5. For 17 boards at three depths we used two fixed runs at 840 commands, three seven-second trials without that work cap and one uncapped run. The timer covers CPU setup through a playable thought. Execution and grading follow separately.

| Board | Median milliseconds at 5 plies, first / repeat | Commands through 5 | Depth at 840 |
|---|---:|---:|---:|
| White grant | 20.8 / 43.5 | 20,697 | 2 |
| Black grant | 19.6 / 21.4 | 19,934 | 2 |
| Quarterly 100 | 22.9 / 23.6 | 18,322 | 3 |

Across both batches all 306 clock decisions met their limited first-move objectives within seven seconds. At each requested depth 96 completed and six verified an immediate win sooner. The slowest decision took 1.604 seconds. At the work cap, 16/17 boards passed at each depth. Cannon 158 missed its only defense. These results leave general speed and strength unmeasured.

**M4 remains open.** Every Quarterly 100 clock decision passed the impact test. Fresh decisions after Qb8 and f2 still found Bc8 and queen promotion, but neither challenge was forecast and both defenses were already present at three plies. No friendly shot was predicted on Cannon 34. Win44 and Wraith 42 remain unsupported. The grant puzzles do not establish planning against active resistance.

## Reproduce

Use the [coverage setup](native-coverage.md#reproduce) from the project root. The temporary macOS library is host-specific. Run clock measurements separately from other heavy processes. Use a fresh output directory for each command.

```sh
work="$(mktemp -d)"
python3 -B tools/run_dupre_native_coverage.py --godot "$GODOT" --out "$work/coverage"
python3 -B tools/run_dupre_native_quarterly.py --godot "$GODOT" --coverage "$work/coverage" --out "$work/check"
for run in first repeat
do
    python3 -B tools/time_dupre_native_quarterly.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --out "$work/$run"
done
python3 -B tools/probe_dupre_native_mirror.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --out "$work/mirror"
python3 -B tools/test_dupre_native_quarterly.py
```
