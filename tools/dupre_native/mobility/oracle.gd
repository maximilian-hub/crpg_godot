extends "res://tools/dupre_native/rules.gd"
## Untimed oracle. A move belongs to the original actor even after turn entry.
## Only settled ordinary moves enter the preference comparison.

func _initial(item: Dictionary) -> ChessCoreState:
	if item.has("position"):
		var state := _decode(item.position)
		if state == null: return null
		# JSON numbers inside untyped entity metadata arrive as floats.
		for entity in state.autonomous_entities:
			var turn = entity.custom_state.landing_turn
			if not _require(int(turn) == turn, "nonintegral landing turn"): return null
			entity.custom_state.landing_turn = int(turn)
		return state
	var king := StringName(item.king)
	var start := ChessPositionPresets.normal_start(king, king)
	for i in start.pieces.size():
		start.pieces[i].piece_id = "piece_%d" % (i + 1)
	start.next_state_id = start.pieces.size() + 1
	for stream in [&"archer_volley", &"lunacy", &"wraith_curse_mark"]:
		start.random_states[stream] = ClassicChessCore.seeded_random_state(int(item.seed))
	var s := _line(ClassicChessCore.import_position(start).state, item.opening, [])
	if s == null or not _require(s.current_turn == item.side and not s.battle_over, "unexpected actor"): return null
	var pos := ClassicChessCore.export_position(s)
	pos.random_states.clear()
	for stream in [&"archer_volley", &"lunacy", &"wraith_curse_mark"]:
		var key := "dupre-v1/%s/%s/%d" % [stream, pos.current_turn, pos.global_turn_number]
		pos.random_states[stream] = ClassicChessCore.seeded_random_state(key.hash())
	return ClassicChessCore.import_position(pos).state


func _mobility(s: ChessCoreState, side: String) -> Dictionary:
	var seen := {}
	var routes := 0
	for a in ClassicChessCore.analysis_actions(s, side):
		if a.kind != ChessCoreAction.Kind.MOVE: continue
		var piece := s.piece_by_id(a.piece_id)
		if piece.type_id not in [&"knight", &"bishop"]: continue
		routes += 1
		seen[[a.piece_id, a.target]] = true
	return {"count":seen.size(), "routes":routes}


func _quiet(s: ChessCoreState, a: ChessCoreAction) -> ChessCoreState:
	if a.kind != ChessCoreAction.Kind.MOVE or a.path.size() != 1 or s.occupant(a.target) != null: return null
	if not s.autonomous_entities.is_empty() or not s.tile_effects.is_empty(): return null
	var p := s.piece_by_id(a.piece_id)
	var shift := absi(a.from.y - a.target.y)
	if p.is_king() and shift == 2: return null
	if p.type_id == &"pawn" and shift > 0: return null # en passant
	var step := ClassicChessCore.resolve_action(s, a, false)
	if step.status == PENDING: return null
	if not _require(step.status == OK_STEP and step.state.random_states == s.random_states, "invalid or stochastic move"): return null
	var child := step.state
	if child.battle_over or child.current_turn == a.color or child.pieces.size() != s.pieces.size(): return null
	return child


func _grade(item: Dictionary) -> Dictionary:
	var s := _initial(item)
	if s == null: return {}
	var before := immutable(s)
	var row := {"id":item.id, "position":_position(s)}
	if item.get("prepare", false): return row
	var side := s.current_turn
	row["start"] = _mobility(s, side)
	row["moves"] = []
	for a in ClassicChessCore.legal_actions(s, side):
		var move := route(a)
		var entry := {"action":move}
		var child := _quiet(s, a)
		if child != null:
			entry["mobility"] = _mobility(child, side).count
			if item.get("children", false):
				entry["child"] = _position(child)
		row.moves.append(entry)
	_require(immutable(s) == before, "analysis changed the parent")
	return row
