extends ChessKingAiLayer
class_name LeviathanKingAiLayer

const STRONG_WAVE_NET := 5 # A rook's worth of pressure after friendly fire.
const SERIOUS_COLLATERAL := 3
const ROOT_WAVE_CAP := 2


func supports(king_type: StringName) -> bool:
	return king_type == &"leviathan_king"


func allows_traditional_opening() -> bool:
	return false


## Current-board exposure, not guaranteed damage two rounds from now.
## x = enemy, y = friendly, each measured in the existing policy's units.
static func _wave_exposure(occupancy: Dictionary, file: int, side: String) -> Vector2i:
	var exposure := Vector2i.ZERO
	var direction := Vector2i(-1 if side == "white" else 1, 0)
	for square in LeviathanCoreRules.area(file):
		var piece = occupancy.get(square)
		if piece == null or not (piece is ChessCorePiece or piece is ModelPiece): continue
		var type_id: StringName = piece.type_id if piece is ChessCorePiece else piece.get_position_type_id()
		if type_id == &"leviathan_king": continue
		var to := square + direction
		if Rect2i(0, 0, 8, 8).has_point(to) and not occupancy.has(to): continue
		var king: bool = piece.is_king() if piece is ChessCorePiece else piece.is_king
		var value := 12 if king else int(DupreEndgamePolicy.MATERIAL_VALUES.get(type_id, 1))
		if piece.color == side: exposure.y += value
		else: exposure.x += value
	return exposure


static func wave_score(occupancy: Dictionary, file: int, side: String, perspective: String) -> float:
	var exposure := _wave_exposure(occupancy, file, side)
	return exposure.x - exposure.y if side == perspective else exposure.y - exposure.x


static func is_wave(action: ChessPrimaryAction) -> bool:
	return action != null and action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY and action.piece is LeviathanKing


func action_policy_bonus(_model: ChessBoardModel, action: ChessPrimaryAction, perspective: String, tactical_map = null) -> float:
	if not action.piece is LeviathanKing or tactical_map == null: return 0.0
	if action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY:
		return wave_score(tactical_map.occupancy, action.target.y, action.piece.color, perspective)
	var victims := {}
	var score := 0.0
	for square in ChessPieceCatalog.footprint(action.piece.type, action.target):
		var victim = tactical_map.occupancy.get(square)
		if victim is ModelPiece and victim.color != action.piece.color and not victims.has(victim):
			victims[victim] = true
			score += 12.0 if victim.is_king else float(DupreEndgamePolicy.MATERIAL_VALUES.get(victim.get_position_type_id(), 1))
	return score


func describe_ability_action(model: ChessBoardModel, action: ChessPrimaryAction, occupancy: Dictionary) -> Array[DupreAbilityEffect]:
	if action.kind != ChessPrimaryAction.Kind.ACTIVE_ABILITY or not action.piece is LeviathanKing: return []
	var effect := DupreAbilityEffect.new()
	effect.source_piece_id = action.piece.piece_id
	effect.source_color = action.piece.color
	effect.ability_id = &"tidal_wave"
	effect.target_coordinate = action.target
	effect.trigger = DupreAbilityEffect.Trigger.SCHEDULED
	effect.kind = DupreAbilityEffect.Kind.AREA_HAZARD
	effect.certainty = DupreAbilityEffect.Certainty.CONDITIONAL
	var exposure := _wave_exposure(occupancy, action.target.y, action.piece.color)
	var strong := exposure.x - exposure.y >= STRONG_WAVE_NET
	var strategic := strong and exposure.y < SERIOUS_COLLATERAL
	effect.metadata = {"area": LeviathanCoreRules.area(action.target.y), "landing_turn": model.global_turn_number + 2,
		"friendly_fire": true, "enemy_exposure": exposure.x, "friendly_exposure": exposure.y, "high_impact": strong,
		"candidate_group": &"tidal_wave", "strategic_priority": 1 if strategic else 0,
		"strategic_reason": &"tidal_wave_pressure" if strategic else &""}
	return [effect]
