extends "res://scripts/ai/chess_king_ai_layer.gd"
class_name ArcherKingAiLayer

const ArcherPolicy := preload("res://scripts/ai/archer_ai_policy.gd")


func supports(king_type: StringName) -> bool:
	return king_type == &"archer_king"


func support_level() -> SupportLevel:
	return SupportLevel.ENHANCED


func action_policy_bonus(model: ChessBoardModel, action: ChessPrimaryAction, perspective: String, tactical_map = null) -> float:
	var result := 0.0
	if action.piece is ArcherKing:
		var archer := action.piece as ArcherKing
		if action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY:
			result += _volley_expected_score_model(model, archer)
		elif action.kind == ChessPrimaryAction.Kind.MOVE:
			var target: ModelPiece = model.board[action.target.x][action.target.y]
			if target != null and target.color != archer.color:
				# The generic root scorer assumes an occupied MOVE is an immediate
				# capture. Archer instead commits to a delayed Draw.
				result += ArcherPolicy.draw_policy_score(target.get_position_type_id(), target.current_hp, target.is_king, archer.arrows) - ArcherPolicy.material_value(target.get_position_type_id(), target.is_king)
	result += _arrow_square_action_bonus(model, action, perspective)
	result += _pending_enemy_draw_response_bonus(model, action, perspective, tactical_map)
	return result


func exchange_policy_adjustment(model: ChessBoardModel, action: ChessPrimaryAction, _perspective: String, exchange: Dictionary, _tactical_map = null) -> float:
	if action.kind != ChessPrimaryAction.Kind.MOVE or not action.piece is ArcherKing:
		return 0.0
	var target: ModelPiece = model.board[action.target.x][action.target.y]
	if target == null or target.color == action.piece.color:
		return 0.0
	# Cancel the ordinary exchange analyzer's imagined capture and relocation.
	return ArcherPolicy.material_value(target.get_position_type_id(), target.is_king) - float(exchange.get("delta", 0.0))


func action_is_forcing(model: ChessBoardModel, action: ChessPrimaryAction, _perspective: String) -> bool:
	if not action.piece is ArcherKing:
		return false
	if action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY:
		return _volley_expected_score_model(model, action.piece) >= 6.0
	var target: ModelPiece = model.board[action.target.x][action.target.y]
	return target != null and target.color != action.piece.color and (target.is_king or ArcherPolicy.material_value(target.get_position_type_id()) >= 5.0)


func collect_ability_threats(model: ChessBoardModel, king: KingPiece, occupancy: Dictionary, horizon: int = 0) -> Array[DupreAbilityEffect]:
	var result: Array[DupreAbilityEffect] = []
	if not king is ArcherKing or not king.is_drawing():
		return result
	var ready_in := 1
	if ready_in > horizon:
		return result
	var target_coordinate := _coordinate_by_id(occupancy, king.draw_target_piece_id)
	var target: ModelPiece = occupancy.get(target_coordinate)
	if target == null or target.color == king.color or not _can_shoot_in_occupancy(king, target_coordinate, occupancy):
		return result
	var effect := AbilityEffect.new()
	effect.source_piece_id = king.piece_id
	effect.source_color = king.color
	effect.ability_id = &"sharpshooter_draw"
	effect.target_piece_id = target.piece_id
	effect.target_coordinate = target_coordinate
	effect.trigger = AbilityEffect.Trigger.SCHEDULED
	effect.kind = AbilityEffect.Kind.DAMAGE
	effect.damage = 1
	effect.lethal = target.current_hp <= 1
	effect.ready_in_turn_entries = ready_in
	effect.certainty = AbilityEffect.Certainty.CERTAIN
	effect.metadata = {"tracks_piece": true, "requires_line_of_sight": true, "cancelled_by_suppression": true}
	result.append(effect)
	return result


func has_ability_threat_effects() -> bool:
	return true


func describe_ability_action(model: ChessBoardModel, action: ChessPrimaryAction, _occupancy: Dictionary) -> Array[DupreAbilityEffect]:
	if action.kind != ChessPrimaryAction.Kind.ACTIVE_ABILITY or not action.piece is ArcherKing:
		return []
	var score := _volley_expected_score_model(model, action.piece)
	var effect := AbilityEffect.new()
	effect.source_piece_id = action.piece.piece_id
	effect.source_color = action.piece.color
	effect.ability_id = ArcherKing.ACTIVE_ABILITY_ID
	effect.target_coordinate = action.piece.coordinate
	effect.kind = AbilityEffect.Kind.AREA_HAZARD
	effect.certainty = AbilityEffect.Certainty.SIMULATION_REQUIRED
	effect.metadata = {
		"randomized": true,
		"high_impact": score >= 6.0,
		"candidate_group": &"archer_volley",
		"strategic_priority": 1 if score >= 6.0 else 0,
		"strategic_reason": &"archer_volley_value" if score >= 6.0 else &"",
	}
	return [effect]


func evaluation_bonus(model: ChessBoardModel, perspective: String) -> float:
	var result := 0.0
	for color in [perspective, model.get_other_color(perspective)]:
		var archer := model.get_king(color)
		if not archer is ArcherKing:
			continue
		var value := ArcherPolicy.loaded_arrow_value(archer.arrows)
		if archer.is_drawing():
			var target: ModelPiece = model.find_piece_by_id(archer.draw_target_piece_id)
			if target != null and _can_shoot_in_occupancy(archer, target.coordinate, _model_occupancy(model)):
				value += ArcherPolicy.pending_draw_pressure(target.get_position_type_id(), target.current_hp, target.is_king, 1)
		for effect in model.tile_effects:
			if effect.type_id != &"archer_arrow" or effect.source_piece_id != archer.piece_id:
				continue
			var occupant: ModelPiece = model.board[effect.coordinate.x][effect.coordinate.y]
			value += ArcherPolicy.DENIED_DROPPED_ARROW_VALUE if occupant != null and occupant.color != color else ArcherPolicy.AVAILABLE_DROPPED_ARROW_VALUE
		result += value if color == perspective else -value
	return result


func _arrow_square_action_bonus(model: ChessBoardModel, action: ChessPrimaryAction, perspective: String) -> float:
	if action.kind != ChessPrimaryAction.Kind.MOVE:
		return 0.0
	for effect in model.tile_effects:
		if effect.type_id != &"archer_arrow" or effect.coordinate != action.target:
			continue
		var archer: ModelPiece = model.find_piece_by_id(effect.source_piece_id)
		if not archer is ArcherKing:
			continue
		if effect.owner_color == perspective and action.piece.color == perspective:
			return ArcherPolicy.recovery_policy_bonus(archer.arrows)
		if effect.owner_color != perspective and action.piece.color == perspective:
			return ArcherPolicy.denial_policy_bonus(archer.arrows)
	return 0.0


func _pending_enemy_draw_response_bonus(model: ChessBoardModel, action: ChessPrimaryAction, perspective: String, tactical_map) -> float:
	var enemy := model.get_king(model.get_other_color(perspective))
	if not enemy is ArcherKing or not enemy.is_drawing():
		return 0.0
	var target: ModelPiece = model.find_piece_by_id(enemy.draw_target_piece_id)
	if target == null or target.color != perspective:
		return 0.0
	var occupancy: Dictionary = tactical_map.occupancy.duplicate() if tactical_map != null else _model_occupancy(model)
	_apply_move_projection(occupancy, action)
	var projected_archer: ModelPiece = _piece_by_id(occupancy, enemy.piece_id)
	var projected_target: ModelPiece = _piece_by_id(occupancy, target.piece_id)
	if projected_archer == null or projected_target == null or not _can_shoot_in_occupancy(enemy, action.target if action.piece == target else projected_target.coordinate, occupancy):
		return ArcherPolicy.pending_draw_pressure(target.get_position_type_id(), target.current_hp, target.is_king, 1) / 10.0
	return 0.0


func _volley_expected_score_model(model: ChessBoardModel, archer: ArcherKing) -> float:
	var enemy_color := model.get_other_color(archer.color)
	var rear_rank := model.get_back_rank(enemy_color)
	var furthest_rank := rear_rank
	for row in model.board:
		for piece in row:
			if piece == null or piece.color != enemy_color: continue
			furthest_rank = mini(furthest_rank, piece.coordinate.x) if enemy_color == "white" else maxi(furthest_rank, piece.coordinate.x)
	var square_count := (absi(furthest_rank - rear_rank) + 1) * 8
	var probability := minf(1.0, float(ArcherKing.VOLLEY_SQUARE_COUNT) / float(maxi(1, square_count)))
	var score := 0.0
	for row in model.board:
		for piece in row:
			if piece == null or piece.coordinate.x < mini(rear_rank, furthest_rank) or piece.coordinate.x > maxi(rear_rank, furthest_rank): continue
			var value := ArcherPolicy.damage_value(piece.get_position_type_id(), piece.current_hp, piece.max_hp, piece.is_king) * probability / 10.0
			score += value if piece.color != archer.color else -value * ArcherPolicy.FRIENDLY_VOLLEY_DAMAGE_MULTIPLIER
	return score


func _can_shoot_in_occupancy(archer: ArcherKing, target: Vector2i, occupancy: Dictionary) -> bool:
	var archer_coordinate := archer.coordinate
	var archer_present := false
	for coordinate in occupancy:
		var piece = occupancy[coordinate]
		if piece is ModelPiece and piece.piece_id == archer.piece_id:
			archer_coordinate = coordinate
			archer_present = true
			break
	if not archer_present:
		return false
	for row in range(maxi(0, archer_coordinate.x - 1), mini(8, archer_coordinate.x + 2)):
		for column in range(maxi(0, archer_coordinate.y - 1), mini(8, archer_coordinate.y + 2)):
			var adjacent = occupancy.get(Vector2i(row, column))
			if adjacent is ModelPiece and adjacent.color != archer.color:
				return false
	var distance := maxi(absi(target.x - archer_coordinate.x), absi(target.y - archer_coordinate.y))
	if distance < 2 or distance > 3:
		return false
	return ChessAttackPosition.from_occupancy(Vector2i(8, 8), occupancy).get_visibility_map(archer_coordinate).has(target)


func _apply_move_projection(occupancy: Dictionary, action: ChessPrimaryAction) -> void:
	if action.kind != ChessPrimaryAction.Kind.MOVE:
		return
	occupancy.erase(action.piece.coordinate)
	occupancy.erase(action.target)
	occupancy[action.target] = action.piece


func _piece_by_id(occupancy: Dictionary, piece_id: String) -> ModelPiece:
	for coordinate in occupancy:
		var piece = occupancy[coordinate]
		if piece is ModelPiece and piece.piece_id == piece_id:
			return piece
	return null


func _coordinate_by_id(occupancy: Dictionary, piece_id: String) -> Vector2i:
	for coordinate in occupancy:
		var piece = occupancy[coordinate]
		if piece is ModelPiece and piece.piece_id == piece_id:
			return coordinate
	return Vector2i(-1, -1)


func _model_occupancy(model: ChessBoardModel) -> Dictionary:
	var result := {}
	for row in model.board:
		for piece in row:
			if piece != null: result[piece.coordinate] = piece
	return result
