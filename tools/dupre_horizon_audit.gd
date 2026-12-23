extends "res://tools/dupre_challenger.gd"
## Outside the clock. Recompute a single played or bounded root with an open
## window, through the same public position and nested decision policy.
const Leaf := preload("res://tools/dupre_terminal_leaf.gd")
const Trade := preload("res://tools/dupre_exchange_probe.gd")


func _grade(item: Dictionary) -> Dictionary:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	root.add_child(model)
	if not _require(model.load_position(ClassicChessCore.export_position(_decode(item.position))), "import"):
		return {}
	var cpu := _cpu(model, model.current_turn)
	var imported := ClassicChessCore.import_position(active._search_position())
	if not _require(imported.ok, "public import"): return {}
	var s: ChessCoreState = imported.state
	var engine: Leaf = Trade.Exchange.new() if item.arm == "exchange" else Leaf.new()
	active.engine = engine
	active.snapshot = s
	engine.order = "tactical"
	engine.terminal_distance = true
	engine.enabled = item.arm != "plain"
	engine.assumptions = Backend.Assumptions.new()
	engine.initial_streams = s.random_states.duplicate()
	engine.perspective = s.current_turn
	var a := _find(s, item.action)
	if a == null: return {}
	var d := Backend.describe(a)
	engine.resolutions += 1
	var step := Backend.resolve(s, d, null, engine.assumptions)
	if not _require(step.status == OK_STEP, "open root rejected"): return {}
	var child := engine.visit(step.state, 2, -INF, INF, 1, Ladder.identity(d), false)
	if not _require(not child.is_empty() and engine.stop.is_empty(), "unfinished open root"): return {}
	var line := _forecast([Ladder.wire(d)] + child.line, child.value)
	cpu.free()
	model.free()
	active = null
	return {"id":item.id, "line":line, "score":child.value, "resolutions":engine.resolutions,
		"extension":engine.metrics(), "assumptions":engine.assumptions.summary()}
