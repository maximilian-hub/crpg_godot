# Dupré • Choosing the right movement

[Roadmap](../../AI_ROADMAP.md) · [Planning sample](transfer.md) · [Longer win proofs](strategy.md) · 23 December 2026

## 3d.3h.5 · The missed attack also hid a defense

**Keep the choice inside the search.** The isolated laboratory player found all eight grant attacks and seven defenses at both paces. The previous worker found five attacks and six defenses. The extra choices cost time, particularly on crowded Quarterly boards. Combine this with early win verification and move ordering before considering release. The campaign and installed players were unchanged for this comparison.

### 5a · What the opponent gets to choose

On grant.0, Black can force a win in five by giving the knight on c3 rook movement from f7. The earlier search always modeled bishop movement there. It preferred moving the knight to d5. Even a deeper search could never see the winning line through the missing answer.

[Search all four movements](../../tools/dupre_engine/grants/branch.patch) when that primary actually reaches a grant prompt. The current player chooses among them inside that decision. Use the existing preference first and keep it on an exact tie. Account for cutoffs and interruptions. Keep a single primary row with the movement attached to the winning line, and send the answer only for the matching king, target and pending request. Unsearched emergency moves retain their ordinary answer policy. A prompt uses work and adds zero plies.

The [selection rule](../../tools/dupre_engine/grants/protocol.json) preceded the comparison. Start with 512 constructed positions. Look for a grant with exactly one winning command and answer within three or five primary actions, with no earlier forced win. Keep at most two per color and horizon. Require the independent game rules to verify the positive strategy, earlier survival and the result after every other first command including all its answers. Seven studies qualified, three at three and four at five. The [240 proofs](../../tools/dupre_engine/grants/selection.json) include choices the old worker already got right.

| Problem missed by the old worker | First command needed | Movement required |
|---|---|---|
| grant.0 | f7 grants to c3 | Rook |
| choice.43 | g5 grants to f2 | Rook |
| choice.105 | c4 grants to b6 | Knight |

The [short comparison](../../tools/dupre_engine/grants/checks.json) covered the eight studies and twenty controls over one and two primary actions. It included cost, death before a prompt, repeat grants, opposing choice, retained turns, promotion and both colors. The pure game enumerated 1,230 root entries including 240 options and resolved 8,027 commands. Checked exact and bounded results and repeated the exact comparison with address and undefined-behavior sanitizers.

### 5b · Where the extra work went

| Subset with Quarterly, millions of commands | Old policy | Full choices | With last-ply shortcut |
|---|---:|---:|---:|
| 27 earlier public starts, five plies | 4.178 | 8.542 | 7.175 |
| Nine packed or control starts, five plies | 0.752 | 0.916 | 0.818 |
| Seven supported longer starts, Maximum | 22.073 | 34.237 | 29.947 |

At the final ply, the first preferred option can sometimes reach the best possible static score for the mover. Require a direct handoff with no intervening effects, extra choices, pass or winning reply in the first line. In these conditions only the recipient's attack on the opposing king can improve the evaluation. If the first choice attacks it already, or even combining all movements cannot attack it, no alternative improves the score. An additional opposing winning reply can only make an alternative worse. The first wins a tie.

[First version](../../tools/dupre_engine/grants/leaf.patch) · [Refinement](../../tools/dupre_engine/grants/quiet.patch) · [Cost before](../../tools/dupre_engine/grants/costs.json) · [After](../../tools/dupre_engine/grants/quiet.json)

Allow a Wraith pursuit that cannot fire during this action and restrict the shortcut to non-king recipients. Revisit the argument whenever the evaluation, tie policy, pursuit or settlement rules change. All 111,727 common root entries agreed with full grant search across the 512 constructed boards, 193 shorter inputs, 327 earlier public inputs and the longer settings. This is a comparison at the same completed depth. Saving work can affect whether the next depth starts.

Fork 14 illustrates that distinction. The full comparison stopped Balanced at five when it predicted the next iteration would exceed budget. The refined bound restored six. At six the answer changes from d8–c7 to e6–c4 and the score falls from +10 to −70. Seven plies prefer d8–c7 again. Keep this disagreement in the next trials. The shortcut still leaves substantial extra cost.

### 5c · Can another player exploit the mistake?

Work backwards from the attacks. Out of [38 proposed parents](../../tools/dupre_engine/grants/defenses.json), seven had a uniquely surviving first response with a verified result for every alternative. The referee checked 56 outcomes. Survival lasts through the declared interval. A later loss remains possible.

On resist.choice.105, White's c8–b8 lets Black grant knight movement from c4 to b6. The earlier player missed this both as attacker and defender. Playing against itself it escaped. The independent referee showed that move loses. With both players free to choose, White played c8–d7 and kept a verified defense. Repeating at the precise required horizon gave the same repair. This is why a self-play result needs an independent check when both sides share an assumption.

### 5d · Real controller decisions

[Method](../../tools/dupre_engine/grants/clock.json) · [Trials](../../tools/dupre_engine/grants/timed.json) · [Controller changes](../../tools/dupre_engine/grants/controller.patch)

Each group includes three orders of the same 15 starts at the ordinary seven-second ceiling. Totals measure wait through submitting the primary action. The test recorded actual prompt answers separately.

| Player and pace | Attacks forced | Surviving defenses | Wait over 45 starts |
|---|---:|---:|---:|
| Existing Maximum | 15/24 | 18/21 | 7.73 s |
| Grant search Maximum | 24/24 | 21/21 | 13.63 s |
| Existing Balanced | 15/24 | 18/21 | 7.90 s |
| Grant search Balanced | 24/24 | 21/21 | 13.45 s |

Each arm made another 55 decisions from the first Maximum rotation with fresh searches from settled positions. All 290 decisions and the associated choices arrived on time. The new player answered 55 prompts and the old one 39. The largest new grant delay after the action was 1.60 ms. Replayed 615 distinct forecasts covering 2,201 commands. Count these as mechanism tests. The constructed problems were selected specifically for movement choice and give no estimate of how often the issue arises in ordinary games.

## Reproduce

Use fresh external directories, the [finish source](engine.md), the same public fixtures and the verified [lab package](lab.md). Each script accepts `--help`. Keep machine timing separate from other jobs.

1. [Find the attacks](../../tools/find_dupre_grants.py) and [defenses](../../tools/find_dupre_grant_defenses.py) with the independent strategy finder and pure game.
2. [Build](../../tools/dupre_grants.py), [check short searches](../../tools/check_dupre_grants.py) and [collect full costs](../../tools/measure_dupre_grants.py).
3. [Build both bounds](../../tools/build_dupre_grant_bound.py) with and without `--quiet`, then [compare to full choices](../../tools/check_dupre_grant_bound.py).
4. [Time both players](../../tools/time_dupre_grants.py) and [check delivery](../../tools/check_dupre_grant_clock.py) against the retained outcomes. [Regression tests](../../tools/test_dupre_grants.py) check the evidence and rejection cases.
