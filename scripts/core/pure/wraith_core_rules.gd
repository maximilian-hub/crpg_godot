extends RefCounted
class_name WraithCoreRules

const TYPE_ID := &"wraith_king"
const ABILITY_ID := &"summon_wraith"
const DAMAGE := 1
const MOVE_INTERVAL_ROUNDS := 3
const MAX_ACTIVE_WRAITHS := 2
const CURSE_MARK_RANDOM_STREAM: StringName = &"wraith_curse_mark"


static func base_cooldown() -> int:
	return 0


static func active_targets(state: ChessCoreState, piece: ChessCorePiece) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	var owned := entities_from_source(state, piece.piece_id)
	var replacement: ChessCoreAutonomousEntity = owned[0] if owned.size() >= MAX_ACTIVE_WRAITHS else null
	var unavailable := {}
	for entity in owned:
		if entity != replacement:
			unavailable[entity.target_piece_id] = true
	for candidate in state.pieces:
		if candidate.current_hp > 0 and candidate.color != piece.color and not unavailable.has(candidate.piece_id):
			result.append_array(ChessPieceCatalog.footprint(candidate.type_id, candidate.coordinate))
	result.sort_custom(func(a: Vector2i, b: Vector2i): return [a.x, a.y] < [b.x, b.y])
	return result


static func active_effect(_state: ChessCoreState, _piece: ChessCorePiece, target: ChessCorePiece) -> Dictionary:
	return {
		"ability_id": ABILITY_ID,
		"summon_wraith": true,
		"target_piece_id": target.piece_id if target != null else "",
	}


static func entities_from_source(state: ChessCoreState, source_piece_id: String) -> Array[ChessCoreAutonomousEntity]:
	var result: Array[ChessCoreAutonomousEntity] = []
	for entity in state.autonomous_entities:
		if entity.type_id == &"wraith" and entity.source_piece_id == source_piece_id:
			result.append(entity)
	return result


static func next_projectile_square(state: ChessCoreState, origin: Vector2i, target: ChessCorePiece) -> Vector2i:
	var near_corner := target.coordinate
	var far_corner := near_corner + Vector2i.ONE if target.type_id == &"leviathan_king" else near_corner
	var waypoint := origin.clamp(near_corner, far_corner)
	var distance := _king_distance(origin, waypoint)
	if distance <= 1 or state.tile_effects.is_empty():
		return origin + (waypoint - origin).sign()

	# Between marks the wraith can cross any square. Search just the marks,
	# working back from the target. Costs sort by activations, then by steps.
	# Entering a mark saves one activation because the next step is immediate.
	var costs: Dictionary[Vector2i, Vector2i] = {}
	for effect in state.tile_effects:
		var square := effect.coordinate
		if effect.type_id != &"cursed_mark" or square == origin:
			continue
		var remaining := _king_distance(square, square.clamp(near_corner, far_corner))
		if remaining > 0: # Impact takes priority over a mark on the target.
			costs[square] = Vector2i(remaining, remaining)
	var best := Vector2i(distance, distance)
	while not costs.is_empty():
		var nearest: Vector2i = costs.keys()[0]
		for square in costs:
			if costs[square] < costs[nearest] or (costs[square] == costs[nearest] and square < nearest):
				nearest = square
		var tail := costs[nearest]
		if tail >= best:
			break
		costs.erase(nearest)
		var steps := _king_distance(origin, nearest)
		var via := Vector2i(steps - 1, steps) + tail
		if via < best:
			best = via
			waypoint = nearest
		for square in costs:
			steps = _king_distance(square, nearest)
			via = Vector2i(steps - 1, steps) + tail
			if via < costs[square]:
				costs[square] = via
	return origin + (waypoint - origin).sign()


static func _king_distance(a: Vector2i, b: Vector2i) -> int:
	var delta := (a - b).abs()
	return maxi(delta.x, delta.y)
