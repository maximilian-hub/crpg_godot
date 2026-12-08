extends SceneTree
## Offline only. Compare a recorded shot and the legal quiet one-square
## relocations, including every opponent reply, not a rollout to impact.

func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or not args[1].is_valid_int():
		printerr("Expected: -- path/to/match.crpggame zero_based_action_frame")
		quit(2)
		return
	var game = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var index := args[1].to_int()
	if not game is Dictionary or not game.get("frames") is Array or index < 1 or index >= game.frames.size():
		printerr("Invalid recording or action frame")
		quit(2)
		return
	var move: Dictionary = game.frames[index].get("action", {})
	if move.get("piece_type") != "cannon_king" or move.get("kind") != ChessCoreAction.Kind.ACTIVE_ABILITY:
		printerr("Select a recorded Cannon shot")
		quit(2)
		return
	var position: ChessPosition = ChessPositionCodec.from_dictionary(game.frames[index - 1].position).position
	var imported := ClassicChessCore.import_position(position)
	if not imported.ok:
		printerr(imported.error)
		quit(1)
		return
	var state: ChessCoreState = imported.state
	var shot := Vector2i(move.target[0], move.target[1])
	var matched := false
	for root in ClassicChessCore.legal_actions(state, state.current_turn):
		if root.piece_id != move.piece_id: continue
		var is_shot: bool = root.kind == ChessCoreAction.Kind.ACTIVE_ABILITY
		if is_shot and root.target != shot: continue
		if not is_shot and (state.occupant(root.target) != null or _distance(root.from, root.target) != 1): continue
		matched = matched or is_shot
		var child := DupreClassicCoreBackend.resolve(state, DupreClassicCoreBackend.describe(root))
		if child.status != ChessCoreStepResult.Status.COMPLETED:
			printerr("Unsettled root: ", root.key())
			quit(1)
			return
		var summary := {"frame":index, "root":root.key(), "turn":child.state.current_turn, "replies":0, "losses":0,
			"minimum_hp":null, "minimum_material":null, "minimum_best_shot":null,
			"king_in_range_replies":0, "queen_in_range_replies":0, "initial_footprint":[],
			"minimum_hp_reply":"", "minimum_shot_reply":""}
		if is_shot:
			summary.initial_footprint = _occupants(state, shot)
		else:
			var piece := child.state.piece_by_id(root.piece_id)
			var potential := _best_footprint(child.state, CannonCoreRules.active_targets(child.state, piece), root.color)
			summary.initial_footprint = potential.occupants
			summary["initial_best_anchor"] = str(potential.anchor)
		for reply in ClassicChessCore.legal_actions(child.state, child.state.current_turn):
			var leaf := DupreClassicCoreBackend.resolve(child.state, DupreClassicCoreBackend.describe(reply))
			if leaf.status != ChessCoreStepResult.Status.COMPLETED:
				printerr("Unsettled reply: ", reply.key())
				quit(1)
				return
			summary.replies += 1
			if leaf.state.battle_over and leaf.state.battle_result == reply.color: summary.losses += 1
			var cannon := leaf.state.piece_by_id(root.piece_id)
			var hp := cannon.current_hp if cannon != null else 0
			if summary.minimum_hp == null or hp < summary.minimum_hp:
				summary.minimum_hp = hp
				summary.minimum_hp_reply = reply.key()
			var balance := 0
			for p in leaf.state.pieces:
				balance += int(DupreClassicCoreBackend.MATERIAL_VALUES.get(p.type_id,0)) * (1 if p.color == root.color else -1)
			if summary.minimum_material == null or balance < summary.minimum_material: summary.minimum_material = balance
			var targets: Array[Vector2i] = []
			if not leaf.state.battle_over and leaf.state.current_turn == root.color:
				for action in ClassicChessCore.legal_actions(leaf.state,root.color):
					if action.piece_id == root.piece_id and action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY:
						targets.append(action.target)
			var best := _best_footprint(leaf.state,targets,root.color)
			if summary.minimum_best_shot == null or best.score < summary.minimum_best_shot:
				summary.minimum_best_shot = best.score
				summary.minimum_shot_reply = reply.key()
			if best.can_target_king: summary.king_in_range_replies += 1
			if best.can_target_queen: summary.queen_in_range_replies += 1
		print("CANNON ", JSON.stringify(summary))
	quit(0 if matched else 1)


func _distance(a: Vector2i,b: Vector2i) -> int:
	return maxi(absi(a.x-b.x),absi(a.y-b.y))


func _occupants(state: ChessCoreState, anchor: Vector2i) -> Array:
	var occupants := []
	for square in CannonCoreRules.area(anchor):
		var p := state.occupant(square)
		if p != null: occupants.append("%s %s %s" % [p.color,p.type_id,square])
	return occupants


func _best_footprint(state: ChessCoreState, anchors: Array[Vector2i], side: String) -> Dictionary:
	var result := {"score":0.0, "anchor":Vector2i(-1,-1), "occupants":[], "can_target_king":false, "can_target_queen":false}
	for anchor in anchors:
		var score := DupreClassicCoreBackend._cannon_footprint_score(state,anchor,side)
		if score > result.score:
			result.score = score
			result.anchor = anchor
		for square in CannonCoreRules.area(anchor):
			var p := state.occupant(square)
			if p == null or p.color == side: continue
			if p.is_king(): result.can_target_king = true
			if p.type_id == &"queen": result.can_target_queen = true
	if result.anchor.x >= 0: result.occupants = _occupants(state,result.anchor)
	return result
