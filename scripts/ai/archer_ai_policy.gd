extends RefCounted
class_name ArcherAiPolicy

## Shared, rules-agnostic values for the live Dupre policy and pure-core leaf
## evaluator. These values describe strategic utility; legality and outcomes
## always come from the authoritative core.
const FIRST_LOADED_ARROW_VALUE := 4.0
const SECOND_LOADED_ARROW_VALUE := 2.0
const AVAILABLE_DROPPED_ARROW_VALUE := 0.75
const DENIED_DROPPED_ARROW_VALUE := 0.15
const FRIENDLY_VOLLEY_DAMAGE_MULTIPLIER := 1.5


static func material_value(type_id: StringName, is_king := false) -> float:
	if is_king: return 12.0
	match type_id:
		&"queen": return 9.0
		&"rook": return 5.0
		&"bishop", &"knight": return 3.0
	return 1.0


static func loaded_arrow_value(arrows: int) -> float:
	match clampi(arrows, 0, 2):
		1: return FIRST_LOADED_ARROW_VALUE
		2: return FIRST_LOADED_ARROW_VALUE + SECOND_LOADED_ARROW_VALUE
	return 0.0


static func recovery_policy_bonus(arrows_before: int) -> float:
	return 1.5 if arrows_before <= 0 else (0.8 if arrows_before == 1 else 0.0)


static func denial_policy_bonus(enemy_arrows: int) -> float:
	return 0.45 if enemy_arrows <= 0 else (0.2 if enemy_arrows == 1 else 0.0)


static func draw_policy_score(type_id: StringName, current_hp: int, is_king: bool, arrows: int) -> float:
	var value := material_value(type_id, is_king)
	var impact := (18.0 if current_hp <= 1 else 12.0) if is_king else value * (0.9 if current_hp <= 1 else 0.35)
	# Beginning Draw does not spend the arrow yet, but a last-arrow shot at a
	# minor target should lose a close policy tie to a reusable tactical move.
	if arrows <= 1 and not is_king and value < 5.0:
		impact -= 0.5
	return impact


static func pending_draw_pressure(type_id: StringName, current_hp: int, is_king: bool, ready_in_turn_entries: int) -> float:
	var value := material_value(type_id, is_king)
	var impact := (80.0 if current_hp <= 1 else 24.0) if is_king else value * (8.0 if current_hp <= 1 else 2.0)
	return impact / (1.0 + 0.35 * float(maxi(0, ready_in_turn_entries - 1)))


static func damage_value(type_id: StringName, current_hp: int, max_hp: int, is_king: bool) -> float:
	if is_king:
		return 50.0 if current_hp > 1 else 250.0
	var value := material_value(type_id, false) * 10.0
	return value if current_hp <= 1 else value * 0.3 / float(maxi(1, max_hp))


static func volley_expected_score(occupancy: Dictionary, archer_color: String, archer_square: Vector2i) -> float:
	var squares := ArcherCoreRules.volley_candidates(occupancy, archer_color, archer_square)
	if squares.is_empty():
		return 0.0
	var probability := minf(1.0, float(ArcherCoreRules.VOLLEY_SQUARE_COUNT) / squares.size())
	var score := 0.0
	for square in squares:
		var piece = occupancy.get(square)
		var value: float
		if piece is ChessCorePiece:
			value = damage_value(piece.type_id, piece.current_hp, piece.max_hp, piece.is_king())
		elif piece is ModelPiece:
			value = damage_value(piece.get_position_type_id(), piece.current_hp, piece.max_hp, piece.is_king)
		else:
			continue
		score += -value * FRIENDLY_VOLLEY_DAMAGE_MULTIPLIER if piece.color == archer_color else value
	return score * probability / 10.0
