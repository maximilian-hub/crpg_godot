# Dupré • How much of a deeper tree repeats?

[Roadmap](../../AI_ROADMAP.md) · [First census](../../tools/DUPRE_REPEAT_CENSUS.md) · [Protocol](../../tools/dupre_native/deeper/repeats/protocol.json) · [Results](../../tools/dupre_native/deeper/repeats/census.json) · [Tests](../../tools/test_dupre_deeper_repeats.py)

**3d.3f.3d.1 · Repetition census · 23 December 2026**

The earlier four-ply census found little work that a score cache could save. The deeper, full-width search now has enough repeated work to justify one controlled experiment with a transposition table. Start with strict identity. A repeated position is useful only if the previous search established a result that answers the current question.

| Same 22 starts | Five plies | Seven plies |
|---|---:|---:|
| Total resolutions | 1,615,003 | 65,913,135 |
| Internal probes | 217,768 | 7,867,370 |
| Matching state, distance and remaining depth | 23,567 | 784,940 |
| Compatible scores or bounds | 22,189 | 778,088 |
| Compatible hits outside an already counted subtree | 10,764 | 343,460 |
| Work below those hits | 207,865 | 11,075,487 |
| Share of observed work | 12.9% | 16.8% |
| Diagnostic with less history | 16.5% | 22.9% |

On Bones 24, 1,392,003 of 5,222,262 resolutions lay below compatible repeats at seven. That is 26.7%. On Wraith 42 the share was 9.1%. Even if all 16.8% disappeared at zero cost and nothing else changed, the resulting total speedup would be about 1.2×. The cache needs to pay for looking up, checking and storing positions. Reusing a subtree can also change later traversal and which positions are available to remember.

## What counted

The [observer](../../tools/dupre_native/deeper/repeats/observe.hpp) recorded the existing traversal of the [threat and history experiment](deeper-tactics.md). It supplied no moves or scores to the search. At both depths every decision, root, counter and line matched the untouched engine.

- Use only settled, ongoing internal nodes with at least two actions already played and at least one left. This excludes the root, the opponent's first refutations and the extra leaf check. Require the same request, root perspective, actual actor, distance from root, remaining depth and rules.
- A direct-mapped table of 8,192 entries used 12,713,984 bytes of slot storage. An index collision can only evict a position. Confirm full active state and order, including last move, identity counters, cooldowns, stuns, grants, swallowed units, timers, mortars, marks, pursuit order and streams. A sanitized [test](../../tools/dupre_native/deeper/repeats/identity.cpp) exercises 27 state changes, distinct history and incompatible windows.
- Count a saved value only when exact or when a lower or upper bound closes the present window. Charge descendants to the outer eligible hit once. The observer continues its original work, so later hits can still depend on entries that actual reuse would have skipped.
- The diagnostic column drops last-move differences only if **neither** move crossed two ranks. Abilities may leave the previous record relevant to en passant. Preserve all history in an actual first prototype.

## Reproduce

Use the [proof](deeper.md#reproduce) and [tactics](deeper-tactics.md#reproduce) work directories. This is a work census. Time the actual cache in a separate trial.

```sh
python3 -B tools/test_dupre_deeper_repeats.py
python3 -B tools/probe_dupre_deeper_repeats.py --proof "$work/proof" --comparison "$work/tactics" --out "$work/census"
```
