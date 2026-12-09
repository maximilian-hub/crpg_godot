extends RefCounted
class_name RhetoricianCoreRules

const TYPE_ID := &"rhetorician_king"
const ABILITY_ID := &"can_logic_move_them"
const BASE_COOLDOWN := 4
const LUNACY_THRESHOLD := 5
const SOCRATIC_TURN_COUNT := 2


## Can Words Prevent Harm? applies only to ordinary direct attacks. Keeping the
## occupancy-based contract here lets live rules and projected AI geometry ask
## the same question after transformations such as pawn promotion.
static func blocks_direct_attack_in_occupancy(attacker: ChessCorePiece, origin: Vector2i, target: Vector2i, occupancy: Dictionary) -> bool:
	if attacker == null or target == origin:
		return false
	var defender = occupancy.get(target)
	return (
		defender is ChessCorePiece
		and defender.type_id == TYPE_ID
		and defender.color != attacker.color
		and maxi(absi(origin.x - target.x), absi(origin.y - target.y)) == 1
	)


static func blocks_direct_attack(state: ChessCoreState, attacker: ChessCorePiece, target: Vector2i) -> bool:
	return state != null and attacker != null and blocks_direct_attack_in_occupancy(attacker, attacker.coordinate, target, state.occupancy)


static func base_cooldown() -> int:
	return BASE_COOLDOWN


static func active_targets(state: ChessCoreState, piece: ChessCorePiece) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	for candidate in state.pieces:
		if candidate.type_id == &"leviathan_king" or candidate.color == piece.color or candidate.current_hp <= 0:
			continue
		var delta := candidate.coordinate - piece.coordinate
		if maxi(absi(delta.x), absi(delta.y)) == 2:
			result.append(candidate.coordinate)
	result.sort_custom(func(a: Vector2i, b: Vector2i): return [a.x, a.y] < [b.x, b.y])
	return result


static func active_effect(_state: ChessCoreState, piece: ChessCorePiece, target: ChessCorePiece) -> Dictionary:
	var destination := Vector2i(-1, -1)
	if target != null:
		destination = target.coordinate
		var delta := piece.coordinate - target.coordinate
		destination += Vector2i(signi(delta.x), signi(delta.y))
	return {
		"ability_id": ABILITY_ID,
		"compel": true,
		"target_piece_id": target.piece_id if target != null else "",
		"destination": destination,
	}
