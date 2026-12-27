# Dupré • Three search changes in one player

[Roadmap](../../AI_ROADMAP.md) · [Session record](session-2026-12-22.md) · [Eight-king lab](lab.md) · 23 December 2026

## 3d.3h.6 · Keep the combination for development

**The combined player forecast and executed all 31 forced plans three times.** The previous player missed one and once substituted an emergency response for a winning plan. The new search answered all 27 alternative defenses tested. The gain on the planning sample came from seeing the correct movement grant and avoiding a timeout. These are familiar, selected opportunities. The [original M4 exam](planning-return.md), prospective trials and human win-rate goal remain separate.

[Longer win proofs](strategy.md) · [Previous-best ordering after four](root-order.md) · [Searching Quarterly grants](grants.md) · [Integration protocol](../../tools/dupre_engine/combined/protocol.json)

### 6a · How to trust a win with a choice

A grant forecast has a recipient and a movement. The [combined verifier](../../tools/dupre_engine/combined/selected.patch) can now use that precise answer to the first primary command. It must still cover every opposing answer and refuses to rely on the claimant making an additional choice later. A separate pure-rule check matches the action and route, the number, owner and kind of answers and the particular movement in the proof. On grant.0 the first move was f7 granting rook movement to the knight on c3. The actual winning forecast takes five actions. Four primary layers plus a terminal witness and an independent proof cost 4,540 commands.

The [offline check](../../tools/dupre_engine/combined/checks.json) compared 85 searches with a control without longer verification. It checked identical results in optimized and sanitized builds on 193 regular and 81 additional requests. Of the 193, three unsupported positions still declined. All 35 distinct early claims held. All 140 damaged strategies failed. Withholding the last command prevented publication in all 35 cases in both builds. The earlier verifier covered another 19 short wins and 193 replies. The game replayed 2,825 forecasts through 9,884 commands. The 155 separate checks of changed first decisions found no new immediate loss.

| Inputs | Installed search | Ordering alone | Combined |
|---|---:|---:|---:|
| 193 short requests | 3,214,793 | 3,106,709 | 3,183,404 |
| 327 earlier public positions through five | 29,140,136 | 27,572,845 | 29,105,248 |
| 51 longer requests, Maximum | 60,977,898 | 54,371,311 | 61,312,536 |
| Same, Balanced | 12,184,643 | 11,507,175 | 12,401,715 |
| Same, Quick diagnostic | 4,729,913 | 4,958,454 | 5,058,519 |

Numbers count resolutions including prompt answers and proof attempts, with no clock. Three of the 51 longer positions were unsupported. Faster move ordering paid for much of the added grant work. It did not make that cost disappear.

The [interruption test](../../tools/dupre_engine/combined/interrupt.json) exercised 128 adverse cases and 24 substitutions of a different legal movement. It interrupted 1,296 times by clock, 1,304 by cancellation and 636 by work limit. The [real controller checks](../../tools/dupre_engine/combined/ownership.json) covered 112 Manual decisions. They rejected 784 malformed lookups. The CPU answered normally 16 times, discarded 16 held decisions after board replacement and withheld the queued response in 80 interrupted or changed prompts. The test driver then manually completed those 80 prompts, as a human could. No stale answer was allowed to settle the board.

### 6b · Seven seconds through the real controller

[Protocol](../../tools/dupre_engine/combined/clock.json) · [Results](../../tools/dupre_engine/combined/timed.json) · [Earlier trials](../../tools/dupre_engine/root-order/timed.json)

Each row below covers three orders of the same 24 packed starts. Timing includes preparation and controller submission. The historical observations and new run were recorded separately on the same Intel Mac. Treat small differences as preliminary.

| Player | Six or more | Seven | Median | p95 | Total |
|---|---:|---:|---:|---:|---:|
| Installed Maximum | 66/72 | 55/72 | 364 ms | 6.89 s | 153.64 s |
| Ordering alone | 66/72 | 59/72 | 201 ms | 6.89 s | 133.22 s |
| Combined Maximum | 66/72 | 57/72 | 236 ms | 6.89 s | 131.40 s |
| Installed Balanced | 66/72 | 39/72 | 340 ms | 1.93 s | 36.51 s |
| Ordering alone | 66/72 | 45/72 | 278 ms | 1.47 s | 31.66 s |
| Combined Balanced | 63/72 | 45/72 | 187 ms | 1.30 s | 28.99 s |

On the six supported [depth fixtures](../../tools/dupre_supplement_v1.json), both paces completed six on all 18 trials. Maximum reached seven on 15 and Balanced on six. Total wait was 63.71 s and 13.36 s respectively. Two are constructed Classic continuations. Two of the original eight depth fixtures are still unsupported. All 48 separate Wraith sequences survived. The player continued to save the a8 rook.

**Fork 14 needs follow-up.** The order-only player reached seven twice at Maximum. The combined player reached six in all three trials, then compared both contenders at seven and chose Qxc7 each time. This counts as six. Balanced stopped after five, predicting 1,620,683 commands against its 1,500,000 target. Six actually takes 1,161,593. However, the fifth and seventh iterations prefer Qxc7 while four and six prefer Bxc4. Test the two moves against concrete threats before adjusting the pace heuristic.

### 6c · Which plans survived?

The [planning sample](transfer.md) had five public positions and 26 constructions. Time for its 93 first decisions was 99.34 s in the earlier Lab comparison, 9.11 s with longer verification and 6.46 s with all three changes, a 15.4× reduction relative to the first. These starts were specifically chosen because they have short forced wins. This ratio cannot be extrapolated to ordinary play.

All commitments were saved before the next search. Each controller received a settled position and its own clock. The referee independently verified the position after the actual choices. It then looked for another legal delaying primary before the new controller played again. Four cases lacked another equally delaying reply in the protocol. On the 27 applicable positions, the new player won 81/81 fresh challenges. Both paces solved eight grant attacks and seven defenses in all three orders. Maximum also completed all those trials from the settled responses. The two tests share grant.0. Count its decisions only once.

Across all groups there were 600 initial test actions including the Wraith sequences, 513 fresh follow-up decisions and 219 responses after the alternative defense. All 1,332 commitments and 132 prompt answers were on time. The longest wait through commitment was 6.890 s. The longest additional grant delay was 1.56 ms. Of the 1,332 primaries, nine reached the deadline inside search. Six used a fully finished iteration and three used a completed two-move comparison in the next iteration. The controller needed no emergency moves.

The independent rerun matched 419 search requests at the actual work limits, verified 73 longer proof trees, 43 earlier certificates with 392 replies, and 1,152 forecasts covering 3,643 commands. Longer proofs ended 234 of the actual searches and used 210,480 commands. Another 42 attempts spent 28,242 without proving a win. The extra setup and defense check accepted 112 strategies.

## Reproduce

Use external directories, the [archived finish source](engine.md), [ordering comparison](root-order.md), earlier public development positions, the [lab package](lab.md) and the independent strategy finder. Leave the installed player intact. See each script's `--help` for inputs and outputs.

1. [Build](../../tools/build_dupre_combined.py) from the finish source. [Collect](../../tools/dupre_combined.py) and [compare](../../tools/check_dupre_combined.py) the search panels. Run [interruption](../../tools/check_dupre_combined_interrupt.py) and [ownership](../../tools/check_dupre_combined_owner.py) separately.
2. [Time and seal](../../tools/time_dupre_combined.py) the real controllers with no competing test jobs. [Verify setups and play alternative defenses](../../tools/review_dupre_combined.py). Leave the earlier commitments in place.
3. [Grade from a fresh reconstruction](../../tools/check_dupre_combined_clock.py), including the recorded assembly, board hashes and all decisions. [Check the retained results](../../tools/test_dupre_combined_search.py).
