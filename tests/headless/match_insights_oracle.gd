extends RefCounted
## Original synchronous HUD analysis, retained only as an independent test oracle.

static func is_king_in_check(state: ChessCoreState, king_color: String) -> bool:
	if state == null or state.battle_over or _king_in_state(state, king_color) == null:
		return false
	var attacker := _other_color(king_color)
	var attack_turn := state.copy()
	attack_turn.current_turn = attacker
	attack_turn.resolution_context.clear()
	attack_turn.pending_choice = null
	for action in ClassicChessCore.analysis_actions(attack_turn, attacker):
		if _action_can_damage_king(attack_turn, action, king_color):
			return true
	return false


static func is_king_mate_threatened(state: ChessCoreState, king_color: String) -> bool:
	if (
		state == null
		or state.battle_over
		or state.current_turn != king_color
		or _king_in_state(state, king_color) == null
	):
		return false
	var responses := ClassicChessCore.legal_actions(state, king_color)
	if responses.is_empty():
		return _forced_pass_leaves_damage_inevitable(state, king_color)
	for response in responses:
		var result := ClassicChessCore.resolve_action(state, response, false)
		for outcome in _settled_outcomes(result):
			var king := _king_in_state(outcome, king_color)
			if king != null and not outcome.battle_over and not _opponent_can_damage_king(outcome, king_color):
				return false
			if king != null and outcome.battle_over and outcome.battle_result == king_color:
				return false
	return true


static func _forced_pass_leaves_damage_inevitable(state: ChessCoreState, king_color: String) -> bool:
	var result := ClassicChessCore.resolve_forced_passes(state, false)
	var outcomes := _settled_outcomes(result)
	if outcomes.is_empty():
		return false
	for outcome in outcomes:
		var king := _king_in_state(outcome, king_color)
		if king != null and not outcome.battle_over and not _opponent_can_damage_king(outcome, king_color):
			return false
		if king != null and outcome.battle_over and outcome.battle_result == king_color:
			return false
	return true


static func _opponent_can_damage_king(state: ChessCoreState, king_color: String) -> bool:
	var king := _king_in_state(state, king_color)
	if king == null:
		return true
	if state.battle_over:
		return false
	var attacker := _other_color(king_color)
	if state.current_turn != attacker:
		return false
	var actions := ClassicChessCore.legal_actions(state, attacker)
	if actions.is_empty():
		var passed := ClassicChessCore.resolve_forced_passes(state, false)
		for outcome in _settled_outcomes(passed):
			if _king_took_damage(state, outcome, king_color):
				return true
		return false
	for action in actions:
		if _action_can_damage_king(state, action, king_color):
			return true
	return false


static func _action_can_damage_king(state: ChessCoreState, action: ChessCoreAction, king_color: String) -> bool:
	var result := ClassicChessCore.resolve_action(state, action, false)
	for outcome in _settled_outcomes(result):
		if _king_took_damage(state, outcome, king_color):
			return true
	return false


static func _king_took_damage(before: ChessCoreState, after: ChessCoreState, king_color: String) -> bool:
	var original := _king_in_state(before, king_color)
	if original == null:
		return false
	var resolved := after.piece_by_id(original.piece_id) if after != null else null
	return resolved == null or resolved.current_hp < original.current_hp


static func _settled_outcomes(result: ChessCoreStepResult) -> Array[ChessCoreState]:
	var outcomes: Array[ChessCoreState] = []
	if result == null or result.status in [ChessCoreStepResult.Status.REJECTED, ChessCoreStepResult.Status.UNSUPPORTED]:
		return outcomes
	if result.status == ChessCoreStepResult.Status.COMPLETED:
		outcomes.append(result.state)
		return outcomes
	if result.status != ChessCoreStepResult.Status.PENDING_CHOICE or result.choice == null:
		return outcomes
	for option in result.choice.options:
		var resolved := ClassicChessCore.resolve_choice(result.state, option, false)
		outcomes.append_array(_settled_outcomes(resolved))
	return outcomes


static func _king_in_state(state: ChessCoreState, color: String) -> ChessCorePiece:
	if state == null:
		return null
	for piece in state.pieces:
		if piece.color == color and piece.is_king():
			return piece
	return null


static func _other_color(color: String) -> String:
	return "black" if color == "white" else "white"
