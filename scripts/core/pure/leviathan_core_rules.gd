extends RefCounted
class_name LeviathanCoreRules

const TYPE_ID := &"leviathan_king"
const DIRECTIONS := [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]


static func base_cooldown() -> int:
	return 6


static func active_targets(_state: ChessCoreState, king: ChessCorePiece) -> Array[Vector2i]:
	var targets: Array[Vector2i] = []
	for file in range(7):
		targets.append(Vector2i(7 if king.color == "white" else 0, file))
	return targets


static func active_effect(_state: ChessCoreState, _king: ChessCorePiece, _target: ChessCorePiece) -> Dictionary:
	return {"ability_id": &"tidal_wave", "tidal_wave": true}


static func area(first_file: int) -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	for row in range(8):
		cells.append(Vector2i(row, first_file))
		cells.append(Vector2i(row, first_file + 1))
	return cells


static func can_step(occupancy: Dictionary, king: ChessCorePiece, anchor: Vector2i, apply_attack_prevention := true) -> bool:
	for square in ChessPieceCatalog.footprint(TYPE_ID, anchor):
		if not Rect2i(0, 0, 8, 8).has_point(square):
			return false
		var target: ChessCorePiece = occupancy.get(square)
		if target == null or target == king:
			continue
		if target.color == king.color or (apply_attack_prevention and target.type_id == &"rhetorician_king"):
			return false
	return true


static func threatens(occupancy: Dictionary, king: ChessCorePiece, origin: Vector2i, target: Vector2i, apply_attack_prevention: bool) -> bool:
	if target in ChessPieceCatalog.footprint(TYPE_ID, origin):
		return false
	for direction: Vector2i in DIRECTIONS:
		var anchor := origin + direction
		if target in ChessPieceCatalog.footprint(TYPE_ID, anchor) and can_step(occupancy, king, anchor, apply_attack_prevention):
			return true
	return false


static func contacts(state: ChessCoreState, king: ChessCorePiece, anchor: Vector2i) -> Array[ChessCorePiece]:
	var victims: Array[ChessCorePiece] = []
	for square in ChessPieceCatalog.footprint(TYPE_ID, anchor):
		var target := state.occupant(square)
		if target != null and target != king and target not in victims:
			victims.append(target)
	return victims
