extends "res://tools/dupre_native/wraith/pursuit/oracle.gd"
## Create real starting armies with the game's HP, cooldowns and king placement.
func _grade(item: Dictionary) -> Dictionary:
	var p := ChessPositionPresets.normal_start(StringName(item.white + "_king"), StringName(item.black + "_king"))
	# The preset has no streams. Obtain the real public search snapshot
	# from the player instead of inventing a seed or weakening the decoder.
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	root.add_child(model)
	if not _require(model.load_position(p), "cannot load starting armies"):
		model.free()
		return {}
	var cpu := _cpu(model, model.current_turn)
	var imported := ClassicChessCore.import_position(active._search_position())
	cpu.free()
	active = null
	model.free()
	if not _require(imported.ok, "invalid starting armies"): return {}
	var state: ChessCoreState = imported.state
	for side in ["white","black"]:
		var kings := state.pieces.filter(func(piece): return piece.color == side and piece.is_king())
		if not _require(kings.size() == 1 and String(kings.front().type_id) == item[side] + "_king", "wrong king"): return {}
	return {"id":label, "position":_position(state)}
