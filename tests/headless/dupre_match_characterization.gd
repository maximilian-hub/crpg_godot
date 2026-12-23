extends Node

const MAX_PLIES := 10


func _ready() -> void:
	var results := []
	results.append(await _play(&"dupre_white_vs_ryck", ChessCpuPlayer.BrainKind.DUPRE, ChessCpuPlayer.BrainKind.RYCK, 101))
	results.append(await _play(&"ryck_white_vs_dupre", ChessCpuPlayer.BrainKind.RYCK, ChessCpuPlayer.BrainKind.DUPRE, 101))
	results.append(await _play(&"dupre_white_vs_lemay", ChessCpuPlayer.BrainKind.DUPRE, ChessCpuPlayer.BrainKind.LEMAY, 211))
	results.append(await _play(&"lemay_white_vs_dupre", ChessCpuPlayer.BrainKind.LEMAY, ChessCpuPlayer.BrainKind.DUPRE, 211))
	print("DUPRE CONTROLLED GAMES: ", JSON.stringify(results))
	for result in results:
		if result.plies == 0 or (result.plies < MAX_PLIES and result.winner == ""):
			printerr("DUPRE CONTROLLED GAME CHARACTERIZATION: FAIL ", result.label, " stopped after ", result.plies, " plies")
			get_tree().quit(1)
			return
	print("DUPRE CONTROLLED GAME CHARACTERIZATION: PASS")
	get_tree().quit(0)


func _play(label: StringName, white_brain: ChessCpuPlayer.BrainKind, black_brain: ChessCpuPlayer.BrainKind, seed_value: int) -> Dictionary:
	var model := _position()
	var white := _cpu(model, "white", white_brain, seed_value)
	var black := _cpu(model, "black", black_brain, seed_value)
	var position_keys := {}
	var reversals := 0
	var dupre_fallbacks := 0
	var actions := []
	var last_by_piece := {}
	for _ply in range(MAX_PLIES):
		if model.battle_over:
			break
		var cpu := white if model.current_turn == "white" else black
		var thought = await cpu.think()
		if thought == null:
			break
		if thought.brain_id == &"dupre" and bool(thought.search_profile.get("unverified_selection", false)):
			dupre_fallbacks += 1
		var record := {
			"color": thought.color,
			"piece": String(thought.piece_type_id),
			"from": str(thought.piece_coordinate),
			"to": str(thought.target),
			"brain": String(thought.brain_id),
		}
		var piece_key := "%s|%s" % [thought.color, thought.piece_type_id]
		var prior: Dictionary = last_by_piece.get(piece_key, {})
		if prior.get("from", Vector2i(-1, -1)) == thought.target and prior.get("to", Vector2i(-1, -1)) == thought.piece_coordinate and prior.get("piece", "") == String(thought.piece_type_id):
			reversals += 1
		last_by_piece[piece_key] = {"piece": String(thought.piece_type_id), "from": thought.piece_coordinate, "to": thought.target}
		if not await cpu.execute_thought():
			break
		actions.append(record)
		position_keys[ChessPositionCodec.to_json(model.capture_position())] = true
	var result := {
		"label": String(label),
		"plies": actions.size(),
		"winner": model.battle_result,
		"reversals": reversals,
		"dupre_unverified_selections": dupre_fallbacks,
		"unique_positions": position_keys.size(),
		"material_balance": _material(model, "white") - _material(model, "black"),
		"actions": actions,
	}
	white.queue_free()
	black.queue_free()
	model.free()
	await get_tree().process_frame
	return result


func _position() -> ChessBoardModel:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	add_child(model)
	var pos := ChessPosition.new()
	pos.current_turn = "white"
	for color in ["white", "black"]:
		var home := 7 if color == "white" else 0
		var front := 6 if color == "white" else 1
		for item in [[&"classic_king", home, 4], [&"rook", home, 0], [&"knight", home, 1],
				[&"pawn", front, 0], [&"pawn", front, 3]]:
			ChessPositionPresets._add(pos, item[0], color, Vector2i(item[1], item[2]))
			pos.pieces.back().piece_id = "piece_%d" % pos.pieces.size()
	if not model.load_position(pos):
		push_error("Cannot load controlled match position")
	return model


func _cpu(model: ChessBoardModel, color: String, kind: ChessCpuPlayer.BrainKind, seed_value: int) -> ChessCpuPlayer:
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, color)
	cpu.set_brain(kind)
	cpu.set_random_seed(seed_value)
	return cpu


func _material(model: ChessBoardModel, color: String) -> int:
	var value := 0
	for row in model.board:
		for piece in row:
			if piece != null and piece.color == color and not piece.is_king:
				value += {"pawn": 1, "knight": 3, "bishop": 3, "rook": 5, "queen": 9}.get(piece.type, 1)
	return value
