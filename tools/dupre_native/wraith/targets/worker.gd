extends "res://tools/dupre_native/wraith/oracle.gd"
## Use the real ticket and the public CPU snapshot. Never execute a fallback.
const Guard := preload("res://tools/dupre_native/handoff/cpu.gd")


func _run() -> void:
	var config := OS.get_environment("DUPRE_WORKER_EXTENSION")
	if GDExtensionManager.load_extension(config) != GDExtensionManager.LOAD_STATUS_OK:
		quit(1)
		return
	await super._run()


func _play(item: Dictionary) -> Dictionary:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	root.add_child(model)
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s), "cargo import failed"): return {}
	for entity in s.autonomous_entities:
		if entity.type_id == &"arc_mortar":
			entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	if not _require(model.load_position(ClassicChessCore.export_position(s)), "model import failed"): return {}
	var cpu := Guard.new()
	cpu.model = model
	root.add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, model.current_turn)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var before := model.position_revision
	var thought = await cpu.think()
	var ticket = cpu.ticket
	if not _require(thought != null and ticket != null and ticket.calls == 1, "missing worker request"): return {}
	_require(model.position_revision == before and model.is_settled(), "thinking changed the board")
	var record := {"id":item.id, "public":ticket.position, "forecast":ticket.forecast,
		"player":ticket.actual, "reason":ticket.reason, "legal":ClassicChessCore.legal_actions(
		ticket.snapshot, ticket.snapshot.current_turn).map(route)}
	if ticket.forecast.get("legal") is Array:
		for move in ticket.forecast.legal:
			_require(ticket.lookup(move) != null, "lost live route")
	cpu.free()
	model.free()
	return record
