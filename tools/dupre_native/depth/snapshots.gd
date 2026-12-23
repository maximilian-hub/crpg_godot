extends "res://tools/dupre_native/rules.gd"
## Normalize authored inputs through the same public root as a live decision.
func _grade(item: Dictionary) -> Dictionary:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	root.add_child(model)
	var s := _decode(item.position)
	for entity in s.autonomous_entities:
		entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	if not _require(model.load_position(ClassicChessCore.export_position(s)), "authoring import"): return {}
	var cpu := _cpu(model,model.current_turn)
	var data := ChessPositionCodec.to_dictionary(active._search_position())
	cpu.free()
	active = null
	model.free()
	return {"id":item.id,"position":data}
