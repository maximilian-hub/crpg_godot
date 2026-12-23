CHESS RPG
=========

A role-playing game in a world where people settle conflict through chess—and
where every king changes the rules.


Start developing
----------------

Use Godot 4.5.2. Run these commands from the project root. Substitute the
quoted path to your Godot executable for godot if it is outside your PATH.

    godot --headless --path . --import
    godot --path .
    godot --path . scenes/sandbox/board_sandbox.tscn

F5 starts the launch router, then the overworld. Exports with the sandbox_build
feature start the board sandbox. Use the sandbox to arrange and play positions.

Task                 Start here and verify
----                 ---------------------
Dialogue choice      Edit content/dialogue/. For Hood, the forest_challenger.tres
                     encounter in assets/encounters/ selects the files. scripts/main.gd
                     handles rematch targets. Use DIALOGUE_AUTHORING_CHEAT_SHEET.md
                     for syntax and lore/README.md for story context. Preview the
                     greeting in tools/dev_dialogue/dialogue_lab.tscn. For either
                     rematch branch, run the game-flow scene below.

King rule            Start with NEW_KING_IMPLEMENTATION_GUIDE.txt and the king's
                     rules in scripts/core/pure/. ChessBoardModel is the live
                     facade. AI policy in scripts/ai/ evaluates the consequences.
                     Try the ability in the sandbox and run its core test.

2x2 king art         Run tools/dev_chess_king_placement/chess_king_placement_lab.tscn
                     to tune Leviathan's height and offsets alongside its armies.
                     Publish to Game writes the placement to its shared art profile.

Board effect         Start with the scene in effects/, the corresponding method
                     in scripts/core/chess_board.gd (ChessBoardView), and its
                     caller in scripts/view/chess_presentation_adapter.gd.
                     Preview the effect scene, then check timing in the sandbox.

    godot --headless --path . tests/dialogue/dialogue_game_flow_characterization.tscn
    godot --headless --path . tests/headless/minotaur_core_characterization.tscn
    godot --headless --path . tests/headless/classic_core_live_presentation_characterization.tscn

For CPU development, start at AI_ROADMAP.md and docs/ai/current.md. See
AI_OPPONENTS_CURRENT_IMPLEMENTATION.txt and tests/headless/ for live behavior.
For legacy battle scenarios and their coverage, see tests/phase0/README.md.

Project map
-----------

scenes/ composes runtime nodes. scripts/ contains rules, live systems, AI and
presentation. Older battle HUD components live in ui/. assets/ holds imported
art, audio and Godot resources. content/ contains playable text, lore/ guides
writing, and docs/ contains dialogue grammar and AI plans. tools/ contains
development labs and replay analysis. tests/ contains runnable scenes and
shared fixtures.
native/ holds Android plugin source and addons/ its packaged integration.
android/, build/, .godot/ and .cache/ contain local build, import or lab data.
saved_matches/ holds local gameplay recordings.

Optional editor integration
---------------------------

For editor automation, install Godot MCP Toolkit under addons/godot_mcp_toolkit/
and enable it in Project Settings > Plugins. The plugin registers MCPRuntimeServer
when enabled. Keep the plugin entry in editor_plugins/enabled and the
autoload/MCPRuntimeServer entry local when committing project.godot. The
tracked .mcp.json configures the companion client. A clean game checkout runs
with Godot alone.

Root Reference Documents
------------------------

* AI_DESIGN_NORTH_STAR.txt
  Desired opponent behavior, opening principles, and scaling AI personality to
  a large king roster.

* AI_ROADMAP.md
  Long-term opponent goals, engine choices and release tests. Follow
  docs/ai/current.md for the active experiment and docs/ai/decisions.md for
  measured results. DUPRE_AI_AUDIT.md explains the December 2026 baseline.

* PURE_DATA_AUTHORITATIVE_CORE_INTENT.txt
  Authoritative rules map, core constraints and validation suites.

* AI_OPPONENTS_CURRENT_IMPLEMENTATION.txt
  How the running brains work today, including Dupre's shared playing policy
  across sandbox layouts. The roadmap distinguishes shipped and proposed work.

* CHESS_PRESENTATION_INTENT.txt
  The physical-board battle aesthetic, piece-art standard, hands, effects, and
  presentation guardrails.

* DIALOGUE_PRESENTATION_INTENT.txt
  Dialogue aesthetics, semantic architecture, authored text, portraits, choices,
  typography, and prototyping direction.

* PRESENTATION_SIZING_INTENT.txt
  Canonical UI composition, overworld scaling, fluid battle-board sizing,
  safe-area constraints, and mobile layout policy.

* IOS_DEVICE_TEST_ROADMAP.txt
  Operational checklist for installing and smoke-testing an iOS build. Unlike
  the intent documents, its toolchain and device details are time-sensitive and
  should be reverified before use.

These documents have deliberately separate scopes. Historical implementation
details belong in version control and tests rather than accumulating here as
permanent migration diaries.
