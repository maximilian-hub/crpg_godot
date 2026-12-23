extends "res://tools/dupre_supplement.gd"
## Replay settled transitions with the authoritative rules. Return only the
## public pre-action snapshot a second, independent search is allowed to see.

func _decode(data: Dictionary) -> ChessCoreState:
	var s := super._decode(data)
	if s != null:
		for entity in s.autonomous_entities:
			entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	return s


func _find(s: ChessCoreState, move) -> ChessCoreAction:
	# Same command can be native and granted. Keep all routes in search.
	var p := s.piece_by_id(move.piece_id)
	if p == null or p.granted_movement_types.is_empty(): return super._find(s, move)
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		if a.color == move.color and Audit.matches(move, Desc.descriptor(a)): return a
	_require(false, "unknown granted route")
	return null


func _grade(item: Dictionary) -> Dictionary:
	var previous := _decode(item.start)
	var public := {}
	for frame in item.steps:
		label = item.id + "." + str(int(frame.index))
		if previous == null: return {}
		if frame.search:
			var pos := ClassicChessCore.export_position(previous)
			pos.random_states.clear()
			for stream in [&"archer_volley", &"lunacy", &"wraith_curse_mark"]:
				var key := "dupre-v1/%s/%s/%d" % [stream, pos.current_turn, pos.global_turn_number]
				pos.random_states[stream] = ClassicChessCore.seeded_random_state(key.hash())
			public[label] = _position(ClassicChessCore.import_position(pos).state)
		var after := _transition(previous, frame.action, frame.selections, [])
		previous = _decode(frame.position)
		if after == null or previous == null: return {}
		_require(_position(after) == _position(previous), "recorded transition changed")
	return {"id":item.id, "positions":public}
