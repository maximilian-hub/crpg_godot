extends RefCounted
class_name ChessPositionEditor

static func place_piece(source: ChessPosition, piece: ChessPieceState) -> Dictionary:
	var next := source.copy()
	_clear_footprint(next, piece, piece.coordinate)
	next.pieces.append(piece.copy())
	_reset_derived_state(next)
	return _result(next)

static func move_piece(source: ChessPosition, from: Vector2i, to: Vector2i) -> Dictionary:
	var next := source.copy()
	var moving := _find_at(next, from)
	if moving == null:
		return {"position": null, "errors": ["No piece at %s." % from]}
	var destination := moving.coordinate + (to - from)
	_clear_footprint(next, moving, destination)
	moving.coordinate = destination
	_reset_derived_state(next)
	return _result(next)

static func remove_piece(source: ChessPosition, at: Vector2i) -> Dictionary:
	var next := source.copy()
	var piece := _find_at(next, at)
	if piece == null:
		return {"position": null, "errors": ["No piece at %s." % at]}
	next.pieces.erase(piece)
	_reset_derived_state(next)
	return _result(next)

static func clear_board(source: ChessPosition) -> Dictionary:
	var next := source.copy()
	next.pieces.clear()
	_reset_derived_state(next)
	return _result(next)

static func set_current_turn(source: ChessPosition, color: String) -> Dictionary:
	var next := source.copy()
	next.current_turn = color
	_reset_derived_state(next)
	return _result(next)

static func update_piece_state(source: ChessPosition, at: Vector2i, values: Dictionary) -> Dictionary:
	var next := source.copy()
	var piece := _find_at(next, at)
	if piece == null:
		return {"position": null, "errors": ["No piece at %s." % at]}
	for property in ["max_hp", "current_hp", "attack_power", "has_moved", "stunned", "stun_timer", "current_cooldown", "cooldown_reset_pending"]:
		if values.has(property):
			piece.set(property, values[property])
	_reset_derived_state(next)
	return _result(next)

static func _find_at(position: ChessPosition, at: Vector2i) -> ChessPieceState:
	for piece in position.pieces:
		if at in ChessPieceCatalog.footprint(piece.type_id, piece.coordinate):
			return piece
	return null

static func _clear_footprint(position: ChessPosition, piece: ChessPieceState, anchor: Vector2i) -> void:
	for square in ChessPieceCatalog.footprint(piece.type_id, anchor):
		var occupant := _find_at(position, square)
		if occupant != null and occupant != piece:
			position.pieces.erase(occupant)

static func _reset_derived_state(position: ChessPosition) -> void:
	if not position.autonomous_entities.is_empty() or not position.tile_effects.is_empty():
		_remove_orphaned_effects(position)
	position.last_move = ChessLastMoveState.new()
	position.battle_over = false
	position.battle_result = ""
	position.defeated_king_colors.clear()

static func _remove_orphaned_effects(position: ChessPosition) -> void:
	var piece_ids := {}
	for piece in position.pieces:
		piece_ids[piece.piece_id] = true
		var cargo: Dictionary = piece.custom_state.get("engulfed_piece", {})
		if cargo.has("id"):
			piece_ids[cargo.id] = true
	for effect: ChessTileEffectState in position.tile_effects.duplicate():
		if not effect.source_piece_id.is_empty() and not piece_ids.has(effect.source_piece_id):
			position.tile_effects.erase(effect)
	for entity: ChessAutonomousEntityState in position.autonomous_entities.duplicate():
		var missing_source := not entity.source_piece_id.is_empty() and not piece_ids.has(entity.source_piece_id)
		var missing_target := not entity.target_piece_id.is_empty() and not piece_ids.has(entity.target_piece_id)
		if missing_source or missing_target:
			position.autonomous_entities.erase(entity)

static func _result(position: ChessPosition) -> Dictionary:
	var report := ChessPositionValidator.validate(position)
	return {"position": position if report.is_structurally_valid() else null, "errors": report.structural_errors}
