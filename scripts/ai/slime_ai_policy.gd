extends RefCounted
class_name SlimeAiPolicy

const FrontlinePolicy = preload("res://scripts/ai/dupre_frontline_policy.gd")

const MATERIAL_VALUES := {
	&"pawn": 1.0, &"bone_pawn": 1.0, &"slime_pawn": 1.0,
	&"knight": 3.0, &"bishop": 3.0, &"rook": 5.0, &"queen": 9.0,
}


static func material_value(type_id: StringName) -> float:
	return float(MATERIAL_VALUES.get(type_id, 1.0))


static func engulf_value(target_type: StringName, target_color: String, slime_color: String, target_threatened: bool, release_space: int, enemy_pressure: int) -> float:
	var value := material_value(target_type)
	var score := 0.0
	if target_color != slime_color:
		# Engulf is temporary removal, not a capture.
		score = value * (0.75 if value >= 5.0 else 0.35)
		if value <= 1.0:
			score -= 0.5
	else:
		# Allied cargo is worthwhile primarily as a rescue.
		score = value * 0.9 if target_threatened and value >= 3.0 else -value * 0.8
	score += minf(float(release_space), 4.0) * 0.12
	score -= float(enemy_pressure) * 1.5
	return score


static func choice_score(color: String, action_type: StringName, target: Vector2i, cargo_color: String, cargo_type: StringName, enemy_attackers: int, defenders: int, adjacent_empty: int) -> float:
	var advance := float(7 - target.x) if color == "white" else float(target.x)
	var center := 3.5 - absf(float(target.y) - 3.5)
	var score := advance * 0.10 + center * 0.04
	if action_type == &"split":
		score += float(adjacent_empty) * 0.08
	else:
		var cargo_value := material_value(cargo_type)
		# Put allied cargo somewhere active and safe. Place enemy cargo less
		# actively, while still avoiding a square that attacks the Slime for free.
		var cargo_sign := 1.0 if cargo_color == color else -0.35
		score += cargo_sign * (advance * 0.08 + center * 0.04) * minf(cargo_value, 5.0) / 3.0
	score += FrontlinePolicy.supported_pressure_adjustment(enemy_attackers, defenders)
	return score

