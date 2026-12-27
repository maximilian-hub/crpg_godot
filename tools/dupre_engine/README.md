# Dupré development engine

Use this directory for the native player. The [roadmap](../../AI_ROADMAP.md) and [current work](../../docs/ai/current.md) track what is ready to play. A local build never changes the campaign or installed preview.

Build from the Godot project root with Python 3, a C++17 compiler, pkg-config and libcjson. Each invocation writes to a fresh directory. The optional desktop worker uses the ABI exported by the supplied macOS Godot executable and links libcjson statically.

```sh
work="$(mktemp -d)"
python3 -B tools/build_dupre_engine.py --out "$work/search"
python3 -B tools/build_dupre_engine.py --out "$work/debug" --sanitize --drivers replay checks
python3 -B tools/build_dupre_engine.py --out "$work/desktop" --drivers checks generator replay --godot "$GODOT"
```

The command-line search reads a JSON array from standard input in `checks search` mode. Each object supplies a public settled position, `depth`, `work`, `ms` and `witness`. A value of −1 disables that particular hard limit in the offline driver. Optional `target` sets a soft resolution goal between completed iterations. Zero disables the soft target. Advanced uses 1,500,000 for both paces with `pace_from` set to seven for Maximum or five for Balanced. The preview caps ordinary search at nine. The game sets its own real deadline. The diagnostic root tables are omitted by the worker.

The editable source now contains [Advanced](../../docs/ai/advanced.md). Reconstruct the earlier [combined search](../../docs/ai/combined-search.md) with [dupre_engine_snapshot.py](../dupre_engine_snapshot.py) and `--revision combined`. Use `--revision finish` and point `DUPRE_ENGINE_SOURCE` to that output for the earlier Dupré Lab release or to rebuild the historical control. The [baseline](../dupre_engine_baseline.py) is shared across archived builds.

For the [Openings player](../../docs/ai/openings.md), apply the [book build](../build_dupre_book.py) to the restored combined source using `--parent`. The [installer](../install_dupre_openings.py) also supports rebuilding from archival patches. Keep the approved scripts and installed release independent of new search trials.

## Dupré Advanced

See [play instructions](../../docs/ai/advanced-play.md), [release results](../../docs/ai/advanced.md) and [reproduction steps](../../docs/ai/advanced-validation.md). On the development Mac, use `python3 -B tools/install_dupre_advanced.py --godot "$GODOT"` to install or check the qualified desktop preview. The [source archive](advanced/native.json) pins the release separately from future work on `src/`. The archive and qualified package include compact three-piece Classic answers.

Use `--verify-only` to check a local installation or `--rebuild` to test the archived source. A different source, release or controller needs a new qualification. The preview checks the game rules and fails closed if they change.

## Keeping changes reviewable

- Edit the native sources in `src/`. Run settlement and search checks before proposing a player change. Keep public command validation separate from the internal entry point for a freshly generated legal move.
- Use the pure Godot rules as the independent authority for legal order, every prompt owner and answer, events, terminal resolution and the next actor. Include every implied choice and scheduled effect when checking a forecast.
- The files and patches in [dupre_native](../dupre_native) preserve previous experiments. Reconstruct the [last comparison](../dupre_engine_baseline.py) separately when auditing a change. The normal build reads the editable sources directly.
- Keep machine-specific outputs outside the project. The build manifest records the exact compiler, flags, input files and binary digests. An interrupted, unsupported or stale request must never publish a claim about the position.
