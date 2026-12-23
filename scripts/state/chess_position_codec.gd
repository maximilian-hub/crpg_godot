extends RefCounted
class_name ChessPositionCodec

static func to_dictionary(position: ChessPosition) -> Dictionary:
	var piece_dicts: Array[Dictionary] = []
	var sorted_pieces := position.pieces.duplicate()
	sorted_pieces.sort_custom(func(a: ChessPieceState, b: ChessPieceState):
		return [a.coordinate.x, a.coordinate.y, String(a.type_id), a.color] < [b.coordinate.x, b.coordinate.y, String(b.type_id), b.color])
	for piece in sorted_pieces:
		piece_dicts.append({
			"type": String(piece.type_id), "color": piece.color,
			"id": piece.piece_id,
			"coordinate": [piece.coordinate.x, piece.coordinate.y],
			"max_hp": piece.max_hp, "current_hp": piece.current_hp,
			"attack_power": piece.attack_power, "has_moved": piece.has_moved,
			"stunned": piece.stunned, "stun_timer": piece.stun_timer,
			"current_cooldown": piece.current_cooldown,
			"cooldown_reset_pending": piece.cooldown_reset_pending,
			"initial_cooldown_turn_pending": piece.initial_cooldown_turn_pending,
			"granted_movement_types": Array(piece.granted_movement_types).map(func(value): return String(value)),
			"custom": piece.custom_state.duplicate(true),
		})
	var last = null
	if position.last_move != null and position.last_move.is_present:
		last = {
			"from": [position.last_move.from.x, position.last_move.from.y],
			"to": [position.last_move.to.x, position.last_move.to.y],
			"piece_type": String(position.last_move.piece_type_id),
			"piece_color": position.last_move.piece_color,
		}
	var effect_dicts: Array[Dictionary] = []
	var sorted_effects := position.tile_effects.duplicate()
	sorted_effects.sort_custom(func(a: ChessTileEffectState, b: ChessTileEffectState): return a.effect_id < b.effect_id)
	for effect in sorted_effects:
		effect_dicts.append({"id": effect.effect_id, "type": String(effect.type_id), "coordinate": [effect.coordinate.x, effect.coordinate.y], "owner_color": effect.owner_color, "source_piece_id": effect.source_piece_id, "custom": effect.custom_state.duplicate(true)})
	var entity_dicts: Array[Dictionary] = []
	# Wraiths activate and are replaced in summon order. Sorting their IDs
	# as text puts entity_10 ahead of entity_9 and changes legal targets.
	var entities := position.autonomous_entities.duplicate()
	if not entities.any(func(e: ChessAutonomousEntityState): return e.type_id == &"wraith"):
		entities.sort_custom(func(a: ChessAutonomousEntityState, b: ChessAutonomousEntityState): return a.entity_id < b.entity_id)
	for entity in entities:
		entity_dicts.append({"id": entity.entity_id, "type": String(entity.type_id), "coordinate": [entity.coordinate.x, entity.coordinate.y], "owner_color": entity.owner_color, "source_piece_id": entity.source_piece_id, "target_piece_id": entity.target_piece_id, "custom": entity.custom_state.duplicate(true)})
	var data := {
		"schema": "crpg_chess_position", "version": position.schema_version,
		"board": {"rows": position.board_size.x, "columns": position.board_size.y, "type": String(position.board_type)},
		"current_turn": position.current_turn, "last_move": last,
		"global_turn_number": position.global_turn_number,
		"next_state_id": position.next_state_id,
		"rules": {"active_ability_cooldowns_disabled": position.active_ability_cooldowns_disabled},
		"battle": {"over": position.battle_over, "result": position.battle_result, "defeated_king_colors": position.defeated_king_colors.duplicate()},
		"lunacy": {"white": int(position.lunacy_by_color.get("white", 0)), "black": int(position.lunacy_by_color.get("black", 0)), "socratic_turns": position.socratic_turns_by_color.duplicate(true)},
		"random_states": _encode_random_states(position.random_states),
		"pieces": piece_dicts, "tile_effects": effect_dicts, "autonomous_entities": entity_dicts,
	}

	if not position.fool_captures.is_empty():
		data["fool_captures"] = position.fool_captures.duplicate()
		data.battle["reason"] = position.victory_reason
	return data

static func to_json(position: ChessPosition, pretty := true) -> String:
	return JSON.stringify(to_dictionary(position), "  " if pretty else "")

static func from_json(text: String) -> Dictionary:
	var json := JSON.new()
	var error := json.parse(text)
	if error != OK:
		return {"position": null, "errors": ["JSON parse error at line %s: %s" % [json.get_error_line(), json.get_error_message()]]}
	if not json.data is Dictionary:
		return {"position": null, "errors": ["Position JSON must contain an object."]}
	return from_dictionary(json.data)

static func from_dictionary(data: Dictionary) -> Dictionary:
	var errors: Array[String] = []
	if data.get("schema", "") != "crpg_chess_position":
		errors.append("Unknown position schema.")
	var input_version := int(data.get("version", -1))
	if input_version not in [1, 2, 3, 4, ChessPosition.CURRENT_SCHEMA_VERSION]:
		errors.append("Unsupported position version.")
	var board_data = data.get("board", {})
	if not board_data is Dictionary:
		errors.append("Board must be an object.")
		board_data = {}
	var position := ChessPosition.new()
	position.schema_version = ChessPosition.CURRENT_SCHEMA_VERSION if input_version in [1, 2, 3, 4] else input_version
	position.board_size = Vector2i(int(board_data.get("rows", 0)), int(board_data.get("columns", 0)))
	position.board_type = StringName(board_data.get("type", "default"))
	position.current_turn = String(data.get("current_turn", ""))
	position.next_state_id = maxi(1, int(data.get("next_state_id", 1)))
	var rules = data.get("rules", {})
	if rules is Dictionary:
		position.active_ability_cooldowns_disabled = bool(rules.get("active_ability_cooldowns_disabled", false))
	if data.has("global_turn_number"):
		position.global_turn_number = maxi(1, int(data.get("global_turn_number", 1)))
	else:
		# Positions saved before shared rounds derived Quarterly's cycle from
		# individual player actions. Preserve their approximate battle progress.
		position.global_turn_number = maxi(1, floori(float(data.get("global_ply_count", 0)) / 2.0) + 1)
	var battle = data.get("battle", {})
	if battle is Dictionary:
		position.battle_over = bool(battle.get("over", false))
		position.battle_result = String(battle.get("result", ""))
		for color in battle.get("defeated_king_colors", []):
			position.defeated_king_colors.append(String(color))
	var counts = data.get("fool_captures", {})
	if counts is Dictionary:
		for color in counts:
			var value = counts[color]
			if color not in ["white", "black"] or typeof(value) not in [TYPE_INT, TYPE_FLOAT] or value != int(value) or value < 0 or value > 12:
				errors.append("Invalid Fool capture tally.")
			else:
				position.fool_captures[color] = int(value)
	else:
		errors.append("Invalid Fool army data.")
	if battle is Dictionary: position.victory_reason = String(battle.get("reason", ""))
	var lunacy = data.get("lunacy", {})
	if lunacy is Dictionary:
		position.lunacy_by_color = {"white": int(lunacy.get("white", 0)), "black": int(lunacy.get("black", 0))}
		var turns = lunacy.get("socratic_turns", {})
		if turns is Dictionary:
			position.socratic_turns_by_color = {"white": int(turns.get("white", 0)), "black": int(turns.get("black", 0))}
	var random_states = data.get("random_states", {})
	if random_states is Dictionary:
		for key in random_states:
			var encoded = random_states[key]
			if encoded is String and String(encoded).is_valid_int():
				position.random_states[StringName(key)] = int(encoded)
			elif encoded is int:
				# Accept hand-authored dictionaries while emitting strings ourselves.
				position.random_states[StringName(key)] = encoded
	var last = data.get("last_move")
	if last is Dictionary:
		position.last_move.is_present = true
		position.last_move.from = _decode_coord(last.get("from", []), errors, "last_move.from")
		position.last_move.to = _decode_coord(last.get("to", []), errors, "last_move.to")
		position.last_move.piece_type_id = StringName(last.get("piece_type", ""))
		position.last_move.piece_color = String(last.get("piece_color", ""))
	var raw_pieces = data.get("pieces", [])
	if not raw_pieces is Array:
		errors.append("Pieces must be an array.")
		raw_pieces = []
	for index in range(raw_pieces.size()):
		var raw = raw_pieces[index]
		if not raw is Dictionary:
			errors.append("Piece %s must be an object." % index)
			continue
		var piece := ChessPieceState.new()
		piece.type_id = StringName(raw.get("type", ""))
		piece.piece_id = String(raw.get("id", ""))
		piece.color = String(raw.get("color", ""))
		piece.coordinate = _decode_coord(raw.get("coordinate", []), errors, "pieces[%s].coordinate" % index)
		piece.max_hp = int(raw.get("max_hp", 1))
		piece.current_hp = int(raw.get("current_hp", piece.max_hp))
		piece.attack_power = int(raw.get("attack_power", 1))
		piece.has_moved = bool(raw.get("has_moved", false))
		piece.stunned = bool(raw.get("stunned", false))
		piece.stun_timer = int(raw.get("stun_timer", 0))
		piece.current_cooldown = int(raw.get("current_cooldown", 0))
		piece.cooldown_reset_pending = bool(raw.get("cooldown_reset_pending", false))
		piece.initial_cooldown_turn_pending = bool(raw.get("initial_cooldown_turn_pending", false))
		for movement_type in raw.get("granted_movement_types", []):
			piece.granted_movement_types.append(StringName(movement_type))
		var custom = raw.get("custom", {})
		piece.custom_state = custom.duplicate(true) if custom is Dictionary else {}
		_normalize_piece_custom_state(piece)
		position.pieces.append(piece)
	for raw in data.get("tile_effects", []):
		if not raw is Dictionary: continue
		var effect := ChessTileEffectState.new()
		effect.effect_id = String(raw.get("id", "")); effect.type_id = StringName(raw.get("type", ""))
		effect.coordinate = _decode_coord(raw.get("coordinate", []), errors, "tile_effect.coordinate")
		effect.owner_color = String(raw.get("owner_color", "")); effect.source_piece_id = String(raw.get("source_piece_id", ""))
		var effect_custom = raw.get("custom", {})
		effect.custom_state = effect_custom.duplicate(true) if effect_custom is Dictionary else {}
		position.tile_effects.append(effect)
	for raw in data.get("autonomous_entities", []):
		if not raw is Dictionary: continue
		var entity := ChessAutonomousEntityState.new()
		entity.entity_id = String(raw.get("id", "")); entity.type_id = StringName(raw.get("type", ""))
		entity.coordinate = _decode_coord(raw.get("coordinate", []), errors, "autonomous_entity.coordinate")
		entity.owner_color = String(raw.get("owner_color", "")); entity.source_piece_id = String(raw.get("source_piece_id", "")); entity.target_piece_id = String(raw.get("target_piece_id", ""))
		var entity_custom = raw.get("custom", {})
		entity.custom_state = entity_custom.duplicate(true) if entity_custom is Dictionary else {}
		position.autonomous_entities.append(entity)
	if not data.has("next_state_id"):
		position.next_state_id = _derived_next_state_id(position)
	if position.battle_over:
		# Older final positions could retain spent arrows after their Archer King died.
		for effect in position.tile_effects.duplicate():
			if effect.type_id == &"archer_arrow" and effect.owner_color in position.defeated_king_colors and not effect.source_piece_id.is_empty():
				if not position.pieces.any(func(piece): return piece.piece_id == effect.source_piece_id):
					position.tile_effects.erase(effect)
	var validation := ChessPositionValidator.validate(position)
	errors.append_array(validation.structural_errors)
	return {"position": position if errors.is_empty() else null, "errors": errors}


static func _normalize_piece_custom_state(piece: ChessPieceState) -> void:
	var type_id := ChessPieceCatalog.normalize_type_id(piece.type_id)
	if type_id in ArcherCoreRules.TYPES:
		var target = piece.custom_state.get("draw_target", [-1, -1])
		piece.custom_state["draw_target"] = [int(target[0]), int(target[1])] if target is Array and target.size() == 2 else [-1, -1]
		piece.custom_state["draw_turns_waited"] = int(piece.custom_state.get("draw_turns_waited", 0))
		piece.custom_state["arrows"] = int(piece.custom_state.get("arrows", 2))
	elif type_id == &"slime_king":
		var swallowed = piece.custom_state.get("engulfed_piece", {})
		piece.custom_state["engulfed_piece"] = swallowed.duplicate(true) if swallowed is Dictionary else {}
		piece.custom_state["engulf_turns_remaining"] = int(piece.custom_state.get("engulf_turns_remaining", 0))
	elif type_id == &"cannon_king" and piece.custom_state.has("scheduled_arc_cooldown"):
		piece.custom_state["scheduled_arc_cooldown"] = int(piece.custom_state.scheduled_arc_cooldown)

static func _decode_coord(value, errors: Array[String], field: String) -> Vector2i:
	if not value is Array or value.size() != 2:
		errors.append("%s must be a two-item array." % field)
		return Vector2i.ZERO
	return Vector2i(int(value[0]), int(value[1]))

static func _encode_random_states(states: Dictionary) -> Dictionary:
	var result := {}
	var keys := states.keys()
	keys.sort_custom(func(a, b): return String(a) < String(b))
	for key in keys:
		result[String(key)] = str(int(states[key]))
	return result

static func _derived_next_state_id(position: ChessPosition) -> int:
	var next_id := 1
	var ids: Array[String] = []
	for piece in position.pieces: ids.append(piece.piece_id)
	for effect in position.tile_effects: ids.append(effect.effect_id)
	for entity in position.autonomous_entities: ids.append(entity.entity_id)
	for id in ids:
		var suffix := id.get_slice("_", id.get_slice_count("_") - 1)
		if suffix.is_valid_int(): next_id = maxi(next_id, suffix.to_int() + 1)
	return next_id
