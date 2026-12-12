extends "res://scripts/ai/chess_king_ai_layer.gd"
class_name NecromancerKingAiLayer

const BonePawnPiece = preload("res://scripts/pieces/bone_pawn.gd")
const DOOMED_SCORE := -100000.0
const REMOVABLE_SUMMON_PENALTY := 6.0


func supports(king_type: StringName) -> bool:
	return king_type == &"necromancer_king"


func should_describe_for_quiescence(_model: ChessBoardModel, action: ChessPrimaryAction, tactical_map: DupreTacticalMap) -> bool:
	# Only inspect summons while the Necromancer is under direct attack; ordinary
	# development and future pawn pressure belong to policy/static evaluation.
	return not tactical_map.king_attackers(action.piece.color).is_empty()


func describe_ability_action(model: ChessBoardModel, action: ChessPrimaryAction, occupancy: Dictionary) -> Array[DupreAbilityEffect]:
	if action.kind != ChessPrimaryAction.Kind.ACTIVE_ABILITY or not action.piece is NecromancerKing:
		return []
	var base := DupreTacticalMap.from_model(model).project(occupancy)
	return describe_active_placement(model, action, base)


static func is_summon(action: ChessPrimaryAction) -> bool:
	return action != null and action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY and action.piece is NecromancerKing


func describe_active_placement(model: ChessBoardModel, action: ChessPrimaryAction, base: DupreTacticalMap) -> Array[DupreAbilityEffect]:
	var effects: Array[DupreAbilityEffect] = []
	if base.occupancy.has(action.target): return effects
	var summon := AbilityEffect.new()
	summon.source_piece_id = action.piece.piece_id
	summon.source_color = action.piece.color
	summon.ability_id = &"summon_bone_pawn"
	summon.target_coordinate = action.target
	summon.kind = AbilityEffect.Kind.SUMMON
	summon.metadata = {"piece_type": "bone_pawn"}
	effects.append(summon)
	summon.metadata["placement_score"] = placement_score(model, action.piece, action.target, action.piece.color, base, true, effects)
	return effects


func action_policy_bonus(model: ChessBoardModel, action: ChessPrimaryAction, perspective: String, tactical_map = null) -> float:
	var result := 0.0
	if action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY and action.piece is NecromancerKing:
		result += placement_score(model, action.piece, action.target, perspective, tactical_map)
	return result


func exchange_policy_adjustment(model: ChessBoardModel, action: ChessPrimaryAction, perspective: String, _exchange: Dictionary, tactical_map = null) -> float:
	# Capturing a major or minor against a Necromancer is not the whole material
	# gain: Raise Dead immediately restores a Bone Pawn. Price that authoritative
	# consequence into the cheap policy without duplicating its execution rules.
	var result := 0.0
	if action.kind == ChessPrimaryAction.Kind.MOVE:
		var target: ModelPiece = model.board[action.target.x][action.target.y]
		if target != null and target.color != action.piece.color and target.current_hp <= action.piece.attack_power and _is_raise_dead_piece(target):
			var enemy_king: ModelPiece = model.get_king(target.color)
			if enemy_king is NecromancerKing:
				var best_raise := DOOMED_SCORE
				for square in _raise_dead_targets(model, target.coordinate):
					best_raise = maxf(best_raise, placement_score(model, enemy_king, square, perspective, tactical_map, false))
				if best_raise > DOOMED_SCORE:
					result += best_raise
	return result


func action_is_forcing(model: ChessBoardModel, action: ChessPrimaryAction, _perspective: String) -> bool:
	if action.kind != ChessPrimaryAction.Kind.ACTIVE_ABILITY or not action.piece is NecromancerKing:
		return false
	return _placement_is_forcing(model, action.piece, action.target)


func reaction_target_score(model: ChessBoardModel, calling_piece: ModelPiece, action_type: String, _event_data, target: Vector2i, perspective: String, tactical_map = null) -> float:
	if not calling_piece is NecromancerKing or action_type != "raise_dead":
		return -INF
	return placement_score(model, calling_piece, target, perspective, tactical_map, false)


func placement_score(model: ChessBoardModel, necromancer: ModelPiece, target: Vector2i, perspective: String, tactical_map = null, include_immediate_pressure := true, effects: Array[DupreAbilityEffect] = []) -> float:
	var base_map: DupreTacticalMap = tactical_map if tactical_map != null else DupreTacticalMap.from_model(model)
	if _doomed_placement(model, necromancer, target, base_map.occupancy):
		return DOOMED_SCORE
	var occupancy: Dictionary = base_map.occupancy.duplicate()
	var pawn := BonePawnPiece.new(necromancer.color, target)
	pawn.piece_id = "dupre_projected_bone_%s_%s" % [target.x, target.y]
	pawn.stunned = not include_immediate_pressure
	pawn.stun_timer = 1 if pawn.stunned else 0
	occupancy[target] = pawn
	var projected: DupreTacticalMap = base_map.project(occupancy)
	var attack_position := ChessAttackPosition.from_occupancy(projected.board_size, projected.occupancy)
	var own_sign := 1.0 if necromancer.color == perspective else -1.0
	var score := 1.0
	var before_attackers: int = base_map.king_attackers(necromancer.color).size()
	var after_attackers: int = projected.king_attackers(necromancer.color).size()
	score += float(before_attackers - after_attackers) * 25.0
	var rescues := after_attackers < before_attackers
	var kicks := false
	var reinforces := false
	var advance := absi(model.get_back_rank(necromancer.color) - target.x)
	if rescues and not effects.is_empty():
		var block := AbilityEffect.new()
		block.source_piece_id = necromancer.piece_id
		block.source_color = necromancer.color
		block.ability_id = &"summon_bone_pawn"
		block.target_piece_id = necromancer.piece_id
		block.target_coordinate = target
		block.kind = AbilityEffect.Kind.BLOCK
		block.metadata = {"king_attackers_removed": before_attackers - after_attackers}
		effects.append(block)
	var hit_ids := {}
	for coordinate in occupancy:
		var piece = occupancy[coordinate]
		if not piece is ModelPiece or piece == pawn:
			continue
		if piece.color != necromancer.color and pawn.can_directly_attack_square(target, coordinate, attack_position):
			if hit_ids.has(piece.piece_id): continue # Four body squares are still one king.
			hit_ids[piece.piece_id] = true
			kicks = kicks or piece.is_king or _piece_value(piece) >= 3.0
			score += 5.0 if piece.is_king else _piece_value(piece) * 0.6
			if not effects.is_empty():
				var pressure := AbilityEffect.new()
				pressure.source_piece_id = pawn.piece_id
				pressure.source_color = pawn.color
				pressure.ability_id = &"summon_bone_pawn"
				pressure.target_piece_id = piece.piece_id
				pressure.target_coordinate = coordinate
				pressure.kind = AbilityEffect.Kind.DAMAGE
				pressure.damage = pawn.attack_power
				pressure.lethal = pressure.damage >= piece.current_hp
				pressure.certainty = AbilityEffect.Certainty.CONDITIONAL
				pressure.metadata = {"summoned_attack": true}
				effects.append(pressure)
		elif piece.color == necromancer.color and not piece.is_king and _piece_value(piece) >= 5.0:
			# A new defender does not save a major which can still be captured; it
			# merely promises a recapture after the expensive piece is gone. Reward
			# only placements which actually remove every direct attacker (typically
			# by blocking a ray).
			if base_map.attack_count(coordinate, model.get_other_color(piece.color)) > 0 and projected.attack_count(coordinate, model.get_other_color(piece.color)) == 0:
				rescues = true
				score += _piece_value(piece) * 4.0
		if include_immediate_pressure and advance >= 2 and piece.color == necromancer.color and not piece.is_king:
			if pawn.can_directly_attack_square(target, coordinate, attack_position) and base_map.attack_count(coordinate, necromancer.color) == 0:
				reinforces = true
	var removable := false
	var enemy_king: ModelPiece = model.get_king(model.get_other_color(necromancer.color))
	if enemy_king is KingPiece:
		var enemy_layer = ChessKingAiRegistry.layer_for(enemy_king.get_position_type_id())
		if enemy_layer != null:
			if _piece_has_lethal_effect(enemy_layer.collect_ability_threats(model, enemy_king, projected.occupancy, 0), pawn, target):
				score -= REMOVABLE_SUMMON_PENALTY
				removable = true
	var enemy := model.get_other_color(necromancer.color)
	var supported := projected.attack_count(target, necromancer.color) > 0
	if projected.attack_count(target, enemy) > 0 and not supported:
		score -= REMOVABLE_SUMMON_PENALTY
		removable = true
	var reason := &""
	if include_immediate_pressure and not removable:
		if rescues: reason = &"bone_block"
		elif kicks: reason = &"bone_kick"
		elif supported and advance >= 2:
			for square in [Vector2i(3, 3), Vector2i(3, 4), Vector2i(4, 3), Vector2i(4, 4)]:
				if not pawn.can_directly_attack_square(target, square, attack_position): continue
				# Establish or contest control; don't pile up on a center we already own.
				if base_map.attack_count(square, necromancer.color) <= base_map.attack_count(square, enemy):
					reinforces = true
					break
			if reinforces: reason = &"bone_foothold"
	if reason != &"":
		score += 2.0 # One development bonus, not future material.
		if not effects.is_empty() and before_attackers == after_attackers:
			effects[0].metadata.merge({"candidate_group": &"bone_summon", "strategic_priority": 1, "strategic_reason": reason})
	var center := 3.5 - absf(float(target.y) - 3.5)
	score += advance * 0.08 + center * 0.04
	var result := score * own_sign
	pawn.free()
	return result


func _doomed_placement(model: ChessBoardModel, necromancer: ModelPiece, target: Vector2i, occupancy: Dictionary) -> bool:
	return occupancy.has(target) or target.x == model.get_back_rank(model.get_other_color(necromancer.color))


func _placement_is_forcing(model: ChessBoardModel, necromancer: ModelPiece, target: Vector2i) -> bool:
	var tactical := DupreTacticalMap.from_model(model)
	if _doomed_placement(model, necromancer, target, tactical.occupancy):
		return false
	var occupancy := tactical.occupancy.duplicate()
	var pawn := BonePawnPiece.new(necromancer.color, target)
	pawn.piece_id = "dupre_forcing_bone_%s_%s" % [target.x, target.y]
	occupancy[target] = pawn
	var projected: DupreTacticalMap = tactical.project(occupancy)
	if projected.king_attackers(necromancer.color).size() < tactical.king_attackers(necromancer.color).size():
		pawn.free()
		return true
	var enemy_king: ModelPiece = model.get_king(model.get_other_color(necromancer.color))
	if enemy_king is KingPiece:
		var enemy_layer = ChessKingAiRegistry.layer_for(enemy_king.get_position_type_id())
		if enemy_layer != null:
			if _piece_has_lethal_effect(enemy_layer.collect_ability_threats(model, enemy_king, projected.occupancy, 0), pawn, target):
				pawn.free()
				return false
	if projected.attack_count(target, model.get_other_color(necromancer.color)) > 0 and projected.attack_count(target, necromancer.color) == 0:
		pawn.free()
		return false
	var attack_position := ChessAttackPosition.from_occupancy(projected.board_size, projected.occupancy)
	for coordinate in occupancy:
		var piece = occupancy[coordinate]
		if piece is ModelPiece and piece.color != necromancer.color and (piece.is_king or _piece_value(piece) >= 5.0):
			if pawn.can_directly_attack_square(target, coordinate, attack_position):
				pawn.free()
				return true
		if piece is ModelPiece and piece.color == necromancer.color and not piece.is_king and _piece_value(piece) >= 5.0:
			if tactical.attack_count(coordinate, model.get_other_color(piece.color)) > 0 and projected.attack_count(coordinate, model.get_other_color(piece.color)) == 0:
				pawn.free()
				return true
	pawn.free()
	return false


func _raise_dead_targets(model: ChessBoardModel, square: Vector2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	for row in range(square.x - 1, square.x + 2):
		for column in range(square.y - 1, square.y + 2):
			var candidate := Vector2i(row, column)
			if model.is_in_bounds(row, column) and model.board[row][column] == null:
				result.append(candidate)
	return result


func _is_raise_dead_piece(piece: ModelPiece) -> bool:
	for base_type in ["knight", "rook", "bishop", "queen"]:
		if piece.type.contains(base_type):
			return true
	return false


func _piece_value(piece: ModelPiece) -> float:
	if piece.is_king: return 100.0
	match piece.type:
		"queen": return 9.0
		"rook": return 5.0
		"bishop", "knight": return 3.0
	return 1.0


func _piece_has_lethal_effect(effects: Array[DupreAbilityEffect], piece: ModelPiece, coordinate: Vector2i) -> bool:
	for effect in effects:
		if effect.lethal and (effect.target_piece_id == piece.piece_id or (effect.target_piece_id.is_empty() and effect.target_coordinate == coordinate)):
			return true
	return false
