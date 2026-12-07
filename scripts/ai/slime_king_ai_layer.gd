extends "res://scripts/ai/chess_king_ai_layer.gd"
class_name SlimeKingAiLayer

const FrontlinePolicy = preload("res://scripts/ai/dupre_frontline_policy.gd")
const SlimePolicy = preload("res://scripts/ai/slime_ai_policy.gd")


func supports(king_type: StringName) -> bool:
	return king_type == &"slime_king"


func support_level() -> SupportLevel:
	return SupportLevel.ENHANCED


func accepts_opening_book_action(_model: ChessBoardModel, action: ChessPrimaryAction) -> bool:
	return not (action.kind == ChessPrimaryAction.Kind.MOVE and action.piece is SlimeKing and FrontlinePolicy.is_castle(action.piece.coordinate, action.target))


func tolerates_projected_king_pressure(_model: ChessBoardModel, action: ChessPrimaryAction, current_attackers: int, projected_attackers: int, projected_map: DupreTacticalMap) -> bool:
	if action.kind != ChessPrimaryAction.Kind.MOVE or not action.piece is SlimeKing:
		return false
	# Retain only one-new-attacker, high-reserve moves for tactical verification.
	# This is not a declaration of safety.
	return action.piece.current_hp >= 5 and projected_attackers == current_attackers + 1 and FrontlinePolicy.adjacent_empty_in_occupancy(action.target, projected_map.occupancy) >= 2


func action_policy_bonus(model: ChessBoardModel, action: ChessPrimaryAction, _perspective: String, tactical_map = null) -> float:
	if not action.piece is SlimeKing:
		return 0.0
	var base_map: DupreTacticalMap = tactical_map if tactical_map != null else DupreTacticalMap.from_model(model)
	if action.kind == ChessPrimaryAction.Kind.MOVE:
		var occupancy := base_map.occupancy.duplicate()
		var origin_space := FrontlinePolicy.adjacent_empty_in_occupancy(action.piece.coordinate, occupancy)
		occupancy.erase(action.piece.coordinate)
		occupancy.erase(action.target)
		occupancy[action.target] = action.piece
		var target_space := FrontlinePolicy.adjacent_empty_in_occupancy(action.target, occupancy)
		return FrontlinePolicy.movement_delta(action.piece.color, action.piece.coordinate, action.target, action.piece.current_hp, action.piece.max_hp, origin_space, target_space)
	if not action.piece.engulfed_piece.is_empty():
		return 0.25
	var target: ModelPiece = model.board[action.target.x][action.target.y]
	if target == null:
		return -4.0
	var threatened := base_map.attack_count(target.coordinate, model.get_other_color(target.color)) > 0
	var enemy_pressure := base_map.attack_count(target.coordinate, model.get_other_color(action.piece.color))
	var occupancy_after := base_map.occupancy.duplicate()
	occupancy_after.erase(action.piece.coordinate)
	occupancy_after.erase(target.coordinate)
	occupancy_after[action.target] = action.piece
	return SlimePolicy.engulf_value(target.get_position_type_id(), target.color, action.piece.color, threatened, FrontlinePolicy.adjacent_empty_in_occupancy(action.target, occupancy_after), enemy_pressure)


func describe_ability_action(model: ChessBoardModel, action: ChessPrimaryAction, _occupancy: Dictionary) -> Array[DupreAbilityEffect]:
	if action.kind != ChessPrimaryAction.Kind.ACTIVE_ABILITY or not action.piece is SlimeKing:
		return []
	var target: ModelPiece = model.board[action.target.x][action.target.y]
	if target == null:
		return []
	var effect := AbilityEffect.new()
	effect.source_piece_id = action.piece.piece_id
	effect.source_color = action.piece.color
	effect.ability_id = SlimeKing.ACTIVE_ABILITY_ID
	effect.target_piece_id = target.piece_id
	effect.target_coordinate = target.coordinate
	effect.kind = AbilityEffect.Kind.FORCED_MOVEMENT
	effect.certainty = AbilityEffect.Certainty.SIMULATION_REQUIRED
	effect.metadata = {
		"temporary_removal": true,
		"source_relocation": action.piece.engulfed_piece.is_empty(),
		"high_impact": target.is_king or _piece_value(target) >= 5.0,
	}
	return [effect]


func action_is_forcing(model: ChessBoardModel, action: ChessPrimaryAction, _perspective: String) -> bool:
	if action.kind != ChessPrimaryAction.Kind.ACTIVE_ABILITY or not action.piece is SlimeKing:
		return false
	var target := model.board[action.target.x][action.target.y] as ModelPiece
	return target != null and target.color != action.piece.color and target.type in ["queen", "rook"]


func reaction_target_score(model: ChessBoardModel, calling_piece: ModelPiece, action_type: String, _event_data, target: Vector2i, _perspective: String, tactical_map = null) -> float:
	if not calling_piece is SlimeKing or action_type not in ["split", "engulf_release"]:
		return -INF
	var tactical: DupreTacticalMap = tactical_map if tactical_map != null else DupreTacticalMap.from_model(model)
	var enemy := model.get_other_color(calling_piece.color)
	var cargo: Dictionary = calling_piece.engulfed_piece
	return SlimePolicy.choice_score(calling_piece.color, StringName(action_type), target, String(cargo.get("color", calling_piece.color)), StringName(cargo.get("type", &"pawn")), tactical.attack_count(target, enemy), tactical.attack_count(target, calling_piece.color), FrontlinePolicy.adjacent_empty_in_occupancy(target, tactical.occupancy))


func evaluation_bonus(model: ChessBoardModel, perspective: String) -> float:
	var result := 0.0
	var occupancy := {}
	for row in model.board:
		for piece in row:
			if piece != null:
				occupancy[piece.coordinate] = piece
	for color in [perspective, model.get_other_color(perspective)]:
		var king := model.get_king(color)
		if not king is SlimeKing:
			continue
		var score := FrontlinePolicy.coordinate_score(color, king.coordinate, king.current_hp, king.max_hp, FrontlinePolicy.adjacent_empty_in_occupancy(king.coordinate, occupancy))
		result += score if color == perspective else -score
	return result


func _piece_value(piece: ModelPiece) -> float:
	return SlimePolicy.material_value(piece.get_position_type_id())
