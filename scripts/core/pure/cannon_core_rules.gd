extends RefCounted
class_name CannonCoreRules

const TYPE_ID := &"cannon_king"
const ABILITY_ID := &"arc_mortar"
const DAMAGE := 1
const RANGE := 5
const DELAY_ROUNDS := 3
const BASE_COOLDOWN := 4
const ANCHOR_BOARD := Rect2i(0, 0, 7, 7)


static func base_cooldown() -> int:
	return BASE_COOLDOWN


static func active_targets(_state: ChessCoreState, piece: ChessCorePiece) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	var bounds := anchor_bounds(piece.coordinate)
	for row in range(bounds.position.x, bounds.end.x):
		for column in range(bounds.position.y, bounds.end.y):
			result.append(Vector2i(row, column))
	return result


static func anchor_bounds(origin: Vector2i) -> Rect2i:
	return ANCHOR_BOARD.intersection(Rect2i(origin - Vector2i.ONE * RANGE, Vector2i.ONE * (2 * RANGE + 1)))


static func active_effect(state: ChessCoreState, piece: ChessCorePiece, _target: ChessCorePiece) -> Dictionary:
	return {
		"ability_id": ABILITY_ID,
		"arc_mortar": true,
		"owner_color": piece.color,
		"landing_turn": state.global_turn_number + DELAY_ROUNDS,
	}


static func area(anchor: Vector2i) -> Array[Vector2i]:
	return [anchor, anchor + Vector2i(0, 1), anchor + Vector2i(1, 0), anchor + Vector2i(1, 1)]
