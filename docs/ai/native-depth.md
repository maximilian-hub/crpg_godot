# Dupré • What changes at four and five plies?

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Three-ply pilot](native-search.md) · [Checks](../../tools/dupre_native/depth/checks.json) · 21 December 2026

**Five plies finished within seven seconds on all 12 development boards.** The slowest timed five-ply decision with the final win check took 263 ms. The deeper player found a forced win by moving the king, avoided a delayed hit and recognized a forced loss in the Cannon position. Keep the final win check in the offline comparison. Next measure how many ordinary matchups can actually use this search.

## How much time did it need?

[First batch](../../tools/dupre_native/depth/timing.json) · [Fresh process repeat](../../tools/dupre_native/depth/repeat.json) · [Timing driver](../../tools/time_dupre_native_depth.py)

Each cell below gives the median time in **milliseconds from the start of CPU think to a playable decision** across six seven-second trials. One run used three trials per board and the second used a fresh Godot process. Both used Intel macOS 12.6.5, Godot 4.5.2 headless and Apple Clang 14 with optimization. The clock includes setup, legal moves, the public snapshot, encoding, one native call, decoding and building the thought. Execution and forecast checks follow the clock. The call is synchronous. Internal iteration timestamps cannot be counted as earlier playable answers.

| Position and search | 3 plies | 4 plies | 5 plies | Work through 5 | First move at 5 plies |
|---|---:|---:|---:|---:|---|
| Italian, plain | 10.7 | 31.9 | 126.2 | 91,559 | Ng5 |
| Italian, final win check | 10.0 | 32.1 | 114.2 | 78,480 | Ng5 |
| Cannon 158, plain | 4.4 | 22.3 | 97.2 | 71,236 | Ba6 |
| Cannon 158, final win check | 7.2 | 26.5 | 203.1 | 192,801 | Ba6 |

The final check made Italian cheaper because earlier refutations changed the cutoffs. In Cannon it exposed a much larger tree. Of the 192,801 charged transitions, 58,271 were checks for immediate victory, 1,481 were policy answers and the remainder were primary actions. The full comparison visited 133,054 nodes and made 25,861 cutoffs. The judgment changed from a material deficit to a proven loss within six actions. The move stayed the same.

Each batch ran 432 starting decisions. For every board, depth and policy there were two fixed-work runs, three seven-second runs and one finite uncapped run. The paired arms alternated order. The CPU rebuilt each forecast under the Godot rules and played the first action. Another 72 follow-up decisions per batch verified retained turns. Every timed comparison finished its requested depth, with zero fallbacks or interruptions. Full outputs matched across processes.

## Did the first move improve?

| Tested depth | Plain search | With final win check |
|---|---:|---:|
| 3 | 6/12 | 9/12 |
| 4 | 10/12 | 12/12 |
| 5 | 12/12 | 12/12 |

These counts are **distinct boards** passing their first-move objective. Repeated measurements do not create new positions. The goals are a forced win for the two king advances and two underpromotions, survival through the impact on the two delayed shots, the longest tested survival on the four knight traps, survival through four actions on Cannon, and immediate safety only on Italian. A move can pass even when its forecast overlooks what happens later. All 12 first moves passed at four plies with a final check. The fifth ply added information about forced losses. Strength against players remains unmeasured.

At the diagnostic cap of 840 transitions the five-ply arm with the final check finished five plies on just two boards, three on six boards and two on four boards. It missed the only defense on Cannon and the two forced king wins. Keep the cap for controlled work comparisons. The strongest experiment should continue to use the clock and a declared finite horizon.

## Where the extra lookahead helped

**A king advance forces a win.** In the two-HP queen and rook position, White has a king on a1 and a queen on f5. Black has a one-HP king on b3 and a rook on h1. The three-ply player chooses Qf3. The deeper player walks into contact with Kb2. The [independent Godot proof](../../tools/dupre_native/depth/proof.gd) tries every legal first move and tests replies and follow-ups with the game rules. Only Kb2 forces victory within five primary actions. The mirrored result is Kb7 for Black. Neither side can win this test within three.

One predicted line shows why the king's second hit point matters.

| Action | Consequence |
|---|---|
| White Ka1–b2 | Approaches the enemy king with two HP. |
| Black Kb3–a4 | Steps away. |
| White Kb2–a3 | Forces another confrontation. |
| Black Ka4 hits a3 | White drops to one HP. Black stays on a4 because the hit was nonlethal. |
| White Ka3 takes a4 | The one-HP Black king falls. |

The line illustrates one defense. The proof checks alternatives. Four plies with a targeted fifth-action win check already find this resource. Plain four-ply search still chooses Qf3. Both five-ply searches find the winning move. This is a development result on a familiar board. It does not establish general planning strength.

**A delayed blast defeats a tempting pawn move.** On a newly authored position, the Cannon King's own projectile will hit the corner after the fourth action. White's three-ply move d2–d3 leaves too little time to escape. Four plies reveal the impact and change the choice to Ka2, followed by Ka3. All three king moves survive against every reply. The mirrored board already chose a king move in the shallow search, so it earns no new save. This example also shows the limits of checking only direct lethal attacks at the horizon.

**A defense can buy time in a losing position.** On the one-HP knight trap, seven of nine legal moves survive two actions, three survive four and none survive six. The five-ply player with a final win check correctly forecasts a sixth-action loss for both colors. The plain evaluator still reports a modest material deficit. All nine first moves survive six actions in the two-HP control. The previously tested knight underpromotions still win after a forced pass and a fresh decision by the same player.

## Cannon 158 • A stronger answer to Ba6

The [earlier defense](../../tools/DUPRE_CANNON_BA6.md) holds up. Ba6 is still Black's only move that survives through White's next two turns. The earlier Qb8 setup tests Black's ability to block the attack. The new forecast shows White can do better by taking the bishop. This changes the assessment of the position while preserving the defensive move.

1. Black moves the bishop from d3 to a6.
2. White takes it with Qxa6 and chooses **b7** for Raise Dead. That prompt belongs to White and consumes no extra primary decision.
3. Black has 48 legal defenses. Two king moves, Kd7 and Ke7, lose immediately to the Necromancer King on d6. Against each of the other 46, White can move the queen to a8.
4. Across those continuations the [rules check](../../tools/dupre_native/depth/cannon.gd) tested 454 legal fifth actions. Every one allows a winning White reply by action six. For example, Black fires at d6, White plays Qa8, Black moves to d8 and the queen takes the king before the shot lands.

The independent proof first establishes that every other Black opening loses within four actions. It then verifies the specific White capture and summon, followed by a refutation of every Black defense. White needs only one legal winning choice. This conclusion is stronger than a prediction under Dupré's usual Raise Dead policy. It is confined to this public position and the captured rules.

**Italian opening** · At three and four plies the player moves the c1 bishop to g5. At five plies it moves the f3 knight there instead. The forecast continues Be6, Nxe6, fxe6, Bxe6. All 34 opening actions in this position pass the two-action safety check. That test cannot tell us whether the knight improvement is sound. Keep the longer-term preference ungraded.

## What the measurements count

A ply is one primary decision, including any mandatory choices and automatic passes. The search uses the actual actor after settlement. Both arms compare every legal primary under the same alpha-beta policy. Direct pawn promotions branch. Other choices follow a fixed policy and are charged. Each complete iteration starts again at the root. The **plain** arm evaluates the resulting position at the frontier. The **witness** arm also tries a deterministic winning action where that could affect the answer, starting at iteration three. A resolved sixth action contributes work and terminal distance, never six-ply depth credit.

The [experiment](../../tools/dupre_native/depth/engine.patch) is a small patch applied only to a temporary copy of the hashed pilot. It extends the line to five actions plus one witness, widens cumulative counters, reserves 48 ID pairs per request and records witness resolutions, wins and skips by iteration. Plain and witness use the same compiled engine. The original three-ply files and player remain reproducible.

The [reference search](../../tools/dupre_native/depth/oracle.gd) uses Godot's authoritative transitions and the filtered GDScript ladder. The separate proof enumerates legal actions and prompt options according to the side that owns them. It stops when the relevant player has demonstrated a winning choice or a refutation. It uses neither engine's scores. Surviving a finite horizon includes draws. Finding no forced win before a cutoff says nothing about later play.

The optimized and sanitized native builds reproduced all 54 prior searches and the same new outputs. In the deeper experiment, 62 Godot comparisons covered 304 complete or interrupted iteration tables, 3,070 root rows and 931,970 charged transitions. These include both search policies on all 12 boards, a second comparison with independent open windows for every root on the ten smaller boards, and 18 work interruptions. The bound checks included 192 equal-score cases. Another 48 native searches at three and four plies verified that the corresponding parts of the five-ply run were unchanged. The [proof results](../../tools/dupre_native/depth/checks.json) are recorded separately from agreement between implementations.

## Limits and next decision

The panel consists of paired tactical controls, an opening and one mixed late game. Only Italian overlaps the [eight-board middlegame pilot](planning-supplement.md). Six of those eight boards include unsupported kings. Test the other Classic board, Gambit, next. Inventory the missing mechanics before choosing the next king family. Keep the broader 90% goal, M4, 10× useful performance and the release decision open. A headless synchronous call lasting 263 ms could still stall rendered play. Native support for actual devices, in-flight cancellation and frame pacing needs its own tests.

## Reproduce

Use the [three-ply prerequisites](native-search.md#reproduce), the system patch tool and a fresh temporary directory outside the project. The [builder](../../tools/run_dupre_native_depth.py) checks the pilot hashes, builds release and sanitizer executables and verifies native decisions against the saved Godot digests. Add `--refresh` to rerun the slow GDScript searches and independent proofs. No game recordings are needed.

```sh
OUT="$(mktemp -d)"
python3 -B tools/run_dupre_native_depth.py --godot "$GODOT" --out "$OUT/check"
python3 -B tools/time_dupre_native_depth.py --godot "$GODOT" --verified "$OUT/check" --out "$OUT/timed"
python3 -B tools/time_dupre_native_depth.py --godot "$GODOT" --verified "$OUT/check" --out "$OUT/again"
python3 -B tools/test_dupre_native_depth.py
```
