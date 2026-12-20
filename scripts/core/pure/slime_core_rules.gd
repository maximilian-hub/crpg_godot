extends RefCounted
class_name SlimeCoreRules

const TYPE_ID := &"slime_king"
const PAWN_TYPE_ID := &"slime_pawn"
const ABILITY_ID := &"engulf"
const RELEASE_ABILITY_ID := &"spit_out"
const BASE_COOLDOWN := 3
const MAX_ENGULF_TURNS := 2
const ADJACENT_OFFSETS: Array[Vector2i] = [
	Vector2i(-1, -1), Vector2i(-1, 0), Vector2i(-1, 1),
	Vector2i(0, -1), Vector2i(0, 1),
	Vector2i(1, -1), Vector2i(1, 0), Vector2i(1, 1),
]


static func base_cooldown() -> int:
	return BASE_COOLDOWN


static func is_engulfing(piece: ChessCorePiece) -> bool:
	return piece != null and not engulfed_snapshot(piece).is_empty()


static func engulfed_snapshot(piece: ChessCorePiece) -> Dictionary:
	var value = piece.custom_state.get("engulfed_piece", {}) if piece != null else {}
	return value if value is Dictionary else {}


static func turns_remaining(piece: ChessCorePiece) -> int:
	return clampi(int(piece.custom_state.get("engulf_turns_remaining", 0)), 0, MAX_ENGULF_TURNS) if piece != null else 0


static func active_targets(state: ChessCoreState, piece: ChessCorePiece) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	if is_engulfing(piece):
		return adjacent_empty_squares(state, piece) if turns_remaining(piece) > 0 else result
	for offset in ADJACENT_OFFSETS:
		var coordinate := piece.coordinate + offset
		if coordinate.x < 0 or coordinate.y < 0 or coordinate.x >= 8 or coordinate.y >= 8:
			continue
		var target := state.occupant(coordinate)
		if target != null and not target.is_king():
			result.append(coordinate)
	return result


static func adjacent_empty_squares(state: ChessCoreState, piece: ChessCorePiece) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	for offset in ADJACENT_OFFSETS:
		var target := piece.coordinate + offset
		if target.x >= 0 and target.y >= 0 and target.x < 8 and target.y < 8 and state.occupant(target) == null:
			result.append(target)
	return result


static func active_effect(_state: ChessCoreState, piece: ChessCorePiece, target: ChessCorePiece) -> Dictionary:
	if is_engulfing(piece):
		return {
			"ability_id": RELEASE_ABILITY_ID,
			"release_engulfed": true,
			"piece_id": piece.piece_id,
		}
	return {
		"ability_id": ABILITY_ID,
		"engulf": true,
		"piece_id": piece.piece_id,
		"target_piece_id": target.piece_id if target != null else "",
	}


static func validate_custom_state(piece: ChessPieceState) -> bool:
	var allowed := ["engulfed_piece", "engulf_turns_remaining"]
	if piece.custom_state.keys().any(func(key): return String(key) not in allowed):
		return false
	var snapshot = piece.custom_state.get("engulfed_piece", {})
	if not snapshot is Dictionary:
		return false
	var remaining := int(piece.custom_state.get("engulf_turns_remaining", 0))
	if remaining < 0 or remaining > MAX_ENGULF_TURNS:
		return false
	if snapshot.is_empty():
		return remaining == 0
	return validate_snapshot(snapshot)


static func validate_snapshot(snapshot: Dictionary) -> bool:
	var allowed := ["type", "id", "color", "coordinate", "max_hp", "current_hp", "attack_power", "has_moved", "stunned", "stun_timer", "current_cooldown", "cooldown_reset_pending", "initial_cooldown_turn_pending", "granted_movement_types", "custom"]
	if snapshot.keys().any(func(key): return String(key) not in allowed):
		return false
	var type_id := ChessPieceCatalog.normalize_type_id(StringName(snapshot.get("type", &"")))
	if type_id not in [&"checker", &"pawn", &"bone_pawn", PAWN_TYPE_ID, &"knight", &"bishop", &"rook", &"queen"]:
		return false
	var coordinate = snapshot.get("coordinate", [])
	if not coordinate is Array or coordinate.size() != 2:
		return false
	if int(coordinate[0]) < 0 or int(coordinate[1]) < 0 or int(coordinate[0]) >= 8 or int(coordinate[1]) >= 8:
		return false
	if String(snapshot.get("id", "")).is_empty() or String(snapshot.get("color", "")) not in ["white", "black"]:
		return false
	var max_hp := int(snapshot.get("max_hp", 0))
	var current_hp := int(snapshot.get("current_hp", -1))
	if max_hp <= 0 or current_hp <= 0 or current_hp > max_hp or int(snapshot.get("stun_timer", 0)) < 0:
		return false
	if not snapshot.get("granted_movement_types", []) is Array or not snapshot.get("custom", {}) is Dictionary:
		return false
	var custom: Dictionary = snapshot.get("custom", {})
	if not custom.is_empty() and (type_id != &"checker" or custom.size() != 1 or not custom.get("crowned") is bool):
		return false
	if int(snapshot.get("current_cooldown", 0)) != 0 or bool(snapshot.get("cooldown_reset_pending", false)) or bool(snapshot.get("initial_cooldown_turn_pending", false)):
		return false
	for movement_type in snapshot.get("granted_movement_types", []):
		if StringName(movement_type) not in [&"pawn", &"knight", &"bishop", &"rook"]:
			return false
	return true


static func normalize_custom_state(piece: ChessCorePiece) -> void:
	var snapshot := engulfed_snapshot(piece).duplicate(true)
	piece.custom_state = {
		"engulfed_piece": snapshot,
		"engulf_turns_remaining": turns_remaining(piece) if not snapshot.is_empty() else 0,
	}


static func snapshot_piece(piece: ChessCorePiece) -> Dictionary:
	return {
		"type": String(piece.type_id),
		"id": piece.piece_id,
		"color": piece.color,
		"coordinate": [piece.coordinate.x, piece.coordinate.y],
		"max_hp": piece.max_hp,
		"current_hp": piece.current_hp,
		"attack_power": piece.attack_power,
		"has_moved": piece.has_moved,
		"stunned": piece.stunned,
		"stun_timer": piece.stun_timer,
		"current_cooldown": piece.current_cooldown,
		"cooldown_reset_pending": piece.cooldown_reset_pending,
		"initial_cooldown_turn_pending": piece.initial_cooldown_turn_pending,
		"granted_movement_types": Array(piece.granted_movement_types).map(func(value): return String(value)),
		"custom": piece.custom_state.duplicate(true),
	}


static func restore_snapshot(snapshot: Dictionary, coordinate: Vector2i) -> ChessCorePiece:
	if not validate_snapshot(snapshot):
		return null
	var piece := ChessCorePiece.new()
	piece.type_id = ChessPieceCatalog.normalize_type_id(StringName(snapshot.type))
	piece.piece_id = String(snapshot.id)
	piece.color = String(snapshot.color)
	piece.coordinate = coordinate
	piece.max_hp = int(snapshot.max_hp)
	piece.current_hp = int(snapshot.current_hp)
	piece.attack_power = int(snapshot.attack_power)
	piece.has_moved = bool(snapshot.has_moved)
	piece.stunned = bool(snapshot.stunned)
	piece.stun_timer = int(snapshot.stun_timer)
	piece.current_cooldown = int(snapshot.current_cooldown)
	piece.cooldown_reset_pending = bool(snapshot.cooldown_reset_pending)
	piece.initial_cooldown_turn_pending = bool(snapshot.initial_cooldown_turn_pending)
	for movement_type in snapshot.granted_movement_types:
		piece.granted_movement_types.append(StringName(movement_type))
	piece.custom_state = snapshot.custom.duplicate(true)
	return piece
