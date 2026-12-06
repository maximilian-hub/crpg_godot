extends RefCounted
class_name DupreFrontlinePolicy

## Cheap, non-authoritative posture scoring shared by aggressive Kings. Rules
## and consequences remain in the pure core; this only values settled geometry.

const CASTLE_PENALTY := 2.5
const UNSUPPORTED_PRESSURE_PENALTY := 0.9


static func is_castle(origin: Vector2i, target: Vector2i) -> bool:
	return origin.y == 4 and origin.x == target.x and target.y in [2, 6]


static func coordinate_score(color: String, coordinate: Vector2i, current_hp: int, max_hp: int, adjacent_empty: int, ability_pressure := 0.0, lane_pressure := 0.0) -> float:
	var advance := float(7 - coordinate.x) if color == "white" else float(coordinate.x)
	# Reward the first three ranks of activity; chasing the opposite back rank is
	# not inherently useful for a King.
	advance = minf(advance, 3.0)
	var center := 3.5 - absf(float(coordinate.y) - 3.5)
	var reserve := clampf(float(current_hp - 1) / float(maxi(1, max_hp - 1)), 0.0, 1.0)
	var space := minf(float(adjacent_empty), 4.0)
	return reserve * (advance * 0.28 + center * 0.10 + space * 0.05 + ability_pressure * 0.35 + lane_pressure * 0.20)


static func movement_delta(color: String, origin: Vector2i, target: Vector2i, current_hp: int, max_hp: int, origin_empty: int, target_empty: int, ability_pressure := 0.0, lane_pressure := 0.0) -> float:
	var result := coordinate_score(color, target, current_hp, max_hp, target_empty, ability_pressure, lane_pressure) \
		- coordinate_score(color, origin, current_hp, max_hp, origin_empty)
	if is_castle(origin, target):
		result -= CASTLE_PENALTY
	return result


static func adjacent_empty_in_occupancy(coordinate: Vector2i, occupancy: Dictionary) -> int:
	var result := 0
	for row in range(maxi(0, coordinate.x - 1), mini(8, coordinate.x + 2)):
		for column in range(maxi(0, coordinate.y - 1), mini(8, coordinate.y + 2)):
			var target := Vector2i(row, column)
			if target != coordinate and not occupancy.has(target):
				result += 1
	return result


static func supported_pressure_adjustment(enemy_attackers: int, defenders: int) -> float:
	if enemy_attackers <= 0:
		return 0.0
	return -float(maxi(0, enemy_attackers - defenders)) * UNSUPPORTED_PRESSURE_PENALTY

